# =============================================================================
# Xevo — Custom Title Bar (no native titlebar)
# Implementa: logo Xevo 24x24, menu File/Edit/View/Terminal/Help, drag finestra,
# pulsanti Minimize/Maximize/Close.
# =============================================================================
from PyQt6.QtCore import Qt, QPoint, pyqtSignal, QRect
from PyQt6.QtGui import QPainter, QColor, QFont, QMouseEvent, QAction
from PyQt6.QtWidgets import (QWidget, QHBoxLayout, QLabel, QMenuBar, QPushButton,
                             QSizePolicy, QMenu)

from ui.theme import current_theme


# ---------------------------------------------------------------------------
# Logo Xevo "mini" (24x24) disegnato a runtime
# ---------------------------------------------------------------------------
class MiniLogo(QWidget):
    """Logo Xevo piccolo (X bianca su sfondo nero, quadrato)."""

    def __init__(self, size: int = 24):
        super().__init__()
        self.setFixedSize(size, size)

    def paintEvent(self, _):
        p = QPainter(self)
        s = self.width()
        p.fillRect(self.rect(), QColor("#000000"))
        p.setPen(QColor("#00FF88"))
        p.drawRect(0, 0, s - 1, s - 1)
        cx = s // 2
        half = int(s * 0.30)
        bar = max(2, s // 10)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#FFFFFF"))
        p.save()
        p.translate(cx, cx)
        p.rotate(45)
        p.drawRect(-bar // 2, -half, bar, half * 2)
        p.rotate(-90)
        p.drawRect(-bar // 2, -half, bar, half * 2)
        p.restore()


# ---------------------------------------------------------------------------
# Title bar custom
# ---------------------------------------------------------------------------
class XevoTitleBar(QWidget):
    """Title bar custom con menu integrato e pulsanti finestra."""

    minimizeRequested = pyqtSignal()
    maximizeRequested = pyqtSignal()
    closeRequested = pyqtSignal()

    def __init__(self, parent_window):
        super().__init__(parent_window)
        self._window = parent_window
        self.setFixedHeight(32)
        t = current_theme()
        self.setStyleSheet(
            f"background-color: {t['bg_titlebar']}; "
            f"color: {t['text_primary']};")

        h = QHBoxLayout(self)
        h.setContentsMargins(6, 0, 0, 0)
        h.setSpacing(6)

        # Logo
        h.addWidget(MiniLogo(20))

        # Etichetta XEVO
        self.title_label = QLabel("XEVO")
        f = QFont("Inter", 9)
        f.setWeight(QFont.Weight.DemiBold)
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 2)
        self.title_label.setFont(f)
        self.title_label.setStyleSheet(f"color: {t['text_primary']};")
        h.addWidget(self.title_label)

        # Menubar
        self.menubar = QMenuBar()
        self.menubar.setStyleSheet(
            f"QMenuBar {{ background: transparent; color: {t['text_primary']}; }}"
            f"QMenuBar::item {{ background: transparent; padding: 4px 8px; }}"
            f"QMenuBar::item:selected {{ background: {t['bg_secondary']}; "
            f"color: {t['accent']}; }}")
        self.menubar.setNativeMenuBar(False)
        h.addWidget(self.menubar)

        h.addStretch(1)

        # Pulsanti finestra (─ □ ×)
        self.min_btn = self._make_btn("─", t["text_primary"], t["bg_secondary"])
        self.max_btn = self._make_btn("□", t["text_primary"], t["bg_secondary"])
        self.close_btn = self._make_btn("×", t["text_primary"], t["close_hover"])
        self.min_btn.clicked.connect(self.minimizeRequested)
        self.max_btn.clicked.connect(self.maximizeRequested)
        self.close_btn.clicked.connect(self.closeRequested)
        h.addWidget(self.min_btn)
        h.addWidget(self.max_btn)
        h.addWidget(self.close_btn)

        # Stato per drag
        self._drag_pos: QPoint | None = None

    def _make_btn(self, text: str, color: str, hover_bg: str) -> QPushButton:
        btn = QPushButton(text)
        btn.setFixedSize(44, 32)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {color}; "
            f"border: none; font-size: 14px; }}"
            f"QPushButton:hover {{ background: {hover_bg}; color: #FFFFFF; }}")
        return btn

    # ------------------------------------------------------------------
    def set_title(self, text: str):
        self.title_label.setText(text)

    # ------------------------------------------------------------------
    # Drag della finestra: click & trascina dalla titlebar
    # ------------------------------------------------------------------
    def mousePressEvent(self, e: QMouseEvent):
        if e.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = e.globalPosition().toPoint() - \
                self._window.frameGeometry().topLeft()
            e.accept()

    def mouseMoveEvent(self, e: QMouseEvent):
        if self._drag_pos is not None and (e.buttons() & Qt.MouseButton.LeftButton):
            if self._window.isMaximized():
                # Esci dal massimizzato per poter trascinare
                self._window.showNormal()
                self._drag_pos = QPoint(self.width() // 2, self.height() // 2)
            self._window.move(e.globalPosition().toPoint() - self._drag_pos)
            e.accept()

    def mouseReleaseEvent(self, e: QMouseEvent):
        self._drag_pos = None

    def mouseDoubleClickEvent(self, e: QMouseEvent):
        # Doppio click: toggle massimizzato
        self.maximizeRequested.emit()
