"""
Book Detail Dialog & 2-Step Borrow Confirmation Wizard for LIBRO Desktop Client.
Clean, well-aligned, professional layout with harmonious colors.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QMessageBox, QFrame, QScrollArea, QTextEdit, QLineEdit,
    QWidget, QDateEdit, QCalendarWidget, QStackedWidget, QComboBox
)
from PySide6.QtCore import Qt, Signal, QDate

from client.network_client import NetworkClient
from client.ui.pdf_reader import PDFReaderDialog
from client.ui.image_loader import ImageLoader
from client.ui.coverflow import get_book_pastel


# ─────────────────────────────────────────────────────────────────────────────
# 2-Step Borrow Confirm Dialog (Step 1: Info -> Step 2: Calendar & Confirm)
# ─────────────────────────────────────────────────────────────────────────────
class BorrowConfirmDialog(QDialog):
    def __init__(self, book: dict, user: dict, parent=None):
        super().__init__(parent)
        self.book = book
        self.user = user or {}
        self.selected_due_qdate = QDate.currentDate().addDays(7)
        self.selected_days = 7

        self.setWindowTitle("Đặt Mượn Sách — LIBRO")
        self.setFixedSize(560, 620)
        self.setStyleSheet("QDialog { background-color: #F8FAFC; }")
        self._init_ui()

    def _init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 22)
        root.setSpacing(16)

        # Header + Step Indicator
        head_box = QVBoxLayout()
        head_box.setSpacing(8)

        title = QLabel("Phiếu Đặt Mượn Sách")
        title.setStyleSheet("font-size: 19px; font-weight: 800; color: #0F172A;")
        head_box.addWidget(title)

        step_row = QHBoxLayout()
        step_row.setSpacing(10)
        self.step1_badge = QLabel("1. Thông tin đặt sách")
        self.step2_badge = QLabel("2. Chọn lịch trả & Xác nhận")
        step_row.addWidget(self.step1_badge, stretch=1)
        step_row.addWidget(self.step2_badge, stretch=1)
        head_box.addLayout(step_row)
        root.addLayout(head_box)

        # Stacked 2 Steps
        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_step1())
        self.stack.addWidget(self._build_step2())
        root.addWidget(self.stack, stretch=1)

        # Bottom Navigation Buttons (Large, clean, well-aligned)
        nav_row = QHBoxLayout()
        nav_row.setSpacing(12)

        self.btn_left = QPushButton("Hủy bỏ")
        self.btn_left.setCursor(Qt.PointingHandCursor)
        self.btn_left.setFixedHeight(46)
        self.btn_left.setMinimumWidth(140)
        self.btn_left.setStyleSheet("""
            QPushButton {
                background-color: #FFFFFF; color: #334155;
                border: 1.5px solid #CBD5E1; border-radius: 9px;
                font-size: 14px; font-weight: 600; padding: 0 20px;
            }
            QPushButton:hover { background-color: #F1F5F9; border-color: #94A3B8; }
        """)
        self.btn_left.clicked.connect(self._on_left_clicked)

        self.btn_right = QPushButton("Tiếp theo  ➔")
        self.btn_right.setCursor(Qt.PointingHandCursor)
        self.btn_right.setFixedHeight(46)
        self.btn_right.setStyleSheet("""
            QPushButton {
                background-color: #2563EB; color: #FFFFFF;
                border: none; border-radius: 9px;
                font-size: 14px; font-weight: 700; padding: 0 24px;
            }
            QPushButton:hover { background-color: #1D4ED8; }
        """)
        self.btn_right.clicked.connect(self._on_right_clicked)

        nav_row.addWidget(self.btn_left)
        nav_row.addWidget(self.btn_right, stretch=1)
        root.addLayout(nav_row)

        self._go_to_step(0)

    def _build_step1(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 4, 0, 4)
        layout.setSpacing(16)

        # Card 1: Reader Info (Grid aligned)
        user_card = QFrame()
        user_card.setStyleSheet(
            "QFrame { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; }"
        )
        u_lay = QVBoxLayout(user_card)
        u_lay.setContentsMargins(18, 16, 18, 16)
        u_lay.setSpacing(10)

        u_head = QLabel("👤  Thông Tin Người Đặt Sách")
        u_head.setStyleSheet("font-size: 14px; font-weight: 700; color: #1E3A8A; border: none;")
        u_lay.addWidget(u_head)

        grid = QGridLayout()
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(8)

        full_name = self.user.get("full_name") or self.user.get("username") or "Độc giả"
        uid = str(self.user.get("id") or "N/A")
        email = self.user.get("email") or self.user.get("username") or "Chưa cập nhật"
        role_txt = "Thủ thư" if (self.user.get("role") or "").upper() in ("LIBRARIAN", "ADMIN") else "Độc giả"

        rows = [
            ("Họ và tên:", full_name),
            ("Mã độc giả:", uid),
            ("Email / Tài khoản:", email),
            ("Vai trò:", role_txt),
        ]
        for r_idx, (k, v) in enumerate(rows):
            kl = QLabel(k)
            kl.setStyleSheet("color: #64748B; font-size: 13px; border: none;")
            vl = QLabel(v)
            vl.setStyleSheet("color: #0F172A; font-size: 13px; font-weight: 600; border: none;")
            vl.setWordWrap(True)
            grid.addWidget(kl, r_idx, 0, Qt.AlignLeft | Qt.AlignTop)
            grid.addWidget(vl, r_idx, 1, Qt.AlignLeft | Qt.AlignTop)
        grid.setColumnStretch(1, 1)
        u_lay.addLayout(grid)
        layout.addWidget(user_card)

        # Card 2: Book Info
        book_card = QFrame()
        book_card.setStyleSheet(
            "QFrame { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; }"
        )
        b_outer = QVBoxLayout(book_card)
        b_outer.setContentsMargins(18, 16, 18, 16)
        b_outer.setSpacing(10)

        b_head = QLabel("📖  Thông Tin Cuốn Sách")
        b_head.setStyleSheet("font-size: 14px; font-weight: 700; color: #1E3A8A; border: none;")
        b_outer.addWidget(b_head)

        b_row = QHBoxLayout()
        b_row.setSpacing(14)

        cover_lbl = QLabel("📖")
        cover_lbl.setFixedSize(76, 106)
        cover_lbl.setAlignment(Qt.AlignCenter)
        cover_lbl.setStyleSheet("background: #F1F5F9; border-radius: 8px; border: none; font-size: 24px;")
        ImageLoader.get_instance().load_cover(cover_lbl, self.book, 76, 106)
        b_row.addWidget(cover_lbl)

        b_info = QVBoxLayout()
        b_info.setSpacing(5)
        b_title = QLabel(self.book.get("title", ""))
        b_title.setStyleSheet("color: #0F172A; font-size: 14px; font-weight: 700; border: none;")
        b_title.setWordWrap(True)
        b_info.addWidget(b_title)

        b_auth = QLabel(f"Tác giả: {self.book.get('author', '')}")
        b_auth.setStyleSheet("color: #475569; font-size: 13px; border: none;")
        b_info.addWidget(b_auth)

        b_cat = QLabel(f"Thể loại: {self.book.get('category', 'Khác')}")
        b_cat.setStyleSheet("color: #64748B; font-size: 12px; border: none;")
        b_info.addWidget(b_cat)

        qty = self.book.get("quantity", 0)
        b_qty = QLabel(f"Tình trạng kho: Còn {qty} cuốn")
        b_qty.setStyleSheet("color: #059669; font-size: 12px; font-weight: 700; border: none;")
        b_info.addWidget(b_qty)
        b_info.addStretch()

        b_row.addLayout(b_info, stretch=1)
        b_outer.addLayout(b_row)
        layout.addWidget(book_card)

        layout.addStretch()
        return page

    def _build_step2(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 4, 0, 4)
        layout.setSpacing(12)

        cal_card = QFrame()
        cal_card.setStyleSheet(
            "QFrame { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; }"
        )
        c_lay = QVBoxLayout(cal_card)
        c_lay.setContentsMargins(18, 14, 18, 14)
        c_lay.setSpacing(10)

        top_row = QHBoxLayout()
        cal_lbl = QLabel("📅  Chọn ngày trả sách:")
        cal_lbl.setStyleSheet("color: #0F172A; font-size: 13px; font-weight: 700; border: none;")
        top_row.addWidget(cal_lbl)
        top_row.addStretch()

        min_d = QDate.currentDate().addDays(1)
        max_d = QDate.currentDate().addDays(60)

        self.date_edit = QDateEdit()
        self.date_edit.setDisplayFormat("dd/MM/yyyy")
        self.date_edit.setDateRange(min_d, max_d)
        self.date_edit.setDate(self.selected_due_qdate)
        self.date_edit.setFixedHeight(34)
        self.date_edit.setStyleSheet(
            "padding: 4px 12px; border: 1.5px solid #2563EB; border-radius: 7px;"
            " background: #FFFFFF; font-weight: 700; color: #1E40AF; font-size: 13px;"
        )
        top_row.addWidget(self.date_edit)
        c_lay.addLayout(top_row)

        self.calendar = QCalendarWidget()
        self.calendar.setMinimumDate(min_d)
        self.calendar.setMaximumDate(max_d)
        self.calendar.setSelectedDate(self.selected_due_qdate)
        self.calendar.setGridVisible(True)
        self.calendar.setFixedHeight(230)
        self.calendar.setStyleSheet("""
            QCalendarWidget QWidget { alternate-background-color: #F8FAFC; }
            QCalendarWidget QToolButton { color: #1E3A8A; font-weight: bold; background: transparent; padding: 4px; }
            QCalendarWidget QAbstractItemView:enabled {
                color: #0F172A; background-color: #FFFFFF;
                selection-background-color: #2563EB; selection-color: #FFFFFF;
                font-size: 12px;
            }
        """)
        c_lay.addWidget(self.calendar)

        self.calendar.selectionChanged.connect(self._on_calendar_changed)
        self.date_edit.dateChanged.connect(self._on_date_edit_changed)
        layout.addWidget(cal_card)

        # Summary & Confirmation Notice
        self.summary_box = QFrame()
        self.summary_box.setStyleSheet(
            "QFrame { background: #EFF6FF; border: 1px solid #BFDBFE; border-radius: 10px; }"
        )
        s_lay = QVBoxLayout(self.summary_box)
        s_lay.setContentsMargins(16, 12, 16, 12)
        s_lay.setSpacing(4)

        self.date_preview = QLabel()
        self.date_preview.setStyleSheet("color: #1E3A8A; font-size: 13px; border: none;")
        self.date_preview.setWordWrap(True)
        s_lay.addWidget(self.date_preview)

        notice_lbl = QLabel(
            "📩 Sau khi xác nhận, hệ thống sẽ gửi phiếu xác nhận đến tài khoản của bạn."
        )
        notice_lbl.setStyleSheet("color: #475569; font-size: 12px; border: none;")
        notice_lbl.setWordWrap(True)
        s_lay.addWidget(notice_lbl)

        layout.addWidget(self.summary_box)
        self._update_date_preview()
        layout.addStretch()
        return page

    def _go_to_step(self, step_idx: int):
        self.stack.setCurrentIndex(step_idx)
        active_badge = (
            "background: #DBEAFE; color: #1E40AF; font-weight: 700; font-size: 12px;"
            " padding: 7px 12px; border-radius: 8px; border: 1px solid #93C5FD;"
        )
        inactive_badge = (
            "background: #F1F5F9; color: #64748B; font-weight: 600; font-size: 12px;"
            " padding: 7px 12px; border-radius: 8px; border: 1px solid #E2E8F0;"
        )
        if step_idx == 0:
            self.step1_badge.setStyleSheet(active_badge)
            self.step2_badge.setStyleSheet(inactive_badge)
            self.btn_left.setText("Hủy bỏ")
            self.btn_right.setText("Tiếp theo  ➔")
        else:
            self.step1_badge.setStyleSheet(inactive_badge)
            self.step2_badge.setStyleSheet(active_badge)
            self.btn_left.setText("⬅  Trở về")
            self.btn_right.setText("✓  Xác nhận đặt mượn")

    def _on_left_clicked(self):
        if self.stack.currentIndex() == 0:
            self.reject()
        else:
            self._go_to_step(0)

    def _on_right_clicked(self):
        if self.stack.currentIndex() == 0:
            self._go_to_step(1)
        else:
            self.accept()

    def _on_calendar_changed(self):
        qdate = self.calendar.selectedDate()
        self.selected_due_qdate = qdate
        self.date_edit.blockSignals(True)
        self.date_edit.setDate(qdate)
        self.date_edit.blockSignals(False)
        self._update_date_preview()

    def _on_date_edit_changed(self, qdate: QDate):
        self.selected_due_qdate = qdate
        self.calendar.blockSignals(True)
        self.calendar.setSelectedDate(qdate)
        self.calendar.blockSignals(False)
        self._update_date_preview()

    def _update_date_preview(self):
        today = QDate.currentDate()
        self.selected_days = max(1, today.daysTo(self.selected_due_qdate))
        self.date_preview.setText(
            f"<b>Ngày đặt mượn:</b> {today.toString('dd/MM/yyyy')} &nbsp;&nbsp;→&nbsp;&nbsp; "
            f"<b>Ngày trả dự kiến:</b> {self.selected_due_qdate.toString('dd/MM/yyyy')} "
            f"({self.selected_days} ngày)"
        )


# ─────────────────────────────────────────────────────────────────────────────
# Book Detail Dialog (Clean, Harmonious, Professional)
# ─────────────────────────────────────────────────────────────────────────────
class DetailDialog(QDialog):
    book_reserved = Signal(object)
    book_favorited = Signal(object, bool)

    def __init__(self, book_data: dict, parent=None):
        super().__init__(parent)
        self.book = book_data
        self.book_id = book_data.get("id")
        self.net = NetworkClient.get_instance()
        self.is_favorite = False
        self.selected_star = 5

        self.setWindowTitle(f"LIBRO — {self.book.get('title', '')}")
        self.resize(860, 760)
        self.setStyleSheet("QDialog { background-color: #F8FAFC; }")
        self._init_ui()
        self._load_details_and_similar()

    def _init_ui(self):
        _, cover_bg, _, _ = get_book_pastel(self.book)

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        # Scrollable main content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background: transparent; border: none;")

        content = QWidget()
        main_layout = QVBoxLayout(content)
        main_layout.setContentsMargins(24, 22, 24, 20)
        main_layout.setSpacing(16)

        # ── 1. Main Book Card ───────────────────────────────────
        card = QFrame()
        card.setStyleSheet(
            "QFrame { background-color: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 14px; }"
        )
        card_layout = QHBoxLayout(card)
        card_layout.setContentsMargins(22, 22, 22, 22)
        card_layout.setSpacing(24)

        self.cover_lbl = QLabel("📖")
        self.cover_lbl.setFixedSize(190, 265)
        self.cover_lbl.setAlignment(Qt.AlignCenter)
        self.cover_lbl.setStyleSheet(
            f"background-color: {cover_bg}; border-radius: 10px; font-size: 36px; border: none;"
        )
        card_layout.addWidget(self.cover_lbl)

        info_layout = QVBoxLayout()
        info_layout.setSpacing(10)

        title_row = QHBoxLayout()
        title_row.setSpacing(12)
        self.title_lbl = QLabel(self.book.get("title", ""))
        self.title_lbl.setStyleSheet("font-size: 20px; font-weight: 800; color: #0F172A; border: none;")
        self.title_lbl.setWordWrap(True)
        title_row.addWidget(self.title_lbl, stretch=1)

        self.fav_btn = QPushButton("🤍 Yêu Thích")
        self.fav_btn.setCursor(Qt.PointingHandCursor)
        self.fav_btn.setFixedSize(120, 34)
        self.fav_btn.clicked.connect(self._toggle_favorite)
        self._update_fav_btn_style(False)
        title_row.addWidget(self.fav_btn, alignment=Qt.AlignTop)
        info_layout.addLayout(title_row)

        self.author_lbl = QLabel(f"Tác giả: <b>{self.book.get('author', '')}</b>")
        self.author_lbl.setStyleSheet("font-size: 13px; color: #475569; border: none;")
        info_layout.addWidget(self.author_lbl)

        meta_row = QHBoxLayout()
        meta_row.setSpacing(8)

        self.cat_badge = QLabel(self.book.get("category", "Khác"))
        self.cat_badge.setStyleSheet(
            "background-color: #EFF6FF; color: #1E40AF; padding: 4px 10px;"
            " border-radius: 6px; font-weight: 700; font-size: 11px; border: 1px solid #DBEAFE;"
        )
        meta_row.addWidget(self.cat_badge)

        rate_val = float(self.book.get("rating") or 5.0)
        rate_badge = QLabel(f"⭐ {rate_val:.1f}")
        rate_badge.setStyleSheet(
            "background-color: #FEF3C7; color: #92400E; padding: 4px 10px;"
            " border-radius: 6px; font-weight: 700; font-size: 11px; border: none;"
        )
        meta_row.addWidget(rate_badge)

        self.stock_lbl = QLabel()
        self._update_stock_badge(self.book.get("quantity", 0))
        meta_row.addWidget(self.stock_lbl)
        meta_row.addStretch()
        info_layout.addLayout(meta_row)

        desc_lbl = QLabel("Tóm tắt nội dung")
        desc_lbl.setStyleSheet("font-weight: 700; color: #334155; font-size: 13px; border: none;")
        info_layout.addWidget(desc_lbl)

        self.desc_text = QTextEdit()
        self.desc_text.setReadOnly(True)
        self.desc_text.setPlainText(self.book.get("description", "Không có tóm tắt nội dung."))
        self.desc_text.setStyleSheet(
            "background-color: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 8px;"
            " padding: 8px; color: #334155; font-size: 12px;"
        )
        self.desc_text.setFixedHeight(96)
        info_layout.addWidget(self.desc_text)

        card_layout.addLayout(info_layout)
        main_layout.addWidget(card)

        # ── 2. Write Review & Rating Card ───────────────────────
        review_card = QFrame()
        review_card.setStyleSheet(
            "QFrame { background-color: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 14px; }"
        )
        rev_layout = QVBoxLayout(review_card)
        rev_layout.setContentsMargins(20, 16, 20, 16)
        rev_layout.setSpacing(10)

        rev_head = QHBoxLayout()
        rev_title = QLabel("Đánh giá & Nhận xét của độc giả")
        rev_title.setStyleSheet("font-size: 14px; font-weight: 700; color: #0F172A; border: none;")
        rev_head.addWidget(rev_title)
        rev_head.addStretch()

        self.star_buttons = []
        for i in range(1, 6):
            btn = QPushButton("★")
            btn.setFixedSize(28, 28)
            btn.setStyleSheet("font-size: 18px; color: #F59E0B; background: transparent; border: none;")
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda checked, star=i: self._select_star(star))
            self.star_buttons.append(btn)
            rev_head.addWidget(btn)

        self.rating_feedback = QLabel("5 ⭐")
        self.rating_feedback.setStyleSheet("color: #B45309; font-size: 12px; font-weight: 700; border: none;")
        rev_head.addWidget(self.rating_feedback)
        rev_layout.addLayout(rev_head)

        input_row = QHBoxLayout()
        input_row.setSpacing(10)
        self.review_input = QLineEdit()
        self.review_input.setPlaceholderText("Viết nhận xét của bạn về cuốn sách này...")
        self.review_input.setFixedHeight(38)
        self.review_input.setStyleSheet(
            "padding: 0 12px; border: 1px solid #CBD5E1; border-radius: 8px;"
            " background: #F8FAFC; font-size: 13px; color: #0F172A;"
        )
        self.review_input.returnPressed.connect(self._submit_review)
        input_row.addWidget(self.review_input, stretch=1)

        self.submit_review_btn = QPushButton("Gửi đánh giá")
        self.submit_review_btn.setCursor(Qt.PointingHandCursor)
        self.submit_review_btn.setFixedSize(120, 38)
        self.submit_review_btn.setStyleSheet("""
            QPushButton {
                background-color: #2563EB; color: #FFFFFF; font-weight: 700;
                border-radius: 8px; font-size: 13px; border: none;
            }
            QPushButton:hover { background-color: #1D4ED8; }
        """)
        self.submit_review_btn.clicked.connect(self._submit_review)
        input_row.addWidget(self.submit_review_btn)
        rev_layout.addLayout(input_row)

        self.reviews_list_layout = QVBoxLayout()
        self.reviews_list_layout.setSpacing(6)
        rev_layout.addLayout(self.reviews_list_layout)
        main_layout.addWidget(review_card)

        # ── 3. AI Similar Books ─────────────────────────────────
        sim_header = QLabel("Sách có nội dung tương tự (AI đề xuất)")
        sim_header.setStyleSheet("font-size: 14px; font-weight: 700; color: #0F172A;")
        main_layout.addWidget(sim_header)

        sim_scroll = QScrollArea()
        sim_scroll.setWidgetResizable(True)
        sim_scroll.setFixedHeight(195)
        sim_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        sim_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        sim_scroll.setStyleSheet("background: transparent; border: none;")

        self.sim_container = QWidget()
        self.sim_layout = QHBoxLayout(self.sim_container)
        self.sim_layout.setContentsMargins(0, 4, 0, 4)
        self.sim_layout.setSpacing(12)
        self.sim_layout.setAlignment(Qt.AlignLeft)
        sim_scroll.setWidget(self.sim_container)
        main_layout.addWidget(sim_scroll)

        scroll.setWidget(content)
        outer_layout.addWidget(scroll, stretch=1)

        # ── 4. Clean Professional Bottom Action Bar (No loud colors/shadows) ──
        bottom_bar = QFrame()
        bottom_bar.setStyleSheet(
            "QFrame { background-color: #FFFFFF; border-top: 1px solid #E2E8F0; }"
        )
        btn_row = QHBoxLayout(bottom_bar)
        btn_row.setContentsMargins(24, 14, 24, 14)
        btn_row.setSpacing(12)

        self.reserve_btn = QPushButton("📥  Đặt Mượn Sách")
        self.reserve_btn.setCursor(Qt.PointingHandCursor)
        self.reserve_btn.setFixedHeight(44)
        self.reserve_btn.setStyleSheet("""
            QPushButton {
                background-color: #2563EB; color: #FFFFFF; font-weight: 700;
                border-radius: 8px; padding: 0 24px; font-size: 14px; border: none;
            }
            QPushButton:hover { background-color: #1D4ED8; }
            QPushButton:disabled { background-color: #94A3B8; }
        """)
        self.reserve_btn.clicked.connect(self._do_reserve)
        btn_row.addWidget(self.reserve_btn, stretch=1)

        self.is_unlocked = False
        self.unlock_btn = QPushButton("")
        self.unlock_btn.setCursor(Qt.PointingHandCursor)
        self.unlock_btn.setFixedHeight(44)
        self.unlock_btn.setStyleSheet("""
            QPushButton {
                background-color: #C25E00; color: #FFFFFF; font-weight: 800;
                border-radius: 8px; padding: 0 20px; font-size: 13px; border: none;
            }
            QPushButton:hover { background-color: #9A3412; }
        """)
        self.unlock_btn.clicked.connect(self._do_unlock_and_pay)
        if _is_rare_book(self.book):
            fee = _get_rare_book_fee(self.book, 7)
            self.unlock_btn.setText(f"🔓  Mở Khóa & Thanh Toán ({fee:,} đ)")
        else:
            self.unlock_btn.setVisible(False)
        btn_row.addWidget(self.unlock_btn)

        self.pdf_btn = QPushButton("📖  Đọc Sách (PDF)")
        self.pdf_btn.setCursor(Qt.PointingHandCursor)
        self.pdf_btn.setFixedHeight(44)
        self.pdf_btn.setStyleSheet("""
            QPushButton {
                background-color: #0F172A; color: #FFFFFF; font-weight: 700;
                border-radius: 8px; padding: 0 24px; font-size: 14px; border: none;
            }
            QPushButton:hover { background-color: #1E293B; }
        """)
        self.pdf_btn.clicked.connect(self._open_pdf)
        btn_row.addWidget(self.pdf_btn, stretch=1)

        close_btn = QPushButton("Đóng")
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setFixedSize(110, 44)
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #F1F5F9; color: #334155; font-weight: 600;
                border-radius: 8px; font-size: 14px; border: 1px solid #CBD5E1;
            }
            QPushButton:hover { background-color: #E2E8F0; }
        """)
        close_btn.clicked.connect(self.close)
        btn_row.addWidget(close_btn)

        outer_layout.addWidget(bottom_bar)
        self._render_cover()

    # ── Helpers ────────────────────────────────────────────────
    def _update_stock_badge(self, qty: int):
        if qty > 0:
            self.stock_lbl.setText(f"Còn {qty} cuốn")
            self.stock_lbl.setStyleSheet(
                "background-color: #DCFCE7; color: #166534; padding: 4px 10px;"
                " border-radius: 6px; font-weight: 700; font-size: 11px; border: none;"
            )
        else:
            self.stock_lbl.setText("Tạm hết")
            self.stock_lbl.setStyleSheet(
                "background-color: #FEE2E2; color: #991B1B; padding: 4px 10px;"
                " border-radius: 6px; font-weight: 700; font-size: 11px; border: none;"
            )

    def _update_fav_btn_style(self, is_fav: bool):
        self.is_favorite = is_fav
        if is_fav:
            self.fav_btn.setText("❤️ Đã Thích")
            self.fav_btn.setStyleSheet(
                "background-color: #FEF2F2; color: #DC2626; font-weight: 700;"
                " border: 1px solid #FECACA; border-radius: 8px; font-size: 12px;"
            )
        else:
            self.fav_btn.setText("🤍 Yêu Thích")
            self.fav_btn.setStyleSheet(
                "background-color: #F8FAFC; color: #475569; font-weight: 600;"
                " border: 1px solid #CBD5E1; border-radius: 8px; font-size: 12px;"
            )

    def _render_cover(self):
        ImageLoader.get_instance().load_cover(self.cover_lbl, self.book, 182, 255)

    def _load_details_and_similar(self):
        user_id = self.net.current_user.get("id") if self.net.current_user else None
        resp = self.net.send_request({
            "action": "GET_BOOK_DETAIL",
            "book_id": self.book_id,
            "user_id": user_id
        })
        if resp.get("status") == "OK":
            book_info = resp.get("book", {})
            self.book.update(book_info)
            self._update_stock_badge(self.book.get("quantity", 0))
            self._update_fav_btn_style(resp.get("is_favorite", False))
            self._populate_similar_books(resp.get("similar_books", []))
            self._populate_reviews(resp.get("reviews", []))

    def _populate_reviews(self, reviews: list):
        while self.reviews_list_layout.count():
            item = self.reviews_list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not reviews:
            empty = QLabel("Chưa có nhận xét nào. Hãy chia sẻ cảm nhận đầu tiên của bạn.")
            empty.setStyleSheet("color: #94A3B8; font-style: italic; font-size: 12px; border: none;")
            self.reviews_list_layout.addWidget(empty)
            return

        for rv in reviews[:8]:
            box = QFrame()
            box.setStyleSheet(
                "QFrame { background-color: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 8px; }"
            )
            b_lay = QVBoxLayout(box)
            b_lay.setContentsMargins(12, 8, 12, 8)
            b_lay.setSpacing(3)

            stars = "★" * int(round(float(rv.get("rating") or 5)))
            top = QHBoxLayout()
            name_lbl = QLabel(f"<b>{rv.get('user_name', 'Độc giả')}</b>")
            name_lbl.setStyleSheet("color: #0F172A; font-size: 12px; border: none;")
            star_lbl = QLabel(stars)
            star_lbl.setStyleSheet("color: #F59E0B; font-size: 12px; border: none;")
            time_lbl = QLabel(str(rv.get("created_at", ""))[:16])
            time_lbl.setStyleSheet("color: #94A3B8; font-size: 11px; border: none;")

            top.addWidget(name_lbl)
            top.addWidget(star_lbl)
            top.addStretch()
            top.addWidget(time_lbl)
            b_lay.addLayout(top)

            if rv.get("comment"):
                cmt = QLabel(rv["comment"])
                cmt.setStyleSheet("color: #334155; font-size: 12px; border: none;")
                cmt.setWordWrap(True)
                b_lay.addWidget(cmt)

            self.reviews_list_layout.addWidget(box)

    def _populate_similar_books(self, books: list):
        while self.sim_layout.count():
            item = self.sim_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        loader = ImageLoader.get_instance()
        valid_books = [b for b in books if not loader.is_book_cover_known_broken(b)]

        if not valid_books:
            no_lbl = QLabel("Chưa có sách tương tự được AI phát hiện.")
            no_lbl.setStyleSheet("color: #94A3B8; font-style: italic; font-size: 12px;")
            self.sim_layout.addWidget(no_lbl)
            self.sim_layout.addStretch()
            return

        for b in valid_books[:8]:
            c_bg, cv_bg, b_col, a_col = get_book_pastel(b)
            card = QFrame()
            card.setFixedSize(140, 180)
            card.setCursor(Qt.PointingHandCursor)
            card.setStyleSheet(f"""
                QFrame {{ background: {c_bg}; border: 1px solid {b_col}; border-radius: 10px; }}
                QFrame:hover {{ border: 1.5px solid {a_col}; }}
            """)
            c_layout = QVBoxLayout(card)
            c_layout.setContentsMargins(6, 6, 6, 6)
            c_layout.setSpacing(4)

            cover = QLabel("📖")
            cover.setFixedSize(124, 110)
            cover.setAlignment(Qt.AlignCenter)
            cover.setStyleSheet(f"background: {cv_bg}; border-radius: 6px; font-size: 20px; border: none;")
            loader.load_cover(cover, b, 118, 104, on_fail=card.hide)
            c_layout.addWidget(cover, alignment=Qt.AlignCenter)

            title_lbl = QLabel(b.get("title", ""))
            title_lbl.setStyleSheet("font-weight: 700; font-size: 10px; color: #0F172A; border: none;")
            title_lbl.setWordWrap(True)
            title_lbl.setFixedHeight(28)
            c_layout.addWidget(title_lbl)

            auth_lbl = QLabel(b.get("author", ""))
            auth_lbl.setStyleSheet("font-size: 9px; color: #64748B; border: none;")
            c_layout.addWidget(auth_lbl)

            card.mousePressEvent = lambda e, target=b: self._switch_to_book(target)
            self.sim_layout.addWidget(card)

        self.sim_layout.addStretch()

    def _switch_to_book(self, target_book: dict):
        self.book = target_book
        self.book_id = target_book.get("id")
        self.setWindowTitle(f"LIBRO — {self.book.get('title', '')}")
        self.title_lbl.setText(self.book.get("title", ""))
        self.author_lbl.setText(f"Tác giả: <b>{self.book.get('author', '')}</b>")
        self.desc_text.setPlainText(self.book.get("description", ""))
        self._update_stock_badge(self.book.get("quantity", 0))
        self.review_input.clear()
        self._render_cover()
        self._load_details_and_similar()

    def _toggle_favorite(self):
        user_id = self.net.current_user.get("id") if self.net.current_user else None
        if not user_id:
            QMessageBox.warning(self, "Chưa đăng nhập", "Vui lòng đăng nhập để lưu sách yêu thích!")
            return
        resp = self.net.send_request({
            "action": "TOGGLE_FAVORITE",
            "user_id": user_id,
            "book_id": self.book_id
        })
        if resp.get("status") == "OK":
            new_fav = resp.get("is_favorite", not self.is_favorite)
            self._update_fav_btn_style(new_fav)
            self.book_favorited.emit(self.book_id, new_fav)

    def _select_star(self, star: int):
        self.selected_star = star
        for idx, btn in enumerate(self.star_buttons):
            color = "#F59E0B" if idx < star else "#CBD5E1"
            btn.setStyleSheet(f"font-size: 18px; color: {color}; background: transparent; border: none;")
        self.rating_feedback.setText(f"{star} ⭐")

    def _submit_review(self):
        user_id = self.net.current_user.get("id") if self.net.current_user else None
        if not user_id:
            QMessageBox.warning(self, "Chưa đăng nhập", "Vui lòng đăng nhập để viết đánh giá!")
            return
        comment = self.review_input.text().strip()
        resp = self.net.send_request({
            "action": "RATE_BOOK",
            "user_id": user_id,
            "book_id": self.book_id,
            "rating": float(self.selected_star),
            "comment": comment
        })
        if resp.get("status") == "OK":
            self.review_input.clear()
            self.rating_feedback.setText(f"✔ Đã lưu {self.selected_star} ⭐")
            self._populate_reviews(resp.get("reviews", []))
        else:
            QMessageBox.warning(self, "Lỗi", resp.get("message", "Không thể gửi đánh giá!"))

    def _do_reserve(self):
        user = self.net.current_user
        user_id = user.get("id") if user else None
        if not user_id:
            QMessageBox.warning(self, "Chưa đăng nhập", "Vui lòng đăng nhập để mượn sách!")
            return
        if self.book.get("quantity", 0) <= 0:
            QMessageBox.warning(self, "Hết sách", "Cuốn sách này hiện đã tạm hết trong kho!")
            return

        confirm_dlg = BorrowConfirmDialog(self.book, user, self)
        if confirm_dlg.exec() != QDialog.Accepted:
            return

        days = confirm_dlg.selected_days
        due_str = confirm_dlg.selected_due_qdate.toString("dd/MM/yyyy")

        is_rare = _is_rare_book(self.book)
        payment_amount = 0
        payment_method = ""
        if is_rare:
            payment_amount = _get_rare_book_fee(self.book, days)
            pay_dlg = RareBookPaymentDialog(self.book, days, payment_amount, self)
            if pay_dlg.exec() != QDialog.Accepted:
                return
            payment_method = pay_dlg.selected_method

        self.reserve_btn.setEnabled(False)
        self.reserve_btn.setText("⏳ Đang xử lý...")

        resp = self.net.send_request({
            "action": "RESERVE_BOOK",
            "user_id": user_id,
            "book_id": self.book_id,
            "days": days
        })

        self.reserve_btn.setEnabled(True)
        self.reserve_btn.setText("📥  Đặt Mượn Sách")

        if resp.get("status") == "OK":
            loan_id = resp.get("loan_id", "LIBRO")
            receipt = BorrowReceiptDialog(
                loan_id=loan_id,
                book=self.book,
                user=user,
                borrow_date=QDate.currentDate().toString("dd/MM/yyyy"),
                due_date=due_str,
                days=days,
                status="PENDING",
                payment_amount=payment_amount,
                payment_method=payment_method,
                is_rare=is_rare,
                parent=self,
            )
            receipt.exec()
            self.book["quantity"] = max(0, self.book.get("quantity", 1) - 1)
            self._update_stock_badge(self.book["quantity"])
            self.book_reserved.emit(self.book_id)
        else:
            QMessageBox.warning(self, "Không thể đặt mượn", resp.get("message", "Lỗi đặt sách!"))

    def _do_unlock_and_pay(self):
        if self.is_unlocked:
            self._open_pdf()
            return
        user = self.net.current_user or {"id": "DG001", "full_name": "Độc giả LIBRO"}
        fee = _get_rare_book_fee(self.book, 7)
        pay_dlg = RareBookPaymentDialog(self.book, 7, fee, self)
        if pay_dlg.exec() != QDialog.Accepted:
            return
        self.is_unlocked = True
        self.unlock_btn.setText("✅  Đã Mở Khóa — Đọc Ngay")
        self.unlock_btn.setStyleSheet("""
            QPushButton {
                background-color: #059669; color: #FFFFFF; font-weight: 800;
                border-radius: 8px; padding: 0 20px; font-size: 13px; border: none;
            }
            QPushButton:hover { background-color: #047857; }
        """)
        receipt = BorrowReceiptDialog(
            loan_id=f"UNLOCK-{self.book_id}",
            book=self.book,
            user=user,
            borrow_date=QDate.currentDate().toString("dd/MM/yyyy"),
            due_date="Vĩnh viễn (Đã mở khóa)",
            days=7,
            status="APPROVED",
            payment_amount=fee,
            payment_method=pay_dlg.selected_method,
            is_rare=True,
            parent=self,
        )
        receipt.exec()

    def _open_pdf(self):
        user_id = self.net.current_user.get("id") if self.net.current_user else None
        if user_id:
            self.net.send_request_async({
                "action": "LOG_INTERACTION",
                "user_id": user_id,
                "book_id": self.book_id,
                "action_type": "READ_PDF",
                "score": 3.0
            }, lambda _resp: None)
        dialog = PDFReaderDialog(self.book_id, self.book.get("title", "Sách"), self.book, self)
        dialog.exec()


# ─────────────────────────────────────────────────────────────────────────────
# Rare Book Payment Helpers & Dialog
# ─────────────────────────────────────────────────────────────────────────────
def _is_rare_book(book: dict) -> bool:
    if not book:
        return False
    if int(book.get("is_rare") or 0) == 1 or book.get("is_rare") is True:
        return True
    if int(book.get("price") or 0) > 0:
        return True
    qty = int(book.get("quantity", 0) or 0)
    if 0 < qty <= 2:
        return True
    text = f"{book.get('title', '')} {book.get('category', '')}".lower()
    return any(k in text for k in ("hiếm", "giới hạn", "đặc biệt", "cổ"))


def _get_rare_book_fee(book: dict, days: int) -> int:
    db_price = int(book.get("price") or 0)
    if db_price > 0:
        return db_price
    base_fee = int(book.get("rare_fee") or 50000)
    extra = max(0, days - 7) * 5000
    return base_fee + extra


class RareBookPaymentDialog(QDialog):
    def __init__(self, book: dict, days: int, amount: int, parent=None):
        super().__init__(parent)
        self.book = book or {}
        self.days = days
        self.amount = amount
        self.selected_method = "Chuyển khoản Ngân hàng / VietQR"

        self.setWindowTitle("💎 Thanh Toán Sách Hiếm — LIBRO")
        self.setFixedSize(430, 420)
        self.setStyleSheet("QDialog { background-color: #FFFBF5; }")
        self._init_ui()

    def _init_ui(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 22, 24, 22)
        lay.setSpacing(14)

        badge = QLabel("💎 SÁCH HIẾM • YÊU CẦU THANH TOÁN")
        badge.setAlignment(Qt.AlignCenter)
        badge.setStyleSheet(
            "background: #FFEDD5; color: #9A3412; font-size: 11px; font-weight: 800;"
            " padding: 6px 12px; border-radius: 12px;"
        )
        lay.addWidget(badge, alignment=Qt.AlignCenter)

        title = QLabel(self.book.get("title", "Sách hiếm"))
        title.setWordWrap(True)
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 16px; font-weight: 800; color: #0F172A;")
        lay.addWidget(title)

        info_box = QFrame()
        info_box.setStyleSheet(
            "QFrame { background: #FFFFFF; border: 1px solid #FED7AA; border-radius: 12px; }"
        )
        ib_lay = QGridLayout(info_box)
        ib_lay.setContentsMargins(16, 14, 16, 14)
        ib_lay.setVerticalSpacing(8)

        ib_lay.addWidget(QLabel("Thời hạn mượn:"), 0, 0)
        d_lbl = QLabel(f"{self.days} ngày")
        d_lbl.setAlignment(Qt.AlignRight)
        d_lbl.setStyleSheet("font-weight: 700; color: #0F172A;")
        ib_lay.addWidget(d_lbl, 0, 1)

        ib_lay.addWidget(QLabel("Phí bảo quản sách hiếm:"), 1, 0)
        amt_lbl = QLabel(f"{self.amount:,} đ")
        amt_lbl.setAlignment(Qt.AlignRight)
        amt_lbl.setStyleSheet("font-size: 16px; font-weight: 900; color: #C25E00;")
        ib_lay.addWidget(amt_lbl, 1, 1)
        lay.addWidget(info_box)

        m_lbl = QLabel("Chọn phương thức thanh toán:")
        m_lbl.setStyleSheet("font-size: 12px; font-weight: 700; color: #475569;")
        lay.addWidget(m_lbl)

        self.method_cb = QComboBox()
        self.method_cb.addItems([
            "🏦 Chuyển khoản Ngân hàng / VietQR",
            "📱 Ví điện tử (MoMo / ZaloPay)",
            "💵 Thanh toán trực tiếp tại quầy",
        ])
        self.method_cb.setStyleSheet(
            "QComboBox { background: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 8px;"
            " padding: 8px 12px; font-size: 13px; color: #0F172A; }"
        )
        self.method_cb.currentTextChanged.connect(self._on_method_changed)
        lay.addWidget(self.method_cb)

        lay.addStretch()

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_cancel = QPushButton("Hủy")
        btn_cancel.setCursor(Qt.PointingHandCursor)
        btn_cancel.setFixedHeight(42)
        btn_cancel.setStyleSheet(
            "QPushButton { background: #E2E8F0; color: #334155; font-weight: 700;"
            " border-radius: 10px; padding: 0 18px; border: none; }"
        )
        btn_cancel.clicked.connect(self.reject)

        btn_pay = QPushButton(f"💳 XÁC NHẬN THANH TOÁN ({self.amount:,} đ)")
        btn_pay.setCursor(Qt.PointingHandCursor)
        btn_pay.setFixedHeight(42)
        btn_pay.setStyleSheet(
            "QPushButton { background: #C25E00; color: #FFFFFF; font-weight: 800;"
            " border-radius: 10px; padding: 0 18px; border: none; }"
            "QPushButton:hover { background: #9A3412; }"
        )
        btn_pay.clicked.connect(self.accept)

        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(btn_pay, stretch=1)
        lay.addLayout(btn_row)

    def _on_method_changed(self, text: str):
        self.selected_method = text.split(" ", 1)[1] if " " in text else text


# ─────────────────────────────────────────────────────────────────────────────
# Borrow Receipt / Invoice Dialog (Styled after Image 11)
# ─────────────────────────────────────────────────────────────────────────────
class BorrowReceiptDialog(QDialog):
    def __init__(
        self,
        loan_id: str,
        book: dict,
        user: dict,
        borrow_date: str,
        due_date: str,
        days: int = 7,
        status: str = "PENDING",
        payment_amount: int = 0,
        payment_method: str = "",
        is_rare: bool = False,
        parent=None,
    ):
        super().__init__(parent)
        self.loan_id = str(loan_id)
        self.book = book or {}
        self.user = user or {}
        self.borrow_date = borrow_date
        self.due_date = due_date
        self.days = days
        self.status = (status or "PENDING").upper()
        self.payment_amount = payment_amount
        self.payment_method = payment_method
        self.is_rare = is_rare

        self.setWindowTitle(f"Hóa Đơn / Phiếu Mượn #{self.loan_id[:12]} — LIBRO")
        self.setFixedSize(460, 620)
        self.setStyleSheet("""
            QDialog {
                background: qlineargradient(
                    x1:0, y1:0, x2:0, y2:1,
                    stop:0 #8B5E3C, stop:0.35 #A67C52, stop:1 #F5EFE6
                );
            }
        """)
        self._init_ui()

    def _init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        # Top Icon Circle
        icon_lbl = QLabel("🧾")
        icon_lbl.setFixedSize(56, 56)
        icon_lbl.setAlignment(Qt.AlignCenter)
        icon_lbl.setStyleSheet(
            "background-color: #FFFFFF; color: #8B5E3C; border-radius: 28px;"
            " font-size: 24px; border: 3px solid #E6D7C3;"
        )
        root.addWidget(icon_lbl, alignment=Qt.AlignCenter)

        # White Receipt Ticket Card
        ticket = QFrame()
        ticket.setStyleSheet(
            "QFrame { background-color: #FFFFFF; border-radius: 16px; border: 1px solid #E6D7C3; }"
        )
        t_lay = QVBoxLayout(ticket)
        t_lay.setContentsMargins(22, 20, 22, 20)
        t_lay.setSpacing(12)

        brand_lbl = QLabel("LIBRO — Thư Viện Trung Tâm")
        brand_lbl.setAlignment(Qt.AlignCenter)
        brand_lbl.setStyleSheet("font-size: 16px; font-weight: 800; color: #0F172A; border: none;")
        t_lay.addWidget(brand_lbl)

        status_map = {
            "PENDING": ("Thư viện đã tiếp nhận phiếu", "#059669", 1),
            "APPROVED": ("Đã duyệt — Đang mượn sách", "#2563EB", 2),
            "BORROWING": ("Đang mượn sách", "#2563EB", 2),
            "RETURNED": ("Đã hoàn tất trả sách", "#475569", 3),
            "CANCELLED": ("Phiếu đã hủy", "#DC2626", 0),
        }
        st_text, st_color, active_step = status_map.get(
            self.status, ("Thư viện đã tiếp nhận phiếu", "#059669", 1)
        )

        st_lbl = QLabel(st_text)
        st_lbl.setAlignment(Qt.AlignCenter)
        st_lbl.setStyleSheet(f"font-size: 13px; font-weight: 700; color: {st_color}; border: none;")
        t_lay.addWidget(st_lbl)

        receiver_name = self.user.get("full_name") or self.user.get("username") or "Độc giả"
        guide_lbl = QLabel(
            f"Hãy đến quầy thư viện hoặc đọc mã phiếu <b>{self.loan_id}</b><br>"
            f"để nhận sách. Đã gửi xác nhận đến <b>{receiver_name}</b>!"
        )
        guide_lbl.setAlignment(Qt.AlignCenter)
        guide_lbl.setWordWrap(True)
        guide_lbl.setStyleSheet("font-size: 12px; color: #475569; border: none;")
        t_lay.addWidget(guide_lbl)

        # 4-Step Horizontal Progress Tracker
        steps_row = QHBoxLayout()
        steps_row.setSpacing(4)
        steps = [
            ("📝", "Tạo phiếu"),
            ("📩", "Đã nhận"),
            ("📖", "Đang mượn"),
            ("✅", "Đã trả"),
        ]
        for idx, (s_ico, s_txt) in enumerate(steps):
            col = QVBoxLayout()
            col.setAlignment(Qt.AlignCenter)
            is_done = idx <= active_step
            circ = QLabel(s_ico)
            circ.setFixedSize(34, 34)
            circ.setAlignment(Qt.AlignCenter)
            circ.setStyleSheet(
                f"background: {'#8B5E3C' if is_done else '#F1F5F9'};"
                f" color: {'#FFFFFF' if is_done else '#94A3B8'};"
                " border-radius: 17px; font-size: 14px; border: none;"
            )
            lbl = QLabel(s_txt)
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setStyleSheet(
                f"font-size: 10px; font-weight: {'700' if is_done else '500'};"
                f" color: {'#8B5E3C' if is_done else '#94A3B8'}; border: none;"
            )
            col.addWidget(circ, alignment=Qt.AlignCenter)
            col.addWidget(lbl)
            steps_row.addLayout(col)
        t_lay.addLayout(steps_row)

        # Dotted separator
        dots = QLabel("•  " * 22)
        dots.setAlignment(Qt.AlignCenter)
        dots.setStyleSheet("color: #CBD5E1; font-size: 10px; border: none;")
        t_lay.addWidget(dots)

        # Details Rows
        grid = QGridLayout()
        grid.setVerticalSpacing(7)
        grid.setHorizontalSpacing(10)

        rows = [
            ("Người đặt sách", receiver_name),
            ("Mã độc giả", str(self.user.get("id") or "N/A")),
            ("Tên cuốn sách", self.book.get("title") or self.book.get("book_title") or "Sách"),
            ("Ngày đặt mượn", self.borrow_date),
            ("Hạn trả dự kiến", f"{self.due_date} ({self.days} ngày)"),
        ]
        if self.is_rare or self.payment_amount > 0:
            rows.append(("Phí sách hiếm", f"{self.payment_amount:,} đ"))
            rows.append(("Phương thức", self.payment_method or "Thanh toán tại quầy"))
            rows.append(("Thanh toán", "✅ ĐÃ THANH TOÁN"))
        else:
            rows.append(("Phí mượn sách", "0đ (Miễn phí hội viên)"))
        for r, (k, v) in enumerate(rows):
            kl = QLabel(k)
            kl.setStyleSheet("color: #64748B; font-size: 12px; border: none;")
            vl = QLabel(v)
            vl.setAlignment(Qt.AlignRight)
            vl.setWordWrap(True)
            vl.setStyleSheet("color: #0F172A; font-size: 12px; font-weight: 700; border: none;")
            grid.addWidget(kl, r, 0, Qt.AlignLeft)
            grid.addWidget(vl, r, 1, Qt.AlignRight)
        grid.setColumnStretch(1, 1)
        t_lay.addLayout(grid)

        root.addWidget(ticket, stretch=1)

        # Footer Dark Button (Image 11)
        btn_close = QPushButton("HOÀN TẤT & ĐÓNG PHIẾU")
        btn_close.setCursor(Qt.PointingHandCursor)
        btn_close.setFixedHeight(44)
        btn_close.setStyleSheet("""
            QPushButton {
                background-color: #1E1B18; color: #FFFFFF; font-weight: 800;
                border-radius: 10px; font-size: 13px; letter-spacing: 0.5px; border: none;
            }
            QPushButton:hover { background-color: #332E2A; }
        """)
        btn_close.clicked.connect(self.accept)
        root.addWidget(btn_close)
