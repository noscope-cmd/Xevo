# =============================================================================
# Xevo — Command Palette (Ctrl+Shift+P)
# Overlay quadrato centrato con campo di ricerca e lista comandi filtrata.
# Sfondo principale leggermente oscurato, palette con bordo 1px accent.
# =============================================================================
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QKeyEvent, QPainter, QColor, QFont
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QLineEdit, QListWidget,
                             QListWidgetItem, QFrame)

from ui.theme import current_theme


class CommandPalette(QWidget):
    """Overlay full-window con palette quadrata centrata."""

    commandExecuted = pyqtSignal(str)  # id del comando scelto

    def __init__(self, parent=None):
        super().__init__(parent)
        # Overlay che copre tutta la finestra
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setAutoFillBackground(False)
        self.commands: list[dict] = []  # [{"id":..., "title":..., "desc":...}]
        self._build_ui()
        self.hide()

    # ------------------------------------------------------------------
    def _build_ui(self):
        t = current_theme()
        # Frame centrale (la "palette" vera e propria)
        self.box = QFrame(self)
        self.box.setStyleSheet(
            f"QFrame {{ background-color: {t['bg_main']}; "
            f"border: 1px solid {t['accent']}; }}")
        self.box.setFixedWidth(620)

        v = QVBoxLayout(self.box)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)

        # Input ricerca
        self.input = QLineEdit()
        self.input.setPlaceholderText("Type a command…")
        self.input.setStyleSheet(
            f"QLineEdit {{ background: {t['bg_secondary']}; "
            f"border: none; border-bottom: 1px solid {t['border']}; "
            f"padding: 12px 14px; color: {t['text_primary']}; font-size: 14px; }}")
        self.input.textChanged.connect(self._filter)
        v.addWidget(self.input)

        # Lista comandi
        self.list = QListWidget()
        self.list.setStyleSheet(
            f"QListWidget {{ background: {t['bg_main']}; "
            f"border: none; color: {t['text_primary']}; outline: 0; }}"
            f"QListWidget::item {{ padding: 8px 14px; "
            f"border-left: 2px solid transparent; }}"
            f"QListWidget::item:selected {{ background: {t['bg_secondary']}; "
            f"border-left: 2px solid {t['accent']}; color: {t['accent']}; }}")
        self.list.itemActivated.connect(self._run_selected)
        v.addWidget(self.list, 1)

    # ------------------------------------------------------------------
    def set_commands(self, commands: list[dict]):
        self.commands = commands
        self._filter("")

    # ------------------------------------------------------------------
    def paintEvent(self, event):
        # Sfondo oscurato (effetto "blur" simulato con velo nero)
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0, 0, 0, 160))

    def resizeEvent(self, event):
        # Centra la box
        if self.parent():
            self.setGeometry(self.parent().rect())
        box_h = min(420, max(220, self.list.sizeHintForRow(0) * 8 + 80))
        self.box.setFixedHeight(box_h)
        self.box.move((self.width() - self.box.width()) // 2,
                      max(80, self.height() // 4))

    # ------------------------------------------------------------------
    def open(self):
        if self.parent():
            self.setGeometry(self.parent().rect())
        self.show()
        self.raise_()
        self.input.clear()
        self.input.setFocus()

    def keyPressEvent(self, e: QKeyEvent):
        if e.key() == Qt.Key.Key_Escape:
            self.hide()
            return
        if e.key() in (Qt.Key.Key_Down,):
            row = min(self.list.count() - 1, self.list.currentRow() + 1)
            self.list.setCurrentRow(row)
            return
        if e.key() in (Qt.Key.Key_Up,):
            row = max(0, self.list.currentRow() - 1)
            self.list.setCurrentRow(row)
            return
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._run_selected()
            return
        super().keyPressEvent(e)

    # ------------------------------------------------------------------
    def _filter(self, text: str):
        text = text.lower().strip()
        self.list.clear()
        for cmd in self.commands:
            title = cmd.get("title", "")
            if text and text not in title.lower() and \
               text not in cmd.get("id", "").lower():
                continue
            it = QListWidgetItem(title)
            it.setData(Qt.ItemDataRole.UserRole, cmd["id"])
            it.setSizeHint(QSize(0, 32))
            self.list.addItem(it)
        if self.list.count():
            self.list.setCurrentRow(0)

    def _run_selected(self, *_):
        it = self.list.currentItem()
        if not it:
            return
        cmd_id = it.data(Qt.ItemDataRole.UserRole)
        self.hide()
        self.commandExecuted.emit(cmd_id)
