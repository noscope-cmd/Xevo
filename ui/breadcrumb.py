# =============================================================================
# Xevo — Breadcrumb Bar
# Sotto la tab bar: mostra il percorso del file corrente come segmenti
# cliccabili separati da " / ". Stile minimal Xevo.
# =============================================================================
import os
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QWidget, QHBoxLayout, QLabel, QPushButton

from ui.theme import current_theme


class Breadcrumb(QWidget):
    """Barra delle briciole di pane."""

    segmentClicked = pyqtSignal(str)  # path del segmento

    def __init__(self, parent=None):
        super().__init__(parent)
        t = current_theme()
        self.setStyleSheet(
            f"background: {t['bg_main']}; "
            f"border-bottom: 1px solid {t['border']};")
        self.setFixedHeight(24)
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(10, 0, 10, 0)
        self._layout.setSpacing(4)
        self._layout.addStretch(1)
        self._root: str | None = None
        self.set_path(None)

    def set_root(self, root: str | None):
        self._root = root

    # ------------------------------------------------------------------
    def set_path(self, path: str | None):
        """Aggiorna i segmenti in base al path corrente."""
        # Pulisci layout
        while self._layout.count():
            it = self._layout.takeAt(0)
            w = it.widget()
            if w:
                w.deleteLater()

        t = current_theme()
        if not path:
            empty = QLabel("workspace")
            empty.setStyleSheet(f"color: {t['text_secondary']}; font-size: 11px;")
            self._layout.addWidget(empty)
            self._layout.addStretch(1)
            return

        # Calcola segmenti relativi al root (se possibile)
        try:
            if self._root and path.startswith(self._root):
                rel = os.path.relpath(path, self._root)
                base = os.path.basename(self._root) or self._root
                parts = [base] + rel.replace("\\", "/").split("/")
            else:
                parts = path.replace("\\", "/").split("/")
        except ValueError:
            parts = path.replace("\\", "/").split("/")

        # Aggiungi pulsantini
        accumulated = self._root or ""
        for i, segment in enumerate(parts):
            if i > 0:
                sep = QLabel("/")
                sep.setStyleSheet(f"color: {t['text_secondary']}; padding: 0 2px;")
                self._layout.addWidget(sep)
                if accumulated:
                    accumulated = os.path.join(accumulated, segment)
                else:
                    accumulated = segment
            else:
                accumulated = self._root or segment

            btn = QPushButton(segment)
            btn.setFlat(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            is_last = (i == len(parts) - 1)
            color = t["accent"] if is_last else t["text_secondary"]
            btn.setStyleSheet(
                f"QPushButton {{ background: transparent; "
                f"color: {color}; border: none; padding: 0 2px; "
                f"font-size: 11px; }}"
                f"QPushButton:hover {{ color: {t['accent']}; }}")
            btn.clicked.connect(lambda _, p=accumulated: self.segmentClicked.emit(p))
            self._layout.addWidget(btn)

        self._layout.addStretch(1)
