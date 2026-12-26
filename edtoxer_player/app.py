import sys
from pathlib import Path

import miniaudio as ma
from mutagen import MutagenError
from mutagen.mp3 import MP3
from PySide6.QtCore import QSettings, QStandardPaths, QTimer
from PySide6.QtGui import QIcon, QImage, QShortcut
from PySide6.QtWidgets import QApplication, QFileDialog, QMainWindow

from . import LOGO_PATH, __version__
from .audio import Audio
from .preferences import Preferences
from .playlist import Playlist, discover
from .library import Library
from .artwork import metadata
from .player_ui import PlayerUI, icon


def clock(ms):
    minutes, seconds = divmod(ms // 1000, 60)
    return f"{minutes}:{seconds:02d}"


class MainWindow(QMainWindow):
    def __init__(self, folder=None, settings=None, audio=None):
        super().__init__()
        self.ui = ui = PlayerUI()
        ui.setupUi(self)
        self.setWindowTitle("Music Player")
        self.settings = settings or QSettings("EdToxer", "MusicPlayer")
        self.audio = audio or Audio()
        self.preferences = Preferences(self)
        self.ui.dynamic = self.preferences.colors.isChecked()
        ui.settings.clicked.connect(self.open_settings)
        ui.settings.setShortcut("Ctrl+,")
        QShortcut("Ctrl+E", self, activated=self.open_settings)
        QShortcut("M", self, activated=self.mute)
        for key, delta in (("Left", -5000), ("Right", 5000)):
            QShortcut(key, self, activated=lambda d=delta: self.seek(self.audio.position + d))
        for key, delta in (("Up", 5), ("Down", -5)):
            QShortcut(key, self, activated=lambda d=delta: ui.slider_Volume.setValue(
                ui.slider_Volume.value() + d))
        self.timer = QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.progress)
        self.paused = False
        self.queue = None
        self.library = None
        ui.library.clicked.connect(self.open_library)
        ui.library.setShortcut("Ctrl+F")

        self.play_icon = icon("play", "#191824")
        self.pause_icon = icon("pause", "#191824")
        ui.bar_Music.requested.connect(self.seek)
        ui.bar_Music.valueChanged.connect(lambda ms: ui.elapsed.setText(clock(ms)))
        QShortcut("Space", self, activated=ui.push_Play_Stop.click)
        QShortcut("Ctrl+Right", self, activated=ui.push_Next.click)
        QShortcut("Ctrl+Left", self, activated=ui.push_Back.click)
        ui.pushButton_2.setShortcut("Ctrl+O")
        ui.pushButton_2.clicked.connect(self.choose_folder)
        ui.push_Play_Stop.clicked.connect(self.toggle)
        ui.push_Back.clicked.connect(lambda: self.play(-1))
        ui.push_Next.clicked.connect(lambda: self.play(1))
        ui.push_Shuffle.toggled.connect(self.shuffle)
        ui.push_Repeat.setToolTip("Repeat current track")
        ui.push_Shuffle.setToolTip("Shuffle")
        ui.slider_Volume.setRange(0, 100)

        ui.slider_Volume.valueChanged.connect(self.volume)
        ui.pushButton.setToolTip("Mute or restore volume")
        ui.pushButton.clicked.connect(self.mute)
        self.last_volume = 75
        ui.slider_Volume.setValue(self.settings.value("volume", 75, type=int))
        self.volume(ui.slider_Volume.value())
        default = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.MusicLocation)
        self.open_folder(Path(folder or self.settings.value("folder", default or Path.home() / "Music")))

    def open_settings(self):
        self.preferences.show()
        self.preferences.raise_()
        self.preferences.activateWindow()

    def recolor(self, enabled):
        self.ui.dynamic = enabled
        self.ui.theme(self.cover)

    def open_library(self):
        if self.library is None:
            self.library = Library(self, self.settings)
            self.library.play_requested.connect(self.play_selection)
            self.library.set_files(self.files)
        self.library.show()
        self.library.raise_()
        self.library.activateWindow()
        self.library.focus_search()

    def play_selection(self, paths, index):
        self.queue = Playlist(paths, index)
        self.shuffle(self.ui.push_Shuffle.isChecked())
        self.enable_transport(True)
        self.play()

    def enable_transport(self, ready):
        for button in (self.ui.push_Back, self.ui.push_Next, self.ui.push_Play_Stop):
            button.setEnabled(ready)

    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Open music folder", str(self.folder))
        if folder:
            self.open_folder(Path(folder))
            if self.queue is not None:
                self.settings.setValue("folder", folder)

    def open_folder(self, folder):
        self.stop()
        self.folder = folder
        try:
            self.files = discover(folder)
            self.queue = Playlist(self.files)
        except OSError:
            self.files = []
            self.queue = None
        if self.library is not None:
            self.library.set_files(self.files)
        ready = bool(self.queue and self.queue.current)
        self.enable_transport(ready)
        if ready:
            self.shuffle(self.ui.push_Shuffle.isChecked())
            self.show_track()
        else:
            self.set_cover(QImage())
            self.ui.label_TrackName.setText("No MP3 files" if self.queue else "Choose your music")
            self.ui.label_Author.setText("Open a folder with MP3 files")

    def shuffle(self, enabled):
        if self.queue:
            self.queue.shuffle(enabled)

    def show_track(self, song=None):
        title, artist, duration, image = metadata(self.queue.current, song)
        self.ui.label_TrackName.setText(title)
        self.ui.label_Author.setText(artist)
        self.ui.label_TrackName.setToolTip(title)
        self.ui.label_Author.setToolTip(artist)
        self.set_cover(image)
        self.ui.bar_Music.setRange(0, max(1, duration))
        self.ui.total.setText(clock(duration))

    def set_cover(self, image):
        self.cover = image
        self.ui.theme(image)

    def seek(self, ms):
        if not (self.paused or self.timer.isActive()):
            return
        target = max(0, min(ms, self.ui.bar_Music.maximum() - 1))
        try:
            self.audio.start(self.queue.current, target, self.paused)
        except (ma.MiniaudioError, OSError):
            self.stop()
            self.ui.label_Author.setText("Seek failed. Retry Play.")
            return
        self.offset = target
        self.ui.bar_Music.setValue(target)

    def volume(self, value):
        self.ui.level.setText(f"{value}%")
        self.ui.pushButton.setIcon(icon("sound" if value else "mute"))
        if value:
            self.last_volume = value
        self.audio.volume = value / 100

    def mute(self):
        slider = self.ui.slider_Volume
        slider.setValue(0 if slider.value() else self.last_volume)

    def stop(self):
        self.timer.stop()
        self.paused = False
        self.audio.stop()
        self.offset = 0
        self.ui.bar_Music.setEnabled(False)
        self.ui.bar_Music.setValue(0)
        self.ui.total.setText("0:00")
        self.ui.push_Play_Stop.setIcon(self.play_icon)

    def play(self, step=0):
        self.stop()
        try:
            self.audio.open()
        except ma.MiniaudioError:
            self.ui.label_Author.setText("Audio unavailable. Retry Play.")
            return

        self.queue.move(step)
        # Try at most one pass, even when every file is damaged.
        for _ in self.queue.tracks:
            path = self.queue.current
            try:
                song = MP3(path)
                self.audio.start(path)
            except (OSError, MutagenError, ma.MiniaudioError):
                self.audio.stop()
                self.queue.move(step or 1)
                continue
            self.show_track(song)
            self.ui.bar_Music.setEnabled(True)
            self.ui.push_Play_Stop.setIcon(self.pause_icon)
            self.timer.start()
            return
        self.set_cover(QImage())
        self.ui.label_TrackName.setText("No playable MP3 files")
        self.ui.label_Author.setText("Open a folder with MP3 files")

    def toggle(self):
        if self.timer.isActive():
            self.audio.paused = True
            self.timer.stop()
            self.paused = True
            self.ui.push_Play_Stop.setIcon(self.play_icon)
        elif self.paused:
            self.audio.paused = False
            self.paused = False
            self.timer.start()
            self.ui.push_Play_Stop.setIcon(self.pause_icon)
        else:
            self.play()

    def progress(self):
        if self.ui.bar_Music.isSliderDown():
            return
        if self.audio.finished:
            if self.ui.push_Repeat.isChecked():
                self.play()
            elif self.preferences.advance.isChecked():
                self.play(1)
            else:
                self.stop()
                self.show_track()
        else:
            self.ui.bar_Music.setValue(self.audio.position)

    def closeEvent(self, event):
        self.timer.stop()
        self.audio.close()
        if self.preferences.remember.isChecked():
            self.settings.setValue("volume", self.ui.slider_Volume.value())
        else:
            self.settings.remove("volume")
        self.settings.sync()
        super().closeEvent(event)


def run():
    app = QApplication(sys.argv)
    app.setApplicationVersion(__version__)
    app.setDesktopFileName("io.github.EdToxer.MusicPlayer")
    app.setWindowIcon(QIcon(str(LOGO_PATH)))
    window = MainWindow()
    window.show()
    return app.exec()
