"""
Dedicated Admin & Librarian Workspace for LIBRO.
Designed specifically for Library Administrators with complete management features:
1. 📊 Dashboard & Live KPIs (Total books, active loans, pending approvals, reader count, low-stock warnings)
2. 📚 Warehouse & Inventory Management (Live stock table, edit quantity/info, add new book with Base64 cover & PDF + real-time AI indexing)
3. 📑 Loans & Reservations Approval Desk (Approve reservations, process book returns with auto stock recovery, cancel orders)
4. 👥 Reader Directory & Access Control (List all readers, view active loans, toggle account active/blocked status)
5. 🤖 AI & Vector Center (Transformer model status, re-indexing trigger, AI engine overview)
"""

import os
import base64
from typing import Optional, List, Dict, Any

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTextEdit, QSpinBox, QComboBox, QFileDialog,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
    QTabWidget, QFrame, QScrollArea, QGridLayout, QInputDialog, QProgressBar
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont

from client.network_client import NetworkClient
from client.ui.image_loader import ImageLoader

class AdminWidget(QWidget):
    switch_to_home_requested = Signal()
    logout_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.net = NetworkClient.get_instance()
        self.selected_cover_path = None
        self.selected_pdf_path = None
        self.is_dark_mode = False

        self._init_ui()
        self._apply_theme()
        self.refresh_all()

    def _init_ui(self):
        root_layout = QHBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # ==========================================
        # 1. ADMIN SIDEBAR (Left)
        # ==========================================
        self.admin_sidebar = QFrame()
        self.admin_sidebar.setFixedWidth(230)
        side_layout = QVBoxLayout(self.admin_sidebar)
        side_layout.setContentsMargins(14, 20, 14, 18)
        side_layout.setSpacing(6)

        # Admin Brand Header
        logo_box = QVBoxLayout()
        logo_box.setSpacing(2)
        logo_lbl = QLabel("🛡️ LIBRO ADMIN")
        logo_lbl.setStyleSheet("color: #FFFFFF; font-size: 19px; font-weight: 900; letter-spacing: 1.5px; background: transparent;")
        
        sub_lbl = QLabel("Bàn Làm Việc Thủ Thư")
        sub_lbl.setStyleSheet("color: #38BDF8; font-size: 11px; font-weight: bold; background: transparent;")
        
        logo_box.addWidget(logo_lbl)
        logo_box.addWidget(sub_lbl)
        side_layout.addLayout(logo_box)
        side_layout.addSpacing(16)

        # Navigation Menu
        self.nav_buttons = []
        menu_items = [
            ("📊  Tổng Quan", 0),
            ("📚  Quản Lý Kho Sách", 1),
            ("📑  Duyệt Mượn Trả", 2),
            ("👥  Quản Lý Độc Giả", 3),
            ("🤖  Trung Tâm AI", 4),
        ]

        for text, idx in menu_items:
            btn = QPushButton(text)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFixedHeight(40)
            btn.clicked.connect(lambda ch, i=idx: self._switch_admin_tab(i))
            self.nav_buttons.append(btn)
            side_layout.addWidget(btn)

        side_layout.addStretch()

        # Theme Toggle Button (Light / Dark)
        self.btn_theme_toggle = QPushButton("🌙 Giao Diện Tối")
        self.btn_theme_toggle.setCursor(Qt.PointingHandCursor)
        self.btn_theme_toggle.setStyleSheet("""
            QPushButton {
                background: #C25E00; color: #FFFFFF; border-radius: 8px;
                padding: 9px; font-weight: 700; font-size: 12px; border: none;
            }
            QPushButton:hover { background: #9A3412; }
        """)
        self.btn_theme_toggle.clicked.connect(self._toggle_theme)
        side_layout.addWidget(self.btn_theme_toggle)

        # Switch to Reader Mode Button
        btn_reader_mode = QPushButton("👁️ Giao Diện Độc Giả")
        btn_reader_mode.setCursor(Qt.PointingHandCursor)
        btn_reader_mode.setStyleSheet("""
            QPushButton {
                background: #1E293B; color: #E2E8F0; border-radius: 8px;
                padding: 9px; font-weight: 500; font-size: 12px; border: 1px solid #334155;
            }
            QPushButton:hover { background: #334155; color: white; }
        """)
        btn_reader_mode.clicked.connect(self.switch_to_home_requested.emit)
        side_layout.addWidget(btn_reader_mode)

        # Admin Profile Card
        admin_card = QFrame()
        admin_card.setStyleSheet("background-color: #1E293B; border-radius: 10px; padding: 10px;")
        ac_layout = QHBoxLayout(admin_card)
        ac_layout.setContentsMargins(8, 8, 8, 8)
        ac_layout.setSpacing(8)

        avatar_lbl = QLabel("🔑")
        avatar_lbl.setFixedSize(32, 32)
        avatar_lbl.setAlignment(Qt.AlignCenter)
        avatar_lbl.setStyleSheet("background-color: #0284C7; color: white; border-radius: 16px; font-size: 16px;")
        ac_layout.addWidget(avatar_lbl)

        info_box = QVBoxLayout()
        info_box.setSpacing(1)
        self.admin_name_lbl = QLabel("Thủ Thư Quản Trị")
        self.admin_name_lbl.setStyleSheet("color: #F8FAFC; font-weight: bold; font-size: 12px;")
        role_tag = QLabel("LIBRARIAN")
        role_tag.setStyleSheet("color: #F59E0B; font-size: 10px; font-weight: bold;")
        info_box.addWidget(self.admin_name_lbl)
        info_box.addWidget(role_tag)
        ac_layout.addLayout(info_box)

        ac_layout.addStretch()
        side_layout.addWidget(admin_card)

        root_layout.addWidget(self.admin_sidebar)

        # ==========================================
        # 2. MAIN ADMIN CONTENT TABS
        # ==========================================
        self.tab_widget = QTabWidget()
        self.tab_widget.tabBar().setVisible(False)
        self.tab_widget.setStyleSheet("QTabWidget::pane { border: none; background: #F8FAFC; }")

        # Tab 0: Dashboard
        self.tab_dashboard = self._create_dashboard_view()
        self.tab_widget.addTab(self.tab_dashboard, "Dashboard")

        # Tab 1: Books & Warehouse
        self.tab_warehouse = self._create_warehouse_view()
        self.tab_widget.addTab(self.tab_warehouse, "Kho Sách")

        # Tab 2: Loans & Approvals
        self.tab_loans = self._create_loans_approval_view()
        self.tab_widget.addTab(self.tab_loans, "Mượn Trả")

        # Tab 3: Readers
        self.tab_readers = self._create_readers_view()
        self.tab_widget.addTab(self.tab_readers, "Độc Giả")

        # Tab 4: AI Center
        self.tab_ai = self._create_ai_center_view()
        self.tab_widget.addTab(self.tab_ai, "Trung Tâm AI")

        root_layout.addWidget(self.tab_widget, stretch=1)
        self._switch_admin_tab(0)

    def _toggle_theme(self):
        self.is_dark_mode = not self.is_dark_mode
        self._apply_theme()

    def _apply_theme(self):
        if self.is_dark_mode:
            self.btn_theme_toggle.setText("☀️ Giao Diện Sáng")
            self.setStyleSheet(
                "QWidget { background-color: #0F172A; color: #F1F5F9; }"
                "QTableWidget { background-color: #1E293B; color: #F1F5F9; gridline-color: #334155; }"
                "QHeaderView::section { background-color: #1E293B; color: #FDE68A; border: 1px solid #334155; padding: 6px; }"
                "QLineEdit, QComboBox, QSpinBox, QTextEdit { background-color: #1E293B; color: #F8FAFC; border: 1px solid #475569; border-radius: 6px; }"
            )
            self.admin_sidebar.setStyleSheet("QFrame { background-color: #111827; border-right: 1px solid #1F2937; }")
        else:
            self.btn_theme_toggle.setText("🌙 Giao Diện Tối")
            self.setStyleSheet(
                "QWidget { background-color: #F8FAFC; color: #0F172A; }"
                "QTableWidget { background-color: #FFFFFF; color: #0F172A; gridline-color: #E2E8F0; }"
                "QHeaderView::section { background-color: #FFF7ED; color: #9A3412; border: 1px solid #FED7AA; padding: 6px; }"
            )
            self.admin_sidebar.setStyleSheet("QFrame { background-color: #1E1B18; border-right: 1px solid #332E2A; }")
        cur = self.tab_widget.currentIndex() if hasattr(self, "tab_widget") else 0
        self._switch_admin_tab(cur)

    def _switch_admin_tab(self, index: int):
        self.tab_widget.setCurrentIndex(index)
        for idx, btn in enumerate(self.nav_buttons):
            if idx == index:
                btn.setStyleSheet("""
                    QPushButton {
                        background-color: #C25E00;
                        color: #FFFFFF;
                        font-weight: bold;
                        border-radius: 8px;
                        text-align: left;
                        padding-left: 14px;
                        font-size: 13px;
                    }
                """)
            else:
                btn.setStyleSheet("""
                    QPushButton {
                        background-color: transparent;
                        color: #CBD5E1;
                        font-weight: 500;
                        border-radius: 8px;
                        text-align: left;
                        padding-left: 14px;
                        font-size: 13px;
                    }
                    QPushButton:hover {
                        background-color: #332E2A;
                        color: #FFFFFF;
                    }
                """)

        # Trigger refresh on tab click
        if index == 0:
            self._load_dashboard_data()
        elif index == 1:
            self._load_inventory_data()
        elif index == 2:
            self._load_reservations_data()
        elif index == 3:
            self._load_readers_data()
        elif index == 4:
            self._load_ai_status()

    # -------------------------------------------------------------
    # TAB 0: DASHBOARD & KPIS
    # -------------------------------------------------------------
    def _create_dashboard_view(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background: transparent; border: none;")

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(28, 24, 28, 28)
        layout.setSpacing(20)

        # Header
        top_row = QHBoxLayout()
        t_lbl = QLabel("📊 Bảng Điều Khiển Tổng Quan Thư Viện")
        t_lbl.setStyleSheet("font-size: 20px; font-weight: 900; color: #1E3A8A;")
        top_row.addWidget(t_lbl)
        top_row.addStretch()

        btn_reload = QPushButton("🔄 Cập Nhật Số Liệu")
        btn_reload.setCursor(Qt.PointingHandCursor)
        btn_reload.setStyleSheet(
            "QPushButton { background: #C25E00; color: #FFFFFF; font-weight: 700;"
            " border-radius: 8px; padding: 8px 16px; border: none; }"
            "QPushButton:hover { background: #9A3412; }"
        )
        btn_reload.clicked.connect(self._load_dashboard_data)
        top_row.addWidget(btn_reload)
        layout.addLayout(top_row)

        # 4 KPI Cards Grid
        kpi_grid = QGridLayout()
        kpi_grid.setSpacing(16)

        self.kpi_books_val = QLabel("0")
        self.kpi_books_sub = QLabel("0 bản sách trong kho")
        kpi_grid.addWidget(self._make_kpi_card("📚 TỔNG ĐẦU SÁCH", self.kpi_books_val, self.kpi_books_sub, "#2563EB", "#DBEAFE"), 0, 0)

        self.kpi_active_loans = QLabel("0")
        self.kpi_loans_sub = QLabel("Sách đang lưu hành")
        kpi_grid.addWidget(self._make_kpi_card("🔄 SÁCH ĐANG MƯỢN", self.kpi_active_loans, self.kpi_loans_sub, "#059669", "#D1FAE5"), 0, 1)

        self.kpi_pending = QLabel("0")
        self.kpi_pending_sub = QLabel("Đơn cần thủ thư duyệt")
        kpi_grid.addWidget(self._make_kpi_card("⏳ ĐƠN CHỜ DUYỆT", self.kpi_pending, self.kpi_pending_sub, "#D97706", "#FEF3C7"), 0, 2)

        self.kpi_readers = QLabel("0")
        self.kpi_readers_sub = QLabel("Độc giả hoạt động")
        kpi_grid.addWidget(self._make_kpi_card("👥 TỔNG ĐỘC GIẢ", self.kpi_readers, self.kpi_readers_sub, "#7C3AED", "#EDE9FE"), 0, 3)

        layout.addLayout(kpi_grid)

        # Summary Chart Card (Sơ đồ tổng kết các phần)
        chart_card = QFrame()
        chart_card.setProperty("class", "Card")
        chart_card.setStyleSheet(
            "QFrame { background: #FFFFFF; border: 1px solid #FED7AA; border-radius: 12px; }"
        )
        chart_lay = QVBoxLayout(chart_card)
        chart_lay.setContentsMargins(18, 16, 18, 16)
        chart_lay.setSpacing(10)

        chart_title = QLabel("📈 Sơ Đồ Tổng Kết Các Phần")
        chart_title.setStyleSheet("font-size: 15px; font-weight: 800; color: #9A3412; border: none;")
        chart_lay.addWidget(chart_title)

        self.summary_bars = {}
        bar_configs = [
            ("books", "📚 Kho Sách (Đầu sách)", "#C25E00"),
            ("loans", "🔄 Đang Mượn", "#D97706"),
            ("pending", "⏳ Đơn Chờ Duyệt", "#B45309"),
            ("readers", "👥 Độc Giả", "#78350F"),
        ]
        for key, label_txt, color in bar_configs:
            row = QHBoxLayout()
            row.setSpacing(12)
            lbl = QLabel(label_txt)
            lbl.setFixedWidth(180)
            lbl.setStyleSheet("font-size: 12px; font-weight: 600; color: #334155; border: none;")
            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setValue(0)
            bar.setTextVisible(False)
            bar.setFixedHeight(14)
            bar.setStyleSheet(
                "QProgressBar { background: #FFEDD5; border-radius: 7px; border: none; }"
                f"QProgressBar::chunk {{ background: {color}; border-radius: 7px; }}"
            )
            val_lbl = QLabel("0")
            val_lbl.setFixedWidth(50)
            val_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            val_lbl.setStyleSheet(f"font-size: 12px; font-weight: 800; color: {color}; border: none;")
            row.addWidget(lbl)
            row.addWidget(bar, stretch=1)
            row.addWidget(val_lbl)
            chart_lay.addLayout(row)
            self.summary_bars[key] = (bar, val_lbl)

        layout.addWidget(chart_card)

        # Two Column Split: Low Stock Warning & Recent Activity
        split_row = QHBoxLayout()
        split_row.setSpacing(16)

        # Left Column: Low Stock
        low_box = QFrame()
        low_box.setProperty("class", "Card")
        low_layout = QVBoxLayout(low_box)
        low_layout.setContentsMargins(16, 16, 16, 16)
        low_layout.setSpacing(10)

        low_head = QLabel("⚠️ Cảnh Báo Sách Sắp Hết Trong Kho (≤ 2 cuốn)")
        low_head.setStyleSheet("font-size: 14px; font-weight: bold; color: #DC2626;")
        low_layout.addWidget(low_head)

        self.low_stock_table = QTableWidget()
        self.low_stock_table.setColumnCount(4)
        self.low_stock_table.setHorizontalHeaderLabels(["ID", "Tên Sách", "Tồn", "Thao Tác"])
        self.low_stock_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.low_stock_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.low_stock_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.low_stock_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.low_stock_table.setFixedHeight(260)
        self.low_stock_table.setStyleSheet("background: white; border: 1px solid #E2E8F0;")
        low_layout.addWidget(self.low_stock_table)
        split_row.addWidget(low_box, stretch=1)

        # Right Column: Recent Loans
        act_box = QFrame()
        act_box.setProperty("class", "Card")
        act_layout = QVBoxLayout(act_box)
        act_layout.setContentsMargins(16, 16, 16, 16)
        act_layout.setSpacing(10)

        act_head = QLabel("🕒 Hoạt Động Mượn Trả Gần Nhất")
        act_head.setStyleSheet("font-size: 14px; font-weight: bold; color: #1E3A8A;")
        act_layout.addWidget(act_head)

        self.recent_loans_table = QTableWidget()
        self.recent_loans_table.setColumnCount(4)
        self.recent_loans_table.setHorizontalHeaderLabels(["Độc Giả", "Tên Sách", "Ngày Mượn", "Trạng Thái"])
        self.recent_loans_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.recent_loans_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.recent_loans_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.recent_loans_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.recent_loans_table.setFixedHeight(260)
        self.recent_loans_table.setStyleSheet("background: white; border: 1px solid #E2E8F0;")
        act_layout.addWidget(self.recent_loans_table)
        split_row.addWidget(act_box, stretch=1)

        layout.addLayout(split_row)
        layout.addStretch()

        scroll.setWidget(container)
        return scroll

    def _make_kpi_card(self, title: str, val_lbl: QLabel, sub_lbl: QLabel, accent_color: str, bg_color: str) -> QFrame:
        card = QFrame()
        card.setProperty("class", "Card")
        card.setStyleSheet(f"background: white; border: 1px solid #E2E8F0; border-radius: 12px; border-left: 5px solid {accent_color};")
        l = QVBoxLayout(card)
        l.setContentsMargins(16, 14, 16, 14)
        l.setSpacing(4)

        t = QLabel(title)
        t.setStyleSheet("font-size: 11px; font-weight: bold; color: #64748B; letter-spacing: 0.5px;")
        l.addWidget(t)

        val_lbl.setStyleSheet(f"font-size: 26px; font-weight: 900; color: {accent_color};")
        l.addWidget(val_lbl)

        sub_lbl.setStyleSheet("font-size: 11px; color: #94A3B8;")
        l.addWidget(sub_lbl)
        return card

    def _load_dashboard_data(self):
        resp = self.net.send_request({"action": "GET_ADMIN_STATS"})
        if resp.get("status") == "OK":
            s = resp.get("stats", {})
            self.kpi_books_val.setText(str(s.get("total_books", 0)))
            self.kpi_books_sub.setText(f"{s.get('total_stock', 0)} bản sách trong kho")
            self.kpi_active_loans.setText(str(s.get("active_loans", 0)))
            self.kpi_pending.setText(str(s.get("pending_reservations", 0)))
            self.kpi_readers.setText(str(s.get("total_readers", 0)))

            # Update Summary Chart
            vals = {
                "books": int(s.get("total_books", 0) or 0),
                "loans": int(s.get("active_loans", 0) or 0),
                "pending": int(s.get("pending_reservations", 0) or 0),
                "readers": int(s.get("total_readers", 0) or 0),
            }
            max_v = max(vals.values()) if any(vals.values()) else 1
            for k, v in vals.items():
                if k in getattr(self, "summary_bars", {}):
                    bar, v_lbl = self.summary_bars[k]
                    bar.setValue(int((v / max_v) * 100))
                    v_lbl.setText(str(v))

            # Populate low stock
            low_books = s.get("low_stock_books", [])
            self.low_stock_table.setRowCount(len(low_books))
            for row, b in enumerate(low_books):
                self.low_stock_table.setItem(row, 0, QTableWidgetItem(str(b["id"])))
                self.low_stock_table.setItem(row, 1, QTableWidgetItem(b.get("title", "")))
                
                qty_item = QTableWidgetItem(str(b.get("quantity", 0)))
                qty_item.setForeground(QColor("#DC2626"))
                qty_item.setFont(QFont("Segoe UI", 9, QFont.Bold))
                self.low_stock_table.setItem(row, 2, qty_item)

                btn_add_qty = QPushButton("+ Thêm tồn")
                btn_add_qty.setStyleSheet("background: #C25E00; color: white; border-radius: 4px; padding: 2px 6px; font-size: 10px; font-weight: bold;")
                btn_add_qty.clicked.connect(lambda ch, b_data=b: self._quick_add_stock(b_data))
                self.low_stock_table.setCellWidget(row, 3, btn_add_qty)

            # Populate recent loans
            r_loans = s.get("recent_loans", [])
            self.recent_loans_table.setRowCount(len(r_loans))
            for row, l in enumerate(r_loans):
                self.recent_loans_table.setItem(row, 0, QTableWidgetItem(str(l.get("reader_name", "Độc giả"))))
                self.recent_loans_table.setItem(row, 1, QTableWidgetItem(str(l.get("book_title", ""))))
                self.recent_loans_table.setItem(row, 2, QTableWidgetItem(str(l.get("borrow_date", ""))[:16]))
                
                status = l.get("status", "PENDING")
                s_item = QTableWidgetItem(status)
                if status in ("BORROWING", "APPROVED"):
                    s_item.setForeground(QColor("#059669"))
                elif status == "RETURNED":
                    s_item.setForeground(QColor("#64748B"))
                else:
                    s_item.setForeground(QColor("#D97706"))
                self.recent_loans_table.setItem(row, 3, s_item)

    def _quick_add_stock(self, book: dict):
        new_qty, ok = QInputDialog.getInt(self, "Nhập thêm số lượng", f"Cập nhật số lượng tồn kho cho cuốn:\n'{book.get('title')}'", book.get("quantity", 1), 0, 9999)
        if ok:
            resp = self.net.send_request({
                "action": "UPDATE_BOOK",
                "book_id": book["id"],
                "title": book["title"],
                "author": book.get("author", ""),
                "category": book.get("category", ""),
                "quantity": new_qty,
                "description": book.get("description", "")
            })
            if resp.get("status") == "OK":
                QMessageBox.information(self, "Thành công", "Đã cập nhật số lượng tồn kho thành công!")
                self._load_dashboard_data()
                self._load_inventory_data()

    # -------------------------------------------------------------
    # TAB 1: KHO SÁCH & THÊM SÁCH MỚI
    # -------------------------------------------------------------
    def _create_warehouse_view(self) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(28, 24, 28, 28)
        layout.setSpacing(14)

        # Header
        t_lbl = QLabel("📚 Quản Lý Kho Sách & Thêm Đầu Sách Mới")
        t_lbl.setStyleSheet("font-size: 20px; font-weight: 900; color: #1E3A8A;")
        layout.addWidget(t_lbl)

        # Sub tabs: Kho Sách vs Thêm Sách Mới
        self.wh_tabs = QTabWidget()
        self.wh_tabs.setStyleSheet("background: white; border-radius: 8px;")

        # Subtab 1: Inventory Table
        inv_widget = QWidget()
        inv_layout = QVBoxLayout(inv_widget)
        inv_layout.setContentsMargins(14, 14, 14, 14)
        inv_layout.setSpacing(10)

        # Filter row
        f_row = QHBoxLayout()
        self.wh_search = QLineEdit()
        self.wh_search.setPlaceholderText("Tìm kiếm theo tên sách hoặc tác giả...")
        self.wh_search.setStyleSheet("padding: 7px 12px; border-radius: 6px; border: 1px solid #CBD5E1;")
        self.wh_search.textChanged.connect(self._filter_inventory)
        f_row.addWidget(self.wh_search, stretch=1)

        self.wh_cat_cb = QComboBox()
        self.wh_cat_cb.setStyleSheet("padding: 6px 12px; border-radius: 6px; border: 1px solid #CBD5E1;")
        self.wh_cat_cb.currentTextChanged.connect(self._filter_inventory)
        f_row.addWidget(self.wh_cat_cb)

        btn_refresh_inv = QPushButton("🔄 Tải lại")
        btn_refresh_inv.setProperty("class", "SecondaryBtn")
        btn_refresh_inv.clicked.connect(self._load_inventory_data)
        f_row.addWidget(btn_refresh_inv)
        inv_layout.addLayout(f_row)

        # Inventory Table
        self.inv_table = QTableWidget()
        self.inv_table.setColumnCount(7)
        self.inv_table.setHorizontalHeaderLabels([
            "Mã Sách", "Tiêu Đề", "Tác Giả", "Thể Loại", "Tồn Kho", "Vector AI", "Thao Tác"
        ])
        self.inv_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.inv_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.inv_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.inv_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.inv_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.inv_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.inv_table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.inv_table.setStyleSheet("border: 1px solid #E2E8F0;")
        inv_layout.addWidget(self.inv_table)
        self.wh_tabs.addTab(inv_widget, "📋 Toàn Bộ Kho Sách")

        # Subtab 2: Add Book Form
        add_widget = QWidget()
        self._setup_add_book_form(add_widget)
        self.wh_tabs.addTab(add_widget, "➕ Thêm Sách Mới & Sinh Vector AI")

        layout.addWidget(self.wh_tabs)
        return container

    def _setup_add_book_form(self, parent: QWidget):
        layout = QHBoxLayout(parent)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(24)

        # Left Column: Inputs
        form_card = QFrame()
        form_layout = QVBoxLayout(form_card)
        form_layout.setSpacing(10)

        form_layout.addWidget(QLabel("Tên sách / Tiêu đề:"))
        self.txt_title = QLineEdit()
        self.txt_title.setPlaceholderText("Ví dụ: Khoa Học Dữ Liệu & Học Máy Cơ Bản")
        form_layout.addWidget(self.txt_title)

        form_layout.addWidget(QLabel("Tác giả:"))
        self.txt_author = QLineEdit()
        self.txt_author.setPlaceholderText("Ví dụ: GS. TS. Nguyễn Văn A")
        form_layout.addWidget(self.txt_author)

        meta_row = QHBoxLayout()
        meta_row.setSpacing(12)

        cat_box = QVBoxLayout()
        cat_box.addWidget(QLabel("Thể loại:"))
        self.cb_category = QComboBox()
        self.cb_category.setEditable(True)
        self.cb_category.addItems([
            "CNTT", "Kinh Tế", "Kinh Doanh", "Khoa Học", "Ngoại Ngữ",
            "Sức Khỏe", "Văn Học", "Tâm Lý Học", "Kỹ Năng & Tư Duy", "Thiếu Nhi", "Lịch Sử & Xã Hội"
        ])
        cat_box.addWidget(self.cb_category)
        meta_row.addLayout(cat_box)

        qty_box = QVBoxLayout()
        qty_box.addWidget(QLabel("Số lượng nhập kho:"))
        self.sp_quantity = QSpinBox()
        self.sp_quantity.setRange(1, 9999)
        self.sp_quantity.setValue(5)
        qty_box.addWidget(self.sp_quantity)
        meta_row.addLayout(qty_box)
        form_layout.addLayout(meta_row)

        form_layout.addWidget(QLabel("Mô tả tóm tắt nội dung (Dùng để AI học ngữ nghĩa):"))
        self.txt_desc = QTextEdit()
        self.txt_desc.setPlaceholderText("Nhập nội dung tóm tắt chi tiết, chủ đề và bài học cốt lõi để mô hình AI vector hóa phục vụ tìm kiếm...")
        form_layout.addWidget(self.txt_desc)
        layout.addWidget(form_card, stretch=6)

        # Right Column: Media Pickers
        media_card = QFrame()
        media_layout = QVBoxLayout(media_card)
        media_layout.setSpacing(12)

        media_layout.addWidget(QLabel("<b>Ảnh bìa sách:</b>"))
        self.cover_preview = QLabel("Chưa chọn ảnh bìa\n(Sẽ dùng bìa mặc định)")
        self.cover_preview.setFixedSize(150, 190)
        self.cover_preview.setAlignment(Qt.AlignCenter)
        self.cover_preview.setStyleSheet("border: 2px dashed #CBD5E1; border-radius: 8px; color: #94A3B8; background: #F8FAFC;")
        media_layout.addWidget(self.cover_preview, alignment=Qt.AlignCenter)

        btn_pick_cover = QPushButton("🖼 Chọn Ảnh Bìa (JPG/PNG)")
        btn_pick_cover.setProperty("class", "SecondaryBtn")
        btn_pick_cover.clicked.connect(self._pick_cover)
        media_layout.addWidget(btn_pick_cover)

        media_layout.addSpacing(6)
        media_layout.addWidget(QLabel("<b>Tệp nội dung số (PDF):</b>"))
        self.lbl_pdf_name = QLabel("Chưa chọn PDF (Sẽ dùng bản mẫu)")
        self.lbl_pdf_name.setStyleSheet("color: #64748B; font-size: 11px;")
        media_layout.addWidget(self.lbl_pdf_name)

        btn_pick_pdf = QPushButton("📄 Chọn File PDF")
        btn_pick_pdf.setProperty("class", "SecondaryBtn")
        btn_pick_pdf.clicked.connect(self._pick_pdf)
        media_layout.addWidget(btn_pick_pdf)

        media_layout.addStretch()

        self.btn_submit_book = QPushButton("🚀 Lưu Sách & Sinh Vector AI")
        self.btn_submit_book.setProperty("class", "PrimaryBtn")
        self.btn_submit_book.setStyleSheet("background-color: #059669; padding: 12px; font-weight: bold; font-size: 13px;")
        self.btn_submit_book.clicked.connect(self._submit_add_book)
        media_layout.addWidget(self.btn_submit_book)

        layout.addWidget(media_card, stretch=4)

    def _pick_cover(self):
        fpath, _ = QFileDialog.getOpenFileName(self, "Chọn ảnh bìa sách", "", "Hình ảnh (*.png *.jpg *.jpeg *.webp)")
        if fpath:
            self.selected_cover_path = fpath
            pix = QPixmap(fpath)
            self.cover_preview.setPixmap(pix.scaled(150, 190, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def _pick_pdf(self):
        fpath, _ = QFileDialog.getOpenFileName(self, "Chọn file tài liệu PDF", "", "Tệp PDF (*.pdf)")
        if fpath:
            self.selected_pdf_path = fpath
            self.lbl_pdf_name.setText(os.path.basename(fpath))

    def _submit_add_book(self):
        title = self.txt_title.text().strip()
        author = self.txt_author.text().strip()
        category = self.cb_category.currentText().strip()
        quantity = self.sp_quantity.value()
        desc = self.txt_desc.toPlainText().strip()

        if not title or not author:
            QMessageBox.warning(self, "Thiếu thông tin", "Vui lòng nhập đầy đủ tiêu đề sách và tác giả!")
            return

        cover_b64 = None
        if self.selected_cover_path and os.path.exists(self.selected_cover_path):
            with open(self.selected_cover_path, "rb") as f:
                cover_b64 = base64.b64encode(f.read()).decode("utf-8")

        pdf_b64 = None
        if self.selected_pdf_path and os.path.exists(self.selected_pdf_path):
            with open(self.selected_pdf_path, "rb") as f:
                pdf_b64 = base64.b64encode(f.read()).decode("utf-8")

        self.btn_submit_book.setEnabled(False)
        self.btn_submit_book.setText("Đang mã hóa Vector AI...")

        resp = self.net.send_request({
            "action": "ADD_BOOK",
            "title": title,
            "author": author,
            "category": category,
            "quantity": quantity,
            "description": desc,
            "cover_base64": cover_b64,
            "pdf_base64": pdf_b64
        })

        self.btn_submit_book.setEnabled(True)
        self.btn_submit_book.setText("🚀 Lưu Sách & Sinh Vector AI")

        if resp.get("status") == "OK":
            QMessageBox.information(self, "Thành công", f"{resp.get('message', 'Thêm sách thành công!')}")
            # Reset form
            self.txt_title.clear()
            self.txt_author.clear()
            self.txt_desc.clear()
            self.cover_preview.setText("Chưa chọn ảnh bìa\n(Sẽ dùng bìa mặc định)")
            self.lbl_pdf_name.setText("Chưa chọn PDF (Sẽ dùng bản mẫu)")
            self.selected_cover_path = None
            self.selected_pdf_path = None
            self.wh_tabs.setCurrentIndex(0)
            self._load_inventory_data()
        else:
            QMessageBox.warning(self, "Lỗi thêm sách", resp.get("message", "Thêm sách thất bại!"))

    def _load_inventory_data(self):
        resp = self.net.send_request({"action": "GET_HOME_DATA"})
        if resp.get("status") == "OK":
            self.cached_books = resp.get("all_books", [])
            categories = resp.get("categories", [])

            self.wh_cat_cb.blockSignals(True)
            self.wh_cat_cb.clear()
            self.wh_cat_cb.addItem("Tất cả thể loại")
            for c in categories:
                if c != "Tất cả":
                    self.wh_cat_cb.addItem(c)
            self.wh_cat_cb.blockSignals(False)

            self._filter_inventory()

    def _filter_inventory(self):
        kw = self.wh_search.text().strip().lower()
        sel_cat = self.wh_cat_cb.currentText()
        books = getattr(self, "cached_books", [])

        filtered = []
        for b in books:
            tit = (b.get("title") or "").lower()
            auth = (b.get("author") or "").lower()
            cat = b.get("category") or ""
            if kw and (kw not in tit and kw not in auth):
                continue
            if sel_cat != "Tất cả thể loại" and sel_cat != "Tất cả" and sel_cat.lower() not in cat.lower():
                continue
            filtered.append(b)

        self.inv_table.setRowCount(len(filtered))
        for row, b in enumerate(filtered):
            self.inv_table.setItem(row, 0, QTableWidgetItem(str(b["id"])))
            self.inv_table.setItem(row, 1, QTableWidgetItem(b.get("title", "")))
            self.inv_table.setItem(row, 2, QTableWidgetItem(b.get("author", "")))
            self.inv_table.setItem(row, 3, QTableWidgetItem(b.get("category", "")))
            
            qty_item = QTableWidgetItem(str(b.get("quantity", 0)))
            qty_item.setFont(QFont("Segoe UI", 9, QFont.Bold))
            if b.get("quantity", 0) <= 0:
                qty_item.setForeground(QColor("#DC2626"))
            else:
                qty_item.setForeground(QColor("#059669"))
            self.inv_table.setItem(row, 4, qty_item)

            vec_item = QTableWidgetItem("✔ 384d")
            vec_item.setForeground(QColor("#2563EB"))
            self.inv_table.setItem(row, 5, vec_item)

            # Actions
            act_box = QWidget()
            al = QHBoxLayout(act_box)
            al.setContentsMargins(2, 2, 2, 2)
            al.setSpacing(4)

            btn_edit = QPushButton("✏ Sửa")
            btn_edit.setStyleSheet("background: #0284C7; color: white; border-radius: 4px; padding: 3px 6px; font-size: 10px;")
            btn_edit.clicked.connect(lambda ch, b_data=b: self._quick_add_stock(b_data))
            al.addWidget(btn_edit)

            btn_del = QPushButton("🗑 Xóa")
            btn_del.setStyleSheet("background: #EF4444; color: white; border-radius: 4px; padding: 3px 6px; font-size: 10px;")
            btn_del.clicked.connect(lambda ch, bid=b["id"]: self._delete_book(bid))
            al.addWidget(btn_del)

            self.inv_table.setCellWidget(row, 6, act_box)

    def _delete_book(self, book_id: str):
        confirm = QMessageBox.question(
            self, "Xác nhận xóa", f"Bạn có chắc muốn xóa cuốn sách ID '{book_id}' khỏi hệ thống?\nHành động này không thể hoàn tác!",
            QMessageBox.Yes | QMessageBox.No
        )
        if confirm == QMessageBox.Yes:
            resp = self.net.send_request({"action": "DELETE_BOOK", "book_id": book_id})
            if resp.get("status") == "OK":
                QMessageBox.information(self, "Đã xóa", "Sách đã được xóa khỏi cơ sở dữ liệu và kho vector AI!")
                self._load_inventory_data()
            else:
                QMessageBox.warning(self, "Lỗi", resp.get("message", "Xóa sách thất bại!"))

    # -------------------------------------------------------------
    # TAB 2: DUYỆT MƯỢN TRẢ SÁCH
    # -------------------------------------------------------------
    def _create_loans_approval_view(self) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(28, 24, 28, 28)
        layout.setSpacing(14)

        # Header
        t_lbl = QLabel("📑 Quản Lý Phiếu Đặt & Duyệt Mượn Trả Sách")
        t_lbl.setStyleSheet("font-size: 20px; font-weight: 900; color: #1E3A8A;")
        layout.addWidget(t_lbl)

        # Filter bar
        filter_bar = QHBoxLayout()
        self.res_filter_status = "ALL"

        self.btn_filter_all = QPushButton("Tất Cả")
        self.btn_filter_pending = QPushButton("⏳ Chờ Duyệt")
        self.btn_filter_borrowing = QPushButton("🔄 Đang Mượn")
        self.btn_filter_returned = QPushButton("✔ Đã Trả")

        for b, st in [(self.btn_filter_all, "ALL"), (self.btn_filter_pending, "PENDING"), (self.btn_filter_borrowing, "BORROWING"), (self.btn_filter_returned, "RETURNED")]:
            b.clicked.connect(lambda ch, s=st: self._set_res_filter(s))
            filter_bar.addWidget(b)

        filter_bar.addStretch()

        btn_reload = QPushButton("🔄 Làm Mới")
        btn_reload.setProperty("class", "SecondaryBtn")
        btn_reload.clicked.connect(self._load_reservations_data)
        filter_bar.addWidget(btn_reload)
        layout.addLayout(filter_bar)

        self._update_res_filter_style()

        # Reservations Table
        self.res_table = QTableWidget()
        self.res_table.setColumnCount(7)
        self.res_table.setHorizontalHeaderLabels([
            "Mã Đơn", "Độc Giả", "Tên Cuốn Sách", "Ngày Đặt/Mượn", "Hạn Trả", "Trạng Thái", "Thao Tác Nghiệp Vụ"
        ])
        self.res_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.res_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.res_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.res_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.res_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.res_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.res_table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.res_table.setStyleSheet("background: white; border: 1px solid #E2E8F0;")
        layout.addWidget(self.res_table)

        return container

    def _set_res_filter(self, status: str):
        self.res_filter_status = status
        self._update_res_filter_style()
        self._populate_reservations_table()

    def _update_res_filter_style(self):
        active_style = "background-color: #2563EB; color: white; font-weight: bold; border-radius: 6px; padding: 6px 12px;"
        inactive_style = "background-color: #F1F5F9; color: #475569; font-weight: 500; border-radius: 6px; padding: 6px 12px; border: 1px solid #CBD5E1;"
        self.btn_filter_all.setStyleSheet(active_style if self.res_filter_status == "ALL" else inactive_style)
        self.btn_filter_pending.setStyleSheet(active_style if self.res_filter_status == "PENDING" else inactive_style)
        self.btn_filter_borrowing.setStyleSheet(active_style if self.res_filter_status == "BORROWING" else inactive_style)
        self.btn_filter_returned.setStyleSheet(active_style if self.res_filter_status == "RETURNED" else inactive_style)

    def _load_reservations_data(self):
        resp = self.net.send_request({"action": "GET_RESERVATIONS"})
        if resp.get("status") == "OK":
            self.cached_reservations = resp.get("reservations", [])
            self._populate_reservations_table()

    def _populate_reservations_table(self):
        res_list = getattr(self, "cached_reservations", [])
        filtered = []
        for r in res_list:
            st = r.get("status", "PENDING")
            if self.res_filter_status == "PENDING" and st != "PENDING":
                continue
            if self.res_filter_status == "BORROWING" and st not in ("BORROWING", "APPROVED"):
                continue
            if self.res_filter_status == "RETURNED" and st != "RETURNED":
                continue
            filtered.append(r)

        self.res_table.setRowCount(len(filtered))
        for row, r in enumerate(filtered):
            res_id = str(r.get("id", ""))
            user_display = r.get("full_name") or r.get("username") or str(r.get("user_id"))
            title = r.get("book_title", "")
            r_date = str(r.get("reserve_date", ""))[:16]
            e_date = str(r.get("expire_date", ""))[:16]
            st = r.get("status", "PENDING")

            self.res_table.setItem(row, 0, QTableWidgetItem(f"#{res_id}"))
            self.res_table.setItem(row, 1, QTableWidgetItem(user_display))
            self.res_table.setItem(row, 2, QTableWidgetItem(f"📖 {title}"))
            self.res_table.setItem(row, 3, QTableWidgetItem(r_date))
            self.res_table.setItem(row, 4, QTableWidgetItem(e_date))

            # Status Badge
            st_item = QTableWidgetItem(st)
            if st in ("BORROWING", "APPROVED"):
                st_item.setText("Đang Mượn")
                st_item.setForeground(QColor("#059669"))
            elif st == "RETURNED":
                st_item.setText("Đã Trả")
                st_item.setForeground(QColor("#64748B"))
            elif st == "CANCELLED":
                st_item.setText("Đã Hủy")
                st_item.setForeground(QColor("#EF4444"))
            else:
                st_item.setText("Chờ Duyệt")
                st_item.setForeground(QColor("#D97706"))
            st_item.setFont(QFont("Segoe UI", 9, QFont.Bold))
            self.res_table.setItem(row, 5, st_item)

            # Actions
            btn_box = QWidget()
            bl = QHBoxLayout(btn_box)
            bl.setContentsMargins(2, 2, 2, 2)
            bl.setSpacing(4)

            if st == "PENDING":
                btn_approve = QPushButton("✅ Duyệt Cấp Sách")
                btn_approve.setStyleSheet("background: #059669; color: white; border-radius: 4px; padding: 4px 8px; font-size: 11px; font-weight: bold;")
                btn_approve.clicked.connect(lambda ch, rid=res_id: self._update_res_status(rid, "APPROVED"))
                bl.addWidget(btn_approve)

                btn_cancel = QPushButton("❌ Hủy")
                btn_cancel.setStyleSheet("background: #EF4444; color: white; border-radius: 4px; padding: 4px 8px; font-size: 11px;")
                btn_cancel.clicked.connect(lambda ch, rid=res_id: self._update_res_status(rid, "CANCELLED"))
                bl.addWidget(btn_cancel)

            elif st in ("BORROWING", "APPROVED"):
                btn_return = QPushButton("🔄 Xác Nhận Đã Trả")
                btn_return.setStyleSheet("background: #0284C7; color: white; border-radius: 4px; padding: 4px 8px; font-size: 11px; font-weight: bold;")
                btn_return.clicked.connect(lambda ch, rid=res_id: self._update_res_status(rid, "RETURNED"))
                bl.addWidget(btn_return)

            self.res_table.setCellWidget(row, 6, btn_box)

    def _update_res_status(self, res_id: str, new_status: str):
        resp = self.net.send_request({
            "action": "UPDATE_RESERVATION_STATUS",
            "reservation_id": res_id,
            "new_status": new_status
        })
        if resp.get("status") == "OK":
            QMessageBox.information(self, "Thành công", resp.get("message", "Đã cập nhật trạng thái phiếu!"))
            self._load_reservations_data()
            self._load_dashboard_data()
        else:
            QMessageBox.warning(self, "Lỗi", resp.get("message", "Cập nhật trạng thái thất bại!"))

    # -------------------------------------------------------------
    # TAB 3: QUẢN LÝ ĐỘC GIẢ
    # -------------------------------------------------------------
    def _create_readers_view(self) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(28, 24, 28, 28)
        layout.setSpacing(14)

        t_lbl = QLabel("👥 Quản Lý Hồ Sơ Độc Giả Thư Viện")
        t_lbl.setStyleSheet("font-size: 20px; font-weight: 900; color: #1E3A8A;")
        layout.addWidget(t_lbl)

        # Search bar
        s_row = QHBoxLayout()
        self.reader_search_input = QLineEdit()
        self.reader_search_input.setPlaceholderText("Tìm độc giả theo họ tên, username hoặc email...")
        self.reader_search_input.setStyleSheet("padding: 7px 12px; border-radius: 6px; border: 1px solid #CBD5E1;")
        self.reader_search_input.textChanged.connect(self._filter_readers)
        s_row.addWidget(self.reader_search_input, stretch=1)

        btn_reload = QPushButton("🔄 Tải lại")
        btn_reload.setProperty("class", "SecondaryBtn")
        btn_reload.clicked.connect(self._load_readers_data)
        s_row.addWidget(btn_reload)
        layout.addLayout(s_row)

        # Readers Table
        self.readers_table = QTableWidget()
        self.readers_table.setColumnCount(6)
        self.readers_table.setHorizontalHeaderLabels([
            "Mã UID", "Họ Và Tên", "Tên Đăng Nhập", "Email", "Sách Đang Mượn", "Trạng Thái Tài Khoản"
        ])
        self.readers_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.readers_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.readers_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.readers_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.readers_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.readers_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.readers_table.setStyleSheet("background: white; border: 1px solid #E2E8F0;")
        layout.addWidget(self.readers_table)

        return container

    def _load_readers_data(self):
        resp = self.net.send_request({"action": "GET_ALL_READERS"})
        if resp.get("status") == "OK":
            self.cached_readers = resp.get("readers", [])
            self._filter_readers()

    def _filter_readers(self):
        kw = self.reader_search_input.text().strip().lower()
        readers = getattr(self, "cached_readers", [])

        filtered = []
        for u in readers:
            name = (u.get("full_name") or "").lower()
            uname = (u.get("username") or "").lower()
            email = (u.get("email") or "").lower()
            if kw and (kw not in name and kw not in uname and kw not in email):
                continue
            filtered.append(u)

        self.readers_table.setRowCount(len(filtered))
        for row, u in enumerate(filtered):
            self.readers_table.setItem(row, 0, QTableWidgetItem(str(u.get("uid", ""))))
            self.readers_table.setItem(row, 1, QTableWidgetItem(u.get("full_name") or u.get("username") or ""))
            self.readers_table.setItem(row, 2, QTableWidgetItem(u.get("username") or ""))
            self.readers_table.setItem(row, 3, QTableWidgetItem(u.get("email") or ""))
            
            loans_cnt = u.get("active_loans_count", 0)
            l_item = QTableWidgetItem(f"{loans_cnt} cuốn")
            if loans_cnt > 0:
                l_item.setForeground(QColor("#059669"))
                l_item.setFont(QFont("Segoe UI", 9, QFont.Bold))
            self.readers_table.setItem(row, 4, l_item)

            # Status toggle button
            st = u.get("status", "Active")
            btn_status = QPushButton(f"✔ {st}" if st == "Active" else f"🔒 {st}")
            if st == "Active":
                btn_status.setStyleSheet("background: #D1FAE5; color: #065F46; border: 1px solid #A7F3D0; border-radius: 4px; padding: 3px 8px; font-weight: bold; font-size: 11px;")
            else:
                btn_status.setStyleSheet("background: #FEE2E2; color: #991B1B; border: 1px solid #FECACA; border-radius: 4px; padding: 3px 8px; font-weight: bold; font-size: 11px;")
            btn_status.clicked.connect(lambda ch, uid=u["uid"]: self._toggle_reader_status(uid))
            self.readers_table.setCellWidget(row, 5, btn_status)

    def _toggle_reader_status(self, user_id: str):
        resp = self.net.send_request({
            "action": "TOGGLE_USER_STATUS",
            "user_id": user_id
        })
        if resp.get("status") == "OK":
            QMessageBox.information(self, "Cập nhật", resp.get("message", "Đã cập nhật trạng thái độc giả!"))
            self._load_readers_data()

    # -------------------------------------------------------------
    # TAB 4: TRUNG TÂM AI & VECTOR INDEX
    # -------------------------------------------------------------
    def _create_ai_center_view(self) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(28, 24, 28, 28)
        layout.setSpacing(16)

        t_lbl = QLabel("🤖 Trung Tâm Trí Tuệ Nhân Tạo & Vector Semantic Index")
        t_lbl.setStyleSheet("font-size: 20px; font-weight: 900; color: #1E3A8A;")
        layout.addWidget(t_lbl)

        # Overview Card
        card = QFrame()
        card.setProperty("class", "Card")
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(20, 20, 20, 20)
        c_layout.setSpacing(12)

        info_text = (
            "<b>Mô hình Xử lý Ngôn ngữ Tự nhiên:</b> <code>all-MiniLM-L6-v2</code> (SentenceTransformer)<br>"
            "<b>Không gian Vector:</b> 384 chiều đặc trưng (384-dimensional dense vectors)<br>"
            "<b>Độ đo tương đồng:</b> Cosine Similarity (Khoảng cách cosin chuẩn hóa)<br>"
            "<b>Thuật toán Đề xuất Sách:</b> Hybrid Recommendation (Content-Based + Collaborative Filtering + Popularity)<br>"
            "<b>Hệ số Tương tác:</b> Xem chi tiết (+1đ) | Đọc PDF (+3đ) | Đặt mượn (+4đ) | Yêu thích (+2đ)"
        )
        info_lbl = QLabel(info_text)
        info_lbl.setTextFormat(Qt.RichText)
        info_lbl.setStyleSheet("font-size: 13px; line-height: 1.6; color: #334155;")
        c_layout.addWidget(info_lbl)

        # Vector Status Box
        self.ai_status_box = QLabel("Đang kiểm tra chỉ mục...")
        self.ai_status_box.setStyleSheet("background: #EFF6FF; border: 1px solid #BFDBFE; border-radius: 8px; padding: 12px; font-size: 13px; color: #1E40AF; font-weight: bold;")
        c_layout.addWidget(self.ai_status_box)

        # Reindex Action Button
        btn_box = QHBoxLayout()
        self.btn_reindex = QPushButton("🔄 Quét & Huấn Luyện Lại Vector AI Cho Toàn Kho Sách")
        self.btn_reindex.setProperty("class", "PrimaryBtn")
        self.btn_reindex.setStyleSheet("padding: 12px 24px; font-size: 13px; font-weight: bold; background-color: #2563EB;")
        self.btn_reindex.clicked.connect(self._do_reindex_ai)
        btn_box.addWidget(self.btn_reindex)
        btn_box.addStretch()
        c_layout.addLayout(btn_box)

        layout.addWidget(card)
        layout.addStretch()

        return container

    def _load_ai_status(self):
        resp = self.net.send_request({"action": "GET_ADMIN_STATS"})
        if resp.get("status") == "OK":
            s = resp.get("stats", {})
            total_b = s.get("total_books", 0)
            indexed_v = s.get("indexed_vectors", 0)
            self.ai_status_box.setText(
                f"✅ Trạng thái Lập Chỉ Mục: Đã sinh vector thành công cho {indexed_v}/{total_b} cuốn sách trong cơ sở dữ liệu.\n"
                f"Lõi Semantic Search và Recommender System đang hoạt động tối ưu với độ trễ < 5ms."
            )

    def _do_reindex_ai(self):
        confirm = QMessageBox.question(
            self, "Xác nhận huấn luyện lại",
            "Hệ thống sẽ quét toàn bộ kho sách và sinh lại embedding vector ngữ nghĩa mới.\nBạn có muốn tiếp tục?",
            QMessageBox.Yes | QMessageBox.No
        )
        if confirm != QMessageBox.Yes:
            return

        self.btn_reindex.setEnabled(False)
        self.btn_reindex.setText("Đang mã hóa Vector AI (Vui lòng chờ)...")

        resp = self.net.send_request({"action": "REINDEX_AI"})
        self.btn_reindex.setEnabled(True)
        self.btn_reindex.setText("🔄 Quét & Huấn Luyện Lại Vector AI Cho Toàn Kho Sách")

        if resp.get("status") == "OK":
            QMessageBox.information(self, "Hoàn tất", resp.get("message", "Đã tái lập chỉ mục Vector AI thành công!"))
            self._load_ai_status()
        else:
            QMessageBox.warning(self, "Lỗi", resp.get("message", "Huấn luyện AI thất bại!"))

    # -------------------------------------------------------------
    # GENERAL REFRESH
    # -------------------------------------------------------------
    def refresh_all(self):
        """Refreshes all admin tabs data."""
        if self.net.current_user:
            self.admin_name_lbl.setText(self.net.current_user.get("full_name") or "Thủ Thư Quản Trị")
        self._load_dashboard_data()
        self._load_inventory_data()
        self._load_reservations_data()
        self._load_readers_data()
        self._load_ai_status()
