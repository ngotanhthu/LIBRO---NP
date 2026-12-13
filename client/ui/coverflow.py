"""
Horizontal CoverFlow / Carousel Widget for LIBRO Desktop Client.
Section: 'LIBRO CHỌN CHO BẠN'
- 5 well-spaced cards with generous horizontal gaps (no crowding).
- Mouse-wheel debounce (280ms) so scrolling never flies past books uncontrollably.
- Center book scales up dynamically with ranking badge (#1, #2...) and pastel palette.
- Automatically hides any book whose cover image fails to load.
"""

import hashlib
import time
from typing import List, Optional
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton,
    QFrame, QGraphicsDropShadowEffect, QSizePolicy
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from client.ui.image_loader import ImageLoader


# Diverse pastel palettes: (card_bg, cover_box_bg, border_color, accent_color)
PASTEL_PALETTES = [
    ("#FFF1F2", "#FFE4E6", "#FDA4AF", "#E11D48"),  # Hồng / Đỏ pastel
    ("#FAF5FF", "#F3E8FF", "#D8B4FE", "#9333EA"),  # Tím pastel
    ("#FFF7ED", "#FFEDD5", "#FDBA74", "#EA580C"),  # Cam pastel
    ("#FEFCE8", "#FEF9C3", "#FDE047", "#CA8A04"),  # Vàng pastel
    ("#EFF6FF", "#DBEAFE", "#93C5FD", "#2563EB"),  # Xanh dương pastel
    ("#F0FDF4", "#DCFCE7", "#86EFAC", "#16A34A"),  # Xanh lá pastel
    ("#FAF6F0", "#EFE3D3", "#D5B895", "#8B5E34"),  # Nâu nhẹ pastel
    ("#F8FAFC", "#E2E8F0", "#CBD5E1", "#475569"),  # Xám nhạt pastel
    ("#E2E8F0", "#CBD5E1", "#94A3B8", "#1E293B"),  # Xám đậm pastel
    ("#F0FDFA", "#CCFBF1", "#5EEAD4", "#0D9488"),  # Xanh ngọc pastel
    ("#EEF2FF", "#E0E7FF", "#A5B4FC", "#4F46E5"),  # Indigo pastel
    ("#FDF2F8", "#FCE7F3", "#F9A8D4", "#DB2777"),  # Hồng đào pastel
]


def get_book_pastel(book: dict) -> tuple:
    """Returns deterministic (card_bg, cover_bg, border_color, accent_color) per book."""
    key = str(book.get("id") or book.get("title") or "0")
    idx = int(hashlib.md5(key.encode("utf-8")).hexdigest(), 16) % len(PASTEL_PALETTES)
    return PASTEL_PALETTES[idx]


class CoverFlowItem(QFrame):
    clicked = Signal(dict)
    read_clicked = Signal(dict)
    detail_clicked = Signal(dict)
    cover_failed = Signal(dict)

    def __init__(self, book: dict, rank: int = 1, is_center: bool = False, parent=None):
        super().__init__(parent)
        self.book = book
        self.rank = rank
        self.is_center = is_center
        self.setCursor(Qt.PointingHandCursor)
        self._init_ui()

    def _init_ui(self):
        card_bg, cover_bg, border_col, accent_col = get_book_pastel(self.book)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        layout.setAlignment(Qt.AlignCenter)

        if self.is_center:
            self.setMinimumSize(240, 355)
            self.setMaximumHeight(365)
            self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            self.setStyleSheet(f"""
                CoverFlowItem {{
                    background-color: {card_bg};
                    border: 2.5px solid {accent_col};
                    border-radius: 16px;
                }}
            """)
            cover_w, cover_h = 186, 190

            shadow = QGraphicsDropShadowEffect(self)
            shadow.setBlurRadius(22)
            c = QColor(accent_col)
            c.setAlpha(90)
            shadow.setColor(c)
            shadow.setOffset(0, 6)
            self.setGraphicsEffect(shadow)
        else:
            self.setMinimumSize(165, 265)
            self.setMaximumHeight(275)
            self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            self.setStyleSheet(f"""
                CoverFlowItem {{
                    background-color: {card_bg};
                    border: 1.5px solid {border_col};
                    border-radius: 14px;
                }}
                CoverFlowItem:hover {{
                    border: 2px solid {accent_col};
                }}
            """)
            cover_w, cover_h = 136, 150

            shadow = QGraphicsDropShadowEffect(self)
            shadow.setBlurRadius(10)
            shadow.setColor(QColor(0, 0, 0, 22))
            shadow.setOffset(0, 3)
            self.setGraphicsEffect(shadow)

        # Cover Image Frame
        self.cover_lbl = QLabel("📖")
        self.cover_lbl.setFixedSize(cover_w, cover_h)
        self.cover_lbl.setAlignment(Qt.AlignCenter)
        self.cover_lbl.setStyleSheet(
            f"background-color: {cover_bg}; border-radius: 10px; font-size: 28px; padding: 4px; border: none;"
        )
        layout.addWidget(self.cover_lbl, alignment=Qt.AlignCenter)

        ImageLoader.get_instance().load_cover(
            self.cover_lbl,
            self.book,
            cover_w - 8,
            cover_h - 8,
            on_fail=lambda b=self.book: self.cover_failed.emit(b),
        )

        # Center Rank + Rating
        if self.is_center:
            rate_row = QHBoxLayout()
            rate_row.setSpacing(6)
            rank_lbl = QLabel(f"🔥 #{self.rank} THỊNH HÀNH")
            rank_lbl.setStyleSheet(
                "background-color: #DC2626; color: #FFFFFF; font-weight: 800;"
                " font-size: 10px; padding: 3px 8px; border-radius: 5px; border: none;"
            )
            rate_val = float(self.book.get("rating") or 5.0)
            stars_lbl = QLabel(f"⭐ {rate_val:.1f}")
            stars_lbl.setStyleSheet(
                "background-color: #FEF3C7; color: #B45309; font-weight: bold;"
                " font-size: 11px; padding: 2px 7px; border-radius: 5px; border: none;"
            )
            rate_row.addWidget(rank_lbl)
            rate_row.addStretch()
            rate_row.addWidget(stars_lbl)
            layout.addLayout(rate_row)

        # Title
        title_lbl = QLabel(self.book.get("title", ""))
        title_lbl.setWordWrap(True)
        title_lbl.setAlignment(Qt.AlignCenter)
        if self.is_center:
            title_lbl.setStyleSheet("font-weight: 800; font-size: 13px; color: #0F172A; border: none;")
            title_lbl.setFixedHeight(34)
        else:
            title_lbl.setStyleSheet("font-weight: 700; font-size: 11px; color: #1E293B; border: none;")
            title_lbl.setFixedHeight(30)
        layout.addWidget(title_lbl)

        # Author
        author_lbl = QLabel(self.book.get("author", ""))
        author_lbl.setAlignment(Qt.AlignCenter)
        author_lbl.setStyleSheet("color: #64748B; font-size: 11px; border: none;")
        layout.addWidget(author_lbl)

        # Center Action Buttons
        if self.is_center:
            btn_row = QHBoxLayout()
            btn_row.setSpacing(8)

            read_btn = QPushButton("📖 Đọc ngay")
            read_btn.setCursor(Qt.PointingHandCursor)
            read_btn.setFixedHeight(32)
            read_btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {accent_col}; color: white; font-weight: bold;
                    font-size: 11px; border-radius: 7px; padding: 0 12px; border: none;
                }}
                QPushButton:hover {{ opacity: 0.9; }}
            """)
            read_btn.clicked.connect(lambda: self.read_clicked.emit(self.book))

            detail_btn = QPushButton("Chi Tiết")
            detail_btn.setCursor(Qt.PointingHandCursor)
            detail_btn.setFixedHeight(32)
            detail_btn.setStyleSheet("""
                QPushButton {
                    background-color: #FFFFFF; color: #1E293B; font-weight: 700;
                    font-size: 11px; border-radius: 7px; padding: 0 12px;
                    border: 1px solid #CBD5E1;
                }
                QPushButton:hover { background-color: #F1F5F9; }
            """)
            detail_btn.clicked.connect(lambda: self.detail_clicked.emit(self.book))

            btn_row.addWidget(read_btn)
            btn_row.addWidget(detail_btn)
            layout.addLayout(btn_row)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.book)
        super().mousePressEvent(event)


class BookCoverFlow(QWidget):
    book_selected = Signal(dict)
    read_requested = Signal(dict)
    detail_requested = Signal(dict)
    center_book_changed = Signal(dict)

    def __init__(self, books: Optional[List[dict]] = None, parent=None):
        super().__init__(parent)
        self.books = books or []
        self.center_idx = 0
        self.visible_count = 5  # 2 left, 1 center, 2 right -> spacious & balanced
        self._last_wheel_ts = 0.0
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 6, 0, 6)
        main_layout.setSpacing(12)

        # Section Header
        head_row = QHBoxLayout()
        title_lbl = QLabel("✨ LIBRO CHỌN CHO BẠN")
        title_lbl.setStyleSheet(
            "font-size: 18px; font-weight: 900; color: #1E3A8A; letter-spacing: 0.4px;"
        )
        head_row.addWidget(title_lbl)

        sub_tag = QLabel("Kéo hoặc bấm mũi tên để chuyển sách")
        sub_tag.setStyleSheet(
            "background: #EFF6FF; color: #1D4ED8; font-size: 11px; font-weight: 600;"
            " padding: 4px 10px; border-radius: 10px; margin-left: 8px;"
        )
        head_row.addWidget(sub_tag)
        head_row.addStretch()

        self.btn_prev = QPushButton("◀")
        self.btn_prev.setFixedSize(36, 36)
        self.btn_prev.setCursor(Qt.PointingHandCursor)
        self.btn_prev.setStyleSheet("""
            QPushButton {
                background: #FFFFFF; border: 1.5px solid #CBD5E1; border-radius: 18px;
                font-weight: bold; color: #334155; font-size: 13px;
            }
            QPushButton:hover { background: #2563EB; color: #FFFFFF; border-color: #2563EB; }
        """)
        self.btn_prev.clicked.connect(self.prev_book)

        self.btn_next = QPushButton("▶")
        self.btn_next.setFixedSize(36, 36)
        self.btn_next.setCursor(Qt.PointingHandCursor)
        self.btn_next.setStyleSheet("""
            QPushButton {
                background: #FFFFFF; border: 1.5px solid #CBD5E1; border-radius: 18px;
                font-weight: bold; color: #334155; font-size: 13px;
            }
            QPushButton:hover { background: #2563EB; color: #FFFFFF; border-color: #2563EB; }
        """)
        self.btn_next.clicked.connect(self.next_book)

        head_row.addWidget(self.btn_prev)
        head_row.addSpacing(4)
        head_row.addWidget(self.btn_next)
        main_layout.addLayout(head_row)

        # Spacious Carousel Container (dynamically tinted to center book's pastel color)
        self.strip_frame = QFrame()
        self.strip_frame.setStyleSheet(
            "QFrame { background-color: #FFFFFF; border-radius: 16px; border: 1px solid #E2E8F0; }"
        )
        self.carousel_box = QHBoxLayout(self.strip_frame)
        self.carousel_box.setContentsMargins(24, 22, 24, 22)
        self.carousel_box.setSpacing(24)  # Generous spacing between books
        main_layout.addWidget(self.strip_frame)

        self.render_items()

    def set_books(self, books: List[dict]):
        loader = ImageLoader.get_instance()
        self.books = [b for b in (books or []) if not loader.is_book_cover_known_broken(b)]
        self.center_idx = min(1, len(self.books) - 1) if self.books else 0
        self.render_items()

    def _on_cover_failed(self, broken_book: dict):
        bid = broken_book.get("id")
        before = len(self.books)
        self.books = [b for b in self.books if b.get("id") != bid]
        if len(self.books) != before:
            self.render_items()

    def render_items(self):
        while self.carousel_box.count():
            item = self.carousel_box.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not self.books:
            no_lbl = QLabel("Đang tải dữ liệu sách LIBRO chọn cho bạn...")
            no_lbl.setStyleSheet("color: #64748B; font-style: italic; padding: 40px;")
            no_lbl.setAlignment(Qt.AlignCenter)
            self.carousel_box.addWidget(no_lbl)
            return

        total = len(self.books)
        self.center_idx = max(0, min(self.center_idx, total - 1))
        center_book = self.books[self.center_idx]
        c_bg, cv_bg, b_col, _ = get_book_pastel(center_book)
        self.strip_frame.setStyleSheet(
            f"QFrame {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 {cv_bg}, stop:0.55 {c_bg}, stop:1 #FFFFFF);"
            f" border-radius: 18px; border: 1.5px solid {b_col}; }}"
        )
        self.center_book_changed.emit(center_book)

        slots = min(self.visible_count, total)
        half = slots // 2
        for offset in range(-half, slots - half):
            target_idx = (self.center_idx + offset) % total
            book = self.books[target_idx]
            is_center = (offset == 0)
            card = CoverFlowItem(book, rank=target_idx + 1, is_center=is_center)
            card.clicked.connect(self._on_item_clicked)
            card.read_clicked.connect(self.read_requested.emit)
            card.detail_clicked.connect(self.detail_requested.emit)
            card.cover_failed.connect(self._on_cover_failed)
            self.carousel_box.addWidget(card, stretch=(3 if is_center else 2))

    def _on_item_clicked(self, book: dict):
        try:
            new_idx = self.books.index(book)
            if new_idx != self.center_idx:
                self.center_idx = new_idx
                self.render_items()
            else:
                self.detail_requested.emit(book)
        except ValueError:
            pass

    def prev_book(self):
        if self.books:
            self.center_idx = (self.center_idx - 1) % len(self.books)
            self.render_items()

    def next_book(self):
        if self.books:
            self.center_idx = (self.center_idx + 1) % len(self.books)
            self.render_items()

    def wheelEvent(self, event):
        # Only react to horizontal scroll or deliberate wheel with 280ms cooldown
        # so vertical page scrolling doesn't fly through CoverFlow accidentally!
        dx = event.angleDelta().x()
        dy = event.angleDelta().y()
        if abs(dx) > abs(dy) and abs(dx) >= 30:
            now = time.monotonic()
            if now - self._last_wheel_ts >= 0.28:
                self._last_wheel_ts = now
                if dx < 0:
                    self.next_book()
                else:
                    self.prev_book()
            event.accept()
        else:
            # Let parent QScrollArea handle vertical scrolling smoothly
            event.ignore()
