# =============================================================================
# Xevo — Registry icone linguaggio
# Mappa estensioni file -> modulo icona e fornisce factory per QIcon/QPixmap.
# Le icone sono GENERATE PROGRAMMATICAMENTE come SVG inline (quadrate, 20x20).
# =============================================================================
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QColor, QFont, QImage
from PyQt6.QtCore import Qt, QByteArray, QRect

from . import (
    lang_python, lang_js, lang_ts, lang_html, lang_css,
    lang_cpp, lang_java, lang_rust, lang_go,
    lang_json, lang_md, lang_default,
)


# Mappa estensione -> (modulo, nome linguaggio)
EXTENSION_MAP = {
    ".py":   (lang_python, "Python"),
    ".pyw":  (lang_python, "Python"),
    ".js":   (lang_js,     "JavaScript"),
    ".mjs":  (lang_js,     "JavaScript"),
    ".cjs":  (lang_js,     "JavaScript"),
    ".ts":   (lang_ts,     "TypeScript"),
    ".tsx":  (lang_ts,     "TypeScript"),
    ".html": (lang_html,   "HTML"),
    ".htm":  (lang_html,   "HTML"),
    ".css":  (lang_css,    "CSS"),
    ".scss": (lang_css,    "SCSS"),
    ".cpp":  (lang_cpp,    "C++"),
    ".cc":   (lang_cpp,    "C++"),
    ".cxx":  (lang_cpp,    "C++"),
    ".hpp":  (lang_cpp,    "C++"),
    ".h":    (lang_cpp,    "C/C++"),
    ".c":    (lang_cpp,    "C"),
    ".java": (lang_java,   "Java"),
    ".rs":   (lang_rust,   "Rust"),
    ".go":   (lang_go,     "Go"),
    ".json": (lang_json,   "JSON"),
    ".md":   (lang_md,     "Markdown"),
    ".markdown": (lang_md, "Markdown"),
}


def get_language_info(file_path: str):
    """Ritorna (modulo_icona, nome_linguaggio) dato un path file."""
    import os
    ext = os.path.splitext(file_path)[1].lower()
    if ext in EXTENSION_MAP:
        return EXTENSION_MAP[ext]
    return (lang_default, "Plain Text")


def build_svg(bg: str, fg: str, label: str, size: int = 20) -> str:
    """Costruisce una stringa SVG quadrata con label centrata."""
    # Adattiamo la dimensione del font in base alla lunghezza della label
    font_size = 11 if len(label) <= 2 else 9
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">
  <rect x="0" y="0" width="{size}" height="{size}" fill="{bg}"/>
  <text x="50%" y="55%" text-anchor="middle" dominant-baseline="middle"
        font-family="Segoe UI, Inter, Arial, sans-serif" font-weight="700"
        font-size="{font_size}" fill="{fg}">{label}</text>
</svg>"""


def make_pixmap(module, size: int = 20) -> QPixmap:
    """Crea un QPixmap dall'icona definita dal modulo linguaggio.

    Disegniamo direttamente con QPainter per garantire compatibilità
    anche senza supporto SVG attivo.
    """
    pm = QPixmap(size, size)
    pm.fill(QColor(module.BG))
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
    painter.setPen(QColor(module.FG))
    label = module.LABEL
    font = QFont("Segoe UI", 8 if len(label) > 2 else 9)
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(QRect(0, 0, size, size),
                     Qt.AlignmentFlag.AlignCenter, label)
    painter.end()
    return pm


def make_icon(file_path: str, size: int = 20) -> QIcon:
    """Ritorna un QIcon adatto al file dato."""
    module, _ = get_language_info(file_path)
    return QIcon(make_pixmap(module, size))


def make_folder_icon(size: int = 20, opened: bool = False) -> QIcon:
    """Disegna una piccola icona cartella quadrata stile Xevo."""
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
    color = QColor("#00FF88") if opened else QColor("#888888")
    painter.setPen(color)
    painter.setBrush(QColor("#1A1A1A"))
    # Corpo cartella quadrato
    painter.drawRect(2, 5, size - 4, size - 8)
    painter.drawRect(2, 3, 8, 3)  # piccolo tab in cima
    painter.end()
    return QIcon(pm)


def make_indicator_pixmap(module, size: int = 10) -> QPixmap:
    """Piccolo quadratino colorato (usato in statusbar)."""
    pm = QPixmap(size, size)
    pm.fill(QColor(module.BG))
    return pm
