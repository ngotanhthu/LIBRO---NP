"""
Login and Registration Window for LIBRO Desktop Client.
Modern, clean interface without technical server configuration clutters.
Supports unified authentication for Readers and Librarians.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QMessageBox, QFrame, QStackedWidget, QWidget, QProgressBar
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QIcon
from client.network_client import NetworkClient


class PremiumPasswordWidget(QWidget):
    """Premium Password UI with toggle eye button, strength bar, and live criteria badges."""
    returnPressed = Signal()

    def __init__(self, default_text: str = "", placeholder: str = "Nhập mật khẩu...", parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        self.box = QFrame()
        self.box.setStyleSheet(
            "QFrame { background: #FFFFFF; border: 2px solid #22C55E; border-radius: 10px; }"
        )
        box_lay = QHBoxLayout(self.box)
        box_lay.setContentsMargins(12, 4, 8, 4)
        box_lay.setSpacing(6)

        self.line_edit = QLineEdit(default_text)
        self.line_edit.setEchoMode(QLineEdit.Password)
        self.line_edit.setPlaceholderText(placeholder)
        self.line_edit.setMinimumHeight(30)
        self.line_edit.setStyleSheet(
            "QLineEdit { border: none; background: transparent; font-size: 13px; color: #0F172A; padding: 2px 0; }"
        )
        self.line_edit.returnPressed.connect(self.returnPressed.emit)
        self.line_edit.textChanged.connect(self._update_strength)
        box_lay.addWidget(self.line_edit, stretch=1)

        self.eye_btn = QPushButton("👁")
        self.eye_btn.setCursor(Qt.PointingHandCursor)
        self.eye_btn.setFixedSize(28, 28)
        self.eye_btn.setCheckable(True)
        self.eye_btn.setStyleSheet(
            "QPushButton { border: none; background: transparent; font-size: 14px; color: #64748B; }"
            "QPushButton:hover { color: #0F172A; }"
        )
        self.eye_btn.toggled.connect(self._toggle_eye)
        box_lay.addWidget(self.eye_btn)
        lay.addWidget(self.box)

        st_row = QHBoxLayout()
        st_row.setContentsMargins(2, 0, 2, 0)
        lbl_left = QLabel("Password Strength")
        lbl_left.setStyleSheet("font-size: 11px; color: #64748B; font-weight: 600;")
        self.strength_lbl = QLabel("Weak")
        self.strength_lbl.setStyleSheet("font-size: 11px; color: #EF4444; font-weight: 700;")
        st_row.addWidget(lbl_left)
        st_row.addStretch()
        st_row.addWidget(self.strength_lbl)
        lay.addLayout(st_row)

        self.bar = QProgressBar()
        self.bar.setRange(0, 5)
        self.bar.setValue(0)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(5)
        lay.addWidget(self.bar)

        crit_row = QHBoxLayout()
        crit_row.setSpacing(6)
        self.badges = {}
        for key, text in [
            ("len", "8 Chars"),
            ("upper", "A-Z"),
            ("lower", "a-z"),
            ("digit", "123"),
            ("sym", "@#$"),
        ]:
            b = QLabel(f"○ {text}")
            b.setStyleSheet("font-size: 10px; color: #94A3B8; font-weight: 600;")
            self.badges[key] = (b, text)
            crit_row.addWidget(b)
        crit_row.addStretch()
        lay.addLayout(crit_row)

        self._update_strength(default_text)

    def _toggle_eye(self, checked: bool):
        self.line_edit.setEchoMode(QLineEdit.Normal if checked else QLineEdit.Password)
        self.eye_btn.setText("🙈" if checked else "👁")

    def _update_strength(self, text: str):
        checks = {
            "len": len(text) >= 8,
            "upper": any(c.isupper() for c in text),
            "lower": any(c.islower() for c in text),
            "digit": any(c.isdigit() for c in text),
            "sym": any(not c.isalnum() for c in text),
        }
        score = sum(checks.values())
        for key, ok in checks.items():
            lbl, raw = self.badges[key]
            if ok:
                lbl.setText(f"✔ {raw}")
                lbl.setStyleSheet("font-size: 10px; color: #16A34A; font-weight: 700;")
            else:
                lbl.setText(f"○ {raw}")
                lbl.setStyleSheet("font-size: 10px; color: #94A3B8; font-weight: 600;")

        self.bar.setValue(score)
        if score <= 2:
            color, label = "#EF4444", "Weak"
        elif score <= 4:
            color, label = "#F59E0B", "Medium"
        else:
            color, label = "#22C55E", "Strong"

        self.strength_lbl.setText(label)
        self.strength_lbl.setStyleSheet(f"font-size: 11px; color: {color}; font-weight: 700;")
        self.box.setStyleSheet(
            f"QFrame {{ background: #FFFFFF; border: 2px solid {color}; border-radius: 10px; }}"
        )
        self.bar.setStyleSheet(
            "QProgressBar { background: #E2E8F0; border-radius: 2px; border: none; }"
            f"QProgressBar::chunk {{ background: {color}; border-radius: 2px; }}"
        )

    def text(self) -> str:
        return self.line_edit.text()

    def setText(self, val: str):
        self.line_edit.setText(val)

class LoginWindow(QDialog):
    login_successful = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("LIBRO - Hệ Thống Quản Trị & Đọc Sách Thông Minh")
        self.setFixedSize(460, 560)
        self.net = NetworkClient.get_instance()
        
        self.server_host = "127.0.0.1"
        self.server_port = 9000
        
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(28, 28, 28, 28)
        main_layout.setSpacing(16)

        # Card container
        card = QFrame()
        card.setProperty("class", "Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(28, 28, 28, 28)
        card_layout.setSpacing(18)

        # 1. Branding Header
        title_box = QVBoxLayout()
        title_box.setSpacing(4)
        
        icon_lbl = QLabel("📚")
        icon_lbl.setAlignment(Qt.AlignCenter)
        icon_lbl.setStyleSheet("font-size: 42px; background: transparent;")
        
        title_lbl = QLabel("LIBRO")
        title_lbl.setAlignment(Qt.AlignCenter)
        title_lbl.setStyleSheet("font-size: 26px; font-weight: 900; color: #1E3A8A; letter-spacing: 2px; background: transparent;")
        
        subtitle_lbl = QLabel("Khám Phá Tri Thức & Đọc Sách Thông Minh")
        subtitle_lbl.setAlignment(Qt.AlignCenter)
        subtitle_lbl.setStyleSheet("font-size: 12px; color: #64748B; background: transparent;")
        
        title_box.addWidget(icon_lbl)
        title_box.addWidget(title_lbl)
        title_box.addWidget(subtitle_lbl)
        card_layout.addLayout(title_box)

        # 2. Segmented Mode Switcher (Đăng Nhập vs Đăng Ký)
        switch_bar = QHBoxLayout()
        switch_bar.setSpacing(8)

        self.tab_login_btn = QPushButton("Đăng Nhập")
        self.tab_login_btn.setCursor(Qt.PointingHandCursor)
        self.tab_login_btn.clicked.connect(lambda: self._switch_view(0))
        
        self.tab_reg_btn = QPushButton("Đăng Ký Tài Khoản")
        self.tab_reg_btn.setCursor(Qt.PointingHandCursor)
        self.tab_reg_btn.clicked.connect(lambda: self._switch_view(1))

        switch_bar.addWidget(self.tab_login_btn)
        switch_bar.addWidget(self.tab_reg_btn)
        card_layout.addLayout(switch_bar)

        # 3. Stacked Forms
        self.stack = QStackedWidget()

        # --- VIEW 1: ĐĂNG NHẬP ---
        login_view = QWidget()
        login_layout = QVBoxLayout(login_view)
        login_layout.setContentsMargins(0, 8, 0, 0)
        login_layout.setSpacing(12)

        login_layout.addWidget(QLabel("Tên đăng nhập hoặc Email:"))
        self.user_input = QLineEdit("KH_001")
        self.user_input.setPlaceholderText("Nhập username hoặc email...")
        self.user_input.setStyleSheet("padding: 9px 12px; font-size: 13px; border-radius: 6px; border: 1px solid #CBD5E1;")
        login_layout.addWidget(self.user_input)

        login_layout.addWidget(QLabel("Mật khẩu:"))
        self.pass_input = PremiumPasswordWidget("123456", "Nhập mật khẩu...")
        self.pass_input.returnPressed.connect(self._do_login)
        login_layout.addWidget(self.pass_input)

        login_layout.addSpacing(6)
        self.login_btn = QPushButton("Đăng Nhập")
        self.login_btn.setProperty("class", "PrimaryBtn")
        self.login_btn.setStyleSheet("padding: 10px; font-size: 14px; font-weight: bold;")
        self.login_btn.clicked.connect(self._do_login)
        login_layout.addWidget(self.login_btn)

        login_layout.addStretch()
        self.stack.addWidget(login_view)

        # --- VIEW 2: ĐĂNG KÝ ---
        reg_view = QWidget()
        reg_layout = QVBoxLayout(reg_view)
        reg_layout.setContentsMargins(0, 8, 0, 0)
        reg_layout.setSpacing(10)

        reg_layout.addWidget(QLabel("Họ và tên:"))
        self.reg_fullname = QLineEdit()
        self.reg_fullname.setPlaceholderText("Ví dụ: Nguyễn Văn An")
        self.reg_fullname.setStyleSheet("padding: 8px 12px; font-size: 12px; border-radius: 6px; border: 1px solid #CBD5E1;")
        reg_layout.addWidget(self.reg_fullname)

        reg_layout.addWidget(QLabel("Tên đăng nhập:"))
        self.reg_user = QLineEdit()
        self.reg_user.setPlaceholderText("Tên tài khoản không dấu...")
        self.reg_user.setStyleSheet("padding: 8px 12px; font-size: 12px; border-radius: 6px; border: 1px solid #CBD5E1;")
        reg_layout.addWidget(self.reg_user)

        reg_layout.addWidget(QLabel("Mật khẩu:"))
        self.reg_pass = PremiumPasswordWidget("", "Tối thiểu 6 ký tự...")
        reg_layout.addWidget(self.reg_pass)

        reg_layout.addSpacing(4)
        self.register_btn = QPushButton("Tạo Tài Khoản Ngay")
        self.register_btn.setProperty("class", "SuccessBtn")
        self.register_btn.setStyleSheet("padding: 10px; font-size: 13px; font-weight: bold;")
        self.register_btn.clicked.connect(self._do_register)
        reg_layout.addWidget(self.register_btn)

        reg_layout.addStretch()
        self.stack.addWidget(reg_view)

        card_layout.addWidget(self.stack)
        main_layout.addWidget(card)

        # Set default active view
        self._switch_view(0)

    def _switch_view(self, index: int):
        self.stack.setCurrentIndex(index)
        active_style = "background-color: #1E3A8A; color: white; font-weight: bold; border-radius: 6px; padding: 7px 14px;"
        inactive_style = "background-color: #F1F5F9; color: #475569; font-weight: 500; border-radius: 6px; padding: 7px 14px; border: 1px solid #E2E8F0;"
        
        if index == 0:
            self.tab_login_btn.setStyleSheet(active_style)
            self.tab_reg_btn.setStyleSheet(inactive_style)
        else:
            self.tab_login_btn.setStyleSheet(inactive_style)
            self.tab_reg_btn.setStyleSheet(active_style)

    def _ensure_connection(self) -> bool:
        if self.net.is_connected:
            return True
        ok, msg = self.net.connect_to_server(self.server_host, self.server_port)
        if not ok:
            QMessageBox.critical(
                self,
                "Không thể kết nối máy chủ",
                "Chưa kết nối được tới hệ thống LIBRO!\nVui lòng đảm bảo Server đã được khởi chạy."
            )
            return False
        return True

    def _do_login(self):
        username = self.user_input.text().strip()
        password = self.pass_input.text().strip()
        if not username or not password:
            QMessageBox.warning(self, "Thiếu thông tin", "Vui lòng nhập tên đăng nhập và mật khẩu!")
            return

        if not self._ensure_connection():
            return

        self.login_btn.setEnabled(False)
        self.login_btn.setText("Đang đăng nhập...")

        resp = self.net.send_request({
            "action": "LOGIN",
            "username": username,
            "password": password
        })

        self.login_btn.setEnabled(True)
        self.login_btn.setText("Đăng Nhập")

        if resp.get("status") == "OK":
            user_data = resp.get("user", {})
            self.net.current_user = user_data
            self.login_successful.emit(user_data)
            self.accept()
        else:
            QMessageBox.warning(self, "Đăng nhập thất bại", resp.get("message", "Sai tên đăng nhập hoặc mật khẩu!"))

    def _do_register(self):
        fullname = self.reg_fullname.text().strip()
        username = self.reg_user.text().strip()
        password = self.reg_pass.text().strip()

        if not username or not password:
            QMessageBox.warning(self, "Thiếu thông tin", "Vui lòng điền đầy đủ tên đăng nhập và mật khẩu!")
            return

        if not self._ensure_connection():
            return

        resp = self.net.send_request({
            "action": "REGISTER",
            "full_name": fullname,
            "username": username,
            "password": password,
            "role": "READER"
        })

        if resp.get("status") == "OK":
            QMessageBox.information(self, "Thành công", "Đăng ký tài khoản thành công! Bạn có thể đăng nhập ngay.")
            self._switch_view(0)
            self.user_input.setText(username)
            self.pass_input.setText(password)
        else:
            QMessageBox.warning(self, "Lỗi đăng ký", resp.get("message", "Đăng ký thất bại!"))
