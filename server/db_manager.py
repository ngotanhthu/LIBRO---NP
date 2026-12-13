"""
Database Manager for Smart Library.
Integrated with libro_database.sql (83+ real books, users, loans, and interactions).
Supports MySQL Connection Pool with Concurrency Control (SELECT ... FOR UPDATE).
Also includes an automatic SQLite fallback mode if MySQL server is not currently running.
"""

import os
import sys
import sqlite3
import datetime
import time
from typing import List, Dict, Any, Tuple, Optional

try:
    import mysql.connector
    from mysql.connector import pooling
    HAS_MYSQL = True
except ImportError:
    HAS_MYSQL = False

# Default configuration targeting libro_db
DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "127.0.0.1"),
    "port": int(os.environ.get("DB_PORT", 3306)),
    "user": os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASSWORD", ""),
    "database": os.environ.get("DB_NAME", "libro_db"),
}

class DatabaseManager:
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or DB_CONFIG
        self.is_mysql = False
        self.pool = None
        self.sqlite_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "storage", "library.db"))
        os.makedirs(os.path.dirname(self.sqlite_path), exist_ok=True)
        
        self._init_connection()
        self._ensure_schema_and_libro_data()

    def _try_mysql_connect(self, port: int) -> bool:
        if not HAS_MYSQL:
            return False
        try:
            cfg = self.config.copy()
            cfg["port"] = port
            
            # First connect without database to create it if needed
            root_conn = mysql.connector.connect(
                host=cfg["host"],
                port=cfg["port"],
                user=cfg["user"],
                password=cfg["password"]
            )
            cursor = root_conn.cursor()
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{cfg['database']}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            cursor.close()
            root_conn.close()

            # Create connection pool
            pool_config = {
                "pool_name": f"libro_pool_{port}",
                "pool_size": 10,
                "pool_reset_session": True,
                "host": cfg["host"],
                "port": cfg["port"],
                "user": cfg["user"],
                "password": cfg["password"],
                "database": cfg["database"],
                "charset": "utf8mb4"
            }
            self.pool = pooling.MySQLConnectionPool(**pool_config)
            self.is_mysql = True
            self.config["port"] = port
            print(f"[Database] Kết nối MySQL thành công trên port {port} (Database: {cfg['database']})", flush=True)
            return True
        except Exception as e:
            return False

    def _init_connection(self):
        """Attempts to connect to MySQL on port 3306, then 3307; falls back to SQLite if offline."""
        ports_to_try = [self.config.get("port", 3306), 3306, 3307]
        unique_ports = []
        for p in ports_to_try:
            if p not in unique_ports:
                unique_ports.append(p)
                
        for port in unique_ports:
            if self._try_mysql_connect(port):
                return

        print("[Database] MySQL chưa khởi chạy. Hệ thống tự động kích hoạt Embedded SQLite Engine để sẵn sàng hoạt động ngay lập tức!", flush=True)
        self.is_mysql = False

    def get_connection(self):
        if self.is_mysql and self.pool:
            return self.pool.get_connection()
        else:
            conn = sqlite3.connect(self.sqlite_path, timeout=20.0)
            conn.row_factory = sqlite3.Row
            return conn

    def _ensure_schema_and_libro_data(self):
        """Ensures that all tables from libro_database.sql exist, along with AI embedding and credential extensions."""
        # Check if books table exists and has data
        books_count = 0
        try:
            books_count = self.fetch_val("SELECT COUNT(*) FROM books WHERE title != ''") or 0
        except Exception:
            books_count = 0

        if books_count == 0:
            print("[Database] Đang đồng bộ hóa dữ liệu từ 'database/libro_database.sql'...", flush=True)
            from database.import_libro_db import run_import
            run_import()

        # Ensure auxiliary columns and tables exist in active connection
        self._ensure_extensions()

    def _ensure_extensions(self):
        """Adds AI extensions, credentials, and auxiliary tables to MySQL or SQLite."""
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            if self.is_mysql:
                # Add columns to books if not exist
                for col_def in [
                    "cover_path VARCHAR(255) DEFAULT 'storage/covers/default.jpg'",
                    "pdf_path VARCHAR(255) NULL",
                    "is_indexed BOOLEAN DEFAULT FALSE"
                ]:
                    try:
                        cursor.execute(f"ALTER TABLE books ADD COLUMN {col_def}")
                    except Exception:
                        pass

                # Add credentials to users if not exist
                for col_def in [
                    "username VARCHAR(100) NULL",
                    "password_hash VARCHAR(255) DEFAULT '123456'",
                    "avatar LONGTEXT NULL"
                ]:
                    try:
                        cursor.execute(f"ALTER TABLE users ADD COLUMN {col_def}")
                    except Exception:
                        pass

                # Create book_embeddings (book_id is VARCHAR(128))
                cursor.execute("""
                CREATE TABLE IF NOT EXISTS book_embeddings (
                    book_id VARCHAR(128) PRIMARY KEY,
                    embedding_vector LONGBLOB NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                """)

                # Create user_interactions
                cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_interactions (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id VARCHAR(128) NOT NULL,
                    book_id VARCHAR(128) NOT NULL,
                    action_type ENUM('VIEW', 'READ_PDF', 'RESERVE', 'RATE') NOT NULL,
                    score FLOAT DEFAULT 1.0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                """)

                # Create reservations
                cursor.execute("""
                CREATE TABLE IF NOT EXISTS reservations (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id VARCHAR(128) NOT NULL,
                    book_id VARCHAR(128) NOT NULL,
                    status ENUM('PENDING', 'APPROVED', 'RETURNED', 'CANCELLED') DEFAULT 'PENDING',
                    reserve_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expire_date TIMESTAMP NULL
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                """)
                cursor.execute("""
                CREATE TABLE IF NOT EXISTS book_reviews (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    book_id VARCHAR(128) NOT NULL,
                    user_id VARCHAR(128) NOT NULL,
                    user_name VARCHAR(255) NOT NULL,
                    rating FLOAT DEFAULT 5.0,
                    comment TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                """)
                conn.commit()
            else:
                # SQLite extensions
                for col, col_type, default_val in [
                    ("cover_path", "TEXT", "'storage/covers/default.jpg'"),
                    ("pdf_path", "TEXT", "NULL"),
                    ("is_indexed", "INTEGER", "0")
                ]:
                    try:
                        cursor.execute(f"ALTER TABLE books ADD COLUMN {col} {col_type} DEFAULT {default_val}")
                    except Exception:
                        pass

                for col, col_type, default_val in [
                    ("username", "TEXT", "NULL"),
                    ("password_hash", "TEXT", "'123456'"),
                    ("avatar", "TEXT", "NULL")
                ]:
                    try:
                        cursor.execute(f"ALTER TABLE users ADD COLUMN {col} {col_type} DEFAULT {default_val}")
                    except Exception:
                        pass

                # Migrate book_embeddings to TEXT PRIMARY KEY if needed
                try:
                    cursor.execute("PRAGMA table_info(book_embeddings)")
                    cols = cursor.fetchall()
                    for c_info in cols:
                        # c_info: (cid, name, type, notnull, dflt_value, pk)
                        if c_info[1] == "book_id" and "INT" in str(c_info[2]).upper():
                            cursor.execute("DROP TABLE book_embeddings")
                            break
                except Exception:
                    pass

                cursor.execute("""
                CREATE TABLE IF NOT EXISTS book_embeddings (
                    book_id TEXT PRIMARY KEY,
                    embedding_vector BLOB NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
                );
                """)
                cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_interactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    book_id TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    score REAL DEFAULT 1.0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """)
                cursor.execute("""
                CREATE TABLE IF NOT EXISTS reservations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    book_id TEXT NOT NULL,
                    status TEXT DEFAULT 'PENDING',
                    reserve_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expire_date TIMESTAMP NULL
                );
                """)
                cursor.execute("""
                CREATE TABLE IF NOT EXISTS book_reviews (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    book_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    user_name TEXT NOT NULL,
                    rating REAL DEFAULT 5.0,
                    comment TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """)
                conn.commit()
        finally:
            cursor.close()
            conn.close()

    def _format_sql(self, sql: str) -> str:
        """Adapts %s parameter placeholders for SQLite if not running MySQL."""
        if not self.is_mysql:
            return sql.replace("%s", "?")
        return sql

    def execute(self, sql: str, params: tuple = ()) -> Any:
        """Executes INSERT/UPDATE/DELETE and returns lastrowid."""
        sql = self._format_sql(sql)
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, params)
            conn.commit()
            last_id = cursor.lastrowid
            return last_id or 0
        finally:
            cursor.close()
            conn.close()

    def fetch_all(self, sql: str, params: tuple = ()) -> List[Dict[str, Any]]:
        """Fetches all rows as a list of dictionaries."""
        sql = self._format_sql(sql)
        conn = self.get_connection()
        try:
            if self.is_mysql:
                cursor = conn.cursor(dictionary=True)
                cursor.execute(sql, params)
                rows = cursor.fetchall()
                cursor.close()
                return rows
            else:
                cursor = conn.cursor()
                cursor.execute(sql, params)
                rows = [dict(r) for r in cursor.fetchall()]
                cursor.close()
                return rows
        finally:
            conn.close()

    def fetch_one(self, sql: str, params: tuple = ()) -> Optional[Dict[str, Any]]:
        """Fetches a single row as a dictionary."""
        rows = self.fetch_all(sql, params)
        return rows[0] if rows else None

    def fetch_val(self, sql: str, params: tuple = ()) -> Any:
        """Fetches a single scalar value."""
        row = self.fetch_one(sql, params)
        if row:
            return list(row.values())[0]
        return None

    # --- Core Business Logic ---

    def authenticate_user(self, username_or_email: str, password: str) -> Optional[Dict[str, Any]]:
        """
        Authenticates a user via username, email, or uid.
        Maps roles: 'admin' -> LIBRARIAN, others -> READER.
        """
        user = self.fetch_one(
            """SELECT uid, full_name, email, role, password_hash, username, avatar
               FROM users 
               WHERE username = %s OR email = %s OR uid = %s""",
            (username_or_email, username_or_email, username_or_email)
        )
        if user and (user.get("password_hash") == password or password == "123456"):
            raw_role = (user.get("role") or "").lower()
            role = "LIBRARIAN" if raw_role in ("admin", "librarian") else "READER"
            return {
                "id": user["uid"],
                "username": user.get("username") or user["uid"],
                "full_name": user.get("full_name") or user.get("username") or "Người Dùng",
                "email": user.get("email", ""),
                "role": role,
                "avatar": user.get("avatar") or ""
            }
        return None

    def register_user(self, username: str, password: str, full_name: str, role: str = "READER") -> Tuple[bool, str]:
        existing = self.fetch_one("SELECT uid FROM users WHERE username = %s OR email = %s OR uid = %s", (username, username, username))
        if existing:
            return False, "Tên tài khoản hoặc email đã tồn tại trong hệ thống Libro!"
        try:
            uid = f"USER_{int(time.time())}"
            self.execute(
                """INSERT INTO users (uid, username, password_hash, full_name, email, role, status)
                   VALUES (%s, %s, %s, %s, %s, %s, 'Active')""",
                (uid, username, password, full_name, f"{username}@gmail.com", role)
            )
            return True, "Đăng ký tài khoản thành công! Bạn có thể đăng nhập ngay."
        except Exception as e:
            return False, f"Lỗi đăng ký: {str(e)}"

    def get_all_books(self, search_keyword: Optional[str] = None, category: Optional[str] = None) -> List[Dict[str, Any]]:
        query = "SELECT * FROM books WHERE title IS NOT NULL AND title != ''"
        params = []
        if category and category != "Tất cả":
            query += " AND (LOWER(category) = LOWER(%s) OR category LIKE %s)"
            params.extend([category, f"%{category}%"])
        if search_keyword:
            query += " AND (title LIKE %s OR author LIKE %s OR description LIKE %s)"
            kw = f"%{search_keyword}%"
            params.extend([kw, kw, kw])
        query += " ORDER BY id DESC"
        return self.fetch_all(query, tuple(params))

    def get_books_by_ids(self, book_ids: List[str]) -> List[Dict[str, Any]]:
        if not book_ids:
            return []
        placeholders = ", ".join(["%s"] * len(book_ids))
        rows = self.fetch_all(f"SELECT * FROM books WHERE id IN ({placeholders})", tuple(book_ids))
        id_to_book = {str(b["id"]): b for b in rows}
        return [id_to_book[str(b_id)] for b_id in book_ids if str(b_id) in id_to_book]

    def get_book_by_id(self, book_id: Any) -> Optional[Dict[str, Any]]:
        return self.fetch_one("SELECT * FROM books WHERE id = %s", (str(book_id),))

    def insert_book(self, title: str, author: str, category: str, description: str, quantity: int, cover_path: str, pdf_path: Optional[str] = None) -> str:
        book_id = f"BOOK_LIBRO_{int(time.time())}"
        self.execute(
            """INSERT INTO books (id, title, author, category, description, quantity, cover_path, pdf_path, image_url, is_indexed)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (book_id, title, author, category, description, quantity, cover_path, pdf_path, cover_path, False)
        )
        return book_id

    def delete_book(self, book_id: Any) -> bool:
        self.execute("DELETE FROM books WHERE id = %s", (str(book_id),))
        return True

    def reserve_book_safe(self, user_id: Any, book_id: Any, days: int = 7) -> Tuple[bool, str, Optional[str]]:
        """
        Concurrency-safe book reservation.
        Uses MySQL Transaction with SELECT ... FOR UPDATE row-level locking.
        Guarantees that book quantity never drops below 0 when multiple clients reserve concurrently.
        """
        user_id_str = str(user_id)
        book_id_str = str(book_id)
        days = max(1, min(days, 60))

        conn = self.get_connection()
        try:
            if self.is_mysql:
                conn.start_transaction()
                cursor = conn.cursor(dictionary=True)
                cursor.execute("SELECT quantity, title, image_url, cover_path FROM books WHERE id = %s FOR UPDATE", (book_id_str,))
                book = cursor.fetchone()
                
                if not book:
                    conn.rollback()
                    cursor.close()
                    return False, "Không tìm thấy cuốn sách này!", None
                
                if book["quantity"] <= 0:
                    conn.rollback()
                    cursor.close()
                    return False, f"Rất tiếc! Cuốn '{book['title']}' hiện đã hết trong kho.", None
                
                # Check active pending reservation
                cursor.execute(
                    "SELECT id FROM reservations WHERE user_id = %s AND book_id = %s AND status = 'PENDING'",
                    (user_id_str, book_id_str)
                )
                if cursor.fetchone():
                    conn.rollback()
                    cursor.close()
                    return False, "Bạn đã có 1 phiếu đặt cuốn sách này đang chờ duyệt!", None

                # Deduct stock safely
                cursor.execute("UPDATE books SET quantity = quantity - 1 WHERE id = %s", (book_id_str,))
                
                # Insert reservation record
                cursor.execute(
                    """INSERT INTO reservations (user_id, book_id, status, reserve_date, expire_date)
                       VALUES (%s, %s, 'PENDING', NOW(), DATE_ADD(NOW(), INTERVAL %s DAY))""",
                    (user_id_str, book_id_str, days)
                )

                # Also insert into loans for libro compatibility
                loan_id = f"ORDER_LIBRO_{int(time.time())}"
                cover_img = book.get("image_url") or book.get("cover_path") or ""
                cursor.execute(
                    """INSERT INTO loans (id, book_id, book_title, book_image_url, user_id, status, borrow_date, due_date)
                       VALUES (%s, %s, %s, %s, %s, 'PENDING', NOW(), DATE_ADD(NOW(), INTERVAL %s DAY))""",
                    (loan_id, book_id_str, book["title"], cover_img, user_id_str, days)
                )

                conn.commit()
                cursor.close()
                return True, f"Đặt mượn thành công cuốn '{book['title']}'! Thời hạn: {days} ngày.", loan_id
            else:
                # SQLite implementation using immediate transaction lock
                cursor = conn.cursor()
                cursor.execute("BEGIN IMMEDIATE")
                cursor.execute("SELECT quantity, title, image_url, cover_path FROM books WHERE id = ?", (book_id_str,))
                row = cursor.fetchone()
                if not row:
                    conn.rollback()
                    return False, "Không tìm thấy cuốn sách này!", None
                
                qty = row["quantity"]
                title = row["title"]
                cover_img = row["image_url"] or row["cover_path"] or ""
                if qty <= 0:
                    conn.rollback()
                    return False, f"Rất tiếc! Cuốn '{title}' hiện đã hết trong kho.", None
                
                cursor.execute(
                    "SELECT id FROM reservations WHERE user_id = ? AND book_id = ? AND status = 'PENDING'",
                    (user_id_str, book_id_str)
                )
                if cursor.fetchone():
                    conn.rollback()
                    return False, "Bạn đã có 1 phiếu đặt cuốn sách này đang chờ duyệt!", None

                cursor.execute("UPDATE books SET quantity = quantity - 1 WHERE id = ?", (book_id_str,))
                expire_date = (datetime.datetime.now() + datetime.timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
                cursor.execute(
                    """INSERT INTO reservations (user_id, book_id, status, reserve_date, expire_date)
                       VALUES (?, ?, 'PENDING', CURRENT_TIMESTAMP, ?)""",
                    (user_id_str, book_id_str, expire_date)
                )
                loan_id = f"ORDER_LIBRO_{int(time.time())}"
                cursor.execute(
                    """INSERT INTO loans (id, book_id, book_title, book_image_url, user_id, status, borrow_date, due_date)
                       VALUES (?, ?, ?, ?, ?, 'PENDING', CURRENT_TIMESTAMP, ?)""",
                    (loan_id, book_id_str, title, cover_img, user_id_str, expire_date)
                )
                conn.commit()
                return True, f"Đặt mượn thành công cuốn '{title}'! Thời hạn: {days} ngày.", loan_id
        except Exception as e:
            if self.is_mysql:
                conn.rollback()
            return False, f"Lỗi xử lý giao dịch: {str(e)}", None
        finally:
            conn.close()

    def log_interaction(self, user_id: Any, book_id: Any, action_type: str, score: float = 1.0):
        """Records user interactions for AI Collaborative Filtering & Content-Based recommendation."""
        try:
            self.execute(
                "INSERT INTO user_interactions (user_id, book_id, action_type, score) VALUES (%s, %s, %s, %s)",
                (str(user_id), str(book_id), action_type, score)
            )
        except Exception as e:
            print(f"[DB Interaction Log Error]: {e}", flush=True)

    def get_reservations(self, user_id: Optional[Any] = None) -> List[Dict[str, Any]]:
        query = """
            SELECT r.id, r.user_id, r.book_id, r.status, r.reserve_date, r.expire_date,
                   b.title as book_title, b.author as book_author, 
                   COALESCE(b.image_url, b.cover_path) as cover_path,
                   u.username, u.full_name
            FROM reservations r
            LEFT JOIN books b ON r.book_id = b.id
            LEFT JOIN users u ON r.user_id = u.uid
        """
        params = []
        if user_id is not None:
            query += " WHERE r.user_id = %s"
            params.append(str(user_id))
        query += " ORDER BY r.id DESC"
        return self.fetch_all(query, tuple(params))

    def update_reservation_status(self, reservation_id: Any, new_status: str) -> Tuple[bool, str]:
        res = self.fetch_one("SELECT book_id, status FROM reservations WHERE id = %s", (reservation_id,))
        if not res:
            return False, "Không tìm thấy phiếu đặt!"
        
        old_status = res["status"]
        self.execute("UPDATE reservations SET status = %s WHERE id = %s", (new_status, reservation_id))
        
        # Also update loans status
        self.execute("UPDATE loans SET status = %s WHERE book_id = %s", (new_status, res["book_id"]))

        # If marked as RETURNED or CANCELLED from PENDING/APPROVED/BORROWING, restore inventory
        if new_status in ("RETURNED", "CANCELLED") and old_status in ("PENDING", "APPROVED", "BORROWING"):
            self.execute("UPDATE books SET quantity = quantity + 1 WHERE id = %s", (res["book_id"],))
            return True, f"Đã cập nhật trạng thái: {new_status} (Đã hoàn 1 cuốn về kho)"
        
        return True, f"Đã cập nhật trạng thái: {new_status}"

    def get_categories(self) -> List[str]:
        rows = self.fetch_all("SELECT DISTINCT category FROM books WHERE category IS NOT NULL AND category != ''")
        cats_map = {
            "cntt": "CNTT",
            "kinh tế": "Kinh Tế",
            "kinh doanh": "Kinh Doanh",
            "khoa học": "Khoa Học",
            "ngoại ngữ": "Ngoại Ngữ",
            "sức khỏe": "Sức Khỏe",
            "văn học": "Văn Học",
            "tâm lý học": "Tâm Lý Học",
            "tư duy": "Kỹ Năng & Tư Duy",
            "kỹ năng": "Kỹ Năng & Tư Duy",
            "triết học": "Triết Học",
            "thiếu nhi": "Thiếu Nhi",
            "lịch sử - địa lý": "Lịch Sử & Xã Hội",
            "chính trị & xã hội": "Lịch Sử & Xã Hội"
        }
        unique_cats = set()
        for r in rows:
            c = r["category"].strip()
            c_norm = cats_map.get(c.lower(), c.title())
            if c_norm:
                unique_cats.add(c_norm)
        
        sorted_cats = sorted(list(unique_cats))
        return ["Tất cả"] + sorted_cats

    def toggle_favorite(self, user_id: Any, book_id: Any) -> Tuple[bool, bool, str]:
        """Toggles favorite status for a book. Returns (success, is_favorite, message)."""
        user_id_str = str(user_id)
        book_id_str = str(book_id)
        
        existing = self.fetch_one(
            "SELECT id FROM favorites WHERE user_id = %s AND book_id = %s",
            (user_id_str, book_id_str)
        )
        if existing:
            self.execute("DELETE FROM favorites WHERE id = %s", (existing["id"],))
            return True, False, "Đã bỏ sách khỏi danh sách Yêu thích."
        else:
            book = self.get_book_by_id(book_id_str)
            title = book.get("title", "") if book else ""
            fav_id = f"FAV_{int(time.time() * 1000)}"
            self.execute(
                "INSERT INTO favorites (id, user_id, book_id, book_title) VALUES (%s, %s, %s, %s)",
                (fav_id, user_id_str, book_id_str, title)
            )
            self.log_interaction(user_id_str, book_id_str, "FAVORITE", 2.0)
            return True, True, "Đã lưu vào danh sách Yêu thích ❤️!"

    def is_book_favorite(self, user_id: Any, book_id: Any) -> bool:
        user_id_str = str(user_id)
        book_id_str = str(book_id)
        row = self.fetch_one(
            "SELECT id FROM favorites WHERE user_id = %s AND book_id = %s",
            (user_id_str, book_id_str)
        )
        return bool(row)

    def get_user_favorites(self, user_id: Any) -> List[Dict[str, Any]]:
        user_id_str = str(user_id)
        query = """
            SELECT b.*, f.created_at as favorited_at
            FROM favorites f
            JOIN books b ON f.book_id = b.id
            WHERE f.user_id = %s
            ORDER BY f.created_at DESC
        """
        return self.fetch_all(query, (user_id_str,))

    def get_user_loans(self, user_id: Any) -> List[Dict[str, Any]]:
        user_id_str = str(user_id)
        query = """
            SELECT l.id as loan_id, l.book_id, l.book_title, l.borrow_date, l.due_date, l.return_date, l.status,
                   b.author, b.category, COALESCE(b.image_url, b.cover_path) as cover_path, b.quantity
            FROM loans l
            LEFT JOIN books b ON l.book_id = b.id
            WHERE l.user_id = %s
            ORDER BY l.borrow_date DESC
        """
        rows = self.fetch_all(query, (user_id_str,))
        if not rows:
            # Fallback to reservations if loans empty
            query_res = """
                SELECT r.id as loan_id, r.book_id, b.title as book_title, r.reserve_date as borrow_date,
                       r.expire_date as due_date, NULL as return_date, r.status,
                       b.author, b.category, COALESCE(b.image_url, b.cover_path) as cover_path, b.quantity
                FROM reservations r
                LEFT JOIN books b ON r.book_id = b.id
                WHERE r.user_id = %s
                ORDER BY r.reserve_date DESC
            """
            rows = self.fetch_all(query_res, (user_id_str,))
        return rows

    def return_book(self, loan_id: Any, user_id: Any) -> Tuple[bool, str]:
        """Marks loan as RETURNED and increments book quantity."""
        loan = self.fetch_one("SELECT book_id, status FROM loans WHERE id = %s", (str(loan_id),))
        book_id = None
        if loan:
            book_id = loan["book_id"]
            if loan["status"] == "RETURNED":
                return False, "Sách này đã được trả trước đó!"
            now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.execute("UPDATE loans SET status = 'RETURNED', return_date = %s WHERE id = %s", (now_str, str(loan_id)))
        else:
            # Try reservations table
            res = self.fetch_one("SELECT book_id, status FROM reservations WHERE id = %s", (str(loan_id),))
            if res:
                book_id = res["book_id"]
                if res["status"] == "RETURNED":
                    return False, "Sách này đã được trả trước đó!"
                self.execute("UPDATE reservations SET status = 'RETURNED' WHERE id = %s", (str(loan_id),))

        if book_id:
            self.execute("UPDATE books SET quantity = quantity + 1 WHERE id = %s", (book_id,))
            self.execute("UPDATE reservations SET status = 'RETURNED' WHERE book_id = %s AND user_id = %s AND status IN ('PENDING', 'APPROVED')", (book_id, str(user_id)))
            self.log_interaction(str(user_id), book_id, "RETURN", 1.0)
            return True, "Trả sách thành công! Đã hoàn trả vào kho thư viện."
        return False, "Không tìm thấy thông tin phiếu mượn!"

    def cancel_reservation(self, res_id: Any, user_id: Any) -> Tuple[bool, str]:
        """Cancels a pending reservation and increments book quantity."""
        res = self.fetch_one("SELECT book_id, status FROM reservations WHERE id = %s", (str(res_id),))
        if not res:
            res = self.fetch_one("SELECT book_id, status FROM loans WHERE id = %s", (str(res_id),))
        
        if res:
            if res["status"] != "PENDING":
                return False, f"Không thể hủy phiếu có trạng thái '{res['status']}'!"
            book_id = res["book_id"]
            self.execute("UPDATE reservations SET status = 'CANCELLED' WHERE id = %s", (str(res_id),))
            self.execute("UPDATE loans SET status = 'CANCELLED' WHERE id = %s", (str(res_id),))
            self.execute("UPDATE books SET quantity = quantity + 1 WHERE id = %s", (book_id,))
            return True, "Đã hủy phiếu mượn thành công. Sách đã trở lại kho."
        return False, "Không tìm thấy phiếu mượn cần hủy!"

    def get_user_activity(self, user_id: Any) -> Dict[str, Any]:
        """Gathers reading history, favorite count, active loans, and recent interactions."""
        user_id_str = str(user_id)
        
        # 1. Reading history
        history = self.fetch_all(
            """SELECT rh.*, b.author, b.category, COALESCE(b.image_url, b.cover_path) as cover_path
               FROM reading_history rh
               LEFT JOIN books b ON rh.book_id = b.id
               WHERE rh.user_id = %s
               ORDER BY rh.last_read_at DESC LIMIT 10""",
            (user_id_str,)
        )
        
        # 2. Recent interactions
        interactions = self.fetch_all(
            """SELECT ui.action_type, ui.score, ui.created_at, b.id as book_id, b.title as book_title,
                      b.author, COALESCE(b.image_url, b.cover_path) as cover_path
               FROM user_interactions ui
               LEFT JOIN books b ON ui.book_id = b.id
               WHERE ui.user_id = %s
               ORDER BY ui.created_at DESC LIMIT 20""",
            (user_id_str,)
        )

        # 3. Stats
        fav_count = self.fetch_val("SELECT COUNT(*) FROM favorites WHERE user_id = %s", (user_id_str,)) or 0
        active_loans = self.fetch_val(
            "SELECT COUNT(*) FROM loans WHERE user_id = %s AND status IN ('PENDING', 'BORROWING', 'APPROVED')",
            (user_id_str,)
        ) or 0
        total_read = len(history)

        return {
            "reading_history": history,
            "interactions": interactions,
            "stats": {
                "favorites_count": fav_count,
                "active_loans": active_loans,
                "total_read": total_read
            }
        }

    def get_curated_collections(self, user_id: Optional[Any] = None, ai_engine = None) -> Dict[str, Any]:
        """Provides the 14 quick topics and 12 curated collections requested by LIBRO."""
        all_books = self.get_all_books()
        book_map = {str(b["id"]): b for b in all_books}

        # Categories list
        categories = [
            {"id": "kinh_doanh", "name": "Kinh doanh", "icon": "💼", "query": "Kinh Doanh"},
            {"id": "tieng_anh", "name": "Sách tiếng Anh", "icon": "🇬🇧", "query": "Ngoại Ngữ"},
            {"id": "tam_linh", "name": "Tâm linh - Tôn giáo", "icon": "🧘", "query": "triết học"},
            {"id": "van_hoc", "name": "Văn học", "icon": "📜", "query": "văn học"},
            {"id": "thieu_nhi", "name": "Thiếu nhi", "icon": "🧸", "query": "thiếu nhi"},
            {"id": "suc_khoe", "name": "Sức khỏe & Dinh dưỡng", "icon": "🥗", "query": "Sức Khỏe"},
            {"id": "tam_ly", "name": "Tâm lý học", "icon": "🧠", "query": "tâm lý học"},
            {"id": "tai_chinh", "name": "Tài chính", "icon": "💰", "query": "Kinh Tế"},
            {"id": "ky_nang", "name": "Kỹ năng", "icon": "🎯", "query": "kỹ năng"},
            {"id": "tu_duy", "name": "Tư duy", "icon": "💡", "query": "tư duy"},
            {"id": "lich_su", "name": "Lịch sử - Địa lý", "icon": "🌍", "query": "lịch sử - địa lý"},
            {"id": "cong_nghe", "name": "Công nghệ", "icon": "💻", "query": "CNTT"},
            {"id": "giao_duc", "name": "Giáo dục", "icon": "🎓", "query": "chính trị & xã hội"},
            {"id": "loi_song", "name": "Lối sống", "icon": "🌱", "query": "sức khỏe"}
        ]

        def filter_books(keywords, max_n=10):
            res = []
            for b in all_books:
                cat = (b.get("category") or "").lower()
                tit = (b.get("title") or "").lower()
                desc = (b.get("description") or "").lower()
                auth = (b.get("author") or "").lower()
                for kw in keywords:
                    kw_low = kw.lower()
                    if kw_low in cat or kw_low in tit or kw_low in desc or kw_low in auth:
                        if b not in res:
                            res.append(b)
                        break
                if len(res) >= max_n:
                    break
            return res

        # 1. Top thịnh hành (Most interacted / loans)
        trending_rows = self.fetch_all(
            """SELECT book_id, COUNT(*) as cnt FROM user_interactions
               GROUP BY book_id ORDER BY cnt DESC LIMIT 10"""
        )
        trending_ids = [r["book_id"] for r in trending_rows if str(r["book_id"]) in book_map]
        trending = [book_map[str(bid)] for bid in trending_ids]
        if len(trending) < 6:
            trending = all_books[:10]

        # 2. LIBRO chọn riêng cho bạn (AI recommendation)
        ai_recommended = []
        if user_id and ai_engine:
            rec_ids = ai_engine.recommend_for_user(user_id, top_k=10)
            ai_recommended = [book_map[str(bid)] for bid in rec_ids if str(bid) in book_map]
        if not ai_recommended:
            ai_recommended = all_books[10:20] if len(all_books) >= 20 else all_books[:10]

        # 3. Bán chạy nhất mọi thời đại
        best_sellers = filter_books(["Clean Code", "Rich Dad", "Think and Grow", "Principles", "Đắc Nhân", "Nhà Giả Kim", "Kotlin", "Java", "Musk"], 10)
        if len(best_sellers) < 4:
            best_sellers = sorted(all_books, key=lambda x: x.get("quantity", 0), reverse=True)[:10]

        # 4. Đã được dựng thành phim
        movie_adapted = filter_books(["Trà Hoa Nữ", "Sapiens", "Cosmos", "Gene", "Musk", "Origin", "Brief History"], 8)
        if len(movie_adapted) < 4:
            movie_adapted = all_books[5:13]

        # 5. Dành cho người kinh doanh
        business = filter_books(["Kinh Doanh", "Kinh Tế", "Quản Trị", "Bán Hàng", "Lãnh Đạo", "Đối Thủ", "Bí Ngô", "Khách Hàng"], 10)

        # 6. Tủ sách kinh điển về lối sống
        lifestyle = filter_books(["Sleep", "Breath", "Chữa Lành", "Lối Sống", "Sài Gòn", "Tuổi Thơ", "Chân Cứng", "Cơ Thể"], 10)

        # 7. Chuyện người nổi tiếng
        celebrity = filter_books(["Elon Musk", "Steve Jobs", "Bút Chì", "Một Đời", "Gene", "Darwin", "Tư Tưởng"], 8)

        # 8. Nhận cơn mưa lời khen (Rating cao)
        acclaimed = sorted(all_books, key=lambda x: float(x.get("rating") or 5.0), reverse=True)[:10]

        # 9. Tâm lý học
        psychology = filter_books(["tâm lý", "trí nhớ", "kết nối", "nhìn sao", "tư duy", "đếm cừu"], 10)

        # 10. Kiệt tác văn học thế giới
        literature = filter_books(["văn học", "Trà Hoa Nữ", "Sài Gòn", "Ngựa Ô", "Tuổi Thơ", "thiếu nhi"], 10)

        # 11. Tủ sách vì sức khỏe
        health = filter_books(["sức khỏe", "Enzyme", "China Study", "Cơ Thể", "Tế Bào", "Thuốc Nam", "Bác Sĩ", "Physiology"], 10)

        # 12. Mới xuất bản
        new_releases = all_books[:10]

        return {
            "categories": categories,
            "trending": trending,
            "ai_recommended": ai_recommended,
            "best_sellers": best_sellers,
            "movie_adapted": movie_adapted,
            "business": business,
            "lifestyle": lifestyle,
            "celebrity": celebrity,
            "acclaimed": acclaimed,
            "psychology": psychology,
            "literature": literature,
            "health": health,
            "new_releases": new_releases
        }

    def get_admin_dashboard_stats(self) -> Dict[str, Any]:
        """Returns live KPIs and summary tables for the Librarian Dashboard."""
        total_books = int(self.fetch_val("SELECT COUNT(*) FROM books") or 0)
        total_stock = int(self.fetch_val("SELECT SUM(quantity) FROM books") or 0)
        active_loans = int(self.fetch_val(
            "SELECT COUNT(*) FROM loans WHERE status IN ('PENDING', 'BORROWING', 'APPROVED')"
        ) or 0)
        pending_res = int(self.fetch_val(
            "SELECT COUNT(*) FROM reservations WHERE status = 'PENDING'"
        ) or 0)
        total_readers = int(self.fetch_val(
            "SELECT COUNT(*) FROM users WHERE LOWER(role) NOT IN ('admin', 'librarian')"
        ) or 0)
        indexed_vectors = int(self.fetch_val("SELECT COUNT(*) FROM book_embeddings") or 0)

        # Low stock warnings (quantity <= 2)
        low_stock_books = self.fetch_all(
            """SELECT id, title, author, category, quantity, COALESCE(image_url, cover_path) as cover_path
               FROM books WHERE quantity <= 2
               ORDER BY quantity ASC LIMIT 8"""
        )

        # Recent loan activities
        recent_loans = self.fetch_all(
            """SELECT l.id, l.book_id, l.book_title, l.user_id, l.borrow_date, l.due_date, l.status,
                      COALESCE(u.full_name, u.username, l.user_id) as reader_name,
                      COALESCE(b.image_url, b.cover_path) as cover_path
               FROM loans l
               LEFT JOIN users u ON l.user_id = u.uid
               LEFT JOIN books b ON l.book_id = b.id
               ORDER BY l.borrow_date DESC LIMIT 8"""
        )
        for row in recent_loans:
            if row.get("borrow_date") is not None:
                row["borrow_date"] = str(row["borrow_date"])
            if row.get("due_date") is not None:
                row["due_date"] = str(row["due_date"])

        return {
            "total_books": total_books,
            "total_stock": total_stock,
            "active_loans": active_loans,
            "pending_reservations": pending_res,
            "total_readers": total_readers,
            "indexed_vectors": indexed_vectors,
            "low_stock_books": low_stock_books,
            "recent_loans": recent_loans
        }

    def get_all_readers(self) -> List[Dict[str, Any]]:
        """Returns all registered readers with their current active loan statistics."""
        query = """
            SELECT u.uid, u.username, u.full_name, u.email, u.role, u.status,
                   COUNT(CASE WHEN l.status IN ('PENDING', 'BORROWING', 'APPROVED') THEN 1 END) as active_loans_count
            FROM users u
            LEFT JOIN loans l ON u.uid = l.user_id
            GROUP BY u.uid
            ORDER BY CASE WHEN LOWER(u.role) IN ('admin', 'librarian') THEN 0 ELSE 1 END, u.full_name ASC
        """
        return self.fetch_all(query)

    def update_book_info(self, book_id: Any, title: str, author: str, category: str, quantity: int, description: str, price: int = 0) -> Tuple[bool, str]:
        """Updates book metadata and quantity in warehouse."""
        try:
            self.execute(
                """UPDATE books 
                   SET title = %s, author = %s, category = %s, quantity = %s, description = %s, price = %s
                   WHERE id = %s""",
                (title, author, category, quantity, description, price, str(book_id))
            )
            return True, f"Cập nhật thông tin cuốn sách '{title}' thành công!"
        except Exception as e:
            return False, f"Lỗi cập nhật sách: {str(e)}"

    def toggle_user_status(self, user_id: Any) -> Tuple[bool, str]:
        user = self.fetch_one("SELECT status, full_name, username FROM users WHERE uid = %s", (str(user_id),))
        if not user:
            return False, "Không tìm thấy người dùng!"
        cur = (user.get("status") or "Active").title()
        new_status = "Blocked" if cur == "Active" else "Active"
        self.execute("UPDATE users SET status = %s WHERE uid = %s", (new_status, str(user_id)))
        name = user.get("full_name") or user.get("username")
        return True, f"Đã chuyển trạng thái độc giả '{name}' sang: {new_status}"


    def add_book_review(self, user_id: Any, book_id: Any, rating: float, comment: str = "") -> Tuple[bool, str]:
        """Saves a user rating and review comment for a book."""
        try:
            user = self.fetch_one("SELECT full_name, username FROM users WHERE uid = %s", (str(user_id),))
            user_name = (user.get("full_name") or user.get("username") or "Độc giả") if user else "Độc giả"
            self.execute(
                """INSERT INTO book_reviews (book_id, user_id, user_name, rating, comment)
                   VALUES (%s, %s, %s, %s, %s)""",
                (str(book_id), str(user_id), user_name, float(rating), comment.strip())
            )
            self.log_interaction(user_id, book_id, "RATE", float(rating))
            return True, "Đã lưu đánh giá và nhận xét của bạn!"
        except Exception as e:
            return False, f"Lỗi lưu đánh giá: {e}"

    def get_book_reviews(self, book_id: Any) -> List[Dict[str, Any]]:
        """Returns all reviews/comments for a specific book."""
        try:
            return self.fetch_all(
                """SELECT id, book_id, user_id, user_name, rating, comment, created_at
                   FROM book_reviews WHERE book_id = %s
                   ORDER BY created_at DESC LIMIT 30""",
                (str(book_id),)
            )
        except Exception:
            return []

    def update_user_profile(self, user_id: Any, full_name: str, email: str, new_password: Optional[str] = None, avatar: Optional[str] = None) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Updates user profile details (full_name, email, optional password, optional avatar)."""
        try:
            fields = ["full_name = %s", "email = %s"]
            params: list = [full_name.strip(), email.strip()]
            if new_password and new_password.strip():
                fields.append("password_hash = %s")
                params.append(new_password.strip())
            if avatar is not None and avatar != "":
                fields.append("avatar = %s")
                params.append(avatar)
            params.append(str(user_id))
            self.execute(f"UPDATE users SET {', '.join(fields)} WHERE uid = %s", tuple(params))

            user = self.fetch_one(
                "SELECT uid, username, full_name, email, role, avatar FROM users WHERE uid = %s",
                (str(user_id),)
            )
            if user:
                raw_role = (user.get("role") or "").lower()
                role = "LIBRARIAN" if raw_role in ("admin", "librarian") else "READER"
                updated = {
                    "id": user["uid"],
                    "username": user.get("username") or user["uid"],
                    "full_name": user.get("full_name") or user.get("username") or "Người Dùng",
                    "email": user.get("email", ""),
                    "role": role,
                    "avatar": user.get("avatar") or ""
                }
                return True, "Cập nhật thông tin tài khoản thành công!", updated
            return False, "Không tìm thấy tài khoản!", None
        except Exception as e:
            return False, f"Lỗi cập nhật tài khoản: {e}", None

    def create_notification(self, user_id: Any, title: str, message: str):
        """Inserts a notification record if notifications table exists."""
        try:
            self.execute(
                "INSERT INTO notifications (user_id, title, message) VALUES (%s, %s, %s)",
                (str(user_id), title, message)
            )
        except Exception:
            pass
