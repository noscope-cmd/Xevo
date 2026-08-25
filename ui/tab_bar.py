# =============================================================================
# Xevo — Tab Bar custom
# QTabWidget personalizzato:
#   - Icona linguaggio a sinistra del nome
#   - Indicatore ● per file modificato
#   - Pulsante chiudi (×) per tab
#   - Tab attiva con bordo SUPERIORE 2px solid #00FF88
#   - Movable (drag per riordinare)
# =============================================================================
import os
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QTabWidget, QTabBar

from ui.theme import current_theme
from assets.icons.registry import make_icon, get_language_info


class XevoTabBar(QTabBar):
    """QTabBar quadrata con drag-to-reorder."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMovable(True)
        self.setTabsClosable(True)
        self.setExpanding(False)
        self.setUsesScrollButtons(True)
        self.setDrawBase(False)


class XevoTabWidget(QTabWidget):
    """Contenitore tab Xevo."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTabBar(XevoTabBar(self))
        self.setDocumentMode(True)
        self.setMovable(True)
        self.setTabsClosable(True)
        self.apply_theme()

    # ------------------------------------------------------------------
    def apply_theme(self):
        t = current_theme()
        self.setStyleSheet(f"""
            QTabWidget::pane {{
                border: none;
                background: {t['bg_main']};
                top: 0px;
            }}
            QTabBar {{
                background: {t['bg_secondary']};
                border-bottom: 1px solid {t['border']};
            }}
            QTabBar::tab {{
                background: {t['bg_secondary']};
                color: {t['text_secondary']};
                padding: 6px 14px;
                margin: 0;
                border: none;
                border-right: 1px solid {t['border']};
                border-top: 2px solid transparent;
                min-width: 100px;
                font-size: 12px;
            }}
            QTabBar::tab:hover {{
                background: {t['bg_panel']};
                color: {t['text_primary']};
            }}
            QTabBar::tab:selected {{
                background: {t['bg_main']};
                color: {t['text_primary']};
                border-top: 2px solid {t['accent']};
            }}
            QTabBar::close-button {{
                image: none;
                subcontrol-position: right;
                width: 14px;
                height: 14px;
            }}
            QTabBar::close-button:hover {{
                background: {t['close_hover']};
            }}
        """)

    # ------------------------------------------------------------------
    def add_editor_tab(self, widget, file_path: str = "", title: str = None):
        """Aggiunge una tab editor con icona linguaggio e titolo."""
        if title is None:
            title = os.path.basename(file_path) if file_path else "Untitled"
        if file_path:
            icon = make_icon(file_path, size=14)
        else:
            icon = QIcon()
        idx = self.addTab(widget, icon, title)
        self.setTabToolTip(idx, file_path or title)
        self.setCurrentIndex(idx)
        return idx

    def mark_modified(self, index: int, modified: bool):
        """Aggiunge/rimuove il puntino ● a sinistra del nome tab."""
        text = self.tabText(index)
        clean = text.lstrip("● ").strip()
        if modified:
            self.setTabText(index, f"● {clean}")
        else:
            self.setTabText(index, clean)
