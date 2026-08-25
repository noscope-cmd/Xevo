# =============================================================================
# Xevo — Sistema temi/colori
# Definisce i due temi: "Xevo Noir" (dark) e "Xevo Frost" (light).
# Espone una funzione `apply_theme()` che genera lo stylesheet QSS globale
# rispettando la filosofia di design: geometria QUADRATA, niente border-radius.
# =============================================================================


# ---------------------------------------------------------------------------
# Palette colori — Xevo Noir (default DARK)
# ---------------------------------------------------------------------------
XEVO_NOIR = {
    "name":             "Xevo Noir",
    "bg_main":          "#0A0A0A",
    "bg_secondary":     "#111111",
    "bg_panel":         "#0F0F0F",
    "bg_titlebar":      "#070707",
    "bg_statusbar":     "#050505",
    "accent":           "#00FF88",
    "accent_secondary": "#0088FF",
    "accent_warning":   "#FF6B00",
    "text_primary":     "#E8E8E8",
    "text_secondary":   "#666666",
    "border":           "#1E1E1E",
    "selection":        "#00FF8830",
    "line_highlight":   "#141414",
    "cursor":           "#00FF88",
    "close_hover":      "#FF4444",

    # Colori syntax highlighting
    "syn_keyword":      "#FF6B6B",
    "syn_string":       "#98FF98",
    "syn_comment":      "#444444",
    "syn_number":       "#FFB347",
    "syn_function":     "#87CEEB",
    "syn_class":        "#DDA0DD",
    "syn_operator":     "#00FF88",
    "syn_default":      "#E8E8E8",
}


# ---------------------------------------------------------------------------
# Palette colori — Xevo Frost (LIGHT)
# ---------------------------------------------------------------------------
XEVO_FROST = {
    "name":             "Xevo Frost",
    "bg_main":          "#F5F5F5",
    "bg_secondary":     "#EDEDED",
    "bg_panel":         "#FAFAFA",
    "bg_titlebar":      "#E8E8E8",
    "bg_statusbar":     "#DDDDDD",
    "accent":           "#007ACC",
    "accent_secondary": "#00AA88",
    "accent_warning":   "#D87000",
    "text_primary":     "#1A1A1A",
    "text_secondary":   "#777777",
    "border":           "#CCCCCC",
    "selection":        "#007ACC30",
    "line_highlight":   "#E0E8F0",
    "cursor":           "#007ACC",
    "close_hover":      "#E04040",

    "syn_keyword":      "#A31515",
    "syn_string":       "#0F7B0F",
    "syn_comment":      "#808080",
    "syn_number":       "#B25000",
    "syn_function":     "#1E6FB8",
    "syn_class":        "#7A3DA0",
    "syn_operator":     "#007ACC",
    "syn_default":      "#1A1A1A",
}


THEMES = {
    "xevo_noir":  XEVO_NOIR,
    "xevo_frost": XEVO_FROST,
}


_CURRENT_THEME_KEY = "xevo_noir"


def current_theme() -> dict:
    """Ritorna il dizionario del tema attivo."""
    return THEMES[_CURRENT_THEME_KEY]


def set_theme(key: str):
    """Cambia il tema attivo (chiave: 'xevo_noir' o 'xevo_frost')."""
    global _CURRENT_THEME_KEY
    if key in THEMES:
        _CURRENT_THEME_KEY = key


def build_stylesheet(theme: dict) -> str:
    """Costruisce lo stylesheet QSS globale dell'applicazione."""
    t = theme
    return f"""
    /* ===== Stylesheet globale Xevo — geometria QUADRATA ===== */
    QWidget {{
        background-color: {t['bg_main']};
        color: {t['text_primary']};
        font-family: "Inter", "Segoe UI Variable", "Segoe UI", sans-serif;
        font-size: 12px;
        border-radius: 0px;
    }}

    QMainWindow, QDialog {{
        background-color: {t['bg_main']};
    }}

    /* --- Tooltip --- */
    QToolTip {{
        background-color: {t['bg_secondary']};
        color: {t['text_primary']};
        border: 1px solid {t['accent']};
        padding: 4px 8px;
    }}

    /* --- Menu --- */
    QMenuBar {{
        background-color: {t['bg_titlebar']};
        color: {t['text_primary']};
        border: none;
        padding: 2px 4px;
    }}
    QMenuBar::item {{
        background: transparent;
        padding: 4px 10px;
    }}
    QMenuBar::item:selected {{
        background-color: {t['bg_secondary']};
        color: {t['accent']};
    }}
    QMenu {{
        background-color: {t['bg_panel']};
        border: 1px solid {t['border']};
        padding: 4px 0;
    }}
    QMenu::item {{
        padding: 5px 24px;
    }}
    QMenu::item:selected {{
        background-color: {t['bg_secondary']};
        color: {t['accent']};
    }}
    QMenu::separator {{
        height: 1px;
        background: {t['border']};
        margin: 4px 0;
    }}

    /* --- Scrollbar quadrata --- */
    QScrollBar:vertical {{
        background: {t['bg_main']};
        width: 10px;
        border: none;
    }}
    QScrollBar::handle:vertical {{
        background: {t['border']};
        min-height: 20px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {t['accent']};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    QScrollBar:horizontal {{
        background: {t['bg_main']};
        height: 10px;
        border: none;
    }}
    QScrollBar::handle:horizontal {{
        background: {t['border']};
        min-width: 20px;
    }}
    QScrollBar::handle:horizontal:hover {{
        background: {t['accent']};
    }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
        width: 0px;
    }}

    /* --- TreeView (sidebar) --- */
    QTreeView, QTreeWidget {{
        background-color: {t['bg_panel']};
        border: none;
        outline: 0;
        color: {t['text_primary']};
        show-decoration-selected: 1;
    }}
    QTreeView::item, QTreeWidget::item {{
        padding: 3px 2px;
        border-left: 2px solid transparent;
    }}
    QTreeView::item:hover, QTreeWidget::item:hover {{
        background-color: {t['accent']}18;
        border-left: 2px solid {t['accent']};
    }}
    QTreeView::item:selected, QTreeWidget::item:selected {{
        background-color: {t['accent']}25;
        border-left: 2px solid {t['accent']};
        color: {t['text_primary']};
    }}

    /* --- PushButton --- */
    QPushButton {{
        background-color: {t['bg_secondary']};
        border: 1px solid {t['border']};
        padding: 4px 10px;
        color: {t['text_primary']};
    }}
    QPushButton:hover {{
        border: 1px solid {t['accent']};
        color: {t['accent']};
    }}
    QPushButton:pressed {{
        background-color: {t['bg_panel']};
    }}

    /* --- LineEdit --- */
    QLineEdit {{
        background-color: {t['bg_secondary']};
        border: 1px solid {t['border']};
        padding: 4px 6px;
        color: {t['text_primary']};
        selection-background-color: {t['accent']}40;
    }}
    QLineEdit:focus {{
        border: 1px solid {t['accent']};
    }}

    /* --- Splitter --- */
    QSplitter::handle {{
        background-color: {t['border']};
    }}
    QSplitter::handle:horizontal {{
        width: 1px;
    }}
    QSplitter::handle:vertical {{
        height: 1px;
    }}

    /* --- HeaderView --- */
    QHeaderView::section {{
        background-color: {t['bg_secondary']};
        color: {t['text_secondary']};
        padding: 4px;
        border: none;
        border-right: 1px solid {t['border']};
        text-transform: uppercase;
        font-size: 11px;
    }}
    """


def apply_theme(app, key: str = None):
    """Applica un tema all'applicazione. Se `key` è None usa quello corrente."""
    if key:
        set_theme(key)
    qss = build_stylesheet(current_theme())
    app.setStyleSheet(qss)
