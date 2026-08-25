# =============================================================================
# Xevo — Engine syntax highlighting basato su QSyntaxHighlighter
# Supporta: Python, JavaScript/TypeScript, HTML, CSS, C/C++, Rust, Java, Go.
# Riconosce keyword, stringhe, commenti, numeri, funzioni e classi.
# I colori sono presi dal tema attivo (vedi ui/theme.py).
# =============================================================================
import os
import re
from PyQt6.QtCore import QRegularExpression, Qt
from PyQt6.QtGui import (QSyntaxHighlighter, QTextCharFormat, QColor, QFont)

from . import python_hl, js_hl, html_hl, css_hl, cpp_hl, rust_hl
from ui.theme import current_theme


# Mappa estensione -> modulo regole
_EXT_TO_RULES = {
    ".py":   python_hl,
    ".pyw":  python_hl,
    ".js":   js_hl,
    ".mjs":  js_hl,
    ".cjs":  js_hl,
    ".ts":   js_hl,
    ".tsx":  js_hl,
    ".jsx":  js_hl,
    ".html": html_hl,
    ".htm":  html_hl,
    ".css":  css_hl,
    ".scss": css_hl,
    ".cpp":  cpp_hl,
    ".cc":   cpp_hl,
    ".cxx":  cpp_hl,
    ".hpp":  cpp_hl,
    ".h":    cpp_hl,
    ".c":    cpp_hl,
    ".java": cpp_hl,   # Java sufficientemente simile a C++ per regole base
    ".go":   cpp_hl,   # Go: usiamo regole simil-C
    ".rs":   rust_hl,
}


def _fmt(color: str, bold: bool = False, italic: bool = False) -> QTextCharFormat:
    """Crea un QTextCharFormat dato un colore hex e attributi opzionali."""
    f = QTextCharFormat()
    f.setForeground(QColor(color))
    if bold:
        f.setFontWeight(QFont.Weight.Bold)
    if italic:
        f.setFontItalic(True)
    return f


class XevoHighlighter(QSyntaxHighlighter):
    """Highlighter generico parametrizzato da un modulo di regole."""

    # Stati per i blocchi (per gestire commenti multi-linea e stringhe ml)
    STATE_NORMAL = 0
    STATE_MULTILINE_COMMENT = 1
    STATE_MULTILINE_STRING_D = 2  # \"\"\" 
    STATE_MULTILINE_STRING_S = 3  # '''

    def __init__(self, document, rules_module):
        super().__init__(document)
        self.rules_module = rules_module
        self._compile_rules()

    # ------------------------------------------------------------------
    def _compile_rules(self):
        """Pre-compila tutte le regex e i formati di colore."""
        theme = current_theme()
        m = self.rules_module

        self.fmt_keyword  = _fmt(theme["syn_keyword"],  bold=True)
        self.fmt_string   = _fmt(theme["syn_string"])
        self.fmt_comment  = _fmt(theme["syn_comment"], italic=True)
        self.fmt_number   = _fmt(theme["syn_number"])
        self.fmt_function = _fmt(theme["syn_function"])
        self.fmt_class    = _fmt(theme["syn_class"],   bold=True)
        self.fmt_operator = _fmt(theme["syn_operator"])

        # Regex base
        keywords = getattr(m, "KEYWORDS", [])
        if keywords:
            pattern = r"\b(" + "|".join(re.escape(k) for k in keywords) + r")\b"
            self.re_keyword = QRegularExpression(pattern)
        else:
            self.re_keyword = None

        # Numeri
        self.re_number = QRegularExpression(
            r"\b[0-9]+(\.[0-9]+)?([eE][+-]?[0-9]+)?\b")

        # Operatori
        self.re_operator = QRegularExpression(
            r"[+\-*/=<>!%&|^~?:]")

        # Definizione funzione: nome dopo 'def ' o 'function ' o 'fn ' ecc.
        self.re_func_def = QRegularExpression(
            r"\b(?:def|function|fn|func)\s+([A-Za-z_][A-Za-z0-9_]*)")

        # Chiamata funzione: nome seguito da (
        self.re_func_call = QRegularExpression(
            r"\b([A-Za-z_][A-Za-z0-9_]*)\s*(?=\()")

        # Classi
        self.re_class = QRegularExpression(
            r"\bclass\s+([A-Za-z_][A-Za-z0-9_]*)")

        # Stringhe single-line: "..." e '...'  e backtick (per JS)
        quotes = getattr(m, "STRING_QUOTES", ['"', "'"])
        parts = []
        for q in quotes:
            if q == "`":
                parts.append(r"`(?:\\.|[^`\\])*`")
            elif q == '"':
                parts.append(r'"(?:\\.|[^"\\])*"')
            elif q == "'":
                parts.append(r"'(?:\\.|[^'\\])*'")
        self.re_string = QRegularExpression("|".join(parts)) if parts else None

        # Commento single-line
        self.single_comment = getattr(m, "SINGLE_LINE_COMMENT", None)
        if self.single_comment:
            self.re_single_comment = QRegularExpression(
                re.escape(self.single_comment) + r"[^\n]*")
        else:
            self.re_single_comment = None

        # Commento multi-line
        self.multi_comment = getattr(m, "MULTI_LINE_COMMENT", None)
        if self.multi_comment:
            self.re_mc_start = QRegularExpression(re.escape(self.multi_comment[0]))
            self.re_mc_end   = QRegularExpression(re.escape(self.multi_comment[1]))
        else:
            self.re_mc_start = None
            self.re_mc_end = None

        # Stringhe multi-line (es. Python """...""")
        self.multi_strings = getattr(m, "MULTI_LINE_STRINGS", [])

    # ------------------------------------------------------------------
    def _apply_regex(self, regex, text, fmt, group: int = 0):
        if regex is None:
            return
        it = regex.globalMatch(text)
        while it.hasNext():
            mt = it.next()
            start = mt.capturedStart(group)
            length = mt.capturedLength(group)
            if start >= 0 and length > 0:
                self.setFormat(start, length, fmt)

    # ------------------------------------------------------------------
    def highlightBlock(self, text: str):
        """Applica l'evidenziazione su un singolo blocco (riga)."""
        # Stato iniziale del blocco precedente
        prev_state = self.previousBlockState()
        self.setCurrentBlockState(self.STATE_NORMAL)

        # 1) Gestione commenti multi-linea cross-blocco
        start_index = 0
        if prev_state == self.STATE_MULTILINE_COMMENT and self.re_mc_end:
            end_match = self.re_mc_end.match(text)
            if end_match.hasMatch():
                end = end_match.capturedStart() + end_match.capturedLength()
                self.setFormat(0, end, self.fmt_comment)
                start_index = end
            else:
                self.setFormat(0, len(text), self.fmt_comment)
                self.setCurrentBlockState(self.STATE_MULTILINE_COMMENT)
                return

        # 2) Gestione stringhe multi-linea Python
        if prev_state in (self.STATE_MULTILINE_STRING_D,
                          self.STATE_MULTILINE_STRING_S):
            delim = '"""' if prev_state == self.STATE_MULTILINE_STRING_D else "'''"
            idx = text.find(delim)
            if idx >= 0:
                self.setFormat(0, idx + 3, self.fmt_string)
                start_index = idx + 3
            else:
                self.setFormat(0, len(text), self.fmt_string)
                self.setCurrentBlockState(prev_state)
                return

        # Lavoriamo sulla parte restante
        sub = text[start_index:]

        def apply(regex, fmt, group=0, offset=start_index):
            if regex is None:
                return
            it = regex.globalMatch(sub)
            while it.hasNext():
                mt = it.next()
                s = mt.capturedStart(group)
                l = mt.capturedLength(group)
                if s >= 0 and l > 0:
                    self.setFormat(offset + s, l, fmt)

        # Ordine: numeri, operatori, keyword, classi, funzioni, stringhe, commenti
        apply(self.re_number,  self.fmt_number)
        apply(self.re_operator, self.fmt_operator)
        apply(self.re_keyword,  self.fmt_keyword)
        apply(self.re_class,    self.fmt_class,    group=1)
        apply(self.re_func_def, self.fmt_function, group=1)
        apply(self.re_func_call, self.fmt_function, group=1)
        apply(self.re_string,   self.fmt_string)
        apply(self.re_single_comment, self.fmt_comment)

        # 3) Apertura commento multi-linea
        if self.re_mc_start and self.re_mc_end:
            sm = self.re_mc_start.match(sub)
            if sm.hasMatch():
                s = sm.capturedStart()
                em = self.re_mc_end.match(sub, s + sm.capturedLength())
                if em.hasMatch():
                    end = em.capturedStart() + em.capturedLength()
                    self.setFormat(start_index + s,
                                   end - s, self.fmt_comment)
                else:
                    self.setFormat(start_index + s,
                                   len(sub) - s, self.fmt_comment)
                    self.setCurrentBlockState(self.STATE_MULTILINE_COMMENT)

        # 4) Apertura stringa multi-linea Python
        for delim in self.multi_strings:
            i = sub.find(delim)
            if i < 0:
                continue
            j = sub.find(delim, i + 3)
            if j >= 0:
                self.setFormat(start_index + i, (j + 3) - i, self.fmt_string)
            else:
                self.setFormat(start_index + i, len(sub) - i, self.fmt_string)
                state = (self.STATE_MULTILINE_STRING_D if delim == '"""'
                         else self.STATE_MULTILINE_STRING_S)
                self.setCurrentBlockState(state)
                break


def build_highlighter_for_path(document, file_path: str):
    """Costruisce un XevoHighlighter scegliendo le regole dall'estensione."""
    ext = os.path.splitext(file_path or "")[1].lower()
    rules = _EXT_TO_RULES.get(ext)
    if not rules:
        return None
    return XevoHighlighter(document, rules)
