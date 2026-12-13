"""
Integrated PDF Reader for LIBRO.
Supports:
1. Base64 PDF bytes from server (GET_PDF action)
2. Direct PDF URLs (including https2:// fix, Google Drive direct links, SSL-tolerant fetch)
3. HTML PDF viewer pages (e.g. dilib.vn/pdf/viewer.php?id=...) -> extracts embedded PDF or opens web reader
4. Smooth zoom, page navigation, fit-width mode.
"""

import base64
import re
import ssl
import urllib.request
import urllib.parse

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QSpinBox, QMessageBox, QWidget, QFrame, QProgressBar
)
from PySide6.QtCore import Qt, QThread, Signal, QUrl
from PySide6.QtGui import QImage, QPixmap, QDesktopServices

try:
    import pymupdf as fitz  # PyMuPDF
    HAS_FITZ = True
except ImportError:
    HAS_FITZ = False

from client.network_client import NetworkClient


def _normalize_pdf_url(url: str) -> str:
    url = (url or "").strip()
    if url.startswith("https2://"):
        url = "https://" + url[len("https2://"):]
    # Convert Google Drive share links to direct download
    m = re.search(r"drive\.google\.com/file/d/([^/]+)", url)
    if m:
        url = f"https://drive.google.com/uc?export=download&id={m.group(1)}"
    return url


def _fetch_url_bytes(url: str, timeout: int = 18):
    ctx = ssl._create_unverified_context()
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 LIBRO/2.0",
            "Accept": "application/pdf,*/*"
        }
    )
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        return resp.read(), resp.geturl()


class PDFLoaderThread(QThread):
    """Background thread to load PDF without blocking UI."""
    finished = Signal(bytes)          # emits raw PDF bytes
    web_viewer_found = Signal(str)    # emits URL when resource is an HTML web viewer
    error = Signal(str)

    def __init__(self, book_id, book_data: dict, net: NetworkClient):
        super().__init__()
        self.book_id = book_id
        self.book_data = book_data
        self.net = net

    def run(self):
        pdf_url = _normalize_pdf_url(
            self.book_data.get("pdf_url") or self.book_data.get("pdf_path") or ""
        )

        # 1. Ask server for PDF (local file, pdf_url, or sample fallback)
        server_sample_b64 = None
        try:
            user_id = self.net.current_user.get("id") if self.net.current_user else None
            resp = self.net.send_request({
                "action": "GET_PDF",
                "book_id": self.book_id,
                "user_id": user_id
            })
            if resp.get("status") == "OK":
                if resp.get("pdf_url"):
                    pdf_url = _normalize_pdf_url(resp["pdf_url"])
                elif resp.get("pdf_base64") and not resp.get("is_sample"):
                    self.finished.emit(base64.b64decode(resp["pdf_base64"]))
                    return
                elif resp.get("pdf_base64") and resp.get("is_sample"):
                    server_sample_b64 = resp["pdf_base64"]
        except Exception:
            pass

        # 2. Fetch from pdf_url if available
        if pdf_url and (pdf_url.startswith("http://") or pdf_url.startswith("https://")):
            try:
                data, final_url = _fetch_url_bytes(pdf_url, timeout=20)
                if data[:5] == b"%PDF-" or b"%PDF-" in data[:1024]:
                    self.finished.emit(data)
                    return

                # Returned HTML (e.g. dilib.vn/pdf/viewer.php?id=...)
                html_text = data.decode("utf-8", errors="ignore")
                # Try to find an embedded direct .pdf link inside the HTML
                pdf_matches = re.findall(r'(https?://[^\s"\'<>]+\.pdf(?:\?[^\s"\'<>]*)?)', html_text, re.IGNORECASE)
                for candidate_pdf in pdf_matches:
                    try:
                        sub_data, _ = _fetch_url_bytes(candidate_pdf, timeout=15)
                        if sub_data[:5] == b"%PDF-" or b"%PDF-" in sub_data[:1024]:
                            self.finished.emit(sub_data)
                            return
                    except Exception:
                        continue

                # Also check relative file= or url= parameters inside viewer HTML
                rel_match = re.search(r'(?:file|url|src)\s*[:=]\s*["\']([^"\']+\.pdf[^"\']*)["\']', html_text, re.IGNORECASE)
                if rel_match:
                    resolved = urllib.parse.urljoin(final_url, rel_match.group(1))
                    try:
                        sub_data, _ = _fetch_url_bytes(resolved, timeout=15)
                        if sub_data[:5] == b"%PDF-" or b"%PDF-" in sub_data[:1024]:
                            self.finished.emit(sub_data)
                            return
                    except Exception:
                        pass

                # Web viewer page without direct raw PDF -> emit web_viewer_found
                self.web_viewer_found.emit(pdf_url)
                return
            except Exception as e:
                # If direct download failed (e.g. Cloudflare / hotlink block), still allow opening in browser
                self.web_viewer_found.emit(pdf_url)
                return

        # 3. Fallback to sample PDF if no pdf_url
        if server_sample_b64:
            self.finished.emit(base64.b64decode(server_sample_b64))
            return

        self.error.emit(
            "Cuốn sách này chưa có file PDF trong hệ thống.\n"
            "Vui lòng liên hệ thủ thư để bổ sung tài liệu số."
        )


class PDFReaderDialog(QDialog):
    def __init__(self, book_id, book_title: str, book_data: dict = None, parent=None):
        super().__init__(parent)
        self.book_id = book_id
        self.book_title = book_title
        self.book_data = book_data or {}
        self.web_url = _normalize_pdf_url(self.book_data.get("pdf_url") or "")
        self.setWindowTitle(f"Trình đọc sách số LIBRO — {book_title}")
        self.resize(900, 940)
        self.setStyleSheet("background:#1E293B;")

        self.net = NetworkClient.get_instance()
        self.doc = None
        self.current_page = 0
        self.total_pages = 0
        self.zoom_factor = 1.4

        self._init_ui()

        if not HAS_FITZ:
            QMessageBox.critical(
                self, "Thiếu thư viện",
                "PyMuPDF chưa được cài đặt!\n\nChạy lệnh: pip install pymupdf"
            )
            self.close()
            return

        self._start_loading()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(8)

        # ── Toolbar ────────────────────────────────────────────
        toolbar = QFrame()
        toolbar.setStyleSheet(
            "background:#0F172A; border-radius:10px; border:1px solid #334155;"
        )
        tb_layout = QHBoxLayout(toolbar)
        tb_layout.setContentsMargins(14, 8, 14, 8)
        tb_layout.setSpacing(10)

        title_lbl = QLabel(f"📖  <b>{self.book_title}</b>")
        title_lbl.setStyleSheet("color:#E2E8F0; font-size:13px;")
        tb_layout.addWidget(title_lbl)
        tb_layout.addStretch()

        self.btn_open_web = QPushButton("🌐 Mở trên trình duyệt")
        self.btn_open_web.setFixedHeight(32)
        self.btn_open_web.setCursor(Qt.PointingHandCursor)
        self.btn_open_web.setStyleSheet(
            "QPushButton { background:#7C3AED; color:white; border:none; border-radius:6px; padding:0 12px; font-weight:bold; font-size:12px; }"
            "QPushButton:hover { background:#6D28D9; }"
        )
        self.btn_open_web.setVisible(bool(self.web_url))
        self.btn_open_web.clicked.connect(self._open_in_browser)
        tb_layout.addWidget(self.btn_open_web)

        self.btn_prev = QPushButton("◀")
        self.btn_prev.setFixedSize(32, 32)
        self.btn_prev.setStyleSheet(self._toolbar_btn_style())
        self.btn_prev.clicked.connect(self._prev_page)
        tb_layout.addWidget(self.btn_prev)

        self.page_spin = QSpinBox()
        self.page_spin.setRange(1, 1)
        self.page_spin.valueChanged.connect(self._on_page_spin_changed)
        self.page_spin.setFixedWidth(58)
        self.page_spin.setStyleSheet(
            "background:#1E293B; color:#E2E8F0; border:1px solid #475569;"
            " border-radius:5px; padding:4px;"
        )
        tb_layout.addWidget(self.page_spin)

        self.page_lbl = QLabel("/ 1")
        self.page_lbl.setStyleSheet("color:#94A3B8; font-weight:bold;")
        tb_layout.addWidget(self.page_lbl)

        self.btn_next = QPushButton("▶")
        self.btn_next.setFixedSize(32, 32)
        self.btn_next.setStyleSheet(self._toolbar_btn_style())
        self.btn_next.clicked.connect(self._next_page)
        tb_layout.addWidget(self.btn_next)

        tb_layout.addSpacing(10)

        self.btn_zoom_out = QPushButton("🔍−")
        self.btn_zoom_out.setFixedSize(42, 32)
        self.btn_zoom_out.setStyleSheet(self._toolbar_btn_style())
        self.btn_zoom_out.clicked.connect(self._zoom_out)
        tb_layout.addWidget(self.btn_zoom_out)

        self.zoom_lbl = QLabel("140%")
        self.zoom_lbl.setStyleSheet("color:#94A3B8; font-weight:600; min-width:40px;")
        self.zoom_lbl.setAlignment(Qt.AlignCenter)
        tb_layout.addWidget(self.zoom_lbl)

        self.btn_zoom_in = QPushButton("🔍+")
        self.btn_zoom_in.setFixedSize(42, 32)
        self.btn_zoom_in.setStyleSheet(self._toolbar_btn_style())
        self.btn_zoom_in.clicked.connect(self._zoom_in)
        tb_layout.addWidget(self.btn_zoom_in)

        self.btn_fit = QPushButton("Vừa trang")
        self.btn_fit.setFixedHeight(32)
        self.btn_fit.setStyleSheet(self._toolbar_btn_style())
        self.btn_fit.clicked.connect(self._fit_width)
        tb_layout.addWidget(self.btn_fit)

        main_layout.addWidget(toolbar)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setFixedHeight(4)
        self.progress_bar.setStyleSheet("""
            QProgressBar { background:#1E293B; border:none; border-radius:2px; }
            QProgressBar::chunk { background:#2563EB; border-radius:2px; }
        """)
        main_layout.addWidget(self.progress_bar)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setAlignment(Qt.AlignCenter)
        self.scroll_area.setStyleSheet(
            "background:#334155; border:1px solid #475569; border-radius:8px;"
        )

        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setText("⏳ Đang kết nối và tải tài liệu PDF...")
        self.image_label.setStyleSheet("color:#94A3B8; font-size:15px; padding:24px;")
        self.scroll_area.setWidget(self.image_label)

        main_layout.addWidget(self.scroll_area)

    def _toolbar_btn_style(self) -> str:
        return """
            QPushButton {
                background:#1E293B; color:#E2E8F0; border:1px solid #475569;
                border-radius:6px; font-size:12px; font-weight:600;
            }
            QPushButton:hover { background:#2563EB; color:white; border-color:#2563EB; }
            QPushButton:disabled { color:#475569; border-color:#334155; }
        """

    def _start_loading(self):
        self.loader_thread = PDFLoaderThread(self.book_id, self.book_data, self.net)
        self.loader_thread.finished.connect(self._on_pdf_loaded)
        self.loader_thread.web_viewer_found.connect(self._on_web_viewer_found)
        self.loader_thread.error.connect(self._on_pdf_error)
        self.loader_thread.start()

    def _on_pdf_loaded(self, pdf_bytes: bytes):
        self.progress_bar.setVisible(False)
        try:
            self.doc = fitz.open(stream=pdf_bytes, filetype="pdf")
            self.total_pages = len(self.doc)
            self.current_page = 0

            self.page_spin.blockSignals(True)
            self.page_spin.setRange(1, self.total_pages)
            self.page_spin.setValue(1)
            self.page_spin.blockSignals(False)
            self.page_lbl.setText(f"/ {self.total_pages}")

            self._render_page()
        except Exception as e:
            if self.web_url:
                self._on_web_viewer_found(self.web_url)
            else:
                QMessageBox.critical(self, "Lỗi mở PDF", f"Không thể hiển thị tài liệu:\n{e}")
                self.close()

    def _on_web_viewer_found(self, url: str):
        self.progress_bar.setVisible(False)
        self.web_url = url
        self.btn_open_web.setVisible(True)
        self.image_label.setText(
            f"🌐 Cuốn sách này sử dụng trình đọc PDF trực tuyến.\n\n"
            f"Hệ thống đang mở liên kết đọc sách trên trình duyệt:\n{url}\n\n"
            f"Nếu trình duyệt chưa tự mở, hãy nhấn nút '🌐 Mở trên trình duyệt' ở góc trên."
        )
        self.image_label.setStyleSheet("color:#38BDF8; font-size:14px; padding:30px;")
        self.image_label.setWordWrap(True)
        QDesktopServices.openUrl(QUrl(url))

    def _open_in_browser(self):
        if self.web_url:
            QDesktopServices.openUrl(QUrl(self.web_url))

    def _on_pdf_error(self, error_msg: str):
        self.progress_bar.setVisible(False)
        self.image_label.setText(f"❌ {error_msg}")
        self.image_label.setStyleSheet("color:#EF4444; font-size:13px; padding:20px;")
        self.image_label.setWordWrap(True)
        QMessageBox.warning(self, "Không thể tải PDF", error_msg)

    def _render_page(self):
        if not self.doc or self.total_pages == 0:
            return
        page = self.doc.load_page(self.current_page)
        mat = fitz.Matrix(self.zoom_factor, self.zoom_factor)
        pix = page.get_pixmap(matrix=mat, alpha=False)

        qimg = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(qimg)
        self.image_label.setPixmap(pixmap)
        self.image_label.setFixedSize(pixmap.size())
        self.zoom_lbl.setText(f"{int(self.zoom_factor * 100)}%")

        self.btn_prev.setEnabled(self.current_page > 0)
        self.btn_next.setEnabled(self.current_page < self.total_pages - 1)
        self.page_spin.blockSignals(True)
        self.page_spin.setValue(self.current_page + 1)
        self.page_spin.blockSignals(False)

    def _prev_page(self):
        if self.current_page > 0:
            self.current_page -= 1
            self._render_page()

    def _next_page(self):
        if self.current_page < self.total_pages - 1:
            self.current_page += 1
            self._render_page()

    def _on_page_spin_changed(self, val):
        self.current_page = val - 1
        self._render_page()

    def _zoom_in(self):
        if self.zoom_factor < 3.0:
            self.zoom_factor = round(self.zoom_factor * 1.2, 2)
            self._render_page()

    def _zoom_out(self):
        if self.zoom_factor > 0.4:
            self.zoom_factor = round(self.zoom_factor / 1.2, 2)
            self._render_page()

    def _fit_width(self):
        if not self.doc:
            return
        page = self.doc.load_page(self.current_page)
        scroll_width = self.scroll_area.viewport().width() - 40
        if scroll_width > 0 and page.rect.width > 0:
            self.zoom_factor = round(scroll_width / page.rect.width, 2)
            self._render_page()

    def closeEvent(self, event):
        if self.doc:
            try:
                self.doc.close()
            except Exception:
                pass
        if hasattr(self, "loader_thread") and self.loader_thread.isRunning():
            self.loader_thread.quit()
            self.loader_thread.wait()
        super().closeEvent(event)
