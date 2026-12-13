"""
Main Server for Smart Library.
Multi-threaded TCP Socket Server running on Port 9000.
Handles concurrent desktop clients, routes requests, and manages transactions.
"""

import os
import sys
import socket
import threading
import argparse

# Ensure workspace root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from common.protocol import send_packet, recv_packet
from server.db_manager import DatabaseManager
from server.ai_engine import LibraryAIEngine
from server.request_handler import RequestHandler

SERVER_HOST = "0.0.0.0"
SERVER_PORT = 9000

class SmartLibraryServer:
    def __init__(self, host=SERVER_HOST, port=SERVER_PORT):
        self.host = host
        self.port = port
        self.running = False
        self.server_sock = None
        self.active_clients = 0
        self.lock = threading.Lock()

        print("=" * 65)
        print("  LIBRO SYSTEM - ĐỒ ÁN CƠ SỞ 4")
        print("  Multi-threaded TCP Socket Server with AI Engine & MySQL")
        print("=" * 65)
        
        # 1. Initialize Database Manager
        print("\n[1/3] Khởi tạo Hệ thống Quản trị Cơ sở Dữ liệu...")
        self.db = DatabaseManager()

        # 2. Initialize AI Engine
        print("[2/3] Khởi tạo Lõi Trí tuệ Nhân tạo (Semantic Search & Recommender)...")
        self.ai = LibraryAIEngine(self.db)

        # 3. Initialize Request Handler
        print("[3/3] Đăng ký Bộ điều hướng Yêu cầu (Request Router)...")
        self.handler = RequestHandler(self.db, self.ai)

    def start(self):
        """Starts the TCP socket listener."""
        self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        try:
            self.server_sock.bind((self.host, self.port))
            self.server_sock.listen(50)
            self.running = True
            print(f"\n[OK] TCP Server đang lắng nghe tại {self.host}:{self.port}")
            print(f"[OK] Sẵn sàng phục vụ kết nối từ các ứng dụng Desktop Client...\n" + "-" * 65)
        except Exception as e:
            print(f"[Fatal Error] Không thể bind port {self.port}: {e}")
            sys.exit(1)

        try:
            while self.running:
                try:
                    client_sock, client_addr = self.server_sock.accept()
                except (OSError, socket.error):
                    if not self.running:
                        break
                    continue

                with self.lock:
                    self.active_clients += 1
                
                print(f"[+ KẾT NỐI MỚI] Client từ {client_addr[0]}:{client_addr[1]} đã kết nối. (Đang online: {self.active_clients})", flush=True)
                
                client_thread = threading.Thread(
                    target=self._handle_client,
                    args=(client_sock, client_addr),
                    daemon=True
                )
                client_thread.start()
        except KeyboardInterrupt:
            print("\n[Server] Nhận tín hiệu dừng từ người dùng. Đang đóng kết nối...", flush=True)
        finally:
            self.stop()

    def _handle_client(self, client_sock: socket.socket, client_addr):
        """Worker thread dedicated to handling packets for a single client connection."""
        try:
            while self.running:
                req = recv_packet(client_sock)
                if req is None:
                    # Client disconnected or closed socket
                    break
                
                action = req.get("action", "UNKNOWN")
                user = req.get("username", "") or req.get("user_id", "")
                user_tag = f" [User: {user}]" if user else ""
                print(f"  -> [Request] {action}{user_tag} từ {client_addr[0]}:{client_addr[1]}")

                # Process business logic and AI
                resp = self.handler.handle(req)

                # Send back response packet
                success = send_packet(client_sock, resp)
                if not success:
                    break
        except Exception as e:
            print(f"[Client Worker Exception] Lỗi xử lý client {client_addr}: {e}")
        finally:
            client_sock.close()
            with self.lock:
                self.active_clients = max(0, self.active_clients - 1)
            print(f"[- NGẮT KẾT NỐI] Client {client_addr[0]}:{client_addr[1]} đã thoát. (Còn online: {self.active_clients})")

    def stop(self):
        """Stops the server safely."""
        self.running = False
        if self.server_sock:
            try:
                self.server_sock.close()
            except Exception:
                pass
        print("[Server] Server đã dừng an toàn.")

def main():
    parser = argparse.ArgumentParser(description="LIBRO TCP Socket Server")
    parser.add_argument("--host", default="0.0.0.0", help="Host IP to bind (default 0.0.0.0)")
    parser.add_argument("--port", type=int, default=9000, help="Port to listen (default 9000)")
    args = parser.parse_args()

    server = SmartLibraryServer(host=args.host, port=args.port)
    server.start()

if __name__ == "__main__":
    main()
