"""
Modern UI Stylesheet and Themes for Smart Library Desktop Client.
Designed with Clean Modern Card UI, Flat styling, and polished typography.
"""

MAIN_STYLE = """
/* Global Settings */
QWidget {
    font-family: 'Segoe UI', 'San Francisco', Arial, sans-serif;
    font-size: 13px;
    color: #1E293B;
    background-color: #F8FAFC;
}

/* ScrollBars */
QScrollBar:vertical {
    border: none;
    background: #F1F5F9;
    width: 8px;
    border-radius: 4px;
}
QScrollBar::handle:vertical {
    background: #CBD5E1;
    min-height: 25px;
    border-radius: 4px;
}
QScrollBar::handle:vertical:hover {
    background: #94A3B8;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar:horizontal {
    border: none;
    background: #F1F5F9;
    height: 8px;
    border-radius: 4px;
}
QScrollBar::handle:horizontal {
    background: #CBD5E1;
    min-width: 25px;
    border-radius: 4px;
}
QScrollBar::handle:horizontal:hover {
    background: #94A3B8;
}

/* Card Containers */
QFrame.Card {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
}
QFrame.Card:hover {
    border: 1px solid #3B82F6;
}

/* Modern Input LineEdit */
QLineEdit {
    background-color: #FFFFFF;
    border: 1.5px solid #CBD5E1;
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 13px;
    color: #0F172A;
}
QLineEdit:focus {
    border: 1.5px solid #2563EB;
    background-color: #FFFFFF;
}

/* Primary Button */
QPushButton.PrimaryBtn {
    background-color: #2563EB;
    color: #FFFFFF;
    border: none;
    border-radius: 8px;
    padding: 9px 18px;
    font-weight: bold;
    font-size: 13px;
}
QPushButton.PrimaryBtn:hover {
    background-color: #1D4ED8;
}
QPushButton.PrimaryBtn:pressed {
    background-color: #1E40AF;
}

/* Secondary Button */
QPushButton.SecondaryBtn {
    background-color: #F1F5F9;
    color: #334155;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 8px 16px;
    font-weight: 500;
}
QPushButton.SecondaryBtn:hover {
    background-color: #E2E8F0;
    color: #0F172A;
}

/* Success Button */
QPushButton.SuccessBtn {
    background-color: #10B981;
    color: #FFFFFF;
    border: none;
    border-radius: 8px;
    padding: 8px 16px;
    font-weight: bold;
}
QPushButton.SuccessBtn:hover {
    background-color: #059669;
}

/* Danger Button */
QPushButton.DangerBtn {
    background-color: #EF4444;
    color: #FFFFFF;
    border: none;
    border-radius: 8px;
    padding: 8px 16px;
    font-weight: bold;
}
QPushButton.DangerBtn:hover {
    background-color: #DC2626;
}

/* Filter Chips */
QPushButton.Chip {
    background-color: #FFFFFF;
    color: #475569;
    border: 1px solid #CBD5E1;
    border-radius: 16px;
    padding: 6px 14px;
    font-size: 12px;
    font-weight: 500;
}
QPushButton.Chip:hover {
    background-color: #F1F5F9;
    color: #1E293B;
}
QPushButton.Chip:checked {
    background-color: #2563EB;
    color: #FFFFFF;
    border: 1px solid #2563EB;
    font-weight: bold;
}

/* Badges */
QLabel.BadgeGreen {
    background-color: #D1FAE5;
    color: #065F46;
    padding: 3px 8px;
    border-radius: 6px;
    font-weight: 600;
    font-size: 11px;
}
QLabel.BadgeBlue {
    background-color: #DBEAFE;
    color: #1E40AF;
    padding: 3px 8px;
    border-radius: 6px;
    font-weight: 600;
    font-size: 11px;
}
QLabel.BadgeAmber {
    background-color: #FEF3C7;
    color: #92400E;
    padding: 3px 8px;
    border-radius: 6px;
    font-weight: 600;
    font-size: 11px;
}
QLabel.BadgeRed {
    background-color: #FEE2E2;
    color: #991B1B;
    padding: 3px 8px;
    border-radius: 6px;
    font-weight: 600;
    font-size: 11px;
}

/* QTableWidget */
QTableWidget {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    gridline-color: #F1F5F9;
}
QTableWidget::item {
    padding: 8px;
    border-bottom: 1px solid #F1F5F9;
}
QTableWidget::item:selected {
    background-color: #EFF6FF;
    color: #1D4ED8;
}
QHeaderView::section {
    background-color: #F8FAFC;
    color: #475569;
    padding: 8px;
    font-weight: bold;
    border: none;
    border-bottom: 2px solid #E2E8F0;
}

/* QTabWidget */
QTabWidget::pane {
    border: 1px solid #E2E8F0;
    background: #FFFFFF;
    border-radius: 8px;
    top: -1px;
}
QTabBar::tab {
    background: #F1F5F9;
    color: #475569;
    padding: 10px 20px;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    margin-right: 4px;
    font-weight: 500;
}
QTabBar::tab:selected {
    background: #FFFFFF;
    color: #2563EB;
    font-weight: bold;
    border: 1px solid #E2E8F0;
    border-bottom: 1px solid #FFFFFF;
}
"""
