# =============================================================================
# Xevo — Terminale integrato
# Wrapper di QProcess per shell di sistema (cmd.exe su Windows, bash altrove).
# Mostra output in QPlainTextEdit con prompt colorato accent #00FF88.
# Non è un emulatore TTY completo, ma copre l'uso quotidiano (comandi e cd).
# =============================================================================
import os
import sys
from PyQt6.QtCore import Qt, QProcess
from PyQt6.QtGui import QColor, QFont, QTextCursor, QTextCharFormat, QKeyEvent
from PyQt6.QtWidgets import QPlainTextEdit, QWidget, QVBoxLayout, QLabel, QHBoxLayout

from ui.theme import current_theme


class XevoTerminal(QWidget):
    """Pannello terminale: header + output + input riga."""

    def __init__(self, parent=None, cwd: str = None):
        super().__init__(parent)
        self.cwd = cwd or os.getcwd()
        self._build_ui()
        self._command_history = []
        self._history_index = -1

    # ------------------------------------------------------------------
    def _build_ui(self):
        t = current_theme()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Header (titolo TERMINAL)
        header = QLabel("  TERMINAL")
        header.setStyleSheet(
            f"background-color: {t['bg_secondary']}; "
            f"color: {t['text_secondary']}; "
            f"padding: 4px 8px; font-size: 11px; "
            f"border-bottom: 1px solid {t['border']};")
        layout.addWidget(header)

        # Area output
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        font = QFont("JetBrains Mono", 10)
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.output.setFont(font)
        self.output.setStyleSheet(
            f"QPlainTextEdit {{ background-color: {t['bg_panel']}; "
            f"color: {t['text_primary']}; border: none; }}")
        layout.addWidget(self.output, 1)

        # Riga input con prompt $
        input_row = QHBoxLayout()
        input_row.setContentsMargins(6, 4, 6, 6)
        input_row.setSpacing(6)
        self.prompt_label = QLabel("xevo $")
        self.prompt_label.setStyleSheet(
            f"color: {t['accent']}; font-weight: bold; "
            f"font-family: 'JetBrains Mono', monospace;")
        input_row.addWidget(self.prompt_label)

        self.input = _TerminalLineEdit(self)
        self.input.setFont(font)
        self.input.setStyleSheet(
            f"background-color: {t['bg_main']}; color: {t['text_primary']}; "
            f"border: 1px solid {t['border']}; padding: 3px 6px;")
        input_row.addWidget(self.input, 1)
        layout.addLayout(input_row)

        # Messaggio iniziale
        self._append(f"Xevo Terminal — cwd: {self.cwd}\n", QColor(t["text_secondary"]))

    # ------------------------------------------------------------------
    def _append(self, text: str, color: QColor = None):
        cur = self.output.textCursor()
        cur.movePosition(QTextCursor.MoveOperation.End)
        fmt = QTextCharFormat()
        if color:
            fmt.setForeground(color)
        cur.insertText(text, fmt)
        self.output.setTextCursor(cur)
        self.output.ensureCursorVisible()

    # ------------------------------------------------------------------
    def run_command(self, command: str):
        """Esegue un comando nella shell."""
        t = current_theme()
        if not command.strip():
            return
        self._command_history.append(command)
        self._history_index = len(self._command_history)

        # Echo del comando con prompt colorato
        self._append(f"xevo $ ", QColor(t["accent"]))
        self._append(command + "\n", QColor(t["text_primary"]))

        # Built-in: cd
        if command.strip().startswith("cd "):
            target = command.strip()[3:].strip().strip('"').strip("'")
            new_cwd = target if os.path.isabs(target) else os.path.join(self.cwd, target)
            if os.path.isdir(new_cwd):
                self.cwd = os.path.abspath(new_cwd)
                self._append(f"[cwd] {self.cwd}\n", QColor(t["text_secondary"]))
            else:
                self._append(f"cd: no such directory: {target}\n",
                             QColor(t["accent_warning"]))
            return
        if command.strip() in ("cls", "clear"):
            self.output.clear()
            return

        # Esecuzione tramite QProcess
        proc = QProcess(self)
        proc.setWorkingDirectory(self.cwd)
        proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        proc.readyReadStandardOutput.connect(
            lambda p=proc: self._on_output(p))
        proc.finished.connect(lambda *_: self._append("\n",
                              QColor(t["text_secondary"])))
        if sys.platform.startswith("win"):
            proc.start("cmd.exe", ["/c", command])
        else:
            proc.start("bash", ["-c", command])

    def _on_output(self, proc: QProcess):
        t = current_theme()
        data = bytes(proc.readAllStandardOutput()).decode(errors="replace")
        self._append(data, QColor(t["text_primary"]))

    # ------------------------------------------------------------------
    def history_prev(self) -> str | None:
        if not self._command_history:
            return None
        self._history_index = max(0, self._history_index - 1)
        return self._command_history[self._history_index]

    def history_next(self) -> str | None:
        if not self._command_history:
            return None
        self._history_index = min(len(self._command_history),
                                  self._history_index + 1)
        if self._history_index == len(self._command_history):
            return ""
        return self._command_history[self._history_index]


# ---------------------------------------------------------------------------
# QLineEdit specializzata per il terminale (frecce su/giù per history)
# ---------------------------------------------------------------------------
from PyQt6.QtWidgets import QLineEdit


class _TerminalLineEdit(QLineEdit):
    def __init__(self, terminal: XevoTerminal):
        super().__init__()
        self._terminal = terminal
        self.returnPressed.connect(self._submit)
        self.setPlaceholderText("type a command and press Enter…")

    def _submit(self):
        cmd = self.text()
        self.clear()
        self._terminal.run_command(cmd)

    def keyPressEvent(self, e: QKeyEvent):
        if e.key() == Qt.Key.Key_Up:
            t = self._terminal.history_prev()
            if t is not None:
                self.setText(t)
            return
        if e.key() == Qt.Key.Key_Down:
            t = self._terminal.history_next()
            if t is not None:
                self.setText(t)
            return
        super().keyPressEvent(e)
