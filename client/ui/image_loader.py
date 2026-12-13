"""
Thread-safe, non-blocking image loader with caching and broken-cover detection.
Handles:
1. Base64 data URIs
2. Web HTTP/HTTPS URLs (with disk cache + SSL tolerance)
3. Local disk files
4. Broken cover detection -> emits image_failed(key) and calls registered on_fail callbacks
   so books with broken/missing cover images are hidden from the UI.
"""

import os
import ssl
import hashlib
import base64
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from typing import Optional, Callable

from PySide6.QtCore import QObject, Signal, Qt
from PySide6.QtGui import QPixmap, QImage
from PySide6.QtWidgets import QLabel

from client.network_client import NetworkClient


class ImageLoaderSignals(QObject):
    image_loaded = Signal(str, QPixmap)
    image_failed = Signal(str)


class ImageLoader:
    _instance = None

    def __init__(self):
        self.signals = ImageLoaderSignals()
        self.signals.image_loaded.connect(self._on_image_loaded)
        self.signals.image_failed.connect(self._on_image_failed)
        self.executor = ThreadPoolExecutor(max_workers=6)

        self.cache_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "cache", "covers")
        os.makedirs(self.cache_dir, exist_ok=True)

        # key -> list of (QLabel, target_w, target_h, on_fail_cb)
        self.waiting_labels = {}
        self.pixmap_cache = {}
        self.failed_keys = set()

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = ImageLoader()
        return cls._instance

    def _url_to_cache_path(self, url: str) -> str:
        md5_name = hashlib.md5(url.encode("utf-8")).hexdigest()
        return os.path.join(self.cache_dir, f"{md5_name}.jpg")

    def _on_image_loaded(self, key: str, pixmap: QPixmap):
        self.pixmap_cache[key] = pixmap
        targets = self.waiting_labels.pop(key, [])
        for lbl, w, h, _ in targets:
            try:
                if lbl and not lbl.isHidden():
                    lbl.setPixmap(pixmap.scaled(w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            except Exception:
                pass

    def _on_image_failed(self, key: str):
        self.failed_keys.add(key)
        targets = self.waiting_labels.pop(key, [])
        for _, _, _, on_fail in targets:
            if callable(on_fail):
                try:
                    on_fail()
                except Exception:
                    pass

    def is_book_cover_known_broken(self, book: dict) -> bool:
        image_url = (book.get("image_url") or "").strip()
        cover_path = (book.get("cover_path") or "").strip()
        if not image_url and (not cover_path or cover_path == "storage/covers/default.jpg"):
            return True
        key = image_url if (image_url.startswith("http://") or image_url.startswith("https://")) else cover_path
        return key in self.failed_keys

    def load_cover(
        self,
        label: QLabel,
        book: dict,
        width: int = 165,
        height: int = 140,
        on_fail: Optional[Callable[[], None]] = None,
    ):
        """Load cover asynchronously onto label; invokes on_fail if image is broken/missing."""
        if not book:
            if callable(on_fail):
                on_fail()
            return

        image_url = (book.get("image_url") or "").strip()
        cover_path = (book.get("cover_path") or "").strip()

        # Priority 1: Base64 data URI
        target_str = (
            image_url if image_url.startswith("data:image/")
            else (cover_path if cover_path.startswith("data:image/") else "")
        )
        if target_str:
            try:
                b64_part = target_str.split(";base64,")[-1]
                raw_bytes = base64.b64decode(b64_part)
                qimg = QImage.fromData(raw_bytes)
                if not qimg.isNull():
                    pix = QPixmap.fromImage(qimg)
                    label.setPixmap(pix.scaled(width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                    return
            except Exception:
                pass

        # Determine lookup key
        key = image_url if (image_url.startswith("http://") or image_url.startswith("https://")) else cover_path
        if not key or key == "storage/covers/default.jpg":
            if callable(on_fail):
                on_fail()
            return

        if key in self.failed_keys:
            if callable(on_fail):
                on_fail()
            return

        # Priority 2: In-memory cache
        if key in self.pixmap_cache:
            pix = self.pixmap_cache[key]
            label.setPixmap(pix.scaled(width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            return

        # Priority 3: Web URL
        if key.startswith("http://") or key.startswith("https://"):
            cache_file = self._url_to_cache_path(key)
            if os.path.exists(cache_file):
                pix = QPixmap(cache_file)
                if not pix.isNull():
                    self.pixmap_cache[key] = pix
                    label.setPixmap(pix.scaled(width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                    return
                else:
                    try:
                        os.remove(cache_file)
                    except Exception:
                        pass

            if key not in self.waiting_labels:
                self.waiting_labels[key] = []
                self.executor.submit(self._fetch_web_image, key, cache_file)
            self.waiting_labels[key].append((label, width, height, on_fail))
            return

        # Priority 4: Local file on disk
        if os.path.exists(key):
            pix = QPixmap(key)
            if not pix.isNull():
                self.pixmap_cache[key] = pix
                label.setPixmap(pix.scaled(width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                return

        # Priority 5: Server GET_COVER (only if non-default local cover_path)
        self._fetch_server_cover(key, label, width, height, on_fail)

    def _fetch_web_image(self, url: str, cache_file: str):
        try:
            ctx = ssl._create_unverified_context()
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) LIBRO/2.0"}
            )
            with urllib.request.urlopen(req, timeout=6, context=ctx) as resp:
                data = resp.read()
            qimg = QImage.fromData(data)
            if not qimg.isNull() and qimg.width() > 10 and qimg.height() > 10:
                with open(cache_file, "wb") as f:
                    f.write(data)
                pix = QPixmap.fromImage(qimg)
                self.signals.image_loaded.emit(url, pix)
                return
        except Exception:
            pass

        # Mark as failed so UI hides broken-cover books
        self.signals.image_failed.emit(url)

    def _fetch_server_cover(
        self,
        cover_path: str,
        label: Optional[QLabel],
        width: int,
        height: int,
        on_fail: Optional[Callable[[], None]] = None,
    ):
        key = cover_path
        if label:
            if key not in self.waiting_labels:
                self.waiting_labels[key] = []
            self.waiting_labels[key].append((label, width, height, on_fail))

        net = NetworkClient.get_instance()

        def on_resp(resp):
            if resp.get("status") == "OK" and resp.get("cover_base64"):
                try:
                    raw = base64.b64decode(resp["cover_base64"])
                    qimg = QImage.fromData(raw)
                    if not qimg.isNull():
                        pix = QPixmap.fromImage(qimg)
                        self.signals.image_loaded.emit(key, pix)
                        return
                except Exception:
                    pass
            self.signals.image_failed.emit(key)

        net.send_request_async({"action": "GET_COVER", "cover_path": cover_path}, on_resp)
