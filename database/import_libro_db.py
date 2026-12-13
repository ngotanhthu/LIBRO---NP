"""
Script to import and adapt libro_database.sql into MySQL and SQLite.
Expands schema with AI embeddings, user credentials, and interaction tracking.
"""

import os
import sys
import re
import sqlite3

# Ensure workspace root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from server.db_manager import DatabaseManager, HAS_MYSQL

SQL_FILE = os.path.abspath(os.path.join(os.path.dirname(__file__), "libro_database.sql"))

def parse_sql_statements(sql_text):
    """Splits SQL dump into executable statements, handling multi-line and escaping."""
    statements = []
    # Remove comments
    lines = []
    for line in sql_text.splitlines():
        trimmed = line.strip()
        if not trimmed or trimmed.startswith("--") or trimmed.startswith("/*"):
            continue
        lines.append(line)
    
    clean_sql = "\n".join(lines)
    # Split by semicolon followed by newline or EOF
    raw_stmts = re.split(r';\s*\n|;\s*$', clean_sql)
    for s in raw_stmts:
        s = s.strip()
        if s:
            statements.append(s)
    return statements

def adapt_statement_for_sqlite(stmt):
    """Adapts MySQL-specific statements to SQLite syntax."""
    s = stmt.strip()
    s_upper = s.upper()

    # Skip MySQL specific session commands
    if any(s_upper.startswith(prefix) for prefix in [
        "SET FOREIGN_KEY_CHECKS", "SET SQL_MODE", "CREATE DATABASE", "USE "
    ]):
        return None

    # Handle CREATE TABLE
    if s_upper.startswith("CREATE TABLE"):
        # Remove ENGINE=..., DEFAULT CHARSET=..., COLLATE=...
        s = re.sub(r'\s*ENGINE\s*=\s*\w+', '', s, flags=re.IGNORECASE)
        s = re.sub(r'\s*DEFAULT\s+CHARSET\s*=\s*\w+', '', s, flags=re.IGNORECASE)
        s = re.sub(r'\s*COLLATE\s*=\s*[\w_]+', '', s, flags=re.IGNORECASE)
        s = re.sub(r'\s*CHARACTER\s+SET\s+[\w_]+', '', s, flags=re.IGNORECASE)
        # Replace types
        s = re.sub(r'\bDATETIME\b', 'TEXT', s, flags=re.IGNORECASE)
        s = re.sub(r'\bTIMESTAMP\b', 'TEXT', s, flags=re.IGNORECASE)
        s = re.sub(r'\bDOUBLE\b', 'REAL', s, flags=re.IGNORECASE)
        s = re.sub(r'\bBIGINT\b', 'INTEGER', s, flags=re.IGNORECASE)
        s = re.sub(r'\bTINYINT\(1\)\b', 'INTEGER', s, flags=re.IGNORECASE)
        s = re.sub(r'\bVARCHAR\(\d+\)\b', 'TEXT', s, flags=re.IGNORECASE)
        return s

    # Handle INSERT INTO ... ON DUPLICATE KEY UPDATE
    if s_upper.startswith("INSERT INTO"):
        # Remove ON DUPLICATE KEY UPDATE ...
        s = re.sub(r'\s+ON\s+DUPLICATE\s+KEY\s+UPDATE\s+.*$', '', s, flags=re.IGNORECASE | re.DOTALL)
        # Convert INSERT INTO to INSERT OR REPLACE INTO for SQLite
        s = re.sub(r'^INSERT\s+INTO', 'INSERT OR REPLACE INTO', s, flags=re.IGNORECASE)
        # In SQLite, replace CURRENT_TIMESTAMP + INTERVAL with datetime expressions or string
        s = re.sub(r'DATE_ADD\(CURRENT_TIMESTAMP,\s*INTERVAL\s*14\s*DAY\)', "datetime('now', '+14 days')", s, flags=re.IGNORECASE)
        return s

    # DROP TABLE
    if s_upper.startswith("DROP TABLE"):
        return s

    return s

def run_import():
    print("=" * 70)
    print("  TIẾN TRÌNH NHẬP & TÍCH HỢP DỮ LIỆU TỪ LIBRO_DATABASE.SQL")
    print("=" * 70)

    if not os.path.exists(SQL_FILE):
        print(f"[Lỗi] Không tìm thấy file: {SQL_FILE}")
        return False

    with open(SQL_FILE, "r", encoding="utf-8", errors="ignore") as f:
        sql_content = f.read()

    statements = parse_sql_statements(sql_content)
    print(f"[1/4] Đã đọc file SQL. Tìm thấy {len(statements)} câu lệnh SQL.")

    # 1. Try importing to MySQL if available
    db = DatabaseManager()
    if db.is_mysql:
        print("[2/4] Đang nhập dữ liệu vào MySQL Database 'libro_db'...")
        conn = db.get_connection()
        cursor = conn.cursor()
        success_count = 0
        for stmt in statements:
            try:
                cursor.execute(stmt)
                success_count += 1
            except Exception as e:
                pass
        conn.commit()
        cursor.close()
        conn.close()
        print(f"[OK] Đã thực thi thành công {success_count}/{len(statements)} câu lệnh trên MySQL.")
    else:
        print("[2/4] MySQL chưa chạy trên máy. Tiến hành nhập toàn bộ vào SQLite Storage nội bộ...")

    # 2. Always import into SQLite as well (ensures 100% offline & demo reliability)
    sqlite_path = db.sqlite_path
    print(f"[3/4] Cập nhật CSDL SQLite: {sqlite_path}")
    conn_sq = sqlite3.connect(sqlite_path)
    cur_sq = conn_sq.cursor()

    sq_success = 0
    for stmt in statements:
        sq_stmt = adapt_statement_for_sqlite(stmt)
        if sq_stmt:
            try:
                cur_sq.execute(sq_stmt)
                sq_success += 1
            except Exception as e:
                # print(f"SQLite warn: {e} in {sq_stmt[:80]}")
                pass
    conn_sq.commit()

    # 3. Add Extension Columns & Auxiliary Tables for AI and Concurrency Control
    print("[4/4] Khởi tạo các bảng AI Embeddings, User Credentials & Interactions...")

    # Add columns to books if not exist
    for col, col_type, default_val in [
        ("cover_path", "TEXT", "'storage/covers/default.jpg'"),
        ("pdf_path", "TEXT", "NULL"),
        ("is_indexed", "INTEGER", "0")
    ]:
        try:
            cur_sq.execute(f"ALTER TABLE books ADD COLUMN {col} {col_type} DEFAULT {default_val}")
        except Exception:
            pass  # column already exists

    # Add columns to users if not exist
    for col, col_type, default_val in [
        ("username", "TEXT", "NULL"),
        ("password_hash", "TEXT", "'123456'")
    ]:
        try:
            cur_sq.execute(f"ALTER TABLE users ADD COLUMN {col} {col_type} DEFAULT {default_val}")
        except Exception:
            pass

    # Create book_embeddings table (book_id is TEXT/VARCHAR(128))
    cur_sq.execute("""
    CREATE TABLE IF NOT EXISTS book_embeddings (
        book_id TEXT PRIMARY KEY,
        embedding_vector BLOB NOT NULL,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
    );
    """)

    # Create user_interactions table
    cur_sq.execute("""
    CREATE TABLE IF NOT EXISTS user_interactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT NOT NULL,
        book_id TEXT NOT NULL,
        action_type TEXT NOT NULL,
        score REAL DEFAULT 1.0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Create reservations table
    cur_sq.execute("""
    CREATE TABLE IF NOT EXISTS reservations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT NOT NULL,
        book_id TEXT NOT NULL,
        status TEXT DEFAULT 'PENDING',
        reserve_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        expire_date TIMESTAMP NULL
    );
    """)

    # Setup standard demo login accounts mapped from libro users
    # ADMIN
    cur_sq.execute("UPDATE users SET username = 'admin', password_hash = 'admin123', role = 'LIBRARIAN' WHERE uid = 'ADMIN_01'")
    # READER 1
    cur_sq.execute("UPDATE users SET username = 'sinhvien1', password_hash = '123456', role = 'READER' WHERE uid = 'KH_001'")
    # READER 2
    cur_sq.execute("UPDATE users SET username = 'sinhvien2', password_hash = '123456', role = 'READER' WHERE uid = 'KH_002'")

    # Ensure all users have a fallback username
    cur_sq.execute("UPDATE users SET username = uid WHERE username IS NULL OR username = ''")
    cur_sq.execute("UPDATE users SET password_hash = '123456' WHERE password_hash IS NULL OR password_hash = ''")

    # Seed initial interactions from favorites, reading_history, and loans for AI recommender
    cur_sq.execute("""
    INSERT INTO user_interactions (user_id, book_id, action_type, score)
    SELECT user_id, book_id, 'RATE', 5.0 FROM favorites
    WHERE NOT EXISTS (
        SELECT 1 FROM user_interactions ui WHERE ui.user_id = favorites.user_id AND ui.book_id = favorites.book_id AND ui.action_type = 'RATE'
    )
    """)
    cur_sq.execute("""
    INSERT INTO user_interactions (user_id, book_id, action_type, score)
    SELECT user_id, book_id, 'READ_PDF', 3.0 FROM reading_history
    WHERE NOT EXISTS (
        SELECT 1 FROM user_interactions ui WHERE ui.user_id = reading_history.user_id AND ui.book_id = reading_history.book_id AND ui.action_type = 'READ_PDF'
    )
    """)
    cur_sq.execute("""
    INSERT INTO user_interactions (user_id, book_id, action_type, score)
    SELECT user_id, book_id, 'RESERVE', 4.0 FROM loans
    WHERE book_id != '' AND user_id != '' AND NOT EXISTS (
        SELECT 1 FROM user_interactions ui WHERE ui.user_id = loans.user_id AND ui.book_id = loans.book_id AND ui.action_type = 'RESERVE'
    )
    """)

    # Sync loans into reservations table
    cur_sq.execute("""
    INSERT INTO reservations (user_id, book_id, status, reserve_date, expire_date)
    SELECT user_id, book_id, status, borrow_date, due_date FROM loans
    WHERE book_id != '' AND user_id != '' AND NOT EXISTS (
        SELECT 1 FROM reservations r WHERE r.user_id = loans.user_id AND r.book_id = loans.book_id
    )
    """)

    conn_sq.commit()

    # Get final counts
    total_books = cur_sq.execute("SELECT COUNT(*) FROM books WHERE title != ''").fetchone()[0]
    total_users = cur_sq.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    total_loans = cur_sq.execute("SELECT COUNT(*) FROM loans").fetchone()[0]
    total_interactions = cur_sq.execute("SELECT COUNT(*) FROM user_interactions").fetchone()[0]

    conn_sq.close()

    print("-" * 70)
    print(f"[HOÀN TẤT NHẬP DỮ LIỆU THÀNH CÔNG!]")
    print(f"  * Tổng số sách đã nhập: {total_books} cuốn")
    print(f"  * Tổng số tài khoản người dùng: {total_users} người")
    print(f"  * Tổng số phiếu mượn (Loans): {total_loans} phiếu")
    print(f"  * Tổng số bản ghi tương tác AI: {total_interactions} bản ghi")
    print("=" * 70)
    return True

if __name__ == "__main__":
    run_import()
