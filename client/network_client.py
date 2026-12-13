"""
Network Client for Smart Library Desktop App.
Manages TCP Socket connection, handles synchronous and asynchronous request/response cycles.
Runs async requests in background threads and emits PySide6 Signals to ensure UI responsiveness.
"""

import socket
import threading
import sys
import os
from typing import Dict, Any, Optional, Tuple

# Ensure workspace root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from PySide6.QtCore import QObject, Signal
from common.protocol import send_packet, recv_packet

class NetworkSignals(QObject):
    response_received = Signal(dict)
    error_occurred = Signal(str)
    connection_lost = Signal()

class NetworkClient:
    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = NetworkClient()
        return cls._instance

    def __init__(self):
        self.sock: Optional[socket.socket] = None
        self.host: str = "127.0.0.1"
        self.port: int = 9000
        self.is_connected: bool = False
        self.current_user: Optional[Dict[str, Any]] = None
        self.lock = threading.Lock()
        self.signals = NetworkSignals()

    def connect_to_server(self, host: str = "127.0.0.1", port: int = 9000) -> Tuple[bool, str]:
        """Connects or reconnects to the TCP server."""
        with self.lock:
            self.disconnect()
            self.host = host
            self.port = port
            try:
                self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.sock.settimeout(10.0)  # 10s connection/recv timeout
                self.sock.connect((self.host, self.port))
                self.is_connected = True
                return True, f"Kết nối thành công tới Server {self.host}:{self.port}"
            except Exception as e:
                self.sock = None
                self.is_connected = False
                return False, f"Không thể kết nối tới Server {host}:{port}: {e}"

    def disconnect(self):
        """Disconnects the socket."""
        self.is_connected = False
        if self.sock:
            try:
                self.sock.close()
            except Exception:
                pass
            self.sock = None

    def send_request(self, req: Dict[str, Any]) -> Dict[str, Any]:
        """
        Synchronously sends a request packet and waits for the response packet.
        Thread-safe using internal lock.
        """
        with self.lock:
            if not self.is_connected or not self.sock:
                # Try auto-reconnecting once
                reconnected, _ = self.connect_to_server(self.host, self.port)
                if not reconnected:
                    return {"status": "ERROR", "message": "Chưa kết nối tới Server!"}

            # Inject user_id if logged in and not specified
            if self.current_user and "user_id" not in req:
                req["user_id"] = self.current_user.get("id")

            try:
                sent = send_packet(self.sock, req)
                if not sent:
                    self.disconnect()
                    return {"status": "ERROR", "message": "Mất kết nối đường truyền tới Server!"}

                resp = recv_packet(self.sock)
                if resp is None:
                    self.disconnect()
                    return {"status": "ERROR", "message": "Server đã ngắt kết nối hoặc không phản hồi!"}

                return resp
            except socket.timeout:
                return {"status": "ERROR", "message": "Hết thời gian chờ phản hồi từ Server (Timeout)!"}
            except Exception as e:
                self.disconnect()
                return {"status": "ERROR", "message": f"Lỗi giao tiếp mạng: {str(e)}"}

    def send_request_async(self, req: Dict[str, Any], callback, error_callback=None):
        """
        Asynchronously sends request in a background thread to prevent UI freezing.
        Calls callback(resp) when done.
        """
        def worker():
            try:
                resp = self.send_request(req)
                if callback:
                    callback(resp)
            except Exception as e:
                if error_callback:
                    error_callback(str(e))
                else:
                    self.signals.error_occurred.emit(str(e))

        t = threading.Thread(target=worker, daemon=True)
        t.start()
