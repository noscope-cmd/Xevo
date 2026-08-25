# =============================================================================
# Xevo — Search & Replace panel (Ctrl+F / Ctrl+H)
# Pannello compatto sopra l'editor con Find/Replace + Prev/Next.
# =============================================================================
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QTextDocument, QTextCursor, QColor, QTextCharFormat
from PyQt6.QtWidgets import (QWidget, QHBoxLayout, QLineEdit, QPushButton,
                             QLabel)

from ui.theme import current_theme


class SearchBar(QWidget):
    """Barra di ricerca/sostituzione integrata."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._editor = None
        t = current_theme()
        self.setStyleSheet(
            f"background: {t['bg_secondary']}; "
            f"border-bottom: 1px solid {t['border']};")

        h = QHBoxLayout(self)
        h.setContentsMargins(8, 6, 8, 6)
        h.setSpacing(6)

        h.addWidget(QLabel("Find:"))
        self.find_input = QLineEdit()
        self.find_input.setPlaceholderText("search…")
        self.find_input.textChanged.connect(self._highlight_all)
        h.addWidget(self.find_input, 1)

        self.prev_btn = QPushButton("↑")
        self.prev_btn.setFixedWidth(28)
        self.prev_btn.clicked.connect(self.find_prev)
        h.addWidget(self.prev_btn)

        self.next_btn = QPushButton("↓")
        self.next_btn.setFixedWidth(28)
        self.next_btn.clicked.connect(self.find_next)
        h.addWidget(self.next_btn)

        h.addSpacing(8)
        h.addWidget(QLabel("Replace:"))
        self.replace_input = QLineEdit()
        self.replace_input.setPlaceholderText("replace…")
        h.addWidget(self.replace_input, 1)

        self.replace_btn = QPushButton("Replace")
        self.replace_btn.clicked.connect(self.replace_one)
        h.addWidget(self.replace_btn)

        self.replace_all_btn = QPushButton("All")
        self.replace_all_btn.clicked.connect(self.replace_all)
        h.addWidget(self.replace_all_btn)

        self.close_btn = QPushButton("×")
        self.close_btn.setFixedWidth(28)
        self.close_btn.clicked.connect(self.hide_panel)
        h.addWidget(self.close_btn)

        self.hide()

    # ------------------------------------------------------------------
    def set_editor(self, editor):
        self._editor = editor

    def show_for(self, editor, replace_mode: bool = False):
        self.set_editor(editor)
        self.show()
        self.find_input.setFocus()
        self.find_input.selectAll()
        self.replace_input.setVisible(replace_mode)
        self.replace_btn.setVisible(replace_mode)
        self.replace_all_btn.setVisible(replace_mode)

    def hide_panel(self):
        self.hide()
        self._clear_highlights()

    # ------------------------------------------------------------------
    def _highlight_all(self):
        self._clear_highlights()
        text = self.find_input.text()
        if not text or self._editor is None:
            return
        t = current_theme()
        fmt = QTextCharFormat()
        fmt.setBackground(QColor(t["accent"]).lighter(120))
        fmt.setForeground(QColor("#000000"))
        doc = self._editor.document()
        cur = QTextCursor(doc)
        extras = list(self._editor.extraSelections())
        while True:
            cur = doc.find(text, cur)
            if cur.isNull():
                break
            from PyQt6.QtWidgets import QTextEdit
            sel = QTextEdit.ExtraSelection()
            sel.cursor = cur
            sel.format = fmt
            extras.append(sel)
        self._editor.setExtraSelections(extras)

    def _clear_highlights(self):
        if self._editor:
            # Lasciamo solo la riga corrente
            self._editor._highlight_current_line()

    # ------------------------------------------------------------------
    def find_next(self):
        if not self._editor:
            return
        text = self.find_input.text()
        if not text:
            return
        if not self._editor.find(text):
            # wrap-around
            cur = self._editor.textCursor()
            cur.movePosition(QTextCursor.MoveOperation.Start)
            self._editor.setTextCursor(cur)
            self._editor.find(text)

    def find_prev(self):
        if not self._editor:
            return
        text = self.find_input.text()
        if not text:
            return
        self._editor.find(text, QTextDocument.FindFlag.FindBackward)

    def replace_one(self):
        if not self._editor:
            return
        cur = self._editor.textCursor()
        if cur.hasSelection() and cur.selectedText() == self.find_input.text():
            cur.insertText(self.replace_input.text())
        self.find_next()

    def replace_all(self):
        if not self._editor:
            return
        find = self.find_input.text()
        repl = self.replace_input.text()
        if not find:
            return
        doc_text = self._editor.toPlainText()
        new_text = doc_text.replace(find, repl)
        self._editor.setPlainText(new_text)
