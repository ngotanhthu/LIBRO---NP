"""
Main Home and Navigation Widget for LIBRO Desktop Client.
Features modern left sidebar navigation with wider sidebar (260px):
- 📖 Sách         (Books: CoverFlow + ALL Books Grid + 3 Top Shelves)
- 🧭 Khám phá     (Explore: 14 Topic Pills + 12 Curated Book Shelves)
- 🔍 Tìm kiếm     (Search: AI Semantic + Keyword Search)
- 🔄 Mượn trả     (Borrow & Return: Improved table UI)
- ⚡ Hoạt động     (Activity: Favorites + Reading Timeline)
- 🏛️ Thư viện     (Library: Personal Bookshelf / Admin Desk)
"""

import os
import base64
from typing import List, Dict, Any, Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QScrollArea, QGridLayout, QFrame, QButtonGroup,
    QMessageBox, QStackedWidget, QTableWidget, QTableWidgetItem,
    QHeaderView, QComboBox, QTabWidget, QSizePolicy, QSpacerItem,
    QDialog, QFileDialog, QProgressBar
)
from PySide6.QtCore import Qt, Signal, QTimer, QByteArray, QBuffer, QIODevice
from PySide6.QtGui import QPixmap, QImage, QColor, QFont, QPainter, QPainterPath

from client.network_client import NetworkClient
from client.ui.detail_dialog import DetailDialog, BorrowReceiptDialog, _is_rare_book
from client.ui.image_loader import ImageLoader
from client.ui.coverflow import BookCoverFlow, get_book_pastel
from client.ui.pdf_reader import PDFReaderDialog
from client.ui.admin_widget import AdminWidget


# =============================================================================
# CẤU HÌNH SỰ KIỆN SẮP TỚI & BỘ SƯU TẬP TÁC GIẢ
# 👉 BẠN CHỈ CẦN DÁN LINK ẢNH (.jpg / .png) VÀO DÒNG "image_url" BÊN DƯỚI!
# =============================================================================
FEATURED_EVENTS = [
    {
        "id": "event_giang_sinh",
        "kind": "EVENT",
        "tag": "SỰ KIỆN SẮP TỚI • THÁNG 12",
        "title": "GIÁNG SINH AN LÀNH",
        "subtitle": "Mùa lễ hội đọc sách ấm áp — Khám phá những cuốn sách chữa lành, sẻ chia và bình yên.",
        "description": (
            "🎄 Sự kiện Đọc Sách Giáng Sinh An Lành tại LIBRO mang đến không gian tri thức ấm áp cuối năm. "
            "Độc giả có thể mượn hoặc đọc trực tuyến các đầu sách về tâm lý, lối sống an yên, gia đình và "
            "những câu chuyện truyền cảm hứng được chọn lọc riêng cho mùa Giáng Sinh.\n\n"
            "📌 Các đầu sách liên quan bên dưới được lấy tự động từ CSDL MySQL/SQLite của bạn!"
        ),
        # 👇 DÁN LINK ẢNH .JPG SỰ KIỆN GIÁNG SINH AN LÀNH VÀO ĐÂY:
        "image_url": os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "events", "giang_sinh.webp"),
        "bg_gradient": ("#7F1D1D", "#14532D"),
        "keywords": ["giáng sinh", "an lành", "tĩnh lặng", "chữa lành", "lối sống", "hạnh phúc", "tâm lý"],
    },
    {
        "id": "event_hanh_trinh",
        "kind": "EVENT",
        "tag": "MỘT ĐỜI ĐỂ KỂ LẠI",
        "title": "Những Hành Trình Thật Đáng Nhớ",
        "subtitle": "Tuyển tập hồi ký, lịch sử & văn hóa truyền cảm hứng cho thế hệ trẻ Việt Nam.",
        "description": (
            "🇻🇳 Những trang sách ghi lại ký ức lịch sử, văn hóa và hành trình vượt khó của các thế hệ đi trước, "
            "giúp người đọc trẻ tìm thấy động lực và góc nhìn sâu sắc về cuộc sống."
        ),
        # 👇 DÁN LINK ẢNH .JPG SỰ KIỆN HÀNH TRÌNH VÀO ĐÂY (nếu muốn):
        "image_url": "",
        "bg_gradient": ("#78350F", "#3F2E21"),
        "keywords": ["lịch sử", "hồi ký", "văn hóa", "Việt Nam", "hành trình"],
    },
]

FEATURED_AUTHORS = [
    {
        "id": "author_giao_tien",
        "kind": "AUTHOR",
        "tag": "BỘ SƯU TẬP TÁC GIẢ",
        "title": "BỘ SƯU TẬP DI SẢN TỪ GIÁO TIẾN",
        "subtitle": "Cố Chủ tịch FPT Telecom Hoàng Nam Tiến — Những bài học quản trị, AI và tình yêu.",
        "description": (
            "👤 Ông Hoàng Nam Tiến (thường được gọi thân mật là 'Giáo Tiến') là nhà lãnh đạo công nghệ, "
            "nhà giáo dục và diễn giả truyền cảm hứng nổi tiếng tại Việt Nam. Các tác phẩm tiêu biểu của ông như "
            "'Thư cho em', '13 bài giảng của Giáo Tiến về quản trị và lãnh đạo', 'Ứng dụng AI vào doanh nghiệp' "
            "mang đến tư duy thực chiến sâu sắc cùng những câu chuyện nhân văn lay động lòng người.\n\n"
            "📌 Các đầu sách liên quan của tác giả bên dưới được lấy tự động từ CSDL MySQL/SQLite!"
        ),
        # 👇 DÁN LINK ẢNH .JPG TÁC GIẢ HOÀNG NAM TIẾN (GIÁO TIẾN) VÀO ĐÂY:
        "image_url": os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "authors", "giao_tien.jpg"),
        "bg_gradient": ("#5C3A21", "#291A10"),
        "keywords": ["Hoàng Nam Tiến", "Giáo Tiến", "Thư cho em", "13 bài giảng", "AI", "quản trị"],
    },
    {
        "id": "author_osho",
        "kind": "AUTHOR",
        "tag": "NHỮNG GIAI THOẠI NHỎ",
        "title": "Thiền — Osho",
        "subtitle": "Tư tưởng tĩnh lặng, chánh niệm và nghệ thuật sống trọn vẹn trong từng khoảnh khắc.",
        "description": (
            "🧘 Osho là bậc thầy tâm linh hiện đại với hàng trăm tác phẩm nổi tiếng về Thiền, "
            "tỉnh thức và khám phá nội tâm con người."
        ),
        # 👇 DÁN LINK ẢNH .JPG TÁC GIẢ OSHO VÀO ĐÂY (nếu muốn):
        "image_url": "",
        "bg_gradient": ("#5E3C23", "#2D1C10"),
        "keywords": ["Osho", "Thiền", "tĩnh lặng", "triết học", "tâm linh"],
    },
    {
        "id": "author_thich_nhat_hanh",
        "kind": "AUTHOR",
        "tag": "BỘ SƯU TẬP TÁC GIẢ",
        "title": "Thiền Sư Thích Nhất Hạnh",
        "subtitle": "Chánh niệm, bình an trong từng hơi thở và nghệ thuật sống tỉnh thức.",
        "description": (
            "🕯️ Thiền sư Thích Nhất Hạnh (1926–2022) là bậc thầy Thiền học, nhà văn, nhà thơ và "
            "nhà hoạt động vì hòa bình nổi tiếng thế giới, người sáng lập Làng Mai (Plum Village).\n\n"
            "📚 Các tác phẩm tiêu biểu: 'Đường Xưa Mây Trắng', 'Phép Lạ Của Sự Tỉnh Thức', "
            "'Giận', 'An Lạc Từng Bước Chân', 'Tĩnh Lặng', 'Muốn An Được An'.\n\n"
            "🏷️ Chủ đề nổi bật: Chánh niệm, Thiền định, Chữa lành nội tâm, Sống tỉnh thức, Hòa bình & Tâm linh.\n\n"
            "📌 Các đầu sách liên quan của tác giả và cùng chủ đề bên dưới được lọc tự động từ CSDL của LIBRO!"
        ),
        "image_url": os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "authors", "thich_nhat_hanh.webp"),
        "bg_gradient": ("#7C2D12", "#431407"),
        "keywords": [
            "Thích Nhất Hạnh", "Thiền", "chánh niệm", "an lạc", "tâm linh",
            "tĩnh lặng", "tỉnh thức", "chữa lành", "đường xưa mây trắng", "giận", "triết học"
        ],
    },
]


class EditorialFeatureCard(QFrame):
    """Big rounded editorial card for Events & Author Collections (Images 8-10)."""
    clicked = Signal(dict)

    def __init__(self, item: dict, parent=None):
        super().__init__(parent)
        self.item = item
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(250)
        c1, c2 = item.get("bg_gradient", ("#5C3A21", "#291A10"))
        self.setStyleSheet(f"""
            EditorialFeatureCard {{
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 {c1}, stop:1 {c2});
                border-radius: 16px;
                border: 1px solid rgba(255,255,255,0.12);
            }}
            EditorialFeatureCard:hover {{
                border: 2px solid #93C5FD;
            }}
        """)
        self._init_ui()

    def _init_ui(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # Top Image Area (if user pasted image_url, loads asynchronously!)
        self.banner_lbl = QLabel()
        self.banner_lbl.setFixedHeight(165)
        self.banner_lbl.setAlignment(Qt.AlignCenter)
        self.banner_lbl.setStyleSheet(
            "background: rgba(255,255,255,0.08); color: #F8FAFC;"
            " border-top-left-radius: 16px; border-top-right-radius: 16px; font-size: 38px;"
        )
        icon = "🎄" if self.item.get("kind") == "EVENT" else "👤"
        self.banner_lbl.setText(icon)
        img_url = (self.item.get("image_url") or "").strip()
        if img_url:
            ImageLoader.get_instance().load_cover(
                self.banner_lbl, {"image_url": img_url}, 540, 165
            )
        lay.addWidget(self.banner_lbl)

        # Bottom Caption Bar
        foot = QHBoxLayout()
        foot.setContentsMargins(18, 10, 18, 12)
        foot.setSpacing(10)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        tag = QLabel(self.item.get("tag", ""))
        tag.setStyleSheet("color: #E2E8F0; font-size: 10px; font-weight: 800; letter-spacing: 0.8px; background: transparent;")
        title = QLabel(self.item.get("title", ""))
        title.setStyleSheet("color: #FFFFFF; font-size: 16px; font-weight: 900; background: transparent;")
        text_col.addWidget(tag)
        text_col.addWidget(title)
        foot.addLayout(text_col, stretch=1)

        go_btn = QLabel("›")
        go_btn.setFixedSize(34, 34)
        go_btn.setAlignment(Qt.AlignCenter)
        go_btn.setStyleSheet(
            "background: rgba(255,255,255,0.18); color: #FFFFFF;"
            " border-radius: 17px; font-size: 18px; font-weight: bold;"
        )
        foot.addWidget(go_btn)
        lay.addLayout(foot)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.item)
        super().mousePressEvent(event)


def _render_circular_avatar(label: QLabel, avatar_str: str, size: int, fallback_text: str = "👤"):
    """Renders a Base64 or file path avatar into a circular QPixmap on QLabel."""
    if not avatar_str:
        label.setPixmap(QPixmap())
        label.setText(fallback_text)
        return
    try:
        pix = QPixmap()
        if avatar_str.startswith("data:image/"):
            b64_part = avatar_str.split(";base64,")[-1]
            raw = base64.b64decode(b64_part)
            pix.loadFromData(raw)
        else:
            pix.load(avatar_str)

        if pix.isNull():
            label.setText(fallback_text)
            return

        scaled = pix.scaled(size, size, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        # Center crop to square
        x = (scaled.width() - size) // 2
        y = (scaled.height() - size) // 2
        square = scaled.copy(x, y, size, size)

        out = QPixmap(size, size)
        out.fill(Qt.transparent)
        painter = QPainter(out)
        painter.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        path.addEllipse(0, 0, size, size)
        painter.setClipPath(path)
        painter.drawPixmap(0, 0, square)
        painter.end()

        label.setText("")
        label.setPixmap(out)
    except Exception:
        label.setText(fallback_text)


# ─────────────────────────────────────────────────────────────────────────────
# ACCOUNT PROFILE DIALOG (Clean, Harmonious & Professional with Avatar Picker)
# ─────────────────────────────────────────────────────────────────────────────
class AccountProfileDialog(QDialog):
    profile_updated = Signal(dict)

    def __init__(self, net_client: NetworkClient, parent=None):
        super().__init__(parent)
        self.net = net_client
        self.user = dict(self.net.current_user or {})
        self.new_avatar_b64: Optional[str] = None

        self.setWindowTitle("Chỉnh Sửa Tài Khoản — LIBRO")
        self.setFixedSize(480, 580)
        self.setStyleSheet("QDialog { background-color: #F8FAFC; }")
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 24, 26, 22)
        layout.setSpacing(16)

        # Header Card with Avatar Picker
        head_card = QFrame()
        head_card.setStyleSheet(
            "QFrame { background-color: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; }"
        )
        head_row = QHBoxLayout(head_card)
        head_row.setContentsMargins(18, 16, 18, 16)
        head_row.setSpacing(16)

        self.avatar_preview = QLabel("👤")
        self.avatar_preview.setFixedSize(76, 76)
        self.avatar_preview.setAlignment(Qt.AlignCenter)
        self.avatar_preview.setStyleSheet(
            "background-color: #EFF6FF; color: #1E3A8A; border-radius: 38px;"
            " font-size: 32px; border: 2px solid #BFDBFE;"
        )
        _render_circular_avatar(self.avatar_preview, self.user.get("avatar", ""), 76, "👤")
        head_row.addWidget(self.avatar_preview)

        info_col = QVBoxLayout()
        info_col.setSpacing(4)
        t_lbl = QLabel(self.user.get("full_name") or self.user.get("username") or "Người Dùng")
        t_lbl.setStyleSheet("color: #0F172A; font-size: 16px; font-weight: 800; border: none;")
        role_raw = (self.user.get("role") or "READER").upper()
        role_txt = "Thủ Thư Quản Trị" if role_raw in ("LIBRARIAN", "ADMIN") else "Độc Giả Thành Viên"
        role_lbl = QLabel(f"{role_txt}  •  @{self.user.get('username', '')}")
        role_lbl.setStyleSheet("color: #64748B; font-size: 12px; font-weight: 500; border: none;")

        btn_pick_avatar = QPushButton("📷  Chọn ảnh đại diện")
        btn_pick_avatar.setCursor(Qt.PointingHandCursor)
        btn_pick_avatar.setFixedHeight(32)
        btn_pick_avatar.setStyleSheet("""
            QPushButton {
                background-color: #EFF6FF; color: #1D4ED8;
                border: 1px solid #BFDBFE; border-radius: 7px;
                padding: 0 12px; font-size: 12px; font-weight: 600;
            }
            QPushButton:hover { background-color: #DBEAFE; }
        """)
        btn_pick_avatar.clicked.connect(self._choose_avatar)

        info_col.addWidget(t_lbl)
        info_col.addWidget(role_lbl)
        info_col.addSpacing(2)
        info_col.addWidget(btn_pick_avatar, alignment=Qt.AlignLeft)
        head_row.addLayout(info_col, stretch=1)
        layout.addWidget(head_card)

        # Form Card
        card = QFrame()
        card.setStyleSheet(
            "QFrame { background-color: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; }"
        )
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(20, 18, 20, 18)
        c_lay.setSpacing(10)

        input_style = """
            QLineEdit {
                background: #F8FAFC; color: #0F172A;
                border: 1px solid #CBD5E1; border-radius: 8px;
                padding: 9px 12px; font-size: 13px;
            }
            QLineEdit:focus { border: 1.5px solid #2563EB; background: #FFFFFF; }
        """
        lbl_style = "color: #334155; font-size: 12px; font-weight: 700; border: none;"

        l1 = QLabel("Họ và tên hiển thị")
        l1.setStyleSheet(lbl_style)
        c_lay.addWidget(l1)
        self.name_input = QLineEdit(self.user.get("full_name", ""))
        self.name_input.setStyleSheet(input_style)
        c_lay.addWidget(self.name_input)

        l2 = QLabel("Địa chỉ Email")
        l2.setStyleSheet(lbl_style)
        c_lay.addWidget(l2)
        self.email_input = QLineEdit(self.user.get("email", ""))
        self.email_input.setPlaceholderText("email@example.com")
        self.email_input.setStyleSheet(input_style)
        c_lay.addWidget(self.email_input)

        l3 = QLabel("Mật khẩu mới (để trống nếu không đổi)")
        l3.setStyleSheet(lbl_style)
        c_lay.addWidget(l3)
        self.pass_input = QLineEdit()
        self.pass_input.setEchoMode(QLineEdit.Password)
        self.pass_input.setPlaceholderText("Nhập mật khẩu mới...")
        self.pass_input.setStyleSheet(input_style)
        c_lay.addWidget(self.pass_input)

        layout.addWidget(card)
        layout.addStretch()

        # Clean Bottom Buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        btn_cancel = QPushButton("Đóng")
        btn_cancel.setCursor(Qt.PointingHandCursor)
        btn_cancel.setFixedSize(120, 44)
        btn_cancel.setStyleSheet("""
            QPushButton {
                background: #FFFFFF; color: #334155; border: 1px solid #CBD5E1;
                border-radius: 8px; font-weight: 600; font-size: 13px;
            }
            QPushButton:hover { background: #F1F5F9; }
        """)
        btn_cancel.clicked.connect(self.reject)

        self.btn_save = QPushButton("✓  Lưu thay đổi")
        self.btn_save.setCursor(Qt.PointingHandCursor)
        self.btn_save.setFixedHeight(44)
        self.btn_save.setStyleSheet("""
            QPushButton {
                background-color: #2563EB; color: #FFFFFF;
                font-weight: 700; border-radius: 8px;
                padding: 0 24px; font-size: 14px; border: none;
            }
            QPushButton:hover { background-color: #1D4ED8; }
        """)
        self.btn_save.clicked.connect(self._save_profile)

        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(self.btn_save, stretch=1)
        layout.addLayout(btn_row)

    def _choose_avatar(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Chọn ảnh đại diện", "", "Hình ảnh (*.png *.jpg *.jpeg *.webp *.bmp)"
        )
        if not file_path:
            return
        pix = QPixmap(file_path)
        if pix.isNull():
            QMessageBox.warning(self, "Lỗi ảnh", "Không thể đọc tệp hình ảnh đã chọn!")
            return

        # Resize to compact 180x180 PNG base64 so it travels fast over TCP JSON
        scaled = pix.scaled(180, 180, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        byte_arr = QByteArray()
        buf = QBuffer(byte_arr)
        buf.open(QIODevice.WriteOnly)
        scaled.save(buf, "PNG")
        b64 = base64.b64encode(bytes(byte_arr)).decode("utf-8")
        self.new_avatar_b64 = f"data:image/png;base64,{b64}"
        _render_circular_avatar(self.avatar_preview, self.new_avatar_b64, 76, "👤")

    def _save_profile(self):
        full_name = self.name_input.text().strip()
        email = self.email_input.text().strip()
        new_pass = self.pass_input.text().strip()
        if not full_name:
            QMessageBox.warning(self, "Thiếu thông tin", "Vui lòng nhập họ và tên!")
            return
        payload = {
            "action": "UPDATE_PROFILE",
            "user_id": self.user.get("id"),
            "full_name": full_name,
            "email": email,
            "new_password": new_pass,
        }
        if self.new_avatar_b64:
            payload["avatar"] = self.new_avatar_b64

        resp = self.net.send_request(payload)
        if resp.get("status") == "OK":
            updated = resp.get("user") or self.user
            self.net.current_user = updated
            self.profile_updated.emit(updated)
            QMessageBox.information(self, "Thành công", resp.get("message", "Đã cập nhật hồ sơ!"))
            self.accept()
        else:
            QMessageBox.warning(self, "Lỗi", resp.get("message", "Không thể cập nhật tài khoản!"))


# ─────────────────────────────────────────────────────────────────────────────
# BOOK CARD WIDGET (Unique Pastel Color + Auto-hide on Broken Cover)
# ─────────────────────────────────────────────────────────────────────────────
class BookCard(QFrame):
    clicked = Signal(dict)
    cover_failed = Signal(dict)

    def __init__(self, book_data: dict, net_client: NetworkClient,
                 is_ai_result: bool = False, compact: bool = False, parent=None):
        super().__init__(parent)
        self.book = book_data
        self.net = net_client
        self.is_ai_result = is_ai_result
        self.compact = compact
        self.setProperty("class", "Card")
        self.setCursor(Qt.PointingHandCursor)

        card_bg, cover_bg, border_col, accent_col = get_book_pastel(self.book)
        self._cover_bg = cover_bg
        self._accent_col = accent_col

        self.setStyleSheet(f"""
            QFrame[class="Card"] {{
                background: {card_bg};
                border: 1.5px solid {border_col};
                border-radius: 12px;
            }}
            QFrame[class="Card"]:hover {{
                border: 2px solid {accent_col};
            }}
        """)

        if self.compact:
            self.setFixedSize(165, 255)
        else:
            self.setFixedSize(185, 275)

        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(5)

        cover_w = 148 if self.compact else 168
        cover_h = 140 if self.compact else 158

        self.cover_lbl = QLabel()
        self.cover_lbl.setFixedSize(cover_w, cover_h)
        self.cover_lbl.setAlignment(Qt.AlignCenter)
        self.cover_lbl.setStyleSheet(
            f"background-color: {self._cover_bg}; border-radius: 8px; font-size: 28px; padding: 3px;"
        )
        self.cover_lbl.setText("📖")
        layout.addWidget(self.cover_lbl, alignment=Qt.AlignCenter)

        # Rare book badge
        if _is_rare_book(self.book):
            rare_lbl = QLabel("💎 SÁCH HIẾM")
            rare_lbl.setStyleSheet(
                "background:#FFEDD5; color:#9A3412; font-size:9px;"
                " font-weight:800; border-radius:4px; padding:1px 5px;"
            )
            layout.addWidget(rare_lbl)

        # AI badge
        if self.is_ai_result and "similarity_score" in self.book:
            score = self.book["similarity_score"]
            score_lbl = QLabel(f"✨ AI: {score:.1f}%")
            score_lbl.setStyleSheet(
                "background:#FEF3C7; color:#92400E; font-size:9px;"
                " font-weight:bold; border-radius:4px; padding:1px 5px;"
            )
            layout.addWidget(score_lbl)

        # Title
        title_lbl = QLabel(self.book.get("title", ""))
        title_lbl.setStyleSheet("font-weight:bold; font-size:11px; color:#0F172A;")
        title_lbl.setWordWrap(True)
        title_lbl.setFixedHeight(32)
        layout.addWidget(title_lbl)

        # Author
        auth_lbl = QLabel(self.book.get("author", ""))
        auth_lbl.setStyleSheet("font-size:10px; color:#475569;")
        auth_lbl.setFixedHeight(14)
        layout.addWidget(auth_lbl)

        # Footer row
        foot_row = QHBoxLayout()
        foot_row.setSpacing(4)

        rate_val = float(self.book.get("rating") or 5.0)
        rate_lbl = QLabel(f"⭐ {rate_val:.1f}")
        rate_lbl.setStyleSheet("font-size:10px; color:#B45309; font-weight:bold;")
        foot_row.addWidget(rate_lbl)
        foot_row.addStretch()

        qty = self.book.get("quantity", 0)
        if qty > 0:
            stock_lbl = QLabel(f"Còn {qty}")
            stock_lbl.setStyleSheet(
                "background:#D1FAE5; color:#065F46; font-size:9px;"
                " font-weight:bold; padding:1px 4px; border-radius:3px;"
            )
        else:
            stock_lbl = QLabel("Hết sách")
            stock_lbl.setStyleSheet(
                "background:#FEE2E2; color:#991B1B; font-size:9px;"
                " font-weight:bold; padding:1px 4px; border-radius:3px;"
            )
        foot_row.addWidget(stock_lbl)
        layout.addLayout(foot_row)

        ImageLoader.get_instance().load_cover(
            self.cover_lbl,
            self.book,
            cover_w - 6,
            cover_h - 6,
            on_fail=self._on_cover_failed,
        )

    def _on_cover_failed(self):
        self.hide()
        self.cover_failed.emit(self.book)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.book)
        super().mousePressEvent(event)


# ─────────────────────────────────────────────────────────────────────────────
# BOOK SHELF ROW (Horizontal Scrollable Shelf)
# ─────────────────────────────────────────────────────────────────────────────
class BookShelfRow(QWidget):
    book_clicked = Signal(dict)

    def __init__(self, title: str, books: List[dict], net_client: NetworkClient, parent=None):
        super().__init__(parent)
        self.title = title
        self.books = books
        self.net = net_client
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 6, 0, 6)
        layout.setSpacing(8)

        # Shelf Title
        title_lbl = QLabel(self.title)
        title_lbl.setStyleSheet(
            "font-size:14px; font-weight:800; color:#1E3A8A; letter-spacing:0.3px;"
        )
        layout.addWidget(title_lbl)

        # Horizontal scroll
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFixedHeight(282)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet("""
            QScrollArea { background:transparent; border:none; }
            QScrollBar:horizontal {
                height:6px; background:#F1F5F9; border-radius:3px;
            }
            QScrollBar::handle:horizontal {
                background:#94A3B8; border-radius:3px;
            }
        """)

        container = QWidget()
        c_layout = QHBoxLayout(container)
        c_layout.setContentsMargins(2, 4, 2, 4)
        c_layout.setSpacing(18)  # Generous spacing between books
        c_layout.setAlignment(Qt.AlignLeft)

        loader = ImageLoader.get_instance()
        for b in self.books:
            if loader.is_book_cover_known_broken(b):
                continue
            card = BookCard(b, self.net, compact=True)
            card.clicked.connect(self.book_clicked.emit)
            c_layout.addWidget(card)

        c_layout.addStretch()
        scroll.setWidget(container)
        layout.addWidget(scroll)


# ─────────────────────────────────────────────────────────────────────────────
# QUICK EXPLORE MODAL (Fonos-style Category Drawer)
# ─────────────────────────────────────────────────────────────────────────────
class QuickExploreModal(QDialog):
    category_selected = Signal(dict)

    def __init__(self, categories: List[dict], parent=None):
        super().__init__(parent)
        self.categories = categories or []
        self.setWindowTitle("Khám Phá Nhanh — LIBRO")
        self.setFixedSize(420, 560)
        self.setStyleSheet("QDialog { background-color: #FFFFFF; }")
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 16)
        layout.setSpacing(12)

        title = QLabel("Khám Phá Nhanh")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 18px; font-weight: 800; color: #0F172A;")
        layout.addWidget(title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background: transparent; border: none;")

        container = QWidget()
        c_lay = QVBoxLayout(container)
        c_lay.setContentsMargins(0, 4, 4, 4)
        c_lay.setSpacing(6)

        for cat in self.categories:
            row_btn = QPushButton()
            row_btn.setCursor(Qt.PointingHandCursor)
            row_btn.setFixedHeight(48)
            row_btn.setStyleSheet("""
                QPushButton {
                    background-color: #FFFFFF; border: none; border-bottom: 1px solid #F1F5F9;
                    border-radius: 10px; text-align: left; padding: 0 12px;
                }
                QPushButton:hover { background-color: #F0F7FF; }
            """)
            r_lay = QHBoxLayout(row_btn)
            r_lay.setContentsMargins(6, 4, 10, 4)
            r_lay.setSpacing(14)

            icon_lbl = QLabel(cat.get("icon", "📚"))
            icon_lbl.setFixedSize(36, 36)
            icon_lbl.setAlignment(Qt.AlignCenter)
            icon_lbl.setStyleSheet(
                "background-color: #F1F5F9; border-radius: 18px; font-size: 16px;"
            )
            r_lay.addWidget(icon_lbl)

            name_lbl = QLabel(cat.get("name", ""))
            name_lbl.setStyleSheet("font-size: 14px; font-weight: 600; color: #1E293B;")
            r_lay.addWidget(name_lbl, stretch=1)

            arrow = QLabel("›")
            arrow.setStyleSheet("font-size: 18px; color: #94A3B8; font-weight: bold;")
            r_lay.addWidget(arrow)

            row_btn.clicked.connect(lambda ch, c=cat: self._pick(c))
            c_lay.addWidget(row_btn)

        c_lay.addStretch()
        scroll.setWidget(container)
        layout.addWidget(scroll, stretch=1)

        close_btn = QPushButton("Đóng")
        close_btn.setFixedHeight(40)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setStyleSheet(
            "background: #F1F5F9; color: #334155; font-weight: 600;"
            " border-radius: 8px; border: 1px solid #CBD5E1;"
        )
        close_btn.clicked.connect(self.reject)
        layout.addWidget(close_btn)

    def _pick(self, cat: dict):
        self.category_selected.emit(cat)
        self.accept()


# ─────────────────────────────────────────────────────────────────────────────
# RANKED BOOK ROW (Top Thịnh Hành Leaderboard Item)
# ─────────────────────────────────────────────────────────────────────────────
class RankedBookRow(QFrame):
    clicked = Signal(dict)

    def __init__(self, rank: int, book: dict, parent=None):
        super().__init__(parent)
        self.rank = rank
        self.book = book
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(88)
        self.setStyleSheet("""
            RankedBookRow {
                background-color: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px;
            }
            RankedBookRow:hover {
                border: 1.5px solid #2563EB; background-color: #F8FAFF;
            }
        """)
        self._init_ui()

    def _init_ui(self):
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 8, 14, 8)
        lay.setSpacing(12)

        medals = {1: ("🥇", "#FEF3C7", "#B45309"), 2: ("🥈", "#F1F5F9", "#475569"), 3: ("🥉", "#FFEDD5", "#C2410C")}
        if self.rank in medals:
            m_txt, m_bg, m_fg = medals[self.rank]
            rank_lbl = QLabel(m_txt)
            rank_lbl.setStyleSheet(
                f"background:{m_bg}; color:{m_fg}; font-size:16px; border-radius:14px;"
            )
        else:
            rank_lbl = QLabel(f"#{self.rank}")
            rank_lbl.setStyleSheet(
                "background:#F1F5F9; color:#475569; font-weight:800; font-size:12px; border-radius:14px;"
            )
        rank_lbl.setFixedSize(28, 28)
        rank_lbl.setAlignment(Qt.AlignCenter)
        lay.addWidget(rank_lbl)

        cover = QLabel("📖")
        cover.setFixedSize(50, 68)
        cover.setAlignment(Qt.AlignCenter)
        _, cv_bg, _, _ = get_book_pastel(self.book)
        cover.setStyleSheet(f"background:{cv_bg}; border-radius:6px; font-size:18px;")
        ImageLoader.get_instance().load_cover(cover, self.book, 50, 68, on_fail=self.hide)
        lay.addWidget(cover)

        info = QVBoxLayout()
        info.setSpacing(3)
        title = QLabel(self.book.get("title", ""))
        title.setStyleSheet("font-weight: 700; font-size: 13px; color: #0F172A;")
        title.setWordWrap(True)
        info.addWidget(title)

        auth = QLabel(self.book.get("author", ""))
        auth.setStyleSheet("font-size: 11px; color: #64748B;")
        info.addWidget(auth)

        rate = float(self.book.get("rating") or 5.0)
        cat = self.book.get("category", "")
        meta = QLabel(f"⭐ {rate:.1f}  •  {cat}")
        meta.setStyleSheet("font-size: 11px; color: #B45309; font-weight: 600;")
        info.addWidget(meta)

        lay.addLayout(info, stretch=1)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.book)
        super().mousePressEvent(event)


# ─────────────────────────────────────────────────────────────────────────────
# HOME WIDGET (Main Navigation)
# ─────────────────────────────────────────────────────────────────────────────
class HomeWidget(QWidget):
    logout_requested = Signal()
    switch_to_admin_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.net = NetworkClient.get_instance()
        self.all_books: List[dict] = []
        self.collections: Dict[str, Any] = {}
        self.categories: list = []
        self.is_ai_search_mode = True
        self._prev_nav_index = 0
        self._current_category_info: Optional[dict] = None
        self._current_category_books: List[dict] = []

        self._init_ui()
        self.load_data()

    # ─────────────────── UI SHELL ────────────────────
    def _init_ui(self):
        root_layout = QHBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # ══════════════════════════════════════════════
        # LEFT SIDEBAR — wider (260px)
        # ══════════════════════════════════════════════
        self.sidebar = QFrame()
        self.sidebar.setFixedWidth(260)
        self.sidebar.setStyleSheet("""
            QFrame {
                background-color: #0D1B2A;
                border-right: 1px solid #1E293B;
            }
        """)
        side_layout = QVBoxLayout(self.sidebar)
        side_layout.setContentsMargins(16, 24, 16, 20)
        side_layout.setSpacing(4)

        # Brand
        logo_lbl = QLabel("📚  LIBRO")
        logo_lbl.setStyleSheet(
            "color:#FFFFFF; font-size:22px; font-weight:900;"
            " letter-spacing:2px; background:transparent;"
        )
        tagline_lbl = QLabel("Khám Phá Tri Thức Mỗi Ngày")
        tagline_lbl.setStyleSheet("color:#64748B; font-size:10px; background:transparent;")
        side_layout.addWidget(logo_lbl)
        side_layout.addWidget(tagline_lbl)
        side_layout.addSpacing(20)

        # Divider
        div = QFrame()
        div.setFrameShape(QFrame.HLine)
        div.setStyleSheet("background:#1E293B; border:none; max-height:1px;")
        side_layout.addWidget(div)
        side_layout.addSpacing(10)

        # Nav section label
        nav_section_lbl = QLabel("ĐIỀU HƯỚNG")
        nav_section_lbl.setStyleSheet(
            "color:#475569; font-size:9px; font-weight:700;"
            " letter-spacing:1.5px; background:transparent;"
        )
        side_layout.addWidget(nav_section_lbl)
        side_layout.addSpacing(6)

        # Scrollable Navigation Buttons (ReadEra-inspired rich taskbar)
        nav_scroll = QScrollArea()
        nav_scroll.setWidgetResizable(True)
        nav_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        nav_scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        nav_container = QWidget()
        nav_container.setStyleSheet("background: transparent;")
        nav_list_lay = QVBoxLayout(nav_container)
        nav_list_lay.setContentsMargins(0, 0, 2, 0)
        nav_list_lay.setSpacing(3)

        self.nav_buttons = []
        # (icon, label, action_type, target)
        nav_items = [
            ("📖", "Sách", "page", 0),
            ("🧭", "Khám phá", "page", 1),
            ("🔍", "Tìm kiếm", "page", 2),
            ("🎉", "Sự kiện", "page", 7),
            ("👤", "Tác giả", "page", 8),
            ("💎", "Sách có giá trị", "page", 11),
            ("❤️", "Yêu thích", "shortcut", "fav"),
            ("⏰", "Sẽ đọc / Chờ mượn", "shortcut", "borrowing"),
            ("✅", "Đã đọc PDF", "shortcut", "read_pdf"),
            ("🔄", "Mượn trả", "page", 3),
            ("⚡", "Hoạt động", "page", 4),
            ("🏛️", "Thư viện", "page", 5),
            ("⚙️", "Cài đặt", "page", 9),
        ]

        for icon, label, kind, target in nav_items:
            btn = QPushButton()
            btn.setText(f"  {icon}   {label}")
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFixedHeight(38)
            btn.setStyleSheet(self._nav_btn_style(False))
            btn.setProperty("nav_kind", kind)
            btn.setProperty("nav_target", target)
            if kind == "page":
                btn.clicked.connect(lambda ch, i=target: self._on_nav_clicked(i))
            else:
                btn.clicked.connect(lambda ch, sc=target: self._on_nav_shortcut(sc))
            self.nav_buttons.append(btn)
            nav_list_lay.addWidget(btn)

        nav_list_lay.addStretch()
        nav_scroll.setWidget(nav_container)
        side_layout.addWidget(nav_scroll, stretch=1)

        # Divider
        div2 = QFrame()
        div2.setFrameShape(QFrame.HLine)
        div2.setStyleSheet("background:#1E293B; border:none; max-height:1px;")
        side_layout.addWidget(div2)
        side_layout.addSpacing(10)

        # Profile Card (Clean, harmonious dark navy matching sidebar)
        profile_card = QFrame()
        profile_card.setStyleSheet("""
            QFrame {
                background-color: #1E293B;
                border: 1px solid #334155;
                border-radius: 12px;
            }
        """)
        prof_outer = QVBoxLayout(profile_card)
        prof_outer.setContentsMargins(10, 10, 10, 10)
        prof_outer.setSpacing(8)

        prof_layout = QHBoxLayout()
        prof_layout.setSpacing(10)

        self.sidebar_avatar_lbl = QLabel("👤")
        self.sidebar_avatar_lbl.setFixedSize(38, 38)
        self.sidebar_avatar_lbl.setAlignment(Qt.AlignCenter)
        self.sidebar_avatar_lbl.setStyleSheet(
            "background-color: #334155; color: #F8FAFC; border-radius: 19px;"
            " font-size: 18px; border: 1.5px solid #475569;"
        )
        prof_layout.addWidget(self.sidebar_avatar_lbl)

        name_box = QVBoxLayout()
        name_box.setSpacing(2)
        self.user_name_lbl = QLabel("Người Dùng")
        self.user_name_lbl.setStyleSheet("color: #F8FAFC; font-weight: bold; font-size: 12px; background: transparent; border: none;")
        self.user_role_lbl = QLabel("Độc giả")
        self.user_role_lbl.setStyleSheet("color: #38BDF8; font-size: 10px; font-weight: 600; background: transparent; border: none;")
        name_box.addWidget(self.user_name_lbl)
        name_box.addWidget(self.user_role_lbl)
        prof_layout.addLayout(name_box)
        prof_layout.addStretch()

        logout_btn = QPushButton("🚪")
        logout_btn.setToolTip("Đăng xuất")
        logout_btn.setFixedSize(30, 30)
        logout_btn.setCursor(Qt.PointingHandCursor)
        logout_btn.setStyleSheet("""
            QPushButton { background: #334155; color: #F87171; border-radius: 15px; font-size: 13px; border: none; }
            QPushButton:hover { background: #DC2626; color: white; }
        """)
        logout_btn.clicked.connect(self.logout_requested.emit)
        prof_layout.addWidget(logout_btn)
        prof_outer.addLayout(prof_layout)

        edit_acc_btn = QPushButton("⚙️  Chỉnh sửa tài khoản")
        edit_acc_btn.setCursor(Qt.PointingHandCursor)
        edit_acc_btn.setFixedHeight(32)
        edit_acc_btn.setStyleSheet("""
            QPushButton {
                background-color: #2563EB;
                color: #FFFFFF; font-weight: 700; font-size: 11px;
                border-radius: 7px; border: none;
            }
            QPushButton:hover {
                background-color: #1D4ED8;
            }
        """)
        edit_acc_btn.clicked.connect(self._open_account_dialog)
        prof_outer.addWidget(edit_acc_btn)

        side_layout.addWidget(profile_card)
        root_layout.addWidget(self.sidebar)

        # ══════════════════════════════════════════════
        # MAIN CONTENT STACK (6 Views)
        # ══════════════════════════════════════════════
        self.stack = QStackedWidget()
        self.stack.setStyleSheet("background-color:#F8FAFC;")

        self.view_books = self._create_books_view()
        self.stack.addWidget(self.view_books)

        self.view_explore = self._create_explore_view()
        self.stack.addWidget(self.view_explore)

        self.view_search = self._create_search_view()
        self.stack.addWidget(self.view_search)

        self.view_loans = self._create_loans_view()
        self.stack.addWidget(self.view_loans)

        self.view_activity = self._create_activity_view()
        self.stack.addWidget(self.view_activity)

        self.view_library = self._create_library_view()
        self.stack.addWidget(self.view_library)

        # Page 6: CHI TIẾT THỂ LOẠI (Category Detail View)
        self.view_category = self._create_category_view()
        self.stack.addWidget(self.view_category)

        # Page 7: SỰ KIỆN SẮP TỚI (Giáng Sinh An Lành, ...)
        self.view_events = self._create_events_view()
        self.stack.addWidget(self.view_events)

        # Page 8: TÁC GIẢ & BỘ SƯU TẬP (Giáo Tiến, Osho, ...)
        self.view_authors = self._create_authors_view()
        self.stack.addWidget(self.view_authors)

        # Page 9: CÀI ĐẶT (Image 2 style)
        self.view_settings = self._create_settings_view()
        self.stack.addWidget(self.view_settings)

        # Page 10: CHI TIẾT SỰ KIỆN / TÁC GIẢ (Banner + Thông tin + Sách liên quan)
        self.view_feature_detail = self._create_feature_detail_view()
        self.stack.addWidget(self.view_feature_detail)

        # Page 11: SÁCH CÓ GIÁ TRỊ / SÁCH HIẾM
        self.view_rare_books = self._create_rare_books_view()
        self.stack.addWidget(self.view_rare_books)

        root_layout.addWidget(self.stack, stretch=1)
        self._on_nav_clicked(0)

    def _nav_btn_style(self, active: bool) -> str:
        if active:
            return """
                QPushButton {
                    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                        stop:0 #2563EB, stop:1 #1D4ED8);
                    color: #FFFFFF; font-weight: 700;
                    border-radius: 10px; text-align: left;
                    padding-left: 10px; font-size: 13px;
                    border: none;
                }
            """
        else:
            return """
                QPushButton {
                    background: transparent;
                    color: #94A3B8; font-weight: 500;
                    border-radius: 10px; text-align: left;
                    padding-left: 10px; font-size: 13px;
                    border: none;
                }
                QPushButton:hover {
                    background: #1E293B;
                    color: #E2E8F0;
                }
            """

    def _on_nav_clicked(self, index: int):
        if index not in (6, 10):
            self._prev_nav_index = index
        self.stack.setCurrentIndex(index)
        for btn in self.nav_buttons:
            is_act = (btn.property("nav_kind") == "page" and btn.property("nav_target") == index)
            btn.setStyleSheet(self._nav_btn_style(is_act))

        if index == 1:
            self._populate_explore_view()
        elif index == 3:
            self._load_loans_data()
        elif index == 4:
            self._load_activity_data()
        elif index == 5:
            self._load_library_data()
        elif index == 7:
            self._populate_events_view()
        elif index == 8:
            self._populate_authors_view()
        elif index == 11:
            self._populate_rare_books_view()

    def _on_nav_shortcut(self, shortcut: str):
        """Handles ReadEra-style quick shortcuts in the left sidebar."""
        if shortcut == "fav":
            self._on_nav_clicked(4)
            self.act_tabs.setCurrentIndex(1)
        elif shortcut in ("borrowing", "read_pdf"):
            self._on_nav_clicked(5)
            role = (self.net.current_user.get("role") or "").upper() if self.net.current_user else ""
            if role not in ("LIBRARIAN", "ADMIN"):
                self._load_personal_library_tab(shortcut)
        for btn in self.nav_buttons:
            is_act = (btn.property("nav_kind") == "shortcut" and btn.property("nav_target") == shortcut)
            btn.setStyleSheet(self._nav_btn_style(is_act))

    # ══════════════════════════════════════════════════════════
    # VIEW 0: SÁCH (CoverFlow + Khám Phá Nhanh + Top Thịnh Hành + Shelves + All Books)
    # ══════════════════════════════════════════════════════════
    def _create_books_view(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background:transparent; border:none;")

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(28, 22, 28, 32)
        layout.setSpacing(26)  # Generous spacing between sections

        # 1. CoverFlow ("LIBRO CHỌN CHO BẠN")
        self.coverflow = BookCoverFlow()
        self.coverflow.read_requested.connect(self._open_pdf_direct)
        self.coverflow.detail_requested.connect(self._open_book_detail)
        layout.addWidget(self.coverflow)

        # 2. Khám Phá Nhanh (Pills + "⌄ Xem tất cả")
        qe_box = QVBoxLayout()
        qe_box.setSpacing(10)
        qe_head = QHBoxLayout()
        qe_title = QLabel("⚡ Khám Phá Nhanh")
        qe_title.setStyleSheet("font-size: 16px; font-weight: 800; color: #0F172A;")
        qe_head.addWidget(qe_title)
        qe_head.addStretch()

        self.btn_qe_all = QPushButton("⌄  Xem tất cả thể loại")
        self.btn_qe_all.setCursor(Qt.PointingHandCursor)
        self.btn_qe_all.setStyleSheet("""
            QPushButton {
                background: #FFFFFF; color: #2563EB; border: 1px solid #BFDBFE;
                border-radius: 14px; padding: 5px 14px; font-size: 12px; font-weight: 700;
            }
            QPushButton:hover { background: #EFF6FF; }
        """)
        self.btn_qe_all.clicked.connect(self._open_quick_explore_modal)
        qe_head.addWidget(self.btn_qe_all)
        qe_box.addLayout(qe_head)

        qe_scroll = QScrollArea()
        qe_scroll.setWidgetResizable(True)
        qe_scroll.setFixedHeight(50)
        qe_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        qe_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        qe_scroll.setStyleSheet("background: transparent; border: none;")
        qe_inner = QWidget()
        self.home_pills_layout = QHBoxLayout(qe_inner)
        self.home_pills_layout.setContentsMargins(0, 2, 0, 2)
        self.home_pills_layout.setSpacing(10)
        qe_scroll.setWidget(qe_inner)
        qe_box.addWidget(qe_scroll)
        layout.addLayout(qe_box)

        # 3. Top Sách Thịnh Hành (Ranked Leaderboard)
        top_box = QVBoxLayout()
        top_box.setSpacing(12)
        top_head = QHBoxLayout()
        top_title = QLabel("🏆 Top Sách Thịnh Hành")
        top_title.setStyleSheet("font-size: 16px; font-weight: 800; color: #0F172A;")
        top_head.addWidget(top_title)
        top_head.addStretch()

        btn_bxh = QPushButton("Xem bảng xếp hạng  ›")
        btn_bxh.setCursor(Qt.PointingHandCursor)
        btn_bxh.setStyleSheet("""
            QPushButton {
                background: #F1F5F9; color: #334155; border: 1px solid #CBD5E1;
                border-radius: 8px; padding: 6px 14px; font-size: 12px; font-weight: 700;
            }
            QPushButton:hover { background: #E2E8F0; }
        """)
        btn_bxh.clicked.connect(self._open_trending_leaderboard)
        top_head.addWidget(btn_bxh)
        top_box.addLayout(top_head)

        self.trending_grid = QGridLayout()
        self.trending_grid.setSpacing(14)
        top_box.addLayout(self.trending_grid)
        layout.addLayout(top_box)

        # 4. Highlight shelves (Dựa trên gu của bạn, Bán chạy nhất)
        self.books_shelves_layout = QVBoxLayout()
        self.books_shelves_layout.setSpacing(20)
        layout.addLayout(self.books_shelves_layout)

        # 5. ALL BOOKS
        all_books_header_row = QHBoxLayout()
        all_lbl = QLabel("📚 TẤT CẢ ĐẦU SÁCH TRONG THƯ VIỆN")
        all_lbl.setStyleSheet(
            "font-size:15px; font-weight:800; color:#1E3A8A; letter-spacing:0.5px;"
        )
        all_books_header_row.addWidget(all_lbl)
        all_books_header_row.addStretch()

        self.all_books_count_lbl = QLabel("")
        self.all_books_count_lbl.setStyleSheet("color:#64748B; font-size:12px;")
        all_books_header_row.addWidget(self.all_books_count_lbl)
        layout.addLayout(all_books_header_row)

        cat_filter_row = QHBoxLayout()
        cat_filter_row.setSpacing(8)
        self.all_books_cat_cb = QComboBox()
        self.all_books_cat_cb.setStyleSheet(
            "padding:6px 12px; border-radius:8px; border:1px solid #CBD5E1;"
            " background:white; font-size:12px; color:#334155;"
        )
        self.all_books_cat_cb.addItem("Tất cả thể loại")
        self.all_books_cat_cb.currentTextChanged.connect(self._filter_all_books)
        cat_filter_row.addWidget(QLabel("Thể loại:"))
        cat_filter_row.addWidget(self.all_books_cat_cb)
        cat_filter_row.addStretch()
        layout.addLayout(cat_filter_row)

        all_scroll = QScrollArea()
        all_scroll.setWidgetResizable(True)
        all_scroll.setFixedHeight(620)
        all_scroll.setStyleSheet("background:transparent; border:none;")

        all_container = QWidget()
        self.all_books_grid = QGridLayout(all_container)
        self.all_books_grid.setContentsMargins(0, 4, 0, 4)
        self.all_books_grid.setSpacing(18)  # Generous spacing
        self.all_books_grid.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        all_scroll.setWidget(all_container)
        layout.addWidget(all_scroll)

        scroll.setWidget(container)
        return scroll

    def _populate_all_books_grid(self, books: List[dict] = None):
        """Populates the all-books grid in View 0, skipping broken-cover books."""
        if books is None:
            books = self.all_books

        loader = ImageLoader.get_instance()
        valid_books = [b for b in books if not loader.is_book_cover_known_broken(b)]

        while self.all_books_grid.count():
            item = self.all_books_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        self.all_books_count_lbl.setText(f"{len(valid_books)} đầu sách")

        COLS = 6
        for idx, b in enumerate(valid_books):
            card = BookCard(b, self.net, compact=True)
            card.clicked.connect(self._open_book_detail)
            card.cover_failed.connect(self._on_book_cover_failed)
            self.all_books_grid.addWidget(card, idx // COLS, idx % COLS)

    def _on_book_cover_failed(self, broken_book: dict):
        bid = broken_book.get("id")
        before = len(self.all_books)
        self.all_books = [b for b in self.all_books if b.get("id") != bid]
        if len(self.all_books) != before:
            QTimer.singleShot(150, self._filter_all_books)

    def _open_account_dialog(self):
        dlg = AccountProfileDialog(self.net, self)
        dlg.profile_updated.connect(self._on_profile_updated)
        dlg.exec()

    def _on_profile_updated(self, updated_user: dict):
        name = updated_user.get("full_name") or updated_user.get("username") or "Độc Giả"
        self.user_name_lbl.setText(name)
        _render_circular_avatar(self.sidebar_avatar_lbl, updated_user.get("avatar", ""), 38, "👤")

    def _filter_all_books(self):
        cat = self.all_books_cat_cb.currentText()
        if cat == "Tất cả thể loại" or not cat:
            self._populate_all_books_grid(self.all_books)
        else:
            filtered = [b for b in self.all_books if b.get("category", "") == cat]
            self._populate_all_books_grid(filtered)

    # ══════════════════════════════════════════════════════════
    # VIEW 1: KHÁM PHÁ (Search bar + Category Tiles + 14 Topics + 12 Shelves)
    # ══════════════════════════════════════════════════════════
    def _create_explore_view(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background:transparent; border:none;")

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(28, 20, 28, 28)
        layout.setSpacing(22)

        # Header + Search bar
        t_lbl = QLabel("🧭 Khám Phá Thế Giới Sách LIBRO")
        t_lbl.setStyleSheet("font-size:20px; font-weight:900; color:#1E3A8A;")
        layout.addWidget(t_lbl)

        exp_search_row = QHBoxLayout()
        exp_search_row.setSpacing(10)
        self.explore_search_input = QLineEdit()
        self.explore_search_input.setPlaceholderText("🔍  Tìm tên sách, tác giả, chủ đề bạn muốn đọc...")
        self.explore_search_input.setFixedHeight(42)
        self.explore_search_input.setStyleSheet(
            "padding: 0 16px; font-size: 13px; border-radius: 10px;"
            " border: 1.5px solid #CBD5E1; background: #FFFFFF;"
        )
        self.explore_search_input.returnPressed.connect(self._search_from_explore)
        exp_search_row.addWidget(self.explore_search_input, stretch=1)

        btn_exp_search = QPushButton("Tìm ngay")
        btn_exp_search.setFixedHeight(42)
        btn_exp_search.setCursor(Qt.PointingHandCursor)
        btn_exp_search.setStyleSheet(
            "background: #2563EB; color: white; font-weight: 700; font-size: 13px;"
            " border-radius: 10px; padding: 0 20px; border: none;"
        )
        btn_exp_search.clicked.connect(self._search_from_explore)
        exp_search_row.addWidget(btn_exp_search)
        layout.addLayout(exp_search_row)

        # Colorful Category Tiles Grid (Image 6-7 adapted for LIBRO reading & borrowing)
        tiles_lbl = QLabel("📚 DANH MỤC NỔI BẬT")
        tiles_lbl.setStyleSheet("font-size:12px; font-weight:800; color:#334155; letter-spacing:0.8px;")
        layout.addWidget(tiles_lbl)

        tiles_grid = QGridLayout()
        tiles_grid.setSpacing(14)
        tile_defs = [
            ("📖 Sách Điện Tử PDF", "Đọc trực tuyến ngay trên ứng dụng", "#1E3A8A", {"name": "Sách Điện Tử PDF", "icon": "📖", "query": "CNTT", "mode": "pdf"}),
            ("🇬🇧 Sách Tiếng Anh", "Kho sách ngoại văn & kỹ năng quốc tế", "#312E81", {"name": "Sách tiếng Anh", "icon": "🇬🇧", "query": "Ngoại Ngữ"}),
            ("💼 Kinh Doanh & Khởi Nghiệp", "Quản trị, đầu tư, lãnh đạo", "#7C2D12", {"name": "Kinh doanh", "icon": "💼", "query": "Kinh Doanh"}),
            ("🧠 Tâm Lý & Tư Duy", "Phát triển bản thân, tư duy phản biện", "#064E3B", {"name": "Tâm lý học", "icon": "🧠", "query": "tâm lý"}),
            ("🏆 BXH Sách Thịnh Hành", "Top sách được đọc và mượn nhiều nhất", "#334155", {"name": "Top Sách Thịnh Hành", "icon": "🏆", "collection_key": "trending"}),
            ("✨ Sách Mới Xuất Bản", "Đầu sách mới cập nhật vào thư viện", "#4C1D95", {"name": "Sách Mới Xuất Bản", "icon": "✨", "collection_key": "new_releases"}),
            ("🌿 Sức Khỏe & Lối Sống", "Dinh dưỡng, sống khỏe, cân bằng", "#14532D", {"name": "Sức khỏe & Dinh dưỡng", "icon": "🌿", "query": "Sức Khỏe"}),
            ("🏛️ Văn Học Thế Giới", "Tác phẩm kinh điển mọi thời đại", "#831843", {"name": "Văn học", "icon": "🏛️", "query": "văn học"}),
        ]
        for idx, (t_name, t_desc, bg_hex, cat_payload) in enumerate(tile_defs):
            tile = QPushButton()
            tile.setCursor(Qt.PointingHandCursor)
            tile.setFixedHeight(86)
            tile.setStyleSheet(f"""
                QPushButton {{
                    background-color: {bg_hex}; border-radius: 12px; border: none; text-align: left;
                }}
                QPushButton:hover {{ opacity: 0.92; border: 2px solid #93C5FD; }}
            """)
            t_lay = QVBoxLayout(tile)
            t_lay.setContentsMargins(16, 12, 16, 12)
            t_lay.setSpacing(4)
            lbl1 = QLabel(t_name)
            lbl1.setStyleSheet("color: #FFFFFF; font-size: 14px; font-weight: 800; background: transparent;")
            lbl2 = QLabel(t_desc)
            lbl2.setStyleSheet("color: #E2E8F0; font-size: 11px; background: transparent;")
            t_lay.addWidget(lbl1)
            t_lay.addWidget(lbl2)
            tile.clicked.connect(lambda ch, c=cat_payload: self._open_category_view(c))
            tiles_grid.addWidget(tile, idx // 4, idx % 4)
        layout.addLayout(tiles_grid)

        # Quick topic pills
        pills_header = QLabel("⚡ KHÁM PHÁ NHANH THEO CHỦ ĐỀ")
        pills_header.setStyleSheet(
            "font-size:12px; font-weight:700; color:#334155; letter-spacing:0.8px;"
        )
        layout.addWidget(pills_header)

        pills_scroll = QScrollArea()
        pills_scroll.setWidgetResizable(True)
        pills_scroll.setFixedHeight(50)
        pills_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        pills_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        pills_scroll.setStyleSheet("background:transparent; border:none;")

        pills_widget = QWidget()
        self.pills_layout = QHBoxLayout(pills_widget)
        self.pills_layout.setContentsMargins(0, 0, 0, 0)
        self.pills_layout.setSpacing(10)
        pills_scroll.setWidget(pills_widget)
        layout.addWidget(pills_scroll)

        # 12 Curated Shelves container
        self.curated_shelves_layout = QVBoxLayout()
        self.curated_shelves_layout.setSpacing(20)
        layout.addLayout(self.curated_shelves_layout)

        scroll.setWidget(container)
        return scroll

    def _search_from_explore(self):
        q = self.explore_search_input.text().strip()
        if not q:
            return
        self._on_nav_clicked(2)
        self.search_input.setText(q)
        self._set_search_mode(True)
        self._do_search()

    # ══════════════════════════════════════════════════════════
    # VIEW 2: TÌM KIẾM
    # ══════════════════════════════════════════════════════════
    def _create_search_view(self) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(28, 20, 28, 28)
        layout.setSpacing(14)

        t_lbl = QLabel("🔍 Tìm Kiếm Thông Minh với AI Transformer")
        t_lbl.setStyleSheet("font-size:20px; font-weight:900; color:#1E3A8A;")
        layout.addWidget(t_lbl)

        # Search bar
        bar_row = QHBoxLayout()
        bar_row.setSpacing(10)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Nhập từ khóa, tác giả, hoặc mô tả tự nhiên (VD: 'sách rèn luyện tư duy')..."
        )
        self.search_input.setStyleSheet(
            "padding:10px 14px; font-size:13px; border-radius:8px;"
            " border:1.5px solid #CBD5E1; background:white;"
        )
        self.search_input.returnPressed.connect(self._do_search)
        bar_row.addWidget(self.search_input, stretch=1)

        self.search_btn = QPushButton("🔍 Tìm Kiếm")
        self.search_btn.setStyleSheet(
            "padding:10px 20px; font-size:13px; font-weight:bold;"
            " background:#2563EB; color:white; border-radius:8px; border:none;"
        )
        self.search_btn.clicked.connect(self._do_search)
        bar_row.addWidget(self.search_btn)
        layout.addLayout(bar_row)

        # Mode & Filter
        filter_row = QHBoxLayout()
        filter_row.setSpacing(10)

        self.btn_ai_search = QPushButton("🤖 Tìm Ngữ Nghĩa AI")
        self.btn_ai_search.setCheckable(True)
        self.btn_ai_search.setChecked(True)
        self.btn_ai_search.clicked.connect(lambda: self._set_search_mode(True))

        self.btn_keyword_search = QPushButton("🔍 Tìm Từ Khóa")
        self.btn_keyword_search.setCheckable(True)
        self.btn_keyword_search.clicked.connect(lambda: self._set_search_mode(False))

        filter_row.addWidget(self.btn_ai_search)
        filter_row.addWidget(self.btn_keyword_search)
        filter_row.addSpacing(12)
        filter_row.addWidget(QLabel("Lọc thể loại:"))

        self.search_cat_cb = QComboBox()
        self.search_cat_cb.setStyleSheet(
            "padding:6px 12px; border-radius:6px; border:1px solid #CBD5E1; background:white;"
        )
        self.search_cat_cb.currentTextChanged.connect(lambda: self._do_search())
        filter_row.addWidget(self.search_cat_cb)
        filter_row.addStretch()

        btn_reset = QPushButton("Làm mới")
        btn_reset.setStyleSheet(
            "padding:6px 14px; border-radius:6px; background:#F1F5F9;"
            " color:#475569; border:1px solid #CBD5E1; font-weight:500;"
        )
        btn_reset.clicked.connect(self._reset_search)
        filter_row.addWidget(btn_reset)
        layout.addLayout(filter_row)

        self._update_search_mode_ui()

        # Status label
        self.search_result_lbl = QLabel("Nhập từ khóa hoặc câu mô tả để bắt đầu tìm kiếm.")
        self.search_result_lbl.setStyleSheet("color:#64748B; font-weight:500; font-size:13px;")
        layout.addWidget(self.search_result_lbl)

        # Results grid
        res_scroll = QScrollArea()
        res_scroll.setWidgetResizable(True)
        res_scroll.setStyleSheet("background:transparent; border:none;")

        res_container = QWidget()
        self.search_grid = QGridLayout(res_container)
        self.search_grid.setContentsMargins(0, 8, 0, 8)
        self.search_grid.setSpacing(14)
        self.search_grid.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        res_scroll.setWidget(res_container)
        layout.addWidget(res_scroll)

        return container

    def _set_search_mode(self, is_ai: bool):
        self.is_ai_search_mode = is_ai
        self.btn_ai_search.setChecked(is_ai)
        self.btn_keyword_search.setChecked(not is_ai)
        self._update_search_mode_ui()

    def _update_search_mode_ui(self):
        active = "background:#2563EB; color:white; font-weight:bold; border-radius:6px; padding:6px 14px; border:none;"
        inactive = ("background:#F1F5F9; color:#475569; font-weight:500;"
                    " border-radius:6px; padding:6px 14px; border:1px solid #CBD5E1;")
        if self.is_ai_search_mode:
            self.btn_ai_search.setStyleSheet(active)
            self.btn_keyword_search.setStyleSheet(inactive)
            self.search_input.setPlaceholderText(
                "✨ Nhập câu mô tả tự nhiên (VD: 'sách rèn luyện tư duy logic')..."
            )
        else:
            self.btn_ai_search.setStyleSheet(inactive)
            self.btn_keyword_search.setStyleSheet(active)
            self.search_input.setPlaceholderText(
                "🔍 Nhập tiêu đề hoặc tác giả sách cần tìm..."
            )

    # ══════════════════════════════════════════════════════════
    # VIEW 3: MƯỢN TRẢ — Improved UI
    # ══════════════════════════════════════════════════════════
    def _create_loans_view(self) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(28, 20, 28, 28)
        layout.setSpacing(16)

        # Header
        head_row = QHBoxLayout()
        t_lbl = QLabel("🔄 Quản Lý Phiếu Mượn & Trả Sách")
        t_lbl.setStyleSheet("font-size:20px; font-weight:900; color:#1E3A8A;")
        head_row.addWidget(t_lbl)
        head_row.addStretch()

        btn_refresh = QPushButton("🔄 Tải lại")
        btn_refresh.setStyleSheet(
            "padding:8px 16px; border-radius:7px; background:#F1F5F9;"
            " color:#334155; border:1px solid #CBD5E1; font-weight:600;"
        )
        btn_refresh.clicked.connect(self._load_loans_data)
        head_row.addWidget(btn_refresh)
        layout.addLayout(head_row)

        # Info banner
        info_banner = QFrame()
        info_banner.setStyleSheet(
            "background:#EFF6FF; border:1px solid #BFDBFE;"
            " border-radius:8px; padding:8px;"
        )
        banner_layout = QHBoxLayout(info_banner)
        banner_layout.setContentsMargins(12, 8, 12, 8)
        banner_lbl = QLabel(
            "💡 Mỗi phiếu mượn có thể có trạng thái: "
            "<b>Chờ duyệt</b> → <b>Đang mượn</b> → <b>Đã trả</b>. "
            "Bạn có thể hủy phiếu khi còn ở trạng thái Chờ duyệt."
        )
        banner_lbl.setStyleSheet("color:#1E40AF; font-size:12px;")
        banner_lbl.setWordWrap(True)
        banner_layout.addWidget(banner_lbl)
        layout.addWidget(info_banner)

        # Loans Table — improved styling
        self.loans_table = QTableWidget()
        self.loans_table.setColumnCount(6)
        self.loans_table.setHorizontalHeaderLabels(
            ["Mã Phiếu", "Tên Cuốn Sách", "Ngày Mượn", "Hạn Trả", "Trạng Thái", "Thao Tác"]
        )
        self.loans_table.setStyleSheet("""
            QTableWidget {
                background: white;
                border: 1px solid #E2E8F0;
                border-radius: 10px;
                gridline-color: #F1F5F9;
                font-size: 12px;
            }
            QTableWidget::item { padding: 8px 10px; color: #0F172A; }
            QTableWidget::item:selected { background: #EFF6FF; color: #1E40AF; }
            QHeaderView::section {
                background: #F8FAFC;
                color: #334155;
                font-weight: 700;
                font-size: 11px;
                padding: 10px;
                border: none;
                border-bottom: 2px solid #E2E8F0;
            }
        """)
        self.loans_table.setAlternatingRowColors(True)
        self.loans_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.loans_table.verticalHeader().setVisible(False)
        self.loans_table.setShowGrid(False)

        hh = self.loans_table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(1, QHeaderView.Stretch)
        hh.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(5, QHeaderView.ResizeToContents)

        self.loans_table.setRowHeight(0, 54)
        layout.addWidget(self.loans_table)

        return container

    def _load_loans_data(self):
        user_id = self.net.current_user.get("id") if self.net.current_user else None
        if not user_id:
            return

        resp = self.net.send_request({"action": "GET_USER_LOANS", "user_id": user_id})
        loans = resp.get("loans", []) if resp.get("status") == "OK" else []

        self.loans_table.setRowCount(len(loans))
        self.loans_table.setRowCount(0)

        STATUS_MAP = {
            "BORROWING": ("🟢 Đang Mượn", "#047857", "#D1FAE5"),
            "APPROVED": ("🟢 Đang Mượn", "#047857", "#D1FAE5"),
            "RETURNED": ("✔️ Đã Trả", "#64748B", "#F1F5F9"),
            "CANCELLED": ("❌ Đã Hủy", "#EF4444", "#FEE2E2"),
            "PENDING": ("⏳ Chờ Duyệt", "#B45309", "#FEF3C7"),
            "OVERDUE": ("🔴 Quá Hạn", "#DC2626", "#FEE2E2"),
        }

        for l in loans:
            row = self.loans_table.rowCount()
            self.loans_table.insertRow(row)
            self.loans_table.setRowHeight(row, 54)

            loan_id = str(l.get("loan_id", ""))
            title = l.get("book_title", "")
            borrow_date = str(l.get("borrow_date", ""))[:10]
            due_date = str(l.get("due_date", ""))[:10]
            status = l.get("status", "PENDING")

            self.loans_table.setItem(row, 0, QTableWidgetItem(f"#{loan_id[:8]}"))
            self.loans_table.setItem(row, 1, QTableWidgetItem(f"📖  {title}"))
            self.loans_table.setItem(row, 2, QTableWidgetItem(borrow_date))
            self.loans_table.setItem(row, 3, QTableWidgetItem(due_date))

            # Status badge cell
            st_txt, st_color, st_bg = STATUS_MAP.get(
                status, ("Không xác định", "#64748B", "#F1F5F9")
            )
            st_item = QTableWidgetItem(st_txt)
            st_item.setForeground(QColor(st_color))
            st_item.setTextAlignment(Qt.AlignCenter)
            self.loans_table.setItem(row, 4, st_item)

            # Action cell
            action_box = QWidget()
            a_layout = QHBoxLayout(action_box)
            a_layout.setContentsMargins(6, 4, 6, 4)
            a_layout.setSpacing(6)

            receipt_btn = QPushButton("🧾 Hóa Đơn")
            receipt_btn.setCursor(Qt.PointingHandCursor)
            receipt_btn.setStyleSheet(
                "background:#C25E00; color:white; border-radius:5px;"
                " padding:5px 8px; font-size:11px; font-weight:bold; border:none;"
            )
            receipt_btn.clicked.connect(
                lambda ch, lid=loan_id, t=title, bd=borrow_date, dd=due_date, st=status: BorrowReceiptDialog(
                    loan_id=lid,
                    book={"title": t},
                    user=self.net.current_user or {},
                    borrow_date=bd,
                    due_date=dd,
                    status=st,
                    parent=self,
                ).exec()
            )
            a_layout.addWidget(receipt_btn)

            if status in ("BORROWING", "APPROVED"):
                ret_btn = QPushButton("✅ Trả Sách")
                ret_btn.setStyleSheet(
                    "background:#059669; color:white; border-radius:5px;"
                    " padding:5px 10px; font-size:11px; font-weight:bold; border:none;"
                )
                ret_btn.clicked.connect(lambda ch, lid=loan_id: self._do_return_book(lid))
                a_layout.addWidget(ret_btn)
            elif status == "PENDING":
                cancel_btn = QPushButton("🗑 Hủy Phiếu")
                cancel_btn.setStyleSheet(
                    "background:#EF4444; color:white; border-radius:5px;"
                    " padding:5px 10px; font-size:11px; font-weight:bold; border:none;"
                )
                cancel_btn.clicked.connect(lambda ch, lid=loan_id: self._do_cancel_loan(lid))
                a_layout.addWidget(cancel_btn)
            else:
                a_layout.addWidget(QLabel("—"))

            self.loans_table.setCellWidget(row, 5, action_box)

    def _do_return_book(self, loan_id: str):
        confirm = QMessageBox.question(
            self, "Xác nhận trả sách",
            "Bạn có muốn hoàn trả cuốn sách này về kho thư viện?",
            QMessageBox.Yes | QMessageBox.No
        )
        if confirm != QMessageBox.Yes:
            return
        user_id = self.net.current_user.get("id") if self.net.current_user else None
        resp = self.net.send_request({
            "action": "RETURN_BOOK", "loan_id": loan_id, "user_id": user_id
        })
        if resp.get("status") == "OK":
            QMessageBox.information(self, "Thành công", resp.get("message", "Trả sách thành công!"))
            self._load_loans_data()
        else:
            QMessageBox.warning(self, "Lỗi", resp.get("message", "Lỗi trả sách!"))

    def _do_cancel_loan(self, loan_id: str):
        confirm = QMessageBox.question(
            self, "Xác nhận hủy phiếu",
            "Bạn có chắc chắn muốn hủy phiếu đặt mượn này?",
            QMessageBox.Yes | QMessageBox.No
        )
        if confirm != QMessageBox.Yes:
            return
        user_id = self.net.current_user.get("id") if self.net.current_user else None
        resp = self.net.send_request({
            "action": "CANCEL_RESERVATION", "reservation_id": loan_id, "user_id": user_id
        })
        if resp.get("status") == "OK":
            QMessageBox.information(self, "Thành công", resp.get("message", "Đã hủy phiếu!"))
            self._load_loans_data()
        else:
            QMessageBox.warning(self, "Lỗi", resp.get("message", "Lỗi hủy phiếu!"))

    # ══════════════════════════════════════════════════════════
    # VIEW 4: HOẠT ĐỘNG (Thử Thách & Huy Hiệu + Yêu Thích + Lịch Sử)
    # ══════════════════════════════════════════════════════════
    def _create_activity_view(self) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(28, 20, 28, 28)
        layout.setSpacing(16)

        t_lbl = QLabel("⚡ Hoạt Động, Thử Thách & Bộ Sưu Tập Cá Nhân")
        t_lbl.setStyleSheet("font-size:20px; font-weight:900; color:#1E3A8A;")
        layout.addWidget(t_lbl)

        self.act_tabs = QTabWidget()
        self.act_tabs.setStyleSheet("""
            QTabWidget::pane { background:white; border:1px solid #E2E8F0; border-radius:8px; }
            QTabBar::tab {
                background:#F8FAFC; color:#64748B; padding:10px 20px;
                font-size:12px; font-weight:600;
                border: 1px solid #E2E8F0; border-bottom:none; border-radius:6px 6px 0 0;
                margin-right:4px;
            }
            QTabBar::tab:selected { background:white; color:#2563EB; border-bottom:2px solid white; }
        """)

        # Tab 1: Challenges & Badges (Images 8-9 adapted for LIBRO reading/borrowing)
        chal_scroll = QScrollArea()
        chal_scroll.setWidgetResizable(True)
        chal_scroll.setStyleSheet("background:transparent; border:none;")
        self.chal_container = QWidget()
        self.chal_layout = QVBoxLayout(self.chal_container)
        self.chal_layout.setContentsMargins(18, 18, 18, 18)
        self.chal_layout.setSpacing(16)
        self.chal_layout.setAlignment(Qt.AlignTop)
        chal_scroll.setWidget(self.chal_container)
        self.act_tabs.addTab(chal_scroll, "🏆 Thử Thách & Huy Hiệu")

        # Tab 2: Favorites
        fav_scroll = QScrollArea()
        fav_scroll.setWidgetResizable(True)
        fav_scroll.setStyleSheet("background:transparent; border:none;")
        fav_container = QWidget()
        self.fav_grid = QGridLayout(fav_container)
        self.fav_grid.setContentsMargins(14, 14, 14, 14)
        self.fav_grid.setSpacing(16)
        self.fav_grid.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        fav_scroll.setWidget(fav_container)
        self.act_tabs.addTab(fav_scroll, "❤️ Sách Yêu Thích")

        # Tab 3: Activity timeline
        act_scroll = QScrollArea()
        act_scroll.setWidgetResizable(True)
        act_scroll.setStyleSheet("background:transparent; border:none;")
        self.act_list_widget = QWidget()
        self.act_list_layout = QVBoxLayout(self.act_list_widget)
        self.act_list_layout.setContentsMargins(14, 14, 14, 14)
        self.act_list_layout.setSpacing(8)
        self.act_list_layout.setAlignment(Qt.AlignTop)
        act_scroll.setWidget(self.act_list_widget)
        self.act_tabs.addTab(act_scroll, "📜 Dòng Thời Gian")

        layout.addWidget(self.act_tabs)
        return container

    def _load_activity_data(self):
        user_id = self.net.current_user.get("id") if self.net.current_user else None
        if not user_id:
            return

        # Favorites
        fav_resp = self.net.send_request({"action": "GET_USER_FAVORITES", "user_id": user_id})
        favs = fav_resp.get("favorites", []) if fav_resp.get("status") == "OK" else []

        while self.fav_grid.count():
            item = self.fav_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not favs:
            no_fav = QLabel(
                "Bạn chưa có cuốn sách nào trong danh sách yêu thích.\n"
                "Hãy bấm ❤️ trên chi tiết sách để lưu lại nhé!"
            )
            no_fav.setStyleSheet("color:#94A3B8; font-style:italic; font-size:13px; margin:20px;")
            self.fav_grid.addWidget(no_fav, 0, 0)
        else:
            for idx, b in enumerate(favs):
                card = BookCard(b, self.net, compact=True)
                card.clicked.connect(self._open_book_detail)
                self.fav_grid.addWidget(card, idx // 5, idx % 5)

        # Activity timeline
        act_resp = self.net.send_request({"action": "GET_USER_ACTIVITY", "user_id": user_id})
        interactions = act_resp.get("interactions", []) if act_resp.get("status") == "OK" else []

        # Render Challenges & Badges based on real interaction stats
        self._render_challenges_tab(interactions, favs)

        while self.act_list_layout.count():
            item = self.act_list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not interactions:
            no_act = QLabel("Chưa ghi nhận hoạt động nào.")
            no_act.setStyleSheet("color:#94A3B8; font-style:italic;")
            self.act_list_layout.addWidget(no_act)
        else:
            action_names = {
                "VIEW": ("👁️ Đã xem chi tiết sách", "#DBEAFE", "#1E40AF"),
                "READ_PDF": ("📖 Đã đọc bản số PDF", "#D1FAE5", "#065F46"),
                "RESERVE": ("📥 Đã đặt mượn sách giấy", "#EDE9FE", "#5B21B6"),
                "RATE": ("⭐ Đã đánh giá cuốn sách", "#FEF3C7", "#92400E"),
                "FAVORITE": ("❤️ Đã thêm vào yêu thích", "#FEE2E2", "#991B1B"),
                "RETURN": ("✅ Đã hoàn trả sách", "#D1FAE5", "#065F46"),
            }
            for act in interactions:
                row_card = QFrame()
                row_card.setStyleSheet(
                    "background:#F8FAFC; border:1px solid #E2E8F0;"
                    " border-radius:8px;"
                )
                rc_layout = QHBoxLayout(row_card)
                rc_layout.setContentsMargins(12, 10, 12, 10)

                atype = act.get("action_type", "VIEW")
                label_txt, bg_col, fg_col = action_names.get(atype, (atype, "#F1F5F9", "#64748B"))
                title = act.get("book_title", "Sách")
                created_at = str(act.get("created_at", ""))[:16]

                type_badge = QLabel(label_txt)
                type_badge.setStyleSheet(
                    f"background:{bg_col}; color:{fg_col}; font-size:11px;"
                    " font-weight:bold; border-radius:5px; padding:3px 8px;"
                )
                rc_layout.addWidget(type_badge)

                txt_lbl = QLabel(f"  <b>'{title}'</b>")
                txt_lbl.setStyleSheet("color:#0F172A; font-size:12px;")
                rc_layout.addWidget(txt_lbl)
                rc_layout.addStretch()

                time_lbl = QLabel(created_at)
                time_lbl.setStyleSheet("color:#94A3B8; font-size:11px;")
                rc_layout.addWidget(time_lbl)

                self.act_list_layout.addWidget(row_card)

    def _render_challenges_tab(self, interactions: list, favs: list):
        while self.chal_layout.count():
            item = self.chal_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        total_act = len(interactions)
        pdf_cnt = sum(1 for x in interactions if x.get("action_type") == "READ_PDF")
        res_cnt = sum(1 for x in interactions if x.get("action_type") == "RESERVE")
        rate_cnt = sum(1 for x in interactions if x.get("action_type") == "RATE")
        fav_cnt = len(favs)

        # Monthly Cup Card
        cup_card = QFrame()
        cup_card.setStyleSheet(
            "QFrame { background: #EFF6FF; border: 1px solid #BFDBFE; border-radius: 12px; }"
        )
        cup_lay = QVBoxLayout(cup_card)
        cup_lay.setContentsMargins(18, 16, 18, 16)
        cup_lay.setSpacing(8)
        cup_title = QLabel(f"🏆  CÚP ĐỌC SÁCH LIBRO — Tiến độ: {min(total_act, 15)} / 15 hoạt động")
        cup_title.setStyleSheet("font-size: 14px; font-weight: 800; color: #1E3A8A; border: none;")
        cup_lay.addWidget(cup_title)

        pbar = QProgressBar()
        pbar.setRange(0, 15)
        pbar.setValue(min(total_act, 15))
        pbar.setFixedHeight(12)
        pbar.setTextVisible(False)
        pbar.setStyleSheet(
            "QProgressBar { background: #DBEAFE; border-radius: 6px; border: none; }"
            "QProgressBar::chunk { background: #2563EB; border-radius: 6px; }"
        )
        cup_lay.addWidget(pbar)
        self.chal_layout.addWidget(cup_card)

        # Daily Tasks
        task_lbl = QLabel("📋 Nhiệm Vụ Đọc Sách")
        task_lbl.setStyleSheet("font-size: 14px; font-weight: 800; color: #0F172A;")
        self.chal_layout.addWidget(task_lbl)

        tasks = [
            ("📖 Đọc 1 sách điện tử PDF trên LIBRO", min(pdf_cnt, 1), 1),
            ("📥 Đặt mượn 1 cuốn sách từ thư viện", min(res_cnt, 1), 1),
            ("⭐ Viết đánh giá hoặc chấm sao 1 cuốn sách", min(rate_cnt, 1), 1),
        ]
        for t_txt, cur, target in tasks:
            row = QFrame()
            row.setStyleSheet("QFrame { background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 10px; }")
            rl = QHBoxLayout(row)
            rl.setContentsMargins(14, 10, 14, 10)
            lbl = QLabel(t_txt)
            lbl.setStyleSheet("font-size: 13px; color: #1E293B; font-weight: 600; border: none;")
            rl.addWidget(lbl)
            rl.addStretch()
            done = cur >= target
            st = QLabel("✅ Hoàn thành" if done else f"{cur}/{target}")
            st.setStyleSheet(
                f"background: {'#DCFCE7' if done else '#E2E8F0'};"
                f" color: {'#166534' if done else '#475569'};"
                " font-weight: 700; font-size: 11px; padding: 4px 10px; border-radius: 8px; border: none;"
            )
            rl.addWidget(st)
            self.chal_layout.addWidget(row)

        # Badges
        badge_lbl = QLabel("🎖️ Huy Hiệu Thành Tích")
        badge_lbl.setStyleSheet("font-size: 14px; font-weight: 800; color: #0F172A; margin-top: 4px;")
        self.chal_layout.addWidget(badge_lbl)

        b_row = QHBoxLayout()
        b_row.setSpacing(12)
        badges = [
            ("🔥 Người Giữ Lửa", f"Đạt {min(total_act, 5)}/5 lượt tương tác", total_act >= 5),
            ("📘 Nhà Chinh Phục", f"Đọc {min(pdf_cnt, 2)}/2 tài liệu PDF", pdf_cnt >= 2),
            ("❤️ Thủ Thư Nhỏ", f"Lưu {min(fav_cnt + res_cnt, 3)}/3 sách yêu thích/mượn", (fav_cnt + res_cnt) >= 3),
        ]
        for b_name, b_desc, unlocked in badges:
            b_card = QFrame()
            b_card.setStyleSheet(
                f"QFrame {{ background: {'#FEF3C7' if unlocked else '#F8FAFC'};"
                f" border: 1.5px solid {'#F59E0B' if unlocked else '#E2E8F0'}; border-radius: 12px; }}"
            )
            bl = QVBoxLayout(b_card)
            bl.setContentsMargins(14, 12, 14, 12)
            bl.setSpacing(4)
            bn = QLabel(b_name)
            bn.setStyleSheet("font-weight: 800; font-size: 13px; color: #0F172A; border: none;")
            bd = QLabel(b_desc)
            bd.setStyleSheet("font-size: 11px; color: #475569; border: none;")
            bs = QLabel("🔓 Đã mở khóa" if unlocked else "🔒 Chưa mở khóa")
            bs.setStyleSheet(f"font-size: 11px; font-weight: 700; color: {'#B45309' if unlocked else '#94A3B8'}; border: none;")
            bl.addWidget(bn)
            bl.addWidget(bd)
            bl.addWidget(bs)
            b_row.addWidget(b_card)
        self.chal_layout.addLayout(b_row)

    # ══════════════════════════════════════════════════════════
    # VIEW 5: THƯ VIỆN (Reader Personal Shelf with Quick Filter Circles / Librarian Admin)
    # ══════════════════════════════════════════════════════════
    def _create_library_view(self) -> QWidget:
        container = QWidget()
        self.library_layout = QVBoxLayout(container)
        self.library_layout.setContentsMargins(0, 0, 0, 0)
        return container

    def _load_library_data(self):
        while self.library_layout.count():
            item = self.library_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        role = (self.net.current_user.get("role") or "").upper() if self.net.current_user else ""
        if role in ("LIBRARIAN", "ADMIN"):
            admin_view = AdminWidget()
            admin_view.switch_to_home_requested.connect(lambda: self._on_nav_clicked(0))
            self.library_layout.addWidget(admin_view)
        else:
            shelf_widget = QWidget()
            s_layout = QVBoxLayout(shelf_widget)
            s_layout.setContentsMargins(28, 24, 28, 28)
            s_layout.setSpacing(18)

            t_lbl = QLabel("🏛️ Thư Viện Cá Nhân")
            t_lbl.setStyleSheet("font-size:20px; font-weight:900; color:#1E3A8A;")
            s_layout.addWidget(t_lbl)

            # Circular Quick Filter Icons (Image 10)
            circles_row = QHBoxLayout()
            circles_row.setSpacing(20)
            filters = [
                ("📖", "Đang mượn", "borrowing"),
                ("❤️", "Yêu thích", "favorites"),
                ("📄", "Đã đọc PDF", "read_pdf"),
                ("🔄", "Quản lý phiếu", "goto_loans"),
            ]
            for icon, label, mode in filters:
                col = QVBoxLayout()
                col.setAlignment(Qt.AlignCenter)
                c_btn = QPushButton(icon)
                c_btn.setFixedSize(56, 56)
                c_btn.setCursor(Qt.PointingHandCursor)
                c_btn.setStyleSheet("""
                    QPushButton {
                        background: #FFFFFF; border: 1.5px solid #CBD5E1;
                        border-radius: 28px; font-size: 22px;
                    }
                    QPushButton:hover { background: #EFF6FF; border-color: #2563EB; }
                """)
                c_btn.clicked.connect(lambda ch, m=mode: self._load_personal_library_tab(m))
                c_lbl = QLabel(label)
                c_lbl.setAlignment(Qt.AlignCenter)
                c_lbl.setStyleSheet("font-size: 12px; font-weight: 600; color: #334155;")
                col.addWidget(c_btn, alignment=Qt.AlignCenter)
                col.addWidget(c_lbl)
                circles_row.addLayout(col)
            circles_row.addStretch()
            s_layout.addLayout(circles_row)

            self.lib_status_lbl = QLabel("Chọn mục phía trên để xem nhanh tủ sách của bạn.")
            self.lib_status_lbl.setStyleSheet("color: #475569; font-size: 13px; font-weight: 600;")
            s_layout.addWidget(self.lib_status_lbl)

            lib_scroll = QScrollArea()
            lib_scroll.setWidgetResizable(True)
            lib_scroll.setStyleSheet("background: transparent; border: none;")
            lib_inner = QWidget()
            self.lib_books_grid = QGridLayout(lib_inner)
            self.lib_books_grid.setContentsMargins(0, 4, 0, 4)
            self.lib_books_grid.setSpacing(16)
            self.lib_books_grid.setAlignment(Qt.AlignTop | Qt.AlignLeft)
            lib_scroll.setWidget(lib_inner)
            s_layout.addWidget(lib_scroll, stretch=1)

            self.library_layout.addWidget(shelf_widget)
            self._load_personal_library_tab("borrowing")

    def _load_personal_library_tab(self, mode: str):
        if mode == "goto_loans":
            self._on_nav_clicked(3)
            return

        user_id = self.net.current_user.get("id") if self.net.current_user else None
        if not user_id:
            return

        while self.lib_books_grid.count():
            item = self.lib_books_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        book_map = {str(b.get("id")): b for b in self.all_books}
        matched_books = []

        if mode == "favorites":
            self.lib_status_lbl.setText("❤️ Sách bạn đã yêu thích:")
            resp = self.net.send_request({"action": "GET_USER_FAVORITES", "user_id": user_id})
            matched_books = resp.get("favorites", []) if resp.get("status") == "OK" else []
        elif mode == "borrowing":
            self.lib_status_lbl.setText("📖 Sách đang mượn / chờ duyệt:")
            resp = self.net.send_request({"action": "GET_USER_LOANS", "user_id": user_id})
            loans = resp.get("loans", []) if resp.get("status") == "OK" else []
            seen = set()
            for l in loans:
                if l.get("status") in ("PENDING", "BORROWING", "APPROVED"):
                    bid = str(l.get("book_id", ""))
                    if bid in book_map and bid not in seen:
                        matched_books.append(book_map[bid])
                        seen.add(bid)
        elif mode == "read_pdf":
            self.lib_status_lbl.setText("📄 Sách điện tử PDF bạn đã mở đọc:")
            resp = self.net.send_request({"action": "GET_USER_ACTIVITY", "user_id": user_id})
            acts = resp.get("interactions", []) if resp.get("status") == "OK" else []
            seen = set()
            for a in acts:
                if a.get("action_type") == "READ_PDF":
                    bid = str(a.get("book_id", ""))
                    if bid in book_map and bid not in seen:
                        matched_books.append(book_map[bid])
                        seen.add(bid)

        if not matched_books:
            empty = QLabel("Chưa có cuốn sách nào trong mục này.")
            empty.setStyleSheet("color: #94A3B8; font-style: italic; font-size: 13px;")
            self.lib_books_grid.addWidget(empty, 0, 0)
        else:
            for idx, b in enumerate(matched_books):
                card = BookCard(b, self.net, compact=True)
                card.clicked.connect(self._open_book_detail)
                self.lib_books_grid.addWidget(card, idx // 5, idx % 5)

    # ══════════════════════════════════════════════════════════
    # VIEW 6: CHI TIẾT THỂ LOẠI (Category Detail View - Images 13-15)
    # ══════════════════════════════════════════════════════════
    def _create_category_view(self) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(28, 20, 28, 28)
        layout.setSpacing(16)

        # Top Bar with Back button
        top_row = QHBoxLayout()
        btn_back = QPushButton("←  Quay lại")
        btn_back.setCursor(Qt.PointingHandCursor)
        btn_back.setFixedHeight(36)
        btn_back.setStyleSheet("""
            QPushButton {
                background: #FFFFFF; color: #1E293B; border: 1px solid #CBD5E1;
                border-radius: 8px; padding: 0 14px; font-weight: 700; font-size: 12px;
            }
            QPushButton:hover { background: #F1F5F9; }
        """)
        btn_back.clicked.connect(lambda: self._on_nav_clicked(self._prev_nav_index))
        top_row.addWidget(btn_back)
        top_row.addStretch()
        layout.addLayout(top_row)

        # Category Banner Card
        banner = QFrame()
        banner.setStyleSheet(
            "QFrame { background: #1E3A8A; border-radius: 14px; }"
        )
        b_lay = QHBoxLayout(banner)
        b_lay.setContentsMargins(22, 18, 22, 18)
        b_lay.setSpacing(14)

        self.cat_view_icon = QLabel("📚")
        self.cat_view_icon.setFixedSize(48, 48)
        self.cat_view_icon.setAlignment(Qt.AlignCenter)
        self.cat_view_icon.setStyleSheet("background: rgba(255,255,255,0.16); border-radius: 12px; font-size: 24px;")
        b_lay.addWidget(self.cat_view_icon)

        b_info = QVBoxLayout()
        b_info.setSpacing(2)
        self.cat_view_title = QLabel("Thể loại")
        self.cat_view_title.setStyleSheet("color: #FFFFFF; font-size: 20px; font-weight: 900;")
        self.cat_view_sub = QLabel("Các đầu sách thuộc thể loại đã chọn")
        self.cat_view_sub.setStyleSheet("color: #BFDBFE; font-size: 12px;")
        b_info.addWidget(self.cat_view_title)
        b_info.addWidget(self.cat_view_sub)
        b_lay.addLayout(b_info, stretch=1)
        layout.addWidget(banner)

        # Sort & Count Row
        sort_row = QHBoxLayout()
        self.cat_count_lbl = QLabel("0 đầu sách")
        self.cat_count_lbl.setStyleSheet("color: #475569; font-weight: 700; font-size: 13px;")
        sort_row.addWidget(self.cat_count_lbl)
        sort_row.addStretch()

        sort_row.addWidget(QLabel("Sắp xếp theo:"))
        self.cat_sort_cb = QComboBox()
        self.cat_sort_cb.addItems([
            "Phổ biến nhất",
            "Đánh giá cao nhất",
            "Còn nhiều sách nhất",
            "Tên A - Z",
        ])
        self.cat_sort_cb.setStyleSheet(
            "padding: 6px 12px; border-radius: 7px; border: 1px solid #CBD5E1; background: white;"
        )
        self.cat_sort_cb.currentIndexChanged.connect(self._sort_and_render_category)
        sort_row.addWidget(self.cat_sort_cb)
        layout.addLayout(sort_row)

        # Books Grid
        cat_scroll = QScrollArea()
        cat_scroll.setWidgetResizable(True)
        cat_scroll.setStyleSheet("background: transparent; border: none;")
        cat_inner = QWidget()
        self.cat_books_grid = QGridLayout(cat_inner)
        self.cat_books_grid.setContentsMargins(0, 4, 0, 8)
        self.cat_books_grid.setSpacing(18)
        self.cat_books_grid.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        cat_scroll.setWidget(cat_inner)
        layout.addWidget(cat_scroll, stretch=1)

        return container

    # ══════════════════════════════════════════════════════════
    # DATA LOADING
    # ══════════════════════════════════════════════════════════
    def load_data(self):
        """Loads curated collections + all books from server."""
        if self.net.current_user:
            name = (
                self.net.current_user.get("full_name")
                or self.net.current_user.get("username")
                or "Độc Giả"
            )
            role = (self.net.current_user.get("role") or "READER").upper()
            self.user_name_lbl.setText(name)
            self.user_role_lbl.setText(
                "Thủ Thư Quản Trị" if role in ("LIBRARIAN", "ADMIN") else "Độc Giả Sinh Viên"
            )
            _render_circular_avatar(
                self.sidebar_avatar_lbl,
                self.net.current_user.get("avatar", ""),
                38,
                "👤",
            )
            is_admin = role in ("LIBRARIAN", "ADMIN")
            self.sidebar.setVisible(not is_admin)
            if is_admin:
                self._on_nav_clicked(5)
                return

        user_id = self.net.current_user.get("id") if self.net.current_user else None

        # 1. Curated collections
        resp = self.net.send_request({
            "action": "GET_CURATED_COLLECTIONS",
            "user_id": user_id
        })
        if resp.get("status") == "OK":
            self.collections = resp.get("collections", {})

        # 2. All books
        all_resp = self.net.send_request({"action": "GET_ALL_BOOKS"})
        if all_resp.get("status") == "OK":
            self.all_books = all_resp.get("books", [])
        elif self.collections:
            # Fallback: flatten collections into all_books
            seen_ids = set()
            for books_list in self.collections.values():
                if isinstance(books_list, list):
                    for b in books_list:
                        if isinstance(b, dict) and b.get("id") not in seen_ids:
                            self.all_books.append(b)
                            seen_ids.add(b.get("id"))

        self._populate_all_views()

    def _populate_all_views(self):
        cols = self.collections
        loader = ImageLoader.get_instance()

        # 1. CoverFlow: LIBRO CHỌN CHO BẠN
        featured = cols.get("ai_recommended") or cols.get("trending") or self.all_books
        self.coverflow.set_books(featured[:15])

        # 2. Khám Phá Nhanh Pills on Sách Page
        while self.home_pills_layout.count():
            item = self.home_pills_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        def _cat_icon(name_low: str) -> str:
            for kw, ico in [
                ("ngoại ngữ", "🇬🇧"), ("tiếng anh", "🇬🇧"),
                ("cntt", "💻"), ("công nghệ", "💻"),
                ("văn học", "📜"), ("tản văn", "✍️"),
                ("chính trị", "🏛️"), ("xã hội", "🏛️"),
                ("thiếu nhi", "🧸"),
                ("sức khỏe", "🥗"), ("dinh dưỡng", "🥗"),
                ("tâm lý", "🧠"),
                ("triết học", "🧘"), ("tâm linh", "🧘"),
                ("kỹ năng", "🎯"),
                ("lịch sử", "🌍"), ("địa lý", "🌍"),
                ("tư duy", "💡"),
                ("kinh doanh", "💼"), ("kinh tế", "💰"), ("tài chính", "💰"),
            ]:
                if kw in name_low:
                    return ico
            return "📖"

        def _title_case_cat(text: str) -> str:
            return " ".join(w if w.isupper() else w.capitalize() for w in text.split())

        db_cats = []
        seen_cats = set()
        for b in getattr(self, "all_books", []):
            c_name = (b.get("category") or "").strip()
            if c_name and c_name.lower() not in seen_cats:
                seen_cats.add(c_name.lower())
                db_cats.append({
                    "name": _title_case_cat(c_name),
                    "icon": _cat_icon(c_name.lower()),
                    "query": c_name,
                })

        categories_to_show = db_cats if db_cats else cols.get("categories", [])
        for cat in categories_to_show:
            pill = QPushButton(f"{cat.get('icon', '')}  {cat['name']}")
            pill.setCursor(Qt.PointingHandCursor)
            pill.setStyleSheet("""
                QPushButton {
                    background: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 18px;
                    padding: 7px 16px; font-size: 12px; font-weight: 600; color: #1E293B;
                }
                QPushButton:hover {
                    background: #2563EB; color: #FFFFFF; border-color: #2563EB;
                }
            """)
            pill.clicked.connect(lambda ch, c=cat: self._open_category_view(c))
            self.home_pills_layout.addWidget(pill)
        self.home_pills_layout.addStretch()

        # 3. Top Sách Thịnh Hành Ranked Leaderboard (2 columns x 3 rows)
        while self.trending_grid.count():
            item = self.trending_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        trending_books = [
            b for b in (cols.get("trending") or self.all_books)
            if not loader.is_book_cover_known_broken(b)
        ][:6]
        for idx, b in enumerate(trending_books):
            row_card = RankedBookRow(idx + 1, b)
            row_card.clicked.connect(self._open_book_detail)
            self.trending_grid.addWidget(row_card, idx % 3, idx // 3)

        # 4. Highlight shelves (Dựa trên gu của bạn & Bán chạy nhất)
        while self.books_shelves_layout.count():
            item = self.books_shelves_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        top_shelves = [
            ("💓 Dựa Trên Gu Của Bạn (AI Đề Xuất)", "ai_recommended"),
            ("⭐ Bán Chạy Nhất Mọi Thời Đại", "best_sellers"),
        ]
        for shelf_title, key in top_shelves:
            books_list = cols.get(key, [])
            if books_list:
                s = BookShelfRow(shelf_title, books_list, self.net)
                s.book_clicked.connect(self._open_book_detail)
                self.books_shelves_layout.addWidget(s)

        # 5. All books grid
        self._populate_all_books_grid()

        # Category filter
        cats = set()
        for b in self.all_books:
            if b.get("category"):
                cats.add(b["category"])
        self.all_books_cat_cb.blockSignals(True)
        self.all_books_cat_cb.clear()
        self.all_books_cat_cb.addItem("Tất cả thể loại")
        for c in sorted(cats):
            self.all_books_cat_cb.addItem(c)
        self.all_books_cat_cb.blockSignals(False)

        # Search category filter
        self.search_cat_cb.clear()
        self.search_cat_cb.addItem("Tất cả thể loại")
        def _cat_icon(name_low: str) -> str:
            for kw, ico in [
                ("ngoại ngữ", "🇬🇧"), ("tiếng anh", "🇬🇧"),
                ("cntt", "💻"), ("công nghệ", "💻"),
                ("văn học", "📜"), ("tản văn", "✍️"),
                ("chính trị", "🏛️"), ("xã hội", "🏛️"),
                ("thiếu nhi", "🧸"),
                ("sức khỏe", "🥗"), ("dinh dưỡng", "🥗"),
                ("tâm lý", "🧠"),
                ("triết học", "🧘"), ("tâm linh", "🧘"),
                ("kỹ năng", "🎯"),
                ("lịch sử", "🌍"), ("địa lý", "🌍"),
                ("tư duy", "💡"),
                ("kinh doanh", "💼"), ("kinh tế", "💰"), ("tài chính", "💰"),
            ]:
                if kw in name_low:
                    return ico
            return "📖"

        def _title_case_cat(text: str) -> str:
            return " ".join(w if w.isupper() else w.capitalize() for w in text.split())

        db_cats = []
        seen_cats = set()
        for b in getattr(self, "all_books", []):
            c_name = (b.get("category") or "").strip()
            if c_name and c_name.lower() not in seen_cats:
                seen_cats.add(c_name.lower())
                db_cats.append({
                    "name": _title_case_cat(c_name),
                    "icon": _cat_icon(c_name.lower()),
                    "query": c_name,
                })

        categories_to_show = db_cats if db_cats else cols.get("categories", [])
        for cat in categories_to_show:
            self.search_cat_cb.addItem(cat["name"], cat.get("query"))

    def _open_quick_explore_modal(self):
        cats = self.collections.get("categories", [])
        if not cats:
            return
        dlg = QuickExploreModal(cats, self)
        dlg.category_selected.connect(self._open_category_view)
        dlg.exec()

    def _open_trending_leaderboard(self):
        self._open_category_view({
            "name": "Bảng Xếp Hạng Sách Thịnh Hành",
            "icon": "🏆",
            "collection_key": "trending",
        })

    def _open_category_view(self, cat: dict):
        """Navigates to View 6 (Category Detail View) showing all books matching the selected category."""
        self._current_category_info = cat
        name = cat.get("name", "Thể loại")
        icon = cat.get("icon", "📚")
        self.cat_view_icon.setText(icon)
        self.cat_view_title.setText(f"Thể loại: {name}")

        loader = ImageLoader.get_instance()
        col_key = cat.get("collection_key")
        if col_key and self.collections.get(col_key):
            matched = [
                b for b in self.collections[col_key]
                if not loader.is_book_cover_known_broken(b)
            ]
        elif cat.get("mode") == "pdf":
            matched = [
                b for b in self.all_books
                if (b.get("pdf_url") or b.get("pdf_path")) and not loader.is_book_cover_known_broken(b)
            ]
        else:
            q_terms = []
            if cat.get("query"):
                q_terms.append(cat["query"].lower())
            if cat.get("name"):
                q_terms.append(cat["name"].lower())
            # Also match individual words in short queries
            matched = []
            for b in self.all_books:
                if loader.is_book_cover_known_broken(b):
                    continue
                haystack = " ".join([
                    str(b.get("category") or ""),
                    str(b.get("title") or ""),
                    str(b.get("description") or ""),
                    str(b.get("author") or ""),
                ]).lower()
                if any(t in haystack for t in q_terms):
                    matched.append(b)

        self._current_category_books = matched
        self.cat_view_sub.setText(f"Tìm thấy {len(matched)} đầu sách phù hợp trong thư viện LIBRO")
        self.cat_sort_cb.setCurrentIndex(0)
        self._sort_and_render_category()
        self.stack.setCurrentIndex(6)

    def _sort_and_render_category(self):
        books = list(self._current_category_books)
        sort_idx = self.cat_sort_cb.currentIndex()
        if sort_idx == 1:
            books.sort(key=lambda b: float(b.get("rating") or 0), reverse=True)
        elif sort_idx == 2:
            books.sort(key=lambda b: int(b.get("quantity") or 0), reverse=True)
        elif sort_idx == 3:
            books.sort(key=lambda b: str(b.get("title") or "").lower())

        while self.cat_books_grid.count():
            item = self.cat_books_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        self.cat_count_lbl.setText(f"{len(books)} đầu sách")
        if not books:
            empty = QLabel("Hiện chưa có đầu sách nào thuộc thể loại này.")
            empty.setStyleSheet("color: #94A3B8; font-style: italic; font-size: 13px; padding: 20px;")
            self.cat_books_grid.addWidget(empty, 0, 0)
            return

        COLS = 5
        for idx, b in enumerate(books):
            card = BookCard(b, self.net, compact=True)
            card.clicked.connect(self._open_book_detail)
            card.cover_failed.connect(card.hide)
            self.cat_books_grid.addWidget(card, idx // COLS, idx % COLS)

    def _populate_explore_view(self):
        """Populates the 14 topic pills and 12 curated shelves in View 1."""
        cols = self.collections

        # Pills
        while self.pills_layout.count():
            item = self.pills_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        def _cat_icon(name_low: str) -> str:
            for kw, ico in [
                ("ngoại ngữ", "🇬🇧"), ("tiếng anh", "🇬🇧"),
                ("cntt", "💻"), ("công nghệ", "💻"),
                ("văn học", "📜"), ("tản văn", "✍️"),
                ("chính trị", "🏛️"), ("xã hội", "🏛️"),
                ("thiếu nhi", "🧸"),
                ("sức khỏe", "🥗"), ("dinh dưỡng", "🥗"),
                ("tâm lý", "🧠"),
                ("triết học", "🧘"), ("tâm linh", "🧘"),
                ("kỹ năng", "🎯"),
                ("lịch sử", "🌍"), ("địa lý", "🌍"),
                ("tư duy", "💡"),
                ("kinh doanh", "💼"), ("kinh tế", "💰"), ("tài chính", "💰"),
            ]:
                if kw in name_low:
                    return ico
            return "📖"

        def _title_case_cat(text: str) -> str:
            return " ".join(w if w.isupper() else w.capitalize() for w in text.split())

        db_cats = []
        seen_cats = set()
        for b in getattr(self, "all_books", []):
            c_name = (b.get("category") or "").strip()
            if c_name and c_name.lower() not in seen_cats:
                seen_cats.add(c_name.lower())
                db_cats.append({
                    "name": _title_case_cat(c_name),
                    "icon": _cat_icon(c_name.lower()),
                    "query": c_name,
                })

        categories_to_show = db_cats if db_cats else cols.get("categories", [])
        for cat in categories_to_show:
            pill = QPushButton(f"{cat.get('icon', '')} {cat['name']}")
            pill.setCursor(Qt.PointingHandCursor)
            pill.setStyleSheet("""
                QPushButton {
                    background:white; border:1px solid #CBD5E1; border-radius:16px;
                    padding:6px 14px; font-size:12px; font-weight:500; color:#334155;
                }
                QPushButton:hover {
                    background:#2563EB; color:white; border-color:#2563EB; font-weight:bold;
                }
            """)
            pill.clicked.connect(
                lambda ch, c=cat: self._open_category_view(c)
            )
            self.pills_layout.addWidget(pill)
        self.pills_layout.addStretch()

        # 12 Curated Shelves
        while self.curated_shelves_layout.count():
            item = self.curated_shelves_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        SHELF_CONFIGS = [
            ("🏆 Top các sách thịnh hành (Lượt click & tương tác cao nhất)", "trending"),
            ("🤖 LIBRO chọn riêng cho bạn (AI cá nhân hóa)", "ai_recommended"),
            ("⭐ Bán chạy nhất mọi thời đại", "best_sellers"),
            ("🎬 Đã được dựng thành phim", "movie_adapted"),
            ("💼 Dành cho người kinh doanh", "business"),
            ("🏡 Tủ sách kinh điển về lối sống", "lifestyle"),
            ("🌟 Chuyện người nổi tiếng", "celebrity"),
            ("🌧️ Nhận cơn mưa lời khen (Đánh giá cao nhất)", "acclaimed"),
            ("🧠 Tâm lý học & Phát triển tư duy", "psychology"),
            ("🏛️ Kiệt tác văn học thế giới", "literature"),
            ("🌿 Tủ sách vì sức khỏe & dinh dưỡng", "health"),
            ("✨ Sách mới xuất bản", "new_releases"),
        ]

        shelves_shown = 0
        self.setUpdatesEnabled(False)
        try:
            for shelf_title, key in SHELF_CONFIGS:
                books_list = cols.get(key, [])[:8]
                if books_list:
                    shelf = BookShelfRow(shelf_title, books_list, self.net)
                    shelf.book_clicked.connect(self._open_book_detail)
                    self.curated_shelves_layout.addWidget(shelf)
                    shelves_shown += 1

            # If server doesn't return some keys yet, build from all_books as fallback
            if shelves_shown < 6 and self.all_books:
                self._build_fallback_shelves()
        finally:
            self.setUpdatesEnabled(True)

    def _build_fallback_shelves(self):
        """Build category-based shelves from all_books when server doesn't send them."""
        cats_seen: Dict[str, List[dict]] = {}
        for b in self.all_books:
            cat = b.get("category", "Khác")
            cats_seen.setdefault(cat, []).append(b)

        for cat, books_list in list(cats_seen.items())[:8]:
            shelf = BookShelfRow(f"📚 {cat}", books_list, self.net)
            shelf.book_clicked.connect(self._open_book_detail)
            self.curated_shelves_layout.addWidget(shelf)

    # ──────────────── HELPERS ──────────────────────────
    def _filter_by_topic(self, query: str, topic_name: str):
        self._on_nav_clicked(2)
        self.search_input.setText(query)
        self._set_search_mode(False)
        self._do_search()

    def _do_search(self):
        query = self.search_input.text().strip()
        cat_data = self.search_cat_cb.currentData()

        while self.search_grid.count():
            item = self.search_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not query:
            self.search_result_lbl.setText("Vui lòng nhập từ khóa hoặc câu mô tả để tìm kiếm.")
            return

        COLS = 5
        if self.is_ai_search_mode:
            self.search_result_lbl.setText(f"⏳ Đang tìm kiếm AI cho: '{query}'...")
            resp = self.net.send_request({
                "action": "SEMANTIC_SEARCH", "query": query, "top_k": 20
            })
            if resp.get("status") == "OK":
                books = resp.get("books", [])
                self.search_result_lbl.setText(
                    f"✨ Tìm thấy {len(books)} cuốn sách phù hợp với AI: '{query}'"
                )
                for idx, b in enumerate(books):
                    card = BookCard(b, self.net, is_ai_result=True)
                    card.clicked.connect(self._open_book_detail)
                    self.search_grid.addWidget(card, idx // COLS, idx % COLS)
            else:
                self.search_result_lbl.setText(resp.get("message", "Không tìm thấy kết quả!"))
        else:
            self.search_result_lbl.setText(f"⏳ Đang tìm kiếm từ khóa: '{query}'...")
            resp = self.net.send_request({
                "action": "KEYWORD_SEARCH",
                "keyword": query,
                "category": cat_data if cat_data else None
            })
            if resp.get("status") == "OK":
                books = resp.get("books", [])
                self.search_result_lbl.setText(
                    f"🔍 Tìm thấy {len(books)} cuốn sách khớp từ khóa: '{query}'"
                )
                for idx, b in enumerate(books):
                    card = BookCard(b, self.net, is_ai_result=False)
                    card.clicked.connect(self._open_book_detail)
                    self.search_grid.addWidget(card, idx // COLS, idx % COLS)
            else:
                self.search_result_lbl.setText(resp.get("message", "Lỗi tìm kiếm!"))

    def _reset_search(self):
        self.search_input.clear()
        self.search_result_lbl.setText("Nhập từ khóa hoặc câu mô tả để bắt đầu tìm kiếm.")
        while self.search_grid.count():
            item = self.search_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _open_book_detail(self, book_data: dict):
        dialog = DetailDialog(book_data, self)
        dialog.book_reserved.connect(lambda b_id: self.load_data())
        dialog.book_favorited.connect(lambda b_id, fav: None)
        dialog.exec()

    def _open_pdf_direct(self, book_data: dict):
        user_id = self.net.current_user.get("id") if self.net.current_user else None
        book_id = book_data.get("id")
        if user_id and book_id:
            self.net.send_request_async({
                "action": "LOG_INTERACTION",
                "user_id": user_id,
                "book_id": book_id,
                "action_type": "READ_PDF",
                "score": 3.0
            })
        dialog = PDFReaderDialog(book_id, book_data.get("title", "Sách"), book_data, self)
        dialog.exec()

    # ──────────────── PAGE 7: SỰ KIỆN SẮP TỚI ──────────────────────────
    def _create_events_view(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: #F8FAFC; }")
        container = QWidget()
        container.setStyleSheet("background: #F8FAFC;")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(28, 24, 28, 28)
        layout.setSpacing(18)

        hdr = QLabel("🎉 Sự Kiện Sắp Tới")
        hdr.setStyleSheet("font-size: 24px; font-weight: 800; color: #0F172A;")
        layout.addWidget(hdr)

        sub = QLabel("Khám phá các chương trình đọc sách, lễ hội tri thức và sự kiện nổi bật tại LIBRO.")
        sub.setStyleSheet("font-size: 13px; color: #64748B;")
        layout.addWidget(sub)

        self.events_list_layout = QVBoxLayout()
        self.events_list_layout.setSpacing(16)
        layout.addLayout(self.events_list_layout)
        layout.addStretch()

        scroll.setWidget(container)
        return scroll

    def _populate_events_view(self):
        while self.events_list_layout.count():
            item = self.events_list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for ev in FEATURED_EVENTS:
            card = EditorialFeatureCard(ev)
            card.clicked.connect(self._open_feature_detail)
            self.events_list_layout.addWidget(card)

    # ──────────────── PAGE 8: TÁC GIẢ & BỘ SƯU TẬP ─────────────────────
    def _create_authors_view(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: #F8FAFC; }")
        container = QWidget()
        container.setStyleSheet("background: #F8FAFC;")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(28, 24, 28, 28)
        layout.setSpacing(18)

        hdr = QLabel("👤 Tác Giả & Bộ Sưu Tập")
        hdr.setStyleSheet("font-size: 24px; font-weight: 800; color: #0F172A;")
        layout.addWidget(hdr)

        sub = QLabel("Tuyển tập tác phẩm tiêu biểu và câu chuyện truyền cảm hứng từ các tác giả nổi bật.")
        sub.setStyleSheet("font-size: 13px; color: #64748B;")
        layout.addWidget(sub)

        self.authors_list_layout = QVBoxLayout()
        self.authors_list_layout.setSpacing(16)
        layout.addLayout(self.authors_list_layout)
        layout.addStretch()

        scroll.setWidget(container)
        return scroll

    def _populate_authors_view(self):
        while self.authors_list_layout.count():
            item = self.authors_list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for au in FEATURED_AUTHORS:
            card = EditorialFeatureCard(au)
            card.clicked.connect(self._open_feature_detail)
            self.authors_list_layout.addWidget(card)

    # ──────────────── PAGE 10: CHI TIẾT SỰ KIỆN / TÁC GIẢ ────────────────
    def _create_feature_detail_view(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: #F8FAFC; }")
        container = QWidget()
        container.setStyleSheet("background: #F8FAFC;")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(28, 24, 28, 28)
        layout.setSpacing(18)

        btn_back = QPushButton("← Quay lại")
        btn_back.setCursor(Qt.PointingHandCursor)
        btn_back.setFixedWidth(120)
        btn_back.setStyleSheet("""
            QPushButton {
                background: #E2E8F0; color: #1E293B; font-weight: 700;
                border-radius: 8px; padding: 8px 14px; font-size: 13px; border: none;
            }
            QPushButton:hover { background: #CBD5E1; }
        """)
        btn_back.clicked.connect(lambda: self._on_nav_clicked(getattr(self, "_prev_nav_index", 7)))
        layout.addWidget(btn_back, alignment=Qt.AlignLeft)

        self.feat_banner = QFrame()
        self.feat_banner.setMinimumHeight(170)
        b_lay = QVBoxLayout(self.feat_banner)
        b_lay.setContentsMargins(26, 22, 26, 22)
        b_lay.setSpacing(8)

        self.feat_tag_lbl = QLabel("")
        self.feat_tag_lbl.setStyleSheet("color: #FDE68A; font-size: 12px; font-weight: 800; letter-spacing: 0.8px; border: none;")
        b_lay.addWidget(self.feat_tag_lbl)

        self.feat_title_lbl = QLabel("")
        self.feat_title_lbl.setWordWrap(True)
        self.feat_title_lbl.setStyleSheet("color: #FFFFFF; font-size: 24px; font-weight: 900; border: none;")
        b_lay.addWidget(self.feat_title_lbl)

        self.feat_sub_lbl = QLabel("")
        self.feat_sub_lbl.setWordWrap(True)
        self.feat_sub_lbl.setStyleSheet("color: #E2E8F0; font-size: 14px; border: none;")
        b_lay.addWidget(self.feat_sub_lbl)

        layout.addWidget(self.feat_banner)

        self.feat_desc_lbl = QLabel("")
        self.feat_desc_lbl.setWordWrap(True)
        self.feat_desc_lbl.setStyleSheet(
            "background: #FFFFFF; color: #334155; font-size: 14px; line-height: 1.5;"
            " padding: 18px; border-radius: 12px; border: 1px solid #E2E8F0;"
        )
        layout.addWidget(self.feat_desc_lbl)

        rel_hdr = QLabel("📚 Đầu sách liên quan")
        rel_hdr.setStyleSheet("font-size: 18px; font-weight: 800; color: #0F172A; margin-top: 6px;")
        layout.addWidget(rel_hdr)

        self.feat_books_grid = QGridLayout()
        self.feat_books_grid.setSpacing(14)
        layout.addLayout(self.feat_books_grid)
        layout.addStretch()

        scroll.setWidget(container)
        return scroll

    def _open_feature_detail(self, item: dict):
        c1, c2 = item.get("bg_gradient", ("#1E293B", "#0F172A"))
        self.feat_banner.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {c1}, stop:1 {c2});
                border-radius: 16px; border: none;
            }}
        """)
        self.feat_tag_lbl.setText(item.get("tag", ""))
        self.feat_title_lbl.setText(item.get("title", ""))
        self.feat_sub_lbl.setText(item.get("subtitle", ""))
        self.feat_desc_lbl.setText(item.get("description", ""))

        while self.feat_books_grid.count():
            child = self.feat_books_grid.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        keywords = [k.lower() for k in item.get("keywords", []) if k]
        matched = []
        for b in getattr(self, "all_books", []):
            haystack = " ".join([
                str(b.get("title") or ""),
                str(b.get("author") or ""),
                str(b.get("category") or ""),
                str(b.get("description") or ""),
            ]).lower()
            if any(kw in haystack for kw in keywords):
                matched.append(b)

        if not matched and getattr(self, "all_books", []):
            matched = self.all_books[:5]

        COLS = 5
        for idx, b in enumerate(matched[:15]):
            card = BookCard(b, self.net)
            card.clicked.connect(self._open_book_detail)
            self.feat_books_grid.addWidget(card, idx // COLS, idx % COLS)

        self._on_nav_clicked(10)

    # ──────────────── PAGE 9: CÀI ĐẶT & HÓA ĐƠN ──────────────────────────
    def _create_settings_view(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: #F8FAFC; }")
        container = QWidget()
        container.setStyleSheet("background: #F8FAFC;")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(28, 24, 28, 28)
        layout.setSpacing(18)

        hdr = QLabel("⚙️ Cài Đặt Hệ Thống & Giao Diện")
        hdr.setStyleSheet("font-size: 24px; font-weight: 800; color: #0F172A;")
        layout.addWidget(hdr)

        # Card 1: Hóa đơn & Phiếu mượn
        inv_card = QFrame()
        inv_card.setStyleSheet(
            "QFrame { background: #FFFFFF; border-radius: 14px; border: 1px solid #E2E8F0; }"
        )
        inv_lay = QVBoxLayout(inv_card)
        inv_lay.setContentsMargins(20, 18, 20, 18)
        inv_lay.setSpacing(10)

        inv_title = QLabel("🧾 Cài Đặt Hóa Đơn / Phiếu Mượn")
        inv_title.setStyleSheet("font-size: 16px; font-weight: 800; color: #0F172A; border: none;")
        inv_lay.addWidget(inv_title)

        inv_desc = QLabel(
            "Quản lý hiển thị phiếu mượn sách và xem trước mẫu hóa đơn điện tử LIBRO."
        )
        inv_desc.setWordWrap(True)
        inv_desc.setStyleSheet("font-size: 13px; color: #64748B; border: none;")
        inv_lay.addWidget(inv_desc)

        btn_preview_invoice = QPushButton("🧾 Xem mẫu Hóa Đơn / Phiếu Mượn")
        btn_preview_invoice.setCursor(Qt.PointingHandCursor)
        btn_preview_invoice.setFixedHeight(40)
        btn_preview_invoice.setStyleSheet("""
            QPushButton {
                background: #8B5E3C; color: #FFFFFF; font-weight: 700;
                border-radius: 10px; padding: 0 18px; font-size: 13px; border: none;
            }
            QPushButton:hover { background: #734C30; }
        """)
        btn_preview_invoice.clicked.connect(self._open_sample_invoice)
        inv_lay.addWidget(btn_preview_invoice, alignment=Qt.AlignLeft)
        layout.addWidget(inv_card)

        # Card 2: Giao diện & Tài khoản
        ui_card = QFrame()
        ui_card.setStyleSheet(
            "QFrame { background: #FFFFFF; border-radius: 14px; border: 1px solid #E2E8F0; }"
        )
        ui_lay = QVBoxLayout(ui_card)
        ui_lay.setContentsMargins(20, 18, 20, 18)
        ui_lay.setSpacing(8)

        ui_title = QLabel("🎨 Giao Diện & Trải Nghiệm")
        ui_title.setStyleSheet("font-size: 16px; font-weight: 800; color: #0F172A; border: none;")
        ui_lay.addWidget(ui_title)

        user_info = self.net.current_user or {}
        acc_lbl = QLabel(
            f"Tài khoản đang đăng nhập: <b>{user_info.get('full_name') or user_info.get('username') or 'Khách'}</b> "
            f"(Vai trò: {user_info.get('role', 'USER')})"
        )
        acc_lbl.setStyleSheet("font-size: 13px; color: #334155; border: none;")
        ui_lay.addWidget(acc_lbl)
        layout.addWidget(ui_card)

        layout.addStretch()
        scroll.setWidget(container)
        return scroll

    def _open_sample_invoice(self):
        user = self.net.current_user or {"id": "DG001", "full_name": "Độc giả LIBRO"}
        sample_book = (
            self.all_books[0]
            if getattr(self, "all_books", [])
            else {"title": "Thư Cho Em — Hoàng Nam Tiến"}
        )
        dlg = BorrowReceiptDialog(
            loan_id="LIBRO-2026-0001",
            book=sample_book,
            user=user,
            borrow_date="12/12/2026",
            due_date="19/12/2026",
            days=7,
            status="PENDING",
            parent=self,
        )
        dlg.exec()

    # ──────────────── PAGE 11: SÁCH CÓ GIÁ TRỊ / SÁCH HIẾM ───────────────
    def _create_rare_books_view(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: #F8FAFC; }")
        container = QWidget()
        container.setStyleSheet("background: #F8FAFC;")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(28, 24, 28, 28)
        layout.setSpacing(16)

        hdr = QLabel("💎 Sách Có Giá Trị & Sách Hiếm")
        hdr.setStyleSheet("font-size: 24px; font-weight: 800; color: #9A3412;")
        layout.addWidget(hdr)

        sub = QLabel(
            "Tuyển tập các đầu sách hiếm, phiên bản đặc biệt có giá trị cao. "
            "Nhấn vào từng cuốn để xem chi tiết, mở khóa sách và thanh toán."
        )
        sub.setWordWrap(True)
        sub.setStyleSheet("font-size: 13px; color: #64748B;")
        layout.addWidget(sub)

        self.rare_books_grid = QGridLayout()
        self.rare_books_grid.setSpacing(14)
        layout.addLayout(self.rare_books_grid)
        layout.addStretch()

        scroll.setWidget(container)
        return scroll

    def _populate_rare_books_view(self):
        while self.rare_books_grid.count():
            item = self.rare_books_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        rare_list = [b for b in getattr(self, "all_books", []) if _is_rare_book(b)]
        if not rare_list:
            empty = QLabel("Hiện chưa có đầu sách hiếm nào trong cơ sở dữ liệu.")
            empty.setStyleSheet("font-size: 14px; color: #64748B; padding: 20px;")
            self.rare_books_grid.addWidget(empty, 0, 0)
            return

        COLS = 5
        for idx, b in enumerate(rare_list):
            card = BookCard(b, self.net)
            card.clicked.connect(self._open_book_detail)
            self.rare_books_grid.addWidget(card, idx // COLS, idx % COLS)
