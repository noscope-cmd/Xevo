# =============================================================================
# Xevo — Main Window
# Combina TitleBar custom, Sidebar (icon bar + explorer), Tab Widget, Editor,
# Search bar, Breadcrumb, Minimap, Bottom Panel (Terminal + Problems),
# StatusBar, Command Palette, Welcome screen.
# =============================================================================
import os
import sys
from PyQt6.QtCore import Qt, QSize, QTimer, QPropertyAnimation, QRect
from PyQt6.QtGui import (QIcon, QAction, QKeySequence, QShortcut, QFontDatabase)
from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QSplitter, QStackedWidget, QTabWidget, QLabel,
                             QPushButton, QFileDialog, QMessageBox, QMenu,
                             QPlainTextEdit)

from ui.theme import apply_theme, current_theme, set_theme
from ui.titlebar import XevoTitleBar
from ui.sidebar import XevoSidebar
from ui.tab_bar import XevoTabWidget
from ui.statusbar import XevoStatusBar
from ui.command_palette import CommandPalette
from ui.minimap import XevoMinimap
from ui.search_bar import SearchBar
from ui.breadcrumb import Breadcrumb
from ui.welcome import WelcomeScreen

from core.editor import XevoEditor
from core.terminal import XevoTerminal
from core.file_manager import (read_text, write_text, detect_eol,
                               add_recent_file, read_git_branch, load_settings,
                               save_settings)
from assets.icons.registry import get_language_info


# ---------------------------------------------------------------------------
# Pannello inferiore (Terminal + Problems con tab semplici)
# ---------------------------------------------------------------------------
class BottomPanel(QTabWidget):
    """Pannello in basso: Terminal + Problems."""

    def __init__(self, parent=None):
        super().__init__(parent)
        t = current_theme()
        self.setDocumentMode(True)
        self.setStyleSheet(f"""
            QTabWidget::pane {{ border: none; background: {t['bg_panel']}; }}
            QTabBar {{ background: {t['bg_secondary']}; }}
            QTabBar::tab {{ background: {t['bg_secondary']};
                color: {t['text_secondary']}; padding: 4px 14px;
                border: none; border-right: 1px solid {t['border']};
                font-size: 11px; letter-spacing: 1px; }}
            QTabBar::tab:selected {{ background: {t['bg_panel']};
                color: {t['accent']}; border-top: 2px solid {t['accent']}; }}
        """)
        # Terminal
        self.terminal = XevoTerminal()
        self.addTab(self.terminal, "TERMINAL")
        # Problems
        problems = QPlainTextEdit()
        problems.setReadOnly(True)
        problems.setPlainText(
            "\n  No problems detected.\n\n  This panel will surface diagnostics in future versions.\n")
        problems.setStyleSheet(
            f"QPlainTextEdit {{ background: {t['bg_panel']}; "
            f"color: {t['text_secondary']}; border: none; padding: 4px; }}")
        self.addTab(problems, "PROBLEMS")


# ---------------------------------------------------------------------------
# Main window
# ---------------------------------------------------------------------------
class XevoMainWindow(QMainWindow):
    """Finestra principale di Xevo (titolo custom, layout completo)."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Xevo")
        self.resize(1280, 800)
        self.setMinimumSize(900, 560)

        # Frameless: titlebar custom
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)

        # Applica tema globale
        apply_theme(self.parent() if self.parent() else self._app(), "xevo_noir")

        # Stato interno
        self._folder_root: str | None = None
        self._editors_by_path: dict[str, XevoEditor] = {}
        self._is_focus_mode = False
        self._show_minimap = True
        self._show_sidebar = True
        self._show_statusbar = True

        self._build_ui()
        self._build_menu()
        self._build_command_palette()
        self._wire_shortcuts()
        self._show_welcome()

    def _app(self):
        from PyQt6.QtWidgets import QApplication
        return QApplication.instance()

    # ------------------------------------------------------------------
    # UI building
    # ------------------------------------------------------------------
    def _build_ui(self):
        t = current_theme()

        # Container centrale con layout verticale: TitleBar | Body | StatusBar
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # -------- Title bar custom --------
        self.titlebar = XevoTitleBar(self)
        self.titlebar.minimizeRequested.connect(self.showMinimized)
        self.titlebar.maximizeRequested.connect(self._toggle_maximize)
        self.titlebar.closeRequested.connect(self.close)
        root_layout.addWidget(self.titlebar)

        # -------- Splitter principale (verticale): editor area | bottom panel --
        self.v_splitter = QSplitter(Qt.Orientation.Vertical)
        self.v_splitter.setHandleWidth(1)
        root_layout.addWidget(self.v_splitter, 1)

        # -------- Top area: sidebar | (editor stack + minimap) --------
        self.h_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.h_splitter.setHandleWidth(1)
        self.v_splitter.addWidget(self.h_splitter)

        # Sidebar
        self.sidebar = XevoSidebar()
        self.sidebar.fileOpenRequested.connect(self.open_file)
        self.sidebar.folderOpened.connect(self._on_folder_opened)
        self.h_splitter.addWidget(self.sidebar)

        # Editor container (search bar + breadcrumb + stack tabs/welcome + minimap)
        editor_container = QWidget()
        ec_layout = QVBoxLayout(editor_container)
        ec_layout.setContentsMargins(0, 0, 0, 0)
        ec_layout.setSpacing(0)

        # Search bar
        self.search_bar = SearchBar()
        ec_layout.addWidget(self.search_bar)

        # Tab widget
        self.tab_widget = XevoTabWidget()
        self.tab_widget.tabCloseRequested.connect(self._on_tab_close)
        self.tab_widget.currentChanged.connect(self._on_tab_changed)

        # Breadcrumb (subito sotto le tab)
        self.breadcrumb = Breadcrumb()
        self.breadcrumb.segmentClicked.connect(self._on_breadcrumb_clicked)

        # Editor area horizontal: (tabs + breadcrumb) | minimap
        editor_inner = QWidget()
        ei_layout = QHBoxLayout(editor_inner)
        ei_layout.setContentsMargins(0, 0, 0, 0)
        ei_layout.setSpacing(0)

        # left part: stack (welcome o tabs)
        self.center_stack = QStackedWidget()
        # welcome
        self.welcome = WelcomeScreen()
        self.welcome.openFileRequested.connect(self.open_file)
        self.welcome.openFolderRequested.connect(self._open_folder_dialog)
        self.welcome.newFileRequested.connect(self.new_file)
        self.center_stack.addWidget(self.welcome)
        # tab area wrapped with breadcrumb
        tab_wrap = QWidget()
        tw_layout = QVBoxLayout(tab_wrap)
        tw_layout.setContentsMargins(0, 0, 0, 0)
        tw_layout.setSpacing(0)
        tw_layout.addWidget(self.tab_widget, 1)
        tw_layout.addWidget(self.breadcrumb)
        self.center_stack.addWidget(tab_wrap)
        ei_layout.addWidget(self.center_stack, 1)

        # right part: minimap
        self.minimap = XevoMinimap()
        ei_layout.addWidget(self.minimap)

        ec_layout.addWidget(editor_inner, 1)

        self.h_splitter.addWidget(editor_container)
        self.h_splitter.setStretchFactor(0, 0)
        self.h_splitter.setStretchFactor(1, 1)
        self.h_splitter.setSizes([240, 1040])

        # -------- Bottom panel (terminal + problems) --------
        self.bottom_panel = BottomPanel()
        self.v_splitter.addWidget(self.bottom_panel)
        self.v_splitter.setStretchFactor(0, 1)
        self.v_splitter.setStretchFactor(1, 0)
        self.v_splitter.setSizes([600, 200])
        self.bottom_panel.hide()  # nascosto di default

        # -------- Status bar --------
        self.statusbar = XevoStatusBar()
        self.setStatusBar(self.statusbar)

        # Command palette overlay
        self.command_palette = CommandPalette(self)

    # ------------------------------------------------------------------
    def _build_menu(self):
        """Costruisce i menu nella titlebar."""
        mb = self.titlebar.menubar

        # ---- File ----
        m_file = mb.addMenu("File")
        m_file.addAction(self._mk_action("New File", "Ctrl+N", self.new_file))
        m_file.addAction(self._mk_action("Open File…", "Ctrl+O", self._open_file_dialog))
        m_file.addAction(self._mk_action("Open Folder…", "Ctrl+K Ctrl+O", self._open_folder_dialog))
        m_file.addSeparator()
        m_file.addAction(self._mk_action("Save", "Ctrl+S", self.save_current))
        m_file.addAction(self._mk_action("Save As…", "Ctrl+Shift+S", self.save_as_current))
        m_file.addSeparator()
        m_file.addAction(self._mk_action("Close Tab", "Ctrl+W", self._close_current_tab))
        m_file.addAction(self._mk_action("Quit", "Ctrl+Q", self.close))

        # ---- Edit ----
        m_edit = mb.addMenu("Edit")
        m_edit.addAction(self._mk_action("Undo", "Ctrl+Z", self._cmd_undo))
        m_edit.addAction(self._mk_action("Redo", "Ctrl+Y", self._cmd_redo))
        m_edit.addSeparator()
        m_edit.addAction(self._mk_action("Cut", "Ctrl+X", self._cmd_cut))
        m_edit.addAction(self._mk_action("Copy", "Ctrl+C", self._cmd_copy))
        m_edit.addAction(self._mk_action("Paste", "Ctrl+V", self._cmd_paste))
        m_edit.addSeparator()
        m_edit.addAction(self._mk_action("Find", "Ctrl+F", self._open_find))
        m_edit.addAction(self._mk_action("Replace", "Ctrl+H", self._open_replace))

        # ---- View ----
        m_view = mb.addMenu("View")
        m_view.addAction(self._mk_action("Command Palette",
                                         "Ctrl+Shift+P", self._open_palette))
        m_view.addSeparator()
        m_view.addAction(self._mk_action("Toggle Sidebar", "Ctrl+B", self._toggle_sidebar))
        m_view.addAction(self._mk_action("Toggle Minimap", "Ctrl+M", self._toggle_minimap))
        m_view.addAction(self._mk_action("Toggle Terminal", "Ctrl+J|Ctrl+`", self._toggle_terminal))
        m_view.addAction(self._mk_action("Focus Mode", "Ctrl+Alt+F", self._toggle_focus_mode))
        m_view.addSeparator()
        m_view.addAction(self._mk_action("Theme: Xevo Noir", "",
                                         lambda: self._switch_theme("xevo_noir")))
        m_view.addAction(self._mk_action("Theme: Xevo Frost", "",
                                         lambda: self._switch_theme("xevo_frost")))

        # ---- Terminal ----
        m_term = mb.addMenu("Terminal")
        m_term.addAction(self._mk_action("Toggle Terminal", "", self._toggle_terminal))
        m_term.addAction(self._mk_action("Clear Terminal", "",
                                         lambda: self.bottom_panel.terminal.output.clear()))

        # ---- Help ----
        m_help = mb.addMenu("Help")
        m_help.addAction(self._mk_action("About Xevo", "", self._about))

    def _mk_action(self, text: str, shortcut: str, slot) -> QAction:
        """Crea una QAction e la registra come shortcut a livello applicazione.

        IMPORTANTISSIMO: usiamo `ApplicationShortcut` e `self.addAction(a)`
        per garantire che la scorciatoia funzioni SEMPRE, anche quando il
        focus è dentro l'editor o quando la titlebar custom non è attiva.
        """
        a = QAction(text, self)
        if shortcut:
            # Accettiamo anche scorciatoie multiple separate da '|'
            seqs = [QKeySequence(s.strip()) for s in shortcut.split("|") if s.strip()]
            if len(seqs) == 1:
                a.setShortcut(seqs[0])
            else:
                a.setShortcuts(seqs)
            a.setShortcutContext(Qt.ShortcutContext.ApplicationShortcut)
        a.triggered.connect(lambda checked=False: slot())
        # Registriamo l'azione sulla MainWindow: necessario per fire globale
        self.addAction(a)
        return a

    # ------------------------------------------------------------------
    def _build_command_palette(self):
        self.command_palette.set_commands([
            {"id": "file.new",          "title": "File: New File"},
            {"id": "file.open",         "title": "File: Open File…"},
            {"id": "file.open_folder",  "title": "File: Open Folder…"},
            {"id": "file.save",         "title": "File: Save"},
            {"id": "file.save_as",      "title": "File: Save As…"},
            {"id": "file.close",        "title": "File: Close Tab"},
            {"id": "view.toggle_sidebar",  "title": "View: Toggle Sidebar"},
            {"id": "view.toggle_minimap",  "title": "View: Toggle Minimap"},
            {"id": "view.toggle_terminal", "title": "View: Toggle Terminal"},
            {"id": "view.focus_mode",      "title": "View: Toggle Focus Mode"},
            {"id": "theme.noir",        "title": "Theme: Switch to Xevo Noir"},
            {"id": "theme.frost",       "title": "Theme: Switch to Xevo Frost"},
            {"id": "edit.find",         "title": "Edit: Find"},
            {"id": "edit.replace",      "title": "Edit: Replace"},
            {"id": "help.about",        "title": "Help: About Xevo"},
        ])
        self.command_palette.commandExecuted.connect(self._run_command)

    def _run_command(self, cmd_id: str):
        mapping = {
            "file.new":           self.new_file,
            "file.open":          self._open_file_dialog,
            "file.open_folder":   self._open_folder_dialog,
            "file.save":          self.save_current,
            "file.save_as":       self.save_as_current,
            "file.close":         self._close_current_tab,
            "view.toggle_sidebar":  self._toggle_sidebar,
            "view.toggle_minimap":  self._toggle_minimap,
            "view.toggle_terminal": self._toggle_terminal,
            "view.focus_mode":      self._toggle_focus_mode,
            "theme.noir":          lambda: self._switch_theme("xevo_noir"),
            "theme.frost":         lambda: self._switch_theme("xevo_frost"),
            "edit.find":           self._open_find,
            "edit.replace":        self._open_replace,
            "help.about":          self._about,
        }
        fn = mapping.get(cmd_id)
        if fn:
            fn()

    # ------------------------------------------------------------------
    def _wire_shortcuts(self):
        """Shortcut globali aggiuntivi (Escape: chiude palette/search bar).

        NOTA: tutti gli altri shortcut sono già registrati come QAction
        nei menu con `_mk_action(..., ShortcutContext.ApplicationShortcut)`.
        Duplicarli qui causerebbe "Ambiguous shortcut overload" e li
        renderebbe TUTTI inattivi (era il bug precedente).
        """
        esc = QShortcut(QKeySequence("Escape"), self)
        esc.setContext(Qt.ShortcutContext.ApplicationShortcut)
        esc.activated.connect(self._on_escape)

    # ==================================================================
    # FILE OPERATIONS
    # ==================================================================
    def new_file(self):
        editor = XevoEditor(file_path="")
        editor.cursorPositionChangedDetailed.connect(self._on_cursor_moved)
        editor.textChanged.connect(lambda e=editor: self._on_editor_modified(e))
        idx = self.tab_widget.add_editor_tab(editor, "", "Untitled")
        editor.set_modified(False)
        self._show_tabs()
        self._on_tab_changed(idx)

    def _open_file_dialog(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open File")
        if path:
            self.open_file(path)

    def open_file(self, path: str):
        if not path or not os.path.isfile(path):
            return
        # Se già aperto, attiva la tab
        if path in self._editors_by_path:
            for i in range(self.tab_widget.count()):
                if self.tab_widget.widget(i) is self._editors_by_path[path]:
                    self.tab_widget.setCurrentIndex(i)
                    return
        try:
            content, enc = read_text(path)
        except Exception as e:
            QMessageBox.warning(self, "Xevo", f"Cannot open file:\n{e}")
            return
        editor = XevoEditor(file_path=path)
        editor.setPlainText(content)
        editor.set_modified(False)
        editor.cursorPositionChangedDetailed.connect(self._on_cursor_moved)
        editor.textChanged.connect(lambda e=editor: self._on_editor_modified(e))
        self._editors_by_path[path] = editor
        idx = self.tab_widget.add_editor_tab(editor, path)
        self._show_tabs()
        add_recent_file(path)
        # Aggiorna statusbar
        self.statusbar.set_encoding(enc)
        self.statusbar.set_eol(detect_eol(content))
        self._on_tab_changed(idx)

    def _open_folder_dialog(self):
        folder = QFileDialog.getExistingDirectory(self, "Open Folder")
        if folder:
            self.sidebar.explorer.set_root(folder)

    def _on_folder_opened(self, folder: str):
        self._folder_root = folder
        self.breadcrumb.set_root(folder)
        self.bottom_panel.terminal.cwd = folder
        branch = read_git_branch(folder)
        self.statusbar.set_branch(branch)
        self.titlebar.set_title(f"XEVO  —  {os.path.basename(folder)}")

    def save_current(self):
        editor = self._current_editor()
        if editor is None:
            return
        if not editor.file_path:
            self.save_as_current()
            return
        try:
            write_text(editor.file_path, editor.toPlainText())
            editor.set_modified(False)
            self.tab_widget.mark_modified(
                self.tab_widget.currentIndex(), False)
            if self._folder_root:
                self.sidebar.explorer.mark_modified(editor.file_path, False)
            self.statusbar.showMessage(
                f"Saved: {editor.file_path}", 2500)
        except OSError as e:
            QMessageBox.warning(self, "Xevo", f"Cannot save:\n{e}")

    def save_as_current(self):
        editor = self._current_editor()
        if editor is None:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Save As", editor.file_path or "untitled.txt")
        if not path:
            return
        try:
            write_text(path, editor.toPlainText())
        except OSError as e:
            QMessageBox.warning(self, "Xevo", f"Cannot save:\n{e}")
            return
        # Aggiorna il path dell'editor
        if editor.file_path and editor.file_path in self._editors_by_path:
            del self._editors_by_path[editor.file_path]
        editor.set_file_path(path)
        editor.set_modified(False)
        self._editors_by_path[path] = editor
        # Aggiorna tab (titolo + icona)
        idx = self.tab_widget.currentIndex()
        self.tab_widget.setTabText(idx, os.path.basename(path))
        from assets.icons.registry import make_icon
        self.tab_widget.setTabIcon(idx, make_icon(path, size=14))
        add_recent_file(path)
        self._on_tab_changed(idx)

    def _close_current_tab(self):
        idx = self.tab_widget.currentIndex()
        if idx >= 0:
            self._on_tab_close(idx)

    def _on_tab_close(self, index: int):
        widget = self.tab_widget.widget(index)
        if isinstance(widget, XevoEditor) and widget.is_modified():
            r = QMessageBox.question(
                self, "Xevo",
                f"Save changes to '{os.path.basename(widget.file_path) or 'Untitled'}'?",
                QMessageBox.StandardButton.Save
                | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel)
            if r == QMessageBox.StandardButton.Cancel:
                return
            if r == QMessageBox.StandardButton.Save:
                self.save_current()
        # Rimuovi dalla mappa
        if isinstance(widget, XevoEditor) and widget.file_path:
            self._editors_by_path.pop(widget.file_path, None)
        self.tab_widget.removeTab(index)
        if self.tab_widget.count() == 0:
            self._show_welcome()

    # ==================================================================
    # EVENT HANDLERS
    # ==================================================================
    def _current_editor(self) -> XevoEditor | None:
        w = self.tab_widget.currentWidget()
        return w if isinstance(w, XevoEditor) else None

    def _on_tab_changed(self, index: int):
        editor = self._current_editor()
        if editor is None:
            self.minimap.attach(None)
            self.breadcrumb.set_path(None)
            return
        # Minimap
        self.minimap.attach(editor)
        # Breadcrumb
        self.breadcrumb.set_path(editor.file_path or None)
        # Statusbar (linguaggio)
        if editor.file_path:
            mod, name = get_language_info(editor.file_path)
            self.statusbar.set_language(name, mod.BG)
        else:
            from assets.icons import lang_default
            self.statusbar.set_language("Plain Text", lang_default.BG)
        # Posizione cursore
        c = editor.textCursor()
        self.statusbar.set_position(c.blockNumber() + 1, c.columnNumber() + 1)
        # Search bar attualmente associata all'editor attivo
        self.search_bar.set_editor(editor)

    def _on_cursor_moved(self, line: int, col: int):
        self.statusbar.set_position(line, col)

    def _on_editor_modified(self, editor: XevoEditor):
        for i in range(self.tab_widget.count()):
            if self.tab_widget.widget(i) is editor:
                self.tab_widget.mark_modified(i, editor.is_modified())
                break
        if editor.file_path and self._folder_root:
            self.sidebar.explorer.mark_modified(
                editor.file_path, editor.is_modified())

    def _on_breadcrumb_clicked(self, path: str):
        # Click su un segmento: se è file aprilo, altrimenti naviga (no-op)
        if os.path.isfile(path):
            self.open_file(path)

    # ==================================================================
    # VIEW TOGGLES
    # ==================================================================
    def _show_welcome(self):
        self.center_stack.setCurrentIndex(0)
        self.minimap.attach(None)
        self.breadcrumb.set_path(None)

    def _show_tabs(self):
        self.center_stack.setCurrentIndex(1)

    def _toggle_sidebar(self):
        self._show_sidebar = not self._show_sidebar
        self.sidebar.setVisible(self._show_sidebar)

    def _toggle_minimap(self):
        self._show_minimap = not self._show_minimap
        self.minimap.setVisible(self._show_minimap)

    def _toggle_terminal(self):
        self.bottom_panel.setVisible(not self.bottom_panel.isVisible())
        if self.bottom_panel.isVisible():
            self.bottom_panel.setCurrentIndex(0)
            self.bottom_panel.terminal.input.setFocus()

    def _toggle_focus_mode(self):
        self._is_focus_mode = not self._is_focus_mode
        self.sidebar.setVisible(not self._is_focus_mode and self._show_sidebar)
        self.minimap.setVisible(not self._is_focus_mode and self._show_minimap)
        self.statusBar().setVisible(not self._is_focus_mode)
        self.bottom_panel.setVisible(
            False if self._is_focus_mode else self.bottom_panel.isVisible())

    def _switch_theme(self, key: str):
        set_theme(key)
        apply_theme(self._app())
        # Riapplica stile alle parti custom non legate al QSS globale
        self.tab_widget.apply_theme()
        # Forza refresh statusbar/titlebar/sidebar ricreando colori
        self.statusbar.setStyleSheet("")  # forza ricalcolo
        # Più semplice: aggiorna tutti gli editor
        for i in range(self.tab_widget.count()):
            w = self.tab_widget.widget(i)
            if isinstance(w, XevoEditor):
                w.apply_theme_colors()
        # Repaint generale
        self.repaint()

    def _open_palette(self):
        self.command_palette.open()
        self.command_palette.resizeEvent(None)

    def _open_find(self):
        editor = self._current_editor()
        if editor:
            self.search_bar.show_for(editor, replace_mode=False)

    def _open_replace(self):
        editor = self._current_editor()
        if editor:
            self.search_bar.show_for(editor, replace_mode=True)

    def _on_escape(self):
        if self.command_palette.isVisible():
            self.command_palette.hide()
            return
        if self.search_bar.isVisible():
            self.search_bar.hide_panel()

    # ---- Edit commands proxy ----
    def _cmd_undo(self):
        e = self._current_editor()
        if e: e.undo()
    def _cmd_redo(self):
        e = self._current_editor()
        if e: e.redo()
    def _cmd_cut(self):
        e = self._current_editor()
        if e: e.cut()
    def _cmd_copy(self):
        e = self._current_editor()
        if e: e.copy()
    def _cmd_paste(self):
        e = self._current_editor()
        if e: e.paste()

    # ==================================================================
    # Window
    # ==================================================================
    def _toggle_maximize(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Mantieni il command palette overlay alla giusta dimensione
        if hasattr(self, "command_palette") and self.command_palette.isVisible():
            self.command_palette.setGeometry(self.rect())

    def _about(self):
        QMessageBox.information(
            self, "About Xevo",
            "XEVO Code Editor\nVersion 1.0.0\n\n"
            "A square, modern, AI-free code editor.\n"
            "Built with PyQt6.")
