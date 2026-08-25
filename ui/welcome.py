# =============================================================================
# Xevo — Welcome / Recent Files Screen
# Mostrata quando non c'è nessuna tab aperta.
# Logo Xevo grande, lista dei file recenti, link "Open Folder" / "New File".
# =============================================================================
import os
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QPainter, QColor
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QPushButton, QGridLayout, QFrame, QScrollArea)

from ui.theme import current_theme
from core.file_manager import get_recent_files


class WelcomeScreen(QWidget):
    """Schermata di benvenuto."""

    openFileRequested = pyqtSignal(str)
    openFolderRequested = pyqtSignal()
    newFileRequested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        t = current_theme()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        # ScrollArea per supportare schermi piccoli
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(f"QScrollArea {{ border: none; background: {t['bg_main']}; }}")
        outer.addWidget(scroll)

        body = QWidget()
        scroll.setWidget(body)
        v = QVBoxLayout(body)
        v.setContentsMargins(60, 50, 60, 50)
        v.setSpacing(18)

        # Logo grande
        logo = _LogoPainter(size=120)
        logo_wrap = QHBoxLayout()
        logo_wrap.addStretch(1)
        logo_wrap.addWidget(logo)
        logo_wrap.addStretch(1)
        v.addLayout(logo_wrap)

        # Titolo
        title = QLabel("XEVO")
        f = QFont("Inter", 26)
        f.setWeight(QFont.Weight.Light)
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 14)
        title.setFont(f)
        title.setStyleSheet(f"color: {t['text_primary']};")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(title)

        subtitle = QLabel("A square, modern code editor.")
        subtitle.setStyleSheet(
            f"color: {t['text_secondary']}; font-size: 13px;")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(subtitle)

        v.addSpacing(20)

        # Azioni rapide (grid)
        actions_grid = QGridLayout()
        actions_grid.setHorizontalSpacing(10)
        actions_grid.setVerticalSpacing(10)

        new_file_btn = self._make_card_btn("NEW FILE",
                                           "Create an empty file (Ctrl+N)")
        new_file_btn.clicked.connect(self.newFileRequested)
        actions_grid.addWidget(new_file_btn, 0, 0)

        open_folder_btn = self._make_card_btn("OPEN FOLDER",
                                              "Open a project folder")
        open_folder_btn.clicked.connect(self.openFolderRequested)
        actions_grid.addWidget(open_folder_btn, 0, 1)

        v.addLayout(actions_grid)

        # Sezione "Recent files"
        recents = get_recent_files()[:10]
        title2 = QLabel("RECENT FILES")
        title2.setStyleSheet(
            f"color: {t['text_secondary']}; font-size: 11px; "
            f"letter-spacing: 2px; padding-top: 24px;")
        v.addWidget(title2)

        if not recents:
            empty = QLabel("  No recent files yet — open a folder or create one.")
            empty.setStyleSheet(
                f"color: {t['text_secondary']}; font-size: 12px; padding: 8px 0;")
            v.addWidget(empty)
        else:
            grid = QGridLayout()
            grid.setHorizontalSpacing(10)
            grid.setVerticalSpacing(8)
            for i, p in enumerate(recents):
                card = self._make_recent_card(p)
                grid.addWidget(card, i // 2, i % 2)
            v.addLayout(grid)

        v.addStretch(1)

    # ------------------------------------------------------------------
    def _make_card_btn(self, title: str, desc: str) -> QPushButton:
        t = current_theme()
        btn = QPushButton()
        btn.setMinimumHeight(70)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet(
            f"QPushButton {{ background: {t['bg_secondary']}; "
            f"border: 1px solid {t['border']}; text-align: left; "
            f"padding: 12px 16px; color: {t['text_primary']}; }}"
            f"QPushButton:hover {{ border: 1px solid {t['accent']}; "
            f"color: {t['accent']}; }}")
        btn.setText(f"{title}\n{desc}")
        return btn

    def _make_recent_card(self, path: str) -> QPushButton:
        t = current_theme()
        name = os.path.basename(path)
        folder = os.path.dirname(path)
        btn = QPushButton(f"{name}\n{folder}")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setMinimumHeight(56)
        btn.setStyleSheet(
            f"QPushButton {{ background: {t['bg_panel']}; "
            f"border: 1px solid {t['border']}; text-align: left; "
            f"padding: 10px 14px; color: {t['text_primary']}; "
            f"font-size: 12px; }}"
            f"QPushButton:hover {{ border: 1px solid {t['accent']}; "
            f"color: {t['accent']}; }}")
        btn.clicked.connect(lambda _, p=path: self.openFileRequested.emit(p))
        return btn


# ---------------------------------------------------------------------------
# Mini renderer del logo (X + scritta XEVO) per la welcome
# ---------------------------------------------------------------------------
class _LogoPainter(QWidget):
    def __init__(self, size: int = 120):
        super().__init__()
        self.setFixedSize(size, size)
        self._size = size

    def paintEvent(self, event):
        p = QPainter(self)
        s = self._size
        p.fillRect(self.rect(), QColor("#000000"))
        # Bordo accent sottile
        p.setPen(QColor("#00FF88"))
        p.drawRect(0, 0, s - 1, s - 1)
        # X bianca
        cx = s // 2
        half = int(s * 0.28)
        bar = max(3, s // 14)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#FFFFFF"))
        p.save()
        p.translate(cx, cx)
        p.rotate(45)
        p.drawRect(-bar // 2, -half, bar, half * 2)
        p.rotate(-90)
        p.drawRect(-bar // 2, -half, bar, half * 2)
        p.restore()
