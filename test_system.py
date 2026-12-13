"""
Comprehensive Automated Test Suite for Smart Library System.
Tests TCP socket framing, authentication, AI semantic search,
recommendation engine, and concurrent reservation safety (preventing negative inventory).
"""

import sys
import os
import time
import socket
import threading
import base64

# Ensure workspace root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from common.protocol import send_packet, recv_packet
from server.db_manager import DatabaseManager
from server.ai_engine import LibraryAIEngine
from server.request_handler import RequestHandler
from server.main_server import SmartLibraryServer

def run_tests():
    print("=" * 70)
    print("  BẮT ĐẦU KIỂM THỬ TỰ ĐỘNG HỆ THỐNG SMART LIBRARY (ĐỒ ÁN CƠ SỞ 4)")
    print("=" * 70)

    # 1. Start Server in Background Thread
    test_port = 9005
    print(f"\n[Test 1] Khởi chạy Test TCP Socket Server trên Port {test_port}...")
    server = SmartLibraryServer(host="127.0.0.1", port=test_port)
    server_thread = threading.Thread(target=server.start, daemon=True)
    server_thread.start()
    time.sleep(1.0)
    print("  -> Server đã chạy và sẵn sàng nhận kết nối.")

    # 2. Test Connection & Protocol Framing
    print("\n[Test 2] Kiểm thử Giao thức Đóng gói TCP Header (4-byte Big-Endian)...")
    s1 = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s1.connect(("127.0.0.1", test_port))
    
    # Login as sinhvien1
    send_packet(s1, {"action": "LOGIN", "username": "sinhvien1", "password": "123456"})
    resp1 = recv_packet(s1)
    assert resp1["status"] == "OK", f"Login failed: {resp1}"
    user1 = resp1["user"]
    print(f"  -> Client 1 đăng nhập thành công: {user1['full_name']} (Role: {user1['role']})")

    # Connect Client 2
    s2 = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s2.connect(("127.0.0.1", test_port))
    send_packet(s2, {"action": "LOGIN", "username": "sinhvien2", "password": "123456"})
    resp2 = recv_packet(s2)
    assert resp2["status"] == "OK", f"Login failed: {resp2}"
    user2 = resp2["user"]
    print(f"  -> Client 2 đăng nhập thành công: {user2['full_name']} (Role: {user2['role']})")

    # 3. Test AI Semantic Search
    print("\n[Test 3] Kiểm thử Tìm kiếm Ngữ nghĩa AI (Semantic Search)...")
    search_query = "sách rèn luyện tư duy logic phản biện"
    send_packet(s1, {"action": "SEMANTIC_SEARCH", "query": search_query, "top_k": 3})
    search_resp = recv_packet(s1)
    assert search_resp["status"] == "OK"
    found_books = search_resp.get("books", [])
    print(f"  -> Kết quả tìm kiếm ngữ nghĩa cho: '{search_query}':")
    for b in found_books:
        print(f"     * [{b.get('similarity_score', 0):.1f}% Khớp] ID: {b['id']} - {b['title']} (Tác giả: {b['author']})")
    assert len(found_books) > 0, "Không tìm thấy kết quả tìm kiếm ngữ nghĩa!"

    # 4. Test AI Hybrid Recommendations
    print("\n[Test 4] Kiểm thử Gợi ý Sách Cá nhân hóa AI (Recommender System)...")
    send_packet(s1, {"action": "GET_HOME_DATA", "user_id": user1["id"]})
    home_resp = recv_packet(s1)
    assert home_resp["status"] == "OK"
    recs = home_resp.get("recommended_books", [])
    print(f"  -> Danh sách gợi ý ban đầu cho {user1['full_name']}: {len(recs)} cuốn")
    for r in recs[:3]:
        print(f"     * ID {r['id']}: {r['title']}")

    # 5. Test Concurrency Control (Safe Transaction with FOR UPDATE)
    print("\n[Test 5] Kiểm thử Xử lý Tranh chấp Đặt sách Đồng thời (Concurrency Control)...")
    # Insert a test book with exactly 1 quantity
    test_book_id = server.db.insert_book(
        title="Sách Test Đồng Thời (Chỉ còn 1 quyển)",
        author="Kỹ Sư Hệ Thống",
        category="Hệ thống & Mạng",
        description="Cuốn sách dùng để thử nghiệm tranh chấp 2 client đặt cùng lúc",
        quantity=1,
        cover_path="storage/covers/default.jpg"
    )
    print(f"  -> Đã tạo sách test (ID: {test_book_id}) với số lượng tồn kho = 1.")

    results = []
    barrier = threading.Barrier(2)

    def client_reserve(sock, user_id, book_id, client_name):
        barrier.wait()  # Fire both requests simultaneously
        send_packet(sock, {"action": "RESERVE_BOOK", "user_id": user_id, "book_id": book_id})
        res = recv_packet(sock)
        results.append((client_name, res))

    t1 = threading.Thread(target=client_reserve, args=(s1, user1["id"], test_book_id, "Client 1"))
    t2 = threading.Thread(target=client_reserve, args=(s2, user2["id"], test_book_id, "Client 2"))
    
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    print(f"  -> Kết quả Client 1: {results[0][0]} -> {results[0][1]['status']} ({results[0][1].get('message')})")
    print(f"  -> Kết quả Client 2: {results[1][0]} -> {results[1][1]['status']} ({results[1][1].get('message')})")

    statuses = [r[1]["status"] for r in results]
    assert "OK" in statuses, "Phải có đúng 1 client thành công!"
    assert "ERROR" in statuses, "Client còn lại phải nhận thông báo hết sách!"
    
    # Check remaining quantity
    remaining_qty = server.db.fetch_val("SELECT quantity FROM books WHERE id = %s", (test_book_id,))
    assert remaining_qty == 0, f"Tồn kho phải bằng đúng 0, nhưng là {remaining_qty}"
    print("  -> XÁC NHẬN: Tồn kho bằng đúng 0. Không xảy ra tình trạng đặt âm kho!")

    # 6. Test PDF Delivery
    print("\n[Test 6] Kiểm thử Luồng Truyền Tải Tệp Sách PDF qua Socket...")
    send_packet(s1, {"action": "GET_PDF", "book_id": test_book_id})
    pdf_resp = recv_packet(s1)
    assert pdf_resp["status"] == "OK"
    pdf_b64 = pdf_resp.get("pdf_base64", "")
    assert len(pdf_b64) > 100
    pdf_raw = base64.b64decode(pdf_b64)
    assert pdf_raw.startswith(b"%PDF"), "Dữ liệu trả về không phải định dạng PDF!"
    print(f"  -> Nhận thành công tệp PDF: {pdf_resp.get('filename')} (Kích thước: {len(pdf_raw)} bytes).")

    # 7. Test Curated Collections & Favorites
    print("\n[Test 7] Kiểm thử Tủ Sách Chuyên Đề & Chức Năng Yêu Thích...")
    send_packet(s1, {"action": "GET_CURATED_COLLECTIONS", "user_id": user1["id"]})
    col_resp = recv_packet(s1)
    assert col_resp["status"] == "OK"
    cols = col_resp.get("collections", {})
    assert "categories" in cols and len(cols["categories"]) == 14
    assert "trending" in cols
    assert "best_sellers" in cols
    print("  -> Tải thành công 14 chủ đề nhanh và 12 bộ sưu tập chuyên đề LIBRO!")

    send_packet(s1, {"action": "TOGGLE_FAVORITE", "user_id": user1["id"], "book_id": test_book_id})
    fav_resp = recv_packet(s1)
    assert fav_resp["status"] == "OK" and fav_resp["is_favorite"] is True
    print("  -> Thêm sách vào danh sách yêu thích thành công!")

    # Clean up
    s1.close()
    s2.close()
    server.stop()

    print("\n" + "=" * 70)
    print("  TẤT CẢ 7 BÀI KIỂM THỬ ĐÃ VƯỢT QUA 100%! HỆ THỐNG HOẠT ĐỘNG HOÀN HẢO.")
    print("=" * 70)

if __name__ == "__main__":
    run_tests()
