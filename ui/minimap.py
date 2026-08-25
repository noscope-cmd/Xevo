# =============================================================================
# Xevo — Minimap
# Versione "pixel" del codice nell'editor, in un pannello stretto a destra.
# Mostra anche un rettangolo del viewport corrente.
# =============================================================================
from PyQt6.QtCore import Qt, QRect, QTimer
from PyQt6.QtGui import QPainter, QColor, QFont, QPen
from PyQt6.QtWidgets import QWidget

from ui.theme import current_theme


class XevoMinimap(QWidget):
    """Minimap che renderizza il testo dell'editor in piccolo."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(100)
        self._editor = None
        # Aggiornamento ritardato (per evitare repaint troppo frequenti)
        self._update_timer = QTimer(self)
        self._update_timer.setSingleShot(True)
        self._update_timer.setInterval(80)
        self._update_timer.timeout.connect(self.update)

    # ------------------------------------------------------------------
    def attach(self, editor):
        """Collega questa minimap a un XevoEditor."""
        if self._editor is editor:
            return
        # Disconnetti il precedente
        if self._editor is not None:
            try:
                self._editor.textChanged.disconnect(self._schedule)
                self._editor.verticalScrollBar().valueChanged.disconnect(self._schedule)
            except TypeError:
                pass
        self._editor = editor
        if editor is not None:
            editor.textChanged.connect(self._schedule)
            editor.verticalScrollBar().valueChanged.connect(self._schedule)
        self.update()

    def _schedule(self, *_):
        self._update_timer.start()

    # ------------------------------------------------------------------
    def paintEvent(self, event):
        t = current_theme()
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(t["bg_panel"]))

        if self._editor is None:
            p.setPen(QColor(t["text_secondary"]))
            f = QFont("Inter", 8)
            p.setFont(f)
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "MINIMAP")
            return

        # Renderizza il testo in piccolo: ogni riga è un blocco di pixel
        text = self._editor.toPlainText()
        lines = text.splitlines() or [""]
        line_h = 2  # altezza riga in minimap
        max_visible_lines = max(1, self.height() // line_h)

        # Determina la prima riga visibile in minimap
        # (segue lo scroll dell'editor)
        first_block = self._editor.firstVisibleBlock().blockNumber()
        total = len(lines)
        if total <= max_visible_lines:
            start = 0
        else:
            # Centra il viewport intorno al blocco visibile
            visible_count = self._editor.viewport().height() // \
                max(1, self._editor.fontMetrics().height())
            start = max(0, min(total - max_visible_lines,
                               first_block - visible_count))

        # Disegna le righe
        p.setPen(Qt.PenStyle.NoPen)
        char_w = 1  # larghezza "carattere" in minimap
        max_chars = (self.width() - 6) // char_w
        for i in range(max_visible_lines):
            idx = start + i
            if idx >= total:
                break
            line = lines[idx]
            y = i * line_h
            # Colora le porzioni in base alla presenza di codice
            x = 3
            for ch in line[:max_chars]:
                if ch == " ":
                    x += char_w
                    continue
                if ch == "\t":
                    x += char_w * 4
                    continue
                color = t["text_secondary"]
                if ch.isalpha():
                    color = t["text_primary"]
                elif ch in "(){}[]":
                    color = t["accent"]
                elif ch in "#/'\"":
                    color = t["syn_comment"]
                p.fillRect(x, y, char_w, line_h - 1, QColor(color))
                x += char_w

        # Rettangolo viewport
        if total > 0:
            visible_count = self._editor.viewport().height() // \
                max(1, self._editor.fontMetrics().height())
            vp_top = (first_block - start) * line_h
            vp_h = visible_count * line_h
            pen = QPen(QColor(t["accent"]))
            pen.setWidth(1)
            p.setPen(pen)
            p.setBrush(QColor(0, 255, 136, 25))
            p.drawRect(QRect(0, vp_top, self.width() - 1,
                             min(vp_h, self.height() - vp_top - 1)))
