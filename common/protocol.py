"""
Protocol module for Smart Library Client-Server communication.
Implements TCP/IP packet framing using a 4-byte big-endian length header
to eliminate packet sticking / fragmentation (dính gói / cắt gói).
"""

import json
import struct
import socket

HEADER_FORMAT = '!I'
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)  # 4 bytes

def send_packet(sock: socket.socket, data_dict: dict) -> bool:
    """
    Serializes a dictionary to JSON bytes, prepends a 4-byte length header,
    and sends the complete packet through the TCP socket.
    """
    try:
        raw_bytes = json.dumps(data_dict, ensure_ascii=False).encode('utf-8')
        header = struct.pack(HEADER_FORMAT, len(raw_bytes))
        sock.sendall(header + raw_bytes)
        return True
    except (socket.error, BrokenPipeError, ConnectionResetError) as e:
        print(f"[Protocol Error] send_packet failed: {e}")
        return False

def recv_packet(sock: socket.socket) -> dict | None:
    """
    Receives exactly one full message based on the 4-byte length header.
    Returns the parsed JSON dictionary, or None if the socket is closed/error.
    """
    try:
        header = _recv_exact(sock, HEADER_SIZE)
        if not header:
            return None
        msg_len = struct.unpack(HEADER_FORMAT, header)[0]
        raw_bytes = _recv_exact(sock, msg_len)
        if not raw_bytes:
            return None
        return json.loads(raw_bytes.decode('utf-8'))
    except (socket.error, ConnectionResetError, json.JSONDecodeError) as e:
        print(f"[Protocol Error] recv_packet failed: {e}")
        return None

def _recv_exact(sock: socket.socket, num_bytes: int) -> bytes | None:
    """
    Helper function to reliably read exactly `num_bytes` from the socket stream.
    """
    buf = bytearray()
    while len(buf) < num_bytes:
        chunk = sock.recv(num_bytes - len(buf))
        if not chunk:
            return None
        buf.extend(chunk)
    return bytes(buf)
