"""
Script to initialize and synchronize AI Vector Embeddings for all books in the database.
Can be executed once or whenever new legacy data is imported into MySQL.
"""

import os
import sys
import time

# Ensure workspace root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from server.db_manager import DatabaseManager
from server.ai_engine import LibraryAIEngine

def main():
    print("=" * 65)
    print("  SMART LIBRARY - SCRIPT ĐỒNG BỘ VECTOR AI CHỈ MỤC SÁCH")
    print("=" * 65)
    
    start_time = time.time()
    db = DatabaseManager()
    ai = LibraryAIEngine(db)

    books = db.get_all_books()
    total_books = len(books)
    print(f"\n[AI Indexing] Tổng số sách hiện có trong cơ sở dữ liệu: {total_books}")

    indexed_count = 0
    for idx, b in enumerate(books, start=1):
        b_id = b["id"]
        title = b["title"]
        author = b["author"]
        category = b.get("category", "Khác")
        desc = b.get("description", "")
        
        print(f"[{idx}/{total_books}] Đang sinh vector cho sách #{b_id}: '{title}' ({category})...")
        ai.encode_and_save_book(b_id, title, author, category, desc)
        indexed_count += 1

    elapsed = time.time() - start_time
    print("-" * 65)
    print(f"[HOÀN TẤT] Đã đồng bộ thành công {indexed_count} cuốn sách vào bảng 'book_embeddings'.")
    print(f"[THỜI GIAN] Tổng thời gian xử lý: {elapsed:.2f} giây.")
    print("=" * 65)

if __name__ == "__main__":
    main()
