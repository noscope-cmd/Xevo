# =============================================================================
# Xevo — Editor di codice
# Implementa:
#   - QPlainTextEdit personalizzato (XevoEditor)
#   - Gutter con numeri di riga (LineNumberArea)
#   - Evidenziazione riga corrente
#   - Auto-indent e auto-close brackets
#   - Tab = 4 spazi
#   - Hook per syntax highlighter (vedi core.syntax.highlighter)
# =============================================================================
from PyQt6.QtCore import Qt, QRect, QSize, QPoint, pyqtSignal
from PyQt6.QtGui import (QColor, QPainter, QTextFormat, QFont, QTextCursor,
                         QKeyEvent, QFontMetrics, QTextOption)
from PyQt6.QtWidgets import QPlainTextEdit, QWidget, QTextEdit

from ui.theme import current_theme
from core.syntax.highlighter import build_highlighter_for_path


# ---------------------------------------------------------------------------
# Gutter dei numeri di riga
# ---------------------------------------------------------------------------
class LineNumberArea(QWidget):
    """Pannello sinistro per disegnare i numeri di riga."""

    def __init__(self, editor):
        super().__init__(editor)
        self._editor = editor

    def sizeHint(self) -> QSize:
        return QSize(self._editor.line_number_area_width(), 0)

    def paintEvent(self, event):
        self._editor.line_number_area_paint(event)


# ---------------------------------------------------------------------------
# Editor principale
# ---------------------------------------------------------------------------
AUTO_CLOSE_PAIRS = {"(": ")", "[": "]", "{": "}", '"': '"', "'": "'"}


class XevoEditor(QPlainTextEdit):
    """Editor di testo con gutter, highlight riga, auto-indent, auto-bracket."""

    cursorPositionChangedDetailed = pyqtSignal(int, int)  # line, col

    def __init__(self, parent=None, file_path: str = ""):
        super().__init__(parent)
        self.file_path = file_path
        self._highlighter = None
        self._modified = False

        # Font monospaziato Xevo
        font = QFont("JetBrains Mono", 11)
        font.setStyleHint(QFont.StyleHint.Monospace)
        font.setFixedPitch(True)
        self.setFont(font)

        # Tab = 4 spazi (calcoliamo larghezza in pixel)
        fm = QFontMetrics(font)
        self.setTabStopDistance(4 * fm.horizontalAdvance(" "))

        # Word wrap disattivo per default (più adatto al codice)
        self.setWordWrapMode(QTextOption.WrapMode.NoWrap)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)

        # Crea gutter dei numeri di riga
        self.line_number_area = LineNumberArea(self)

        # Segnali per aggiornare gutter e highlight riga
        self.blockCountChanged.connect(self._update_line_area_width)
        self.updateRequest.connect(self._on_update_request)
        self.cursorPositionChanged.connect(self._highlight_current_line)
        self.cursorPositionChanged.connect(self._emit_cursor_info)
        self.textChanged.connect(self._on_text_changed)

        # Applichiamo colori tema
        self.apply_theme_colors()

        self._update_line_area_width(0)
        self._highlight_current_line()

        # Crea highlighter sintattico se il path è noto
        if file_path:
            self.set_file_path(file_path)

    # ------------------------------------------------------------------
    # Colorazione editor (richiamabile su cambio tema)
    # ------------------------------------------------------------------
    def apply_theme_colors(self):
        """Applica i colori dell'editor (background, testo, cursore, selezione)."""
        t = current_theme()
        pal = self.palette()
        pal.setColor(self.viewport().backgroundRole(), QColor(t["bg_main"]))
        pal.setColor(pal.ColorRole.Base, QColor(t["bg_main"]))
        pal.setColor(pal.ColorRole.Text, QColor(t["text_primary"]))
        pal.setColor(pal.ColorRole.Highlight, QColor(t["selection"]))
        pal.setColor(pal.ColorRole.HighlightedText, QColor(t["text_primary"]))
        self.setPalette(pal)
        # Stile diretto per cursore
        self.setStyleSheet(
            f"QPlainTextEdit {{ background-color: {t['bg_main']}; "
            f"color: {t['text_primary']}; border: none; "
            f"selection-background-color: {t['selection']}; }}"
        )
        # Cursore largo 2px nel colore accent
        self.setCursorWidth(2)

    # ------------------------------------------------------------------
    # File path / highlighter
    # ------------------------------------------------------------------
    def set_file_path(self, path: str):
        """Imposta il file path e crea l'highlighter sintattico."""
        self.file_path = path
        if self._highlighter:
            self._highlighter.setDocument(None)
            self._highlighter = None
        self._highlighter = build_highlighter_for_path(self.document(), path)

    # ------------------------------------------------------------------
    # Gestione "modified"
    # ------------------------------------------------------------------
    def is_modified(self) -> bool:
        return self._modified

    def set_modified(self, value: bool):
        self._modified = value

    def _on_text_changed(self):
        self._modified = True

    # ------------------------------------------------------------------
    # Numeri di riga
    # ------------------------------------------------------------------
    def line_number_area_width(self) -> int:
        digits = max(3, len(str(max(1, self.blockCount()))))
        space = 12 + self.fontMetrics().horizontalAdvance("9") * digits
        return space

    def _update_line_area_width(self, _):
        self.setViewportMargins(self.line_number_area_width(), 0, 0, 0)

    def _on_update_request(self, rect: QRect, dy: int):
        if dy:
            self.line_number_area.scroll(0, dy)
        else:
            self.line_number_area.update(
                0, rect.y(), self.line_number_area.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self._update_line_area_width(0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        cr = self.contentsRect()
        self.line_number_area.setGeometry(
            QRect(cr.left(), cr.top(),
                  self.line_number_area_width(), cr.height()))

    def line_number_area_paint(self, event):
        """Disegna i numeri di riga nel gutter."""
        t = current_theme()
        painter = QPainter(self.line_number_area)
        painter.fillRect(event.rect(), QColor(t["bg_panel"]))

        block = self.firstVisibleBlock()
        block_number = block.blockNumber()
        top = int(self.blockBoundingGeometry(block)
                  .translated(self.contentOffset()).top())
        bottom = top + int(self.blockBoundingRect(block).height())

        current_line = self.textCursor().blockNumber()
        font = self.font()
        painter.setFont(font)

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                number = str(block_number + 1)
                if block_number == current_line:
                    painter.setPen(QColor(t["accent"]))
                    f = QFont(font)
                    f.setBold(True)
                    painter.setFont(f)
                else:
                    painter.setPen(QColor("#333333"))
                    painter.setFont(font)
                painter.drawText(0, top,
                                 self.line_number_area.width() - 6,
                                 self.fontMetrics().height(),
                                 Qt.AlignmentFlag.AlignRight,
                                 number)
            block = block.next()
            top = bottom
            bottom = top + int(self.blockBoundingRect(block).height())
            block_number += 1
        painter.end()

    # ------------------------------------------------------------------
    # Highlight riga corrente
    # ------------------------------------------------------------------
    def _highlight_current_line(self):
        extras = []
        if not self.isReadOnly():
            sel = QTextEdit.ExtraSelection()
            t = current_theme()
            sel.format.setBackground(QColor(t["line_highlight"]))
            sel.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
            sel.cursor = self.textCursor()
            sel.cursor.clearSelection()
            extras.append(sel)
        self.setExtraSelections(extras)

    def _emit_cursor_info(self):
        c = self.textCursor()
        line = c.blockNumber() + 1
        col  = c.columnNumber() + 1
        self.cursorPositionChangedDetailed.emit(line, col)

    # ------------------------------------------------------------------
    # Auto-indent + auto-close brackets
    # ------------------------------------------------------------------
    def keyPressEvent(self, event: QKeyEvent):
        key = event.key()
        text = event.text()

        # ---- Tab => 4 spazi ----
        if key == Qt.Key.Key_Tab and not (event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
            self.insertPlainText("    ")
            return

        # ---- Enter => auto-indent + apertura blocco ----
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            cur = self.textCursor()
            block_text = cur.block().text()
            indent = ""
            for ch in block_text:
                if ch in (" ", "\t"):
                    indent += ch
                else:
                    break
            extra = ""
            stripped = block_text.rstrip()
            if stripped.endswith((":", "{", "[", "(")):
                extra = "    "
            super().keyPressEvent(event)
            self.insertPlainText(indent + extra)
            return

        # ---- Auto-close brackets/quotes ----
        if text in AUTO_CLOSE_PAIRS:
            cur = self.textCursor()
            if cur.hasSelection():
                # Avvolgi la selezione
                sel = cur.selectedText()
                close = AUTO_CLOSE_PAIRS[text]
                cur.insertText(f"{text}{sel}{close}")
                return
            else:
                close = AUTO_CLOSE_PAIRS[text]
                self.insertPlainText(text + close)
                cur = self.textCursor()
                cur.movePosition(QTextCursor.MoveOperation.Left)
                self.setTextCursor(cur)
                return

        # ---- Salto della parentesi di chiusura se è già lì ----
        if text in (")", "]", "}", '"', "'"):
            cur = self.textCursor()
            pos = cur.position()
            doc_text = self.toPlainText()
            if pos < len(doc_text) and doc_text[pos] == text:
                cur.movePosition(QTextCursor.MoveOperation.Right)
                self.setTextCursor(cur)
                return

        super().keyPressEvent(event)
