"""
Main Desktop Client Application for Smart Library (Đồ Án Cơ Sở 4).
Initializes PySide6 Application, applies modern stylesheet,
displays LoginWindow, and manages seamless switching between Reader and Admin views.
"""

import sys
import os

# Ensure workspace root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QStackedWidget, QMessageBox
)
from PySide6.QtGui import QFont
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon

from client.network_client import NetworkClient
from client.ui.styles import MAIN_STYLE
from client.ui.login_window import LoginWindow
from client.ui.home_widget import HomeWidget
from client.ui.admin_widget import AdminWidget

class MainWindow(QMainWindow):
    def __init__(self, user_data: dict, parent=None):
        super().__init__(parent)
        self.user = user_data
        self.setWindowTitle("LIBRO - Hệ Thống Quản Trị & Đọc Sách Thông Minh")
        self.resize(1260, 840)
        self.setMinimumSize(1040, 720)

        self._init_ui()

    def _init_ui(self):
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        # Main LIBRO Unified Interface
        self.home_widget = HomeWidget()
        self.home_widget.logout_requested.connect(self._do_logout)
        self.home_widget.switch_to_admin_requested.connect(self._go_to_admin)
        self.stack.addWidget(self.home_widget)

        # Dedicated Admin view (if needed)
        self.admin_widget = AdminWidget()
        self.admin_widget.switch_to_home_requested.connect(self._go_to_home)
        self.stack.addWidget(self.admin_widget)

        self.stack.setCurrentIndex(0)

    def _go_to_admin(self):
        self.admin_widget.refresh_all()
        self.stack.setCurrentIndex(1)

    def _go_to_home(self):
        self.home_widget.load_data()
        self.stack.setCurrentIndex(0)

    def _do_logout(self):
        confirm = QMessageBox.question(
            self, "Đăng xuất", "Bạn có chắc chắn muốn đăng xuất khỏi hệ thống?",
            QMessageBox.Yes | QMessageBox.No
        )
        if confirm == QMessageBox.Yes:
            NetworkClient.get_instance().disconnect()
            NetworkClient.get_instance().current_user = None
            self.close()
            # Show login window again
            app = QApplication.instance()
            login = LoginWindow()
            login.login_successful.connect(lambda user: _launch_main_window(user))
            login.exec()


def _launch_main_window(user_data: dict):
    window = MainWindow(user_data)
    window.show()
    # Keep reference so window is not garbage collected
    QApplication.instance().main_window = window


def main():
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(MAIN_STYLE)

    # Show Login Window first
    login = LoginWindow()
    login.login_successful.connect(_launch_main_window)

    if login.exec() == LoginWindow.Accepted:
        sys.exit(app.exec())
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()
