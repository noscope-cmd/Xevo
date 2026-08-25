# =============================================================================
# Xevo — Sidebar (Icon bar + File Explorer)
# La sidebar è composta da:
#   - Icon bar verticale 44px (📁 🔍 🔧 📊 ⚡)
#   - File Explorer ad albero (QTreeWidget) con icone linguaggio
#   - Context menu: Nuovo File, Nuova Cartella, Rinomina, Elimina
# =============================================================================
import os
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QIcon, QPixmap, QColor, QPainter, QFont, QAction
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QTreeWidget, QTreeWidgetItem, QPushButton,
                             QFileDialog, QMenu, QInputDialog, QMessageBox,
                             QStackedWidget, QFrame)

from ui.theme import current_theme
from assets.icons.registry import make_icon, make_folder_icon
from core.file_manager import list_directory, safe_remove, safe_rename


# ---------------------------------------------------------------------------
# Icon bar laterale (verticale)
# ---------------------------------------------------------------------------
class XevoIconBar(QWidget):
    """Striscia verticale a sinistra con icone delle viste."""

    viewRequested = pyqtSignal(str)  # 'files' | 'search' | 'settings' | 'git' | 'ext'

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(44)
        t = current_theme()
        self.setStyleSheet(
            f"background-color: {t['bg_titlebar']}; "
            f"border-right: 1px solid {t['border']};")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 8, 0, 8)
        layout.setSpacing(2)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        items = [
            ("📁", "files",    "File Explorer"),
            ("🔍", "search",   "Search"),
            ("🔧", "settings", "Settings"),
            ("📊", "git",      "Git Status"),
            ("⚡", "ext",      "Extensions"),
        ]
        self._buttons = {}
        for emoji, key, tooltip in items:
            btn = QPushButton(emoji)
            btn.setToolTip(tooltip)
            btn.setFixedSize(44, 40)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(self._btn_style(active=False))
            btn.clicked.connect(lambda _, k=key: self._on_click(k))
            layout.addWidget(btn)
            self._buttons[key] = btn
        layout.addStretch(1)

        # File explorer è la vista di default
        self.set_active("files")

    def _btn_style(self, active: bool) -> str:
        t = current_theme()
        if active:
            return (f"QPushButton {{ background: {t['bg_main']}; "
                    f"border: none; border-left: 2px solid {t['accent']}; "
                    f"color: {t['accent']}; font-size: 18px; padding: 0; }}")
        return (f"QPushButton {{ background: transparent; border: none; "
                f"color: {t['text_secondary']}; font-size: 18px; padding: 0; "
                f"border-left: 2px solid transparent; }}"
                f"QPushButton:hover {{ background: {t['bg_secondary']}; "
                f"color: {t['text_primary']}; }}")

    def set_active(self, key: str):
        for k, b in self._buttons.items():
            b.setStyleSheet(self._btn_style(active=(k == key)))

    def _on_click(self, key: str):
        self.set_active(key)
        self.viewRequested.emit(key)


# ---------------------------------------------------------------------------
# Tree File Explorer
# ---------------------------------------------------------------------------
class FileExplorer(QWidget):
    """Esplora file e cartelle. Emette fileOpenRequested(path) al click."""

    fileOpenRequested = pyqtSignal(str)
    folderOpened = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.root_path: str | None = None
        self._modified_paths: set[str] = set()
        self._build_ui()

    def _build_ui(self):
        t = current_theme()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Header
        header_wrap = QWidget()
        header_wrap.setStyleSheet(
            f"background-color: {t['bg_secondary']}; "
            f"border-bottom: 1px solid {t['border']};")
        hl = QHBoxLayout(header_wrap)
        hl.setContentsMargins(10, 6, 6, 6)
        self.header_label = QLabel("EXPLORER")
        self.header_label.setStyleSheet(
            f"color: {t['text_secondary']}; font-size: 11px; "
            f"letter-spacing: 1px; font-weight: bold;")
        hl.addWidget(self.header_label)
        hl.addStretch(1)
        open_btn = QPushButton("Open Folder")
        open_btn.setFixedHeight(22)
        open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        open_btn.clicked.connect(self.choose_folder)
        hl.addWidget(open_btn)
        layout.addWidget(header_wrap)

        # Albero file
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(14)
        self.tree.setIconSize(QSize(16, 16))
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.itemDoubleClicked.connect(self._on_item_double_clicked)
        self.tree.itemClicked.connect(self._on_item_clicked)
        self.tree.itemExpanded.connect(self._on_item_expanded)
        self.tree.customContextMenuRequested.connect(self._on_context_menu)
        layout.addWidget(self.tree, 1)

        # Stato vuoto
        self._empty_state = QLabel(
            "\n  No folder opened.\n\n  Click 'Open Folder' above\n  to start working with Xevo.")
        self._empty_state.setStyleSheet(
            f"color: {t['text_secondary']}; padding: 16px; font-size: 12px;")
        self._empty_state.setWordWrap(True)
        layout.addWidget(self._empty_state)

    # ------------------------------------------------------------------
    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Open Folder")
        if folder:
            self.set_root(folder)

    def set_root(self, path: str):
        self.root_path = path
        self.header_label.setText(os.path.basename(path).upper() or "EXPLORER")
        self.tree.clear()
        self._empty_state.hide()
        root_item = QTreeWidgetItem([os.path.basename(path) or path])
        root_item.setData(0, Qt.ItemDataRole.UserRole, path)
        root_item.setData(0, Qt.ItemDataRole.UserRole + 1, "dir")
        root_item.setIcon(0, make_folder_icon(opened=True))
        self.tree.addTopLevelItem(root_item)
        self._populate(root_item, path)
        root_item.setExpanded(True)
        self.folderOpened.emit(path)

    def _populate(self, parent_item: QTreeWidgetItem, path: str):
        """Riempie il nodo con file e sottocartelle (lazy un livello)."""
        parent_item.takeChildren()
        for entry in list_directory(path):
            it = QTreeWidgetItem([entry["name"]])
            it.setData(0, Qt.ItemDataRole.UserRole, entry["path"])
            if entry["is_dir"]:
                it.setData(0, Qt.ItemDataRole.UserRole + 1, "dir")
                it.setIcon(0, make_folder_icon(opened=False))
                # placeholder figli (lazy load)
                ph = QTreeWidgetItem(["..."])
                ph.setDisabled(True)
                it.addChild(ph)
            else:
                it.setData(0, Qt.ItemDataRole.UserRole + 1, "file")
                it.setIcon(0, make_icon(entry["path"], size=14))
                if entry["path"] in self._modified_paths:
                    self._mark_item_modified(it, True)
            parent_item.addChild(it)

    # ------------------------------------------------------------------
    def _on_item_expanded(self, item: QTreeWidgetItem):
        if item.data(0, Qt.ItemDataRole.UserRole + 1) != "dir":
            return
        path = item.data(0, Qt.ItemDataRole.UserRole)
        # Se primo figlio è il placeholder, ricarica
        if (item.childCount() == 1 and
                item.child(0).text(0) == "..." and item.child(0).isDisabled()):
            self._populate(item, path)
        item.setIcon(0, make_folder_icon(opened=True))

    def _on_item_clicked(self, item: QTreeWidgetItem, _col: int):
        if item.data(0, Qt.ItemDataRole.UserRole + 1) == "dir":
            item.setExpanded(not item.isExpanded())
            item.setIcon(0, make_folder_icon(opened=item.isExpanded()))

    def _on_item_double_clicked(self, item: QTreeWidgetItem, _col: int):
        kind = item.data(0, Qt.ItemDataRole.UserRole + 1)
        path = item.data(0, Qt.ItemDataRole.UserRole)
        if kind == "file":
            self.fileOpenRequested.emit(path)

    # ------------------------------------------------------------------
    # Context menu
    # ------------------------------------------------------------------
    def _on_context_menu(self, pos):
        item = self.tree.itemAt(pos)
        menu = QMenu(self)
        t = current_theme()
        menu.setStyleSheet(
            f"QMenu {{ background: {t['bg_panel']}; "
            f"border: 1px solid {t['border']}; color: {t['text_primary']}; }}"
            f"QMenu::item:selected {{ background: {t['bg_secondary']}; "
            f"color: {t['accent']}; }}")

        a_new_file = QAction("New File", self)
        a_new_dir  = QAction("New Folder", self)
        a_rename   = QAction("Rename…", self)
        a_delete   = QAction("Delete", self)
        a_refresh  = QAction("Refresh", self)
        menu.addAction(a_new_file)
        menu.addAction(a_new_dir)
        menu.addSeparator()
        menu.addAction(a_rename)
        menu.addAction(a_delete)
        menu.addSeparator()
        menu.addAction(a_refresh)

        target_path = (item.data(0, Qt.ItemDataRole.UserRole)
                       if item else self.root_path)
        target_is_dir = (item.data(0, Qt.ItemDataRole.UserRole + 1) == "dir"
                         if item else True)

        def _new_file():
            base = target_path if target_is_dir else os.path.dirname(target_path)
            name, ok = QInputDialog.getText(self, "New File", "File name:")
            if ok and name:
                p = os.path.join(base, name)
                try:
                    open(p, "a", encoding="utf-8").close()
                    self.refresh()
                    self.fileOpenRequested.emit(p)
                except OSError as e:
                    QMessageBox.warning(self, "Xevo", str(e))

        def _new_dir():
            base = target_path if target_is_dir else os.path.dirname(target_path)
            name, ok = QInputDialog.getText(self, "New Folder", "Folder name:")
            if ok and name:
                try:
                    os.makedirs(os.path.join(base, name), exist_ok=False)
                    self.refresh()
                except OSError as e:
                    QMessageBox.warning(self, "Xevo", str(e))

        def _rename():
            if not item:
                return
            old = item.data(0, Qt.ItemDataRole.UserRole)
            new_name, ok = QInputDialog.getText(
                self, "Rename", "New name:", text=os.path.basename(old))
            if ok and new_name:
                new_path = os.path.join(os.path.dirname(old), new_name)
                if safe_rename(old, new_path):
                    self.refresh()

        def _delete():
            if not item:
                return
            path = item.data(0, Qt.ItemDataRole.UserRole)
            if QMessageBox.question(self, "Delete",
                                    f"Delete '{os.path.basename(path)}'?") \
                    == QMessageBox.StandardButton.Yes:
                safe_remove(path)
                self.refresh()

        a_new_file.triggered.connect(_new_file)
        a_new_dir.triggered.connect(_new_dir)
        a_rename.triggered.connect(_rename)
        a_delete.triggered.connect(_delete)
        a_refresh.triggered.connect(self.refresh)

        menu.exec(self.tree.viewport().mapToGlobal(pos))

    def refresh(self):
        if self.root_path:
            self.set_root(self.root_path)

    # ------------------------------------------------------------------
    def mark_modified(self, path: str, modified: bool):
        """Aggiunge un indicatore visivo (●) ai file modificati."""
        if modified:
            self._modified_paths.add(path)
        else:
            self._modified_paths.discard(path)
        # Aggiorna gli item visibili
        def walk(it):
            for i in range(it.childCount()):
                ch = it.child(i)
                if ch.data(0, Qt.ItemDataRole.UserRole) == path:
                    self._mark_item_modified(ch, modified)
                walk(ch)
        for i in range(self.tree.topLevelItemCount()):
            walk(self.tree.topLevelItem(i))

    def _mark_item_modified(self, item: QTreeWidgetItem, modified: bool):
        name = os.path.basename(item.data(0, Qt.ItemDataRole.UserRole))
        t = current_theme()
        if modified:
            item.setText(0, f"● {name}")
            item.setForeground(0, QColor(t["accent_warning"]))
        else:
            item.setText(0, name)
            item.setForeground(0, QColor(t["text_primary"]))


# ---------------------------------------------------------------------------
# Pannello sidebar completo (Icon bar + Stack di viste)
# ---------------------------------------------------------------------------
class XevoSidebar(QWidget):
    """Wrapper di IconBar + viste (Files / Search / Settings / Git / Ext)."""

    fileOpenRequested = pyqtSignal(str)
    folderOpened = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        t = current_theme()
        self.setStyleSheet(f"background-color: {t['bg_panel']};")

        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)

        # Icon bar
        self.icon_bar = XevoIconBar()
        self.icon_bar.viewRequested.connect(self._switch_view)
        h.addWidget(self.icon_bar)

        # Linea verticale separatrice
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.VLine)
        sep.setStyleSheet(f"color: {t['border']}; background: {t['border']};")
        sep.setFixedWidth(1)
        h.addWidget(sep)

        # Stack di viste
        self.stack = QStackedWidget()
        self.stack.setMinimumWidth(180)
        h.addWidget(self.stack, 1)

        # Vista 0: File explorer
        self.explorer = FileExplorer()
        self.explorer.fileOpenRequested.connect(self.fileOpenRequested)
        self.explorer.folderOpened.connect(self.folderOpened)
        self.stack.addWidget(self.explorer)

        # Vista 1: Search (placeholder)
        self.stack.addWidget(self._make_simple_view(
            "SEARCH",
            "Global search across files coming with your workflow.\n\n"
            "Use Ctrl+F inside an editor to search the current file."))

        # Vista 2: Settings (placeholder)
        self.stack.addWidget(self._make_simple_view(
            "SETTINGS",
            "Settings are stored in config/settings.json\n\n"
            "Switch theme: Ctrl+K Ctrl+T\nToggle minimap: Ctrl+M"))

        # Vista 3: Git status (decorativo)
        self.stack.addWidget(self._make_simple_view(
            "GIT STATUS",
            "Read-only view.\n\nThe current branch is shown on the status bar "
            "(it is read from .git/HEAD if present)."))

        # Vista 4: Extensions (placeholder)
        self.stack.addWidget(self._make_simple_view(
            "EXTENSIONS",
            "Xevo extension marketplace is not bundled.\n\n"
            "This panel reserves space for future plugins."))

        self.stack.setCurrentIndex(0)

    def _make_simple_view(self, title: str, body: str) -> QWidget:
        t = current_theme()
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        header = QLabel(f"  {title}")
        header.setStyleSheet(
            f"background: {t['bg_secondary']}; color: {t['text_secondary']}; "
            f"padding: 8px; font-size: 11px; letter-spacing: 1px; "
            f"border-bottom: 1px solid {t['border']}; font-weight: bold;")
        v.addWidget(header)
        body_label = QLabel(body)
        body_label.setWordWrap(True)
        body_label.setStyleSheet(
            f"color: {t['text_secondary']}; padding: 16px; font-size: 12px;")
        body_label.setAlignment(Qt.AlignmentFlag.AlignTop)
        v.addWidget(body_label, 1)
        return w

    def _switch_view(self, key: str):
        mapping = {"files": 0, "search": 1, "settings": 2, "git": 3, "ext": 4}
        self.stack.setCurrentIndex(mapping.get(key, 0))
