# =============================================================================
# Xevo — Status Bar
# Mostra: [● Lingua] [Ln X, Col Y] [Encoding] [EOL] [Tab/Spazi]
# A destra: [Branch git] [XEVO v1.0]
# =============================================================================
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap, QColor, QPainter
from PyQt6.QtWidgets import QStatusBar, QLabel, QWidget, QHBoxLayout

from ui.theme import current_theme


class XevoStatusBar(QStatusBar):
    """Status bar custom di Xevo (geometria quadrata, sfondo #050505)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSizeGripEnabled(False)
        t = current_theme()
        self.setStyleSheet(
            f"QStatusBar {{ background-color: {t['bg_statusbar']}; "
            f"color: {t['text_secondary']}; border-top: 1px solid {t['border']}; "
            f"font-size: 11px; }}"
            f"QStatusBar::item {{ border: none; }}"
            f"QLabel {{ color: {t['text_secondary']}; padding: 2px 8px; }}"
        )

        # ----- Lato sinistro: indicatore lingua + posizione cursore -----
        self.lang_icon = QLabel()
        self.lang_icon.setFixedSize(10, 10)
        self.lang_label = QLabel("Plain Text")

        wrap_lang = QWidget()
        h = QHBoxLayout(wrap_lang)
        h.setContentsMargins(8, 0, 8, 0)
        h.setSpacing(6)
        h.addWidget(self.lang_icon)
        h.addWidget(self.lang_label)
        self.addWidget(wrap_lang)

        self.pos_label = QLabel("Ln 1, Col 1")
        self.addWidget(self.pos_label)

        self.enc_label = QLabel("UTF-8")
        self.addWidget(self.enc_label)

        self.eol_label = QLabel("LF")
        self.addWidget(self.eol_label)

        self.indent_label = QLabel("Spaces: 4")
        self.addWidget(self.indent_label)

        # ----- Lato destro -----
        self.branch_label = QLabel("")
        self.addPermanentWidget(self.branch_label)

        self.version_label = QLabel("XEVO v1.0")
        self.version_label.setStyleSheet(
            f"color: {t['accent']}; font-weight: bold; padding: 2px 8px;")
        self.addPermanentWidget(self.version_label)

    # ------------------------------------------------------------------
    def set_language(self, name: str, bg_color: str = "#333333"):
        """Aggiorna indicatore lingua (colorato)."""
        pm = QPixmap(10, 10)
        pm.fill(QColor(bg_color))
        self.lang_icon.setPixmap(pm)
        self.lang_label.setText(name)

    def set_position(self, line: int, col: int):
        self.pos_label.setText(f"Ln {line}, Col {col}")

    def set_encoding(self, enc: str):
        self.enc_label.setText(enc.upper())

    def set_eol(self, eol: str):
        self.eol_label.setText(eol)

    def set_branch(self, branch: str | None):
        if branch:
            self.branch_label.setText(f"  {branch} ")
            t = current_theme()
            self.branch_label.setStyleSheet(
                f"color: {t['accent_secondary']}; padding: 2px 8px;")
        else:
            self.branch_label.setText("")
