"""Application stylesheet. Colors and sizes are defined in one place."""

APP_STYLESHEET = """
QWidget {
    font-family: "Segoe UI";
    font-size: 13px;
    color: #0F172A;
}

#mainContainer {
    background-color: #F8FAFC;
    border: 1px solid #CBD5E1;
    border-radius: 10px;
}

#titleBar {
    background-color: #1E293B;
    border-top-left-radius: 9px;
    border-top-right-radius: 9px;
}

#titleLabel {
    color: #FFFFFF;
    font-size: 14px;
    font-weight: bold;
    background: transparent;
}

QPushButton#windowButton,
QPushButton#closeButton {
    color: #FFFFFF;
    background: transparent;
    border: none;
    border-radius: 4px;
    font-size: 15px;
}

QPushButton#windowButton:hover {
    background-color: #475569;
}

QPushButton#closeButton:hover {
    background-color: #DC2626;
}

#sectionLabel {
    font-weight: bold;
    color: #334155;
}

QTextEdit {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 8px;
}

QPushButton#actionButton {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 6px 14px;
}

QPushButton#actionButton:hover {
    background-color: #F1F5F9;
}

#statusLabel {
    color: #334155;
}

#statusLabel[error="true"] {
    color: #B91C1C;
}

QProgressBar#loadingBar {
    background-color: #E2E8F0;
    border: none;
    border-radius: 2px;
}

QProgressBar#loadingBar::chunk {
    background-color: #2563EB;
    border-radius: 2px;
}
"""
