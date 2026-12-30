"""Main StudyMate AI window: frameless, always on top, resizable."""

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QProgressBar,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
)

from config.settings import APP_NAME, WINDOW
from ui.edge_resize import EdgeResizeFilter
from ui.styles import APP_STYLESHEET
from ui.widgets import TitleBar


class MainWindow(QWidget):
    minimize_requested = Signal()
    close_requested = Signal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        # Lets the rounded container corners show the desktop behind them.
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(WINDOW.default_width, WINDOW.default_height)
        self.setMinimumSize(WINDOW.min_width, WINDOW.min_height)
        self.setStyleSheet(APP_STYLESHEET)

        self._build_ui()
        # Must come after _build_ui so every child widget exists.
        self._resize_filter = EdgeResizeFilter(self)

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        container = QWidget()
        container.setObjectName("mainContainer")
        root.addWidget(container)

        body = QVBoxLayout(container)
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        self.title_bar = TitleBar(APP_NAME)
        self.title_bar.minimize_requested.connect(lambda: self.minimize_requested.emit())
        self.title_bar.maximize_requested.connect(self.toggle_maximize)
        self.title_bar.close_requested.connect(lambda: self.close_requested.emit())
        body.addWidget(self.title_bar)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(14, 12, 14, 14)
        layout.setSpacing(8)
        body.addWidget(content)

        layout.addWidget(self._section_label("Selected text"))

        self.input_text = QTextEdit()
        self.input_text.setPlaceholderText("Select text in your PDF and press Alt + Q...")
        self.input_text.setFixedHeight(100)
        layout.addWidget(self.input_text)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        self.copy_button = QPushButton("Copy result")
        self.copy_button.setObjectName("actionButton")
        self.copy_button.clicked.connect(self._copy_result)
        self.clear_button = QPushButton("Clear")
        self.clear_button.setObjectName("actionButton")
        self.clear_button.clicked.connect(self.clear)
        actions.addWidget(self.copy_button)
        actions.addWidget(self.clear_button)
        actions.addStretch(1)
        layout.addLayout(actions)

        self.loading_bar = QProgressBar()
        self.loading_bar.setObjectName("loadingBar")
        self.loading_bar.setRange(0, 0)  # Indeterminate "busy" animation.
        self.loading_bar.setTextVisible(False)
        self.loading_bar.setFixedHeight(4)
        self.loading_bar.setVisible(False)
        layout.addWidget(self.loading_bar)

        self.status_label = QLabel("")
        self.status_label.setObjectName("statusLabel")
        self.status_label.setWordWrap(True)
        self.status_label.setVisible(False)
        layout.addWidget(self.status_label)

        layout.addWidget(self._section_label("Explanation"))

        self.output_text = QTextEdit()
        self.output_text.setPlaceholderText("Translation and explanation will appear here...")
        self.output_text.setReadOnly(True)
        layout.addWidget(self.output_text, 1)

    @staticmethod
    def _section_label(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("sectionLabel")
        return label

    # ------------------------------------------------------------------
    # Public API used by the application controller
    # ------------------------------------------------------------------

    def show_window(self) -> None:
        if self.isMinimized():
            self.showNormal()
        self.show()
        self.raise_()
        self.activateWindow()

    def set_selected_text(self, text: str) -> None:
        self.input_text.setPlainText(text)

    def set_explanation(self, text: str) -> None:
        self.output_text.setPlainText(text)

    def set_loading(self, loading: bool) -> None:
        self.loading_bar.setVisible(loading)

    def show_status(self, message: str, is_error: bool = False) -> None:
        self.status_label.setText(message)
        self.status_label.setProperty("error", is_error)
        style = self.status_label.style()
        style.unpolish(self.status_label)
        style.polish(self.status_label)
        self.status_label.setVisible(bool(message))

    def clear(self) -> None:
        self.input_text.clear()
        self.output_text.clear()
        self.show_status("")

    def toggle_maximize(self) -> None:
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()
        self.title_bar.set_maximized(self.isMaximized())

    # ------------------------------------------------------------------
    # Qt overrides
    # ------------------------------------------------------------------

    def changeEvent(self, event):
        if event.type() == QEvent.Type.WindowStateChange:
            self.title_bar.set_maximized(self.isMaximized())
        super().changeEvent(event)

    def hideEvent(self, event):
        self._resize_filter.reset_cursor()
        super().hideEvent(event)

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _copy_result(self) -> None:
        text = self.output_text.toPlainText()
        if not text:
            self.show_status("There is no result to copy yet.", is_error=True)
            return
        QApplication.clipboard().setText(text)
        self.show_status("Result copied to clipboard.")
