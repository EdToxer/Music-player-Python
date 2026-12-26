"""Browse a music folder and save ordered playlists in the user's Qt settings."""
import json
from collections import deque
from pathlib import Path

from mutagen import MutagenError
from mutagen.id3 import ID3
from PySide6.QtCore import QTimer, Signal
from PySide6.QtGui import QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QHBoxLayout, QHeaderView, QInputDialog,
    QLabel, QLineEdit, QMenu, QMessageBox, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout,
)


def load_playlists(settings):
    """Preserve unreadable data before allowing edits to a fresh collection."""
    raw = settings.value("playlists", "{}")
    try:
        lists = json.loads(raw)
        if isinstance(lists, dict) and all(
            name.strip() and isinstance(tracks, list)
            and all(isinstance(track, str) and track and "\0" not in track for track in tracks)
            for name, tracks in lists.items()
        ):
            return lists, False
    except (ValueError, TypeError):
        pass
    if not settings.contains("playlistsBackup"):
        settings.setValue("playlistsBackup", raw)
    return {}, True


def describe(path):
    artist, _, title = path.stem.partition(" - ")
    if not title:
        title, artist = artist, ""
    album = ""
    try:
        tags = ID3(path)
        title = str(tags.get("TIT2", title))
        artist = str(tags.get("TPE1", artist))
        album = str(tags.get("TALB", ""))
    except (OSError, MutagenError):
        pass
    return title, artist, album


class Library(QDialog):
    play_requested = Signal(list, int)

    def __init__(self, parent, settings):
        super().__init__(parent)
        self.setWindowTitle("Music library")
        self.resize(620, 540)
        self.settings = settings
        self.lists, damaged = load_playlists(settings)
        self.files = []
        self.current = None
        self.cache = {}
        self.scan = QTimer(self)
        self.scan.setInterval(12)
        self.scan.timeout.connect(self.index_batch)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(12)
        top = QHBoxLayout()
        layout.addLayout(top)
        if damaged:
            warning = QLabel("Saved playlists could not be read. Check playlistsBackup in settings.")
            warning.setWordWrap(True)
            layout.addWidget(warning)
        top.addWidget(QLabel("Library", objectName="libraryTitle"))
        top.addStretch()
        self.new = QPushButton("+  New playlist")
        self.new.clicked.connect(self.name_list)
        top.addWidget(self.new)
        filters = QHBoxLayout()
        layout.addLayout(filters)
        self.source = QComboBox()
        self.source.setMinimumWidth(146)
        self.source.setMaximumWidth(195)
        self.source.currentIndexChanged.connect(self.refresh)
        filters.addWidget(self.source)
        self.options = QPushButton("•••")
        self.options.setAccessibleName("Playlist options")
        self.options.setFixedWidth(44)
        self.options.clicked.connect(self.manage)
        filters.addWidget(self.options)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search title, artist, album or file")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter)
        self.search.returnPressed.connect(self.play)
        QShortcut("Ctrl+F", self, activated=self.focus_search)
        filters.addWidget(self.search, 1)
        self.table = QTableWidget(0, 3)
        self.empty = QLabel(self.table.viewport())
        self.empty.setStyleSheet("color:#ccc6d7; padding:12px;")
        self.empty.setWordWrap(True)
        self.empty.setFixedWidth(345)
        self.table.setHorizontalHeaderLabels(["Title", "Artist", "Album"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setShowGrid(False)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(38)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self.update_buttons)
        self.table.itemActivated.connect(self.play)
        layout.addWidget(self.table)
        bottom = QHBoxLayout()
        layout.addLayout(bottom)
        self.count = QLabel()
        bottom.addWidget(self.count, 1)
        self.remove = QPushButton("Remove")
        self.remove.clicked.connect(self.remove_selected)
        self.add = QPushButton("Add to playlist")
        self.add.clicked.connect(self.add_menu)
        self.start = QPushButton("Play", objectName="start")
        self.start.clicked.connect(self.play)
        for b in (self.remove, self.add, self.start):
            bottom.addWidget(b)
        for b in self.findChildren(QPushButton):
            b.setAutoDefault(False)
        self.setStyleSheet("""
            QDialog {background:#191824;}
            QLabel, QPushButton, QLineEdit, QComboBox, QTableWidget, QMenu,
            QComboBox QAbstractItemView {color:#faf6ff; font-size:14px;}
            QLabel#libraryTitle {font-size:26px; font-weight:bold;}
            QPushButton, QLineEdit, QComboBox {background:#343042; padding:9px 12px;
                border-radius:10px; border:1px solid transparent;}
            QLineEdit:focus, QPushButton:focus {border:1px solid #ffb18e;}
            QPushButton:hover {background:#494055;}
            QPushButton#start {background:#ffb18e; color:#241d29; padding:9px 22px;}
            QPushButton:disabled, QPushButton#start:disabled {background:#292735;color:#9993a8;}
            QTableWidget {background:#201f2d; border:none; border-radius:10px;
                selection-background-color:#583c54; selection-color:white;}
            QTableWidget::item {padding-left:6px; border-bottom:1px solid #2c293a;}
            QHeaderView::section {background:#302c3f; color:#d5cfe3; border:none;
                padding:9px; font-size:13px; font-weight:bold;}
            QMenu, QComboBox QAbstractItemView {background:#302c3f; selection-background-color:#583c54;}
            QMenu::item {padding:8px 15px;}
            QMenu::item:selected {background:#583c54;}
        """)
        self.populate_sources()

    def focus_search(self):
        self.search.setFocus()
        self.search.selectAll()

    def set_files(self, files):
        self.files = list(files)
        self.cache.clear()
        self.search.clear()
        self.populate_sources()

    def populate_sources(self, name=None):
        self.source.blockSignals(True)
        self.source.clear()
        self.source.addItem("All tracks")
        for key in self.lists:
            self.source.addItem(key, key)
        self.source.setCurrentIndex(self.source.findText(name) if name else 0)
        self.source.blockSignals(False)
        self.refresh()

    def refresh(self):
        self.scan.stop()
        self.current = self.source.currentData()
        self.paths = ([Path(p) for p in self.lists[self.current]]
                      if self.current else self.files)
        self.options.setEnabled(bool(self.current))
        self.remove.setVisible(bool(self.current))
        self.table.setRowCount(0)
        self.table.setRowCount(len(self.paths))
        self.pending = deque()
        for row, path in enumerate(self.paths):
            if path not in self.cache:
                self.pending.append(row)
            self.fill(row, self.cache.get(path, (path.stem, "", "")))
        self.filter()
        if self.pending and self.isVisible():
            self.scan.start()

    def showEvent(self, event):
        super().showEvent(event)
        if self.pending:
            self.scan.start()

    def hideEvent(self, event):
        self.scan.stop()
        super().hideEvent(event)

    def fill(self, row, values):
        for col, value in enumerate(values):
            item = QTableWidgetItem(value)
            item.setToolTip(str(self.paths[row]))
            self.table.setItem(row, col, item)

    def index_batch(self):
        for _ in range(min(8, len(self.pending))):
            row = self.pending.popleft()
            path = self.paths[row]
            self.cache[path] = describe(path)
            self.fill(row, self.cache[path])
            self.match(row)
        if not self.pending:
            self.scan.stop()
        self.update_buttons()

    def match(self, row):
        path = self.paths[row]
        text = " ".join((path.name, *self.cache.get(path, ()))).casefold()
        self.table.setRowHidden(row, not all(word in text for word in self.words))

    def filter(self):
        self.words = self.search.text().casefold().split()
        self.table.clearSelection()
        for row in range(len(self.paths)):
            self.match(row)
        self.update_buttons()

    def selected(self):
        return sorted(i.row() for i in self.table.selectionModel().selectedRows()
                      if not self.table.isRowHidden(i.row()))

    def update_buttons(self):
        n = len(self.selected())
        count = self.table.verticalHeader().count() - self.table.verticalHeader().hiddenSectionCount()
        self.count.setText(f"{n} selected" if n else f"{count} track" + ("" if count == 1 else "s"))
        self.empty.setVisible(count == 0)
        if not count:
            if self.words:
                message = "No matches. Try another search."
            elif self.current:
                message = "Select tracks in All tracks, then choose Add to playlist."
            else:
                message = "Open a folder from the player to see your music here."
            self.empty.setText(message)
            self.empty.adjustSize()
        self.start.setEnabled(count > 0)
        self.add.setEnabled(n > 0)
        self.remove.setEnabled(n > 0)

    def play(self, item=None):
        rows = [r for r in range(len(self.paths)) if not self.table.isRowHidden(r)]
        if rows:
            selected = self.selected()
            row = item.row() if isinstance(item, QTableWidgetItem) else (selected or rows)[0]
            self.play_requested.emit([self.paths[i] for i in rows], rows.index(row))

    def save(self, name):
        self.settings.setValue("playlists", json.dumps(self.lists))
        self.settings.sync()
        self.populate_sources(name)

    def name_list(self, rename=False, paths=()):
        old = self.current if rename else None
        name, ok = QInputDialog.getText(self, "Playlist", "Playlist name", text=old or "")
        name = name.strip()
        if not ok or not name or name == old:
            return
        if name.casefold() in {s.casefold() for s in ("All tracks", *self.lists) if s != old}:
            QMessageBox.information(self, "Playlist", "Choose a different name.")
            return
        self.lists[name] = self.lists.pop(old) if old else list(paths)
        self.search.clear()
        self.save(name)

    def manage(self):
        menu = QMenu(self)
        rename = menu.addAction("Rename playlist")
        delete = menu.addAction("Delete playlist")
        action = menu.exec(self.options.mapToGlobal(self.options.rect().bottomLeft()))
        if action == rename:
            self.name_list(True)
        elif action == delete and QMessageBox.question(
                self, "Delete playlist", "Delete this playlist? Music files will be kept."
        ) == QMessageBox.StandardButton.Yes:
            del self.lists[self.current]
            self.save(None)
        menu.deleteLater()

    def add_menu(self):
        paths = [str(self.paths[i]) for i in self.selected()]
        menu = QMenu(self)
        create = menu.addAction("New playlist…")
        menu.addSeparator()
        targets = {menu.addAction(name.replace("&", "&&")): name
                   for name in self.lists if name != self.current}
        choice = menu.exec(self.add.mapToGlobal(self.add.rect().topLeft()))
        if choice == create:
            self.name_list(paths=paths)
        elif choice in targets:
            self.append_tracks(targets[choice], paths)
        menu.deleteLater()

    def append_tracks(self, name, paths):
        self.lists[name] = list(dict.fromkeys(self.lists[name] + paths))
        self.save(self.current)
        self.count.setText("Playlist updated")

    def remove_selected(self):
        rows = set(self.selected())
        self.lists[self.current] = [p for i, p in enumerate(self.lists[self.current]) if i not in rows]
        self.save(self.current)
