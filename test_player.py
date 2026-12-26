import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


import miniaudio as ma
from edtoxer_player.audio import Audio
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from edtoxer_player.app import MainWindow


class PlayerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        settings = QSettings(str(self.folder / "test.ini"), QSettings.Format.IniFormat)
        backends = [ma.Backend.PULSEAUDIO] if os.getenv("TEST_PULSE") else [ma.Backend.NULL]
        self.window = MainWindow(self.folder, settings, Audio(backends))
        self.addCleanup(self.window.close)
        self.ui = self.window.ui

    def populate(self):
        # MPEG-1 Layer III frames with zeroed side information and silent data.
        for name in ("Artist - First.MP3", "Second.mp3"):
            (self.folder / name).write_bytes((bytes.fromhex("fffb9000") + bytes(413)) * 80)
        self.window.open_folder(self.folder)

    def test_logo_survives_theme_changes(self):
        from PySide6.QtGui import QIcon, QImage
        from edtoxer_player import LOGO_PATH

        logo = self.ui.mark.pixmap()
        self.assertFalse(logo.isNull())
        expected = QIcon(str(LOGO_PATH)).pixmap(
            logo.deviceIndependentSize().toSize(), logo.devicePixelRatio()
        )
        self.assertEqual(logo.toImage(), expected.toImage())
        cover = QImage(32, 32, QImage.Format.Format_RGB32)
        cover.fill(0xff00ff00)
        self.window.set_cover(cover)
        self.assertEqual(self.ui.mark.pixmap().toImage(), logo.toImage())

    def test_empty_and_missing(self):
        self.assertFalse(self.ui.push_Play_Stop.isEnabled())
        self.window.open_folder(self.folder / "missing")
        self.assertFalse(self.ui.push_Next.isEnabled())
        self.assertTrue(self.ui.pushButton_2.isEnabled())

    def test_wrap_and_shuffle(self):
        self.populate()
        self.ui.push_Back.click()
        self.assertEqual(self.ui.label_TrackName.text(), "Second")
        self.ui.push_Shuffle.click()
        self.assertEqual(self.window.queue.current.name, "Second.mp3")
        self.ui.push_Shuffle.click()
        self.ui.push_Next.click()
        self.assertEqual(self.ui.label_TrackName.text(), "First")
        self.assertEqual(self.ui.label_Author.text(), "Artist")

    def test_pause_resume_volume_and_switch_folder(self):
        self.populate()
        self.ui.slider_Volume.setValue(32)
        self.ui.push_Play_Stop.click()
        self.assertTrue(self.window.audio.playing)
        self.assertAlmostEqual(self.window.audio.volume, .32, delta=.01)
        self.ui.pushButton.click()
        self.assertEqual(self.window.audio.volume, 0)
        self.ui.pushButton.click()
        self.ui.push_Play_Stop.click()
        self.assertFalse(self.window.timer.isActive())
        self.ui.push_Play_Stop.click()
        self.assertTrue(self.window.timer.isActive())
        self.window.open_folder(self.folder / "missing")
        self.assertFalse(self.window.audio.playing)

    def test_end_and_repeat(self):
        self.populate()
        self.window.play()
        self.window.audio.finished = True
        self.window.progress()
        self.assertEqual(self.window.queue.index, 1)
        self.ui.push_Repeat.click()
        self.window.audio.finished = True
        self.window.progress()
        self.assertEqual(self.window.queue.index, 1)
        self.assertTrue(self.window.audio.playing)

    def test_bad_files(self):
        (self.folder / "0.mp3").write_bytes(b"bad")
        self.window.open_folder(self.folder)
        self.window.play()
        self.assertFalse(self.window.timer.isActive())
        self.populate()
        self.window.play()
        self.assertEqual(self.window.queue.index, 1)
        self.assertTrue(self.window.timer.isActive())

    def test_no_device(self):
        self.populate()
        with patch.object(self.window.audio, "open", side_effect=ma.MiniaudioError("no device")):
            self.window.play()
        self.assertFalse(self.window.timer.isActive())
        self.window.play()
        self.assertTrue(self.window.timer.isActive())

    def test_seek_while_paused_and_reset(self):
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest

        self.populate()
        self.window.show()
        self.app.processEvents()
        self.window.play()
        self.window.toggle()
        bar = self.ui.bar_Music
        QTest.mouseClick(bar, Qt.MouseButton.LeftButton, pos=bar.rect().center())
        self.assertAlmostEqual(self.window.offset, bar.maximum()/2, delta=20)
        self.assertTrue(self.window.paused)
        self.assertFalse(self.window.timer.isActive())
        self.window.toggle()
        self.window.progress()
        self.assertGreaterEqual(bar.value(), self.window.offset)
        self.ui.push_Next.click()
        self.assertEqual(self.window.offset, 0)
        self.assertEqual(self.ui.elapsed.text(), "0:00")

    def test_cover_priority_and_artist(self):
        from mutagen.id3 import APIC, TIT2, TPE1
        from mutagen.mp3 import MP3
        from PySide6.QtGui import QImage

        self.populate()
        cover = QImage(30, 30, QImage.Format.Format_RGB32)
        cover.fill(0xff00ff00)
        file = self.folder / "cover.png"
        self.assertTrue(cover.save(str(file)))
        song = MP3(self.window.queue.current)
        song.add_tags()
        song.tags.add(TIT2(text=["Tagged title"]))
        song.tags.add(TPE1(text=["Tagged artist"]))
        song.tags.add(APIC(mime="image/png", type=3, data=file.read_bytes()))
        song.save()
        cover.fill(0xffff0000)
        cover.save(str(file))
        self.window.open_folder(self.folder)
        self.assertEqual(self.ui.label_TrackName.text(), "Tagged title")
        self.assertEqual(self.ui.label_Author.text(), "Tagged artist")
        self.assertEqual(self.ui.sleeve.image.pixelColor(0, 0).name(), "#00ff00")
        accent = self.ui.accent
        self.window.play(1)
        self.assertEqual(self.ui.sleeve.image.pixelColor(0, 0).name(), "#ff0000")
        self.assertNotEqual(accent, self.ui.accent)

    def test_space_shortcut(self):
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest

        self.populate()
        self.window.show()
        self.window.activateWindow()
        self.app.processEvents()
        QTest.keyClick(self.window, Qt.Key.Key_Space)
        self.assertTrue(self.window.timer.isActive())

    def library(self):
        self.window.open_library()
        lib = self.window.library
        lib.index_batch()
        return lib

    def test_recursive_search_and_play(self):
        from mutagen.id3 import TALB, TPE1
        from mutagen.mp3 import MP3

        self.populate()
        nested = self.folder / "Album"
        nested.mkdir()
        path = (self.folder / "Second.mp3").rename(nested / "Hidden.Mp3")
        song = MP3(path)
        song.add_tags()
        song.tags.add(TALB(text=["Salt Air"]))
        song.tags.add(TPE1(text=["Low Tide"]))
        song.save()
        self.window.open_folder(self.folder)
        lib = self.library()
        self.assertEqual(len(lib.paths), 2)
        lib.search.setText("AIR low")
        self.assertEqual(lib.count.text(), "1 track")
        lib.start.click()
        self.assertEqual(self.window.queue.tracks, [path])
        self.assertTrue(self.window.timer.isActive())
        lib.search.setText("no match")
        self.assertFalse(lib.start.isEnabled())
        lib.search.clear()
        lib.table.selectRow(0)
        lib.start.click()
        self.assertEqual(self.window.queue.current.name, "Artist - First.MP3")
        self.assertEqual(len(self.window.queue.tracks), 2)

    def test_damaged_playlist_settings_preserved(self):
        from edtoxer_player.library import load_playlists

        settings = self.window.settings
        for raw in ('{', '[]', '{"Broken": "path.mp3"}', '{"Mix": [42]}'):
            with self.subTest(raw=raw):
                settings.remove("playlistsBackup")
                settings.setValue("playlists", raw)
                self.assertEqual(load_playlists(settings), ({}, True))
                self.assertEqual(settings.value("playlistsBackup"), raw)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "Requires POSIX named pipes")
    def test_discovery_ignores_non_regular_files(self):
        from edtoxer_player.playlist import discover

        os.mkfifo(self.folder / "pipe.mp3")
        self.assertEqual(discover(self.folder), [])

    def test_saved_list_order_and_removal(self):
        from edtoxer_player.library import Library

        self.populate()
        lib = self.library()
        with patch("edtoxer_player.library.QInputDialog.getText", return_value=("Late nights", True)):
            lib.new.click()
        first, second = map(str, self.window.files)
        lib.append_tracks("Late nights", [second, first, second])
        self.assertEqual(lib.paths, list(reversed(self.window.files)))
        lib.start.click()
        self.ui.push_Shuffle.click()
        self.ui.push_Shuffle.click()
        self.assertEqual(self.window.queue.tracks, lib.paths)
        lib.table.selectRow(1)
        lib.remove.click()
        self.assertTrue(Path(first).exists())
        self.assertEqual(len(self.window.queue.tracks), 2)
        with patch("edtoxer_player.library.QInputDialog.getText", return_value=("Evening", True)):
            lib.name_list(True)
        restored = Library(self.window, self.window.settings)
        self.assertEqual(restored.lists, {"Evening": [second]})
        restored.close()

    def test_saved_playlist_without_folder(self):
        self.populate()
        lib = self.library()
        with patch("edtoxer_player.library.QInputDialog.getText", return_value=("Mix", True)):
            lib.new.click()
        lib.append_tracks("Mix", [str(self.folder / "gone.mp3"), str(self.window.files[0])])
        self.window.open_folder(self.folder / "missing")
        lib.source.setCurrentIndex(1)
        lib.start.click()
        self.assertTrue(self.ui.push_Play_Stop.isEnabled())
        self.assertEqual(self.window.queue.index, 1)
        self.assertTrue(self.window.timer.isActive())

    def test_remember_settings_and_disable_advance(self):
        prefs = self.window.preferences
        prefs.choose("Warm")
        prefs.sliders[1].setValue(7)
        self.assertEqual(prefs.preset.currentText(), "Custom")
        self.assertIsNotNone(self.window.audio.filter)
        prefs.enabled.setChecked(False)
        self.assertIsNone(self.window.audio.filter)
        prefs.colors.setChecked(False)
        prefs.advance.setChecked(False)
        self.populate()
        self.window.play()
        self.window.audio.finished = True
        self.window.progress()
        self.assertFalse(self.window.timer.isActive())
        self.assertEqual(self.window.queue.index, 0)
        self.ui.slider_Volume.setValue(39)
        self.window.close()
        restored = MainWindow(self.folder, self.window.settings)
        self.addCleanup(restored.close)
        self.assertEqual(restored.audio.volume, .39)
        self.assertFalse(restored.ui.dynamic)
        self.assertFalse(restored.preferences.advance.isChecked())
        self.assertFalse(restored.preferences.enabled.isChecked())
        self.assertEqual(restored.preferences.sliders[1].value(), 7)

    def test_real_stream_end(self):
        import time

        self.populate()
        self.window.preferences.choose("Bass boost")
        self.window.play()
        deadline = time.monotonic() + 5
        while not self.window.audio.finished and time.monotonic() < deadline:
            time.sleep(.025)
        self.assertTrue(self.window.audio.finished)
        self.assertGreater(self.window.audio.position, 1700)
        self.window.progress()
        self.assertEqual(self.window.queue.index, 1)


class AudioTests(unittest.TestCase):
    def test_eq_response_and_channel_isolation(self):
        import numpy as np
        from edtoxer_player.audio import RATE, kernel

        audio = Audio()
        audio.volume = 1
        data = np.zeros((RATE, 2), dtype=np.float32)
        data[:, 0] = .1 * np.sin(2 * np.pi * 1000 * np.arange(RATE) / RATE)
        self.assertEqual(audio.process(data), data.tobytes())
        for gain in (6, -6):
            audio.filter = kernel([0, 0, gain, 0, 0])
            result = b"".join(audio.process(chunk) for chunk in np.array_split(data, 40))
            out = np.frombuffer(result, dtype=np.float32).reshape(-1, 2)
            self.assertTrue(np.all(out[:, 1] == 0))
            ratio = np.std(out[4410:, 0]) / np.std(data[4410:, 0])
            self.assertAlmostEqual(20 * np.log10(ratio), gain, delta=.35)
        audio.volume = 0
        self.assertTrue(np.all(np.frombuffer(audio.process(data[:2000]), dtype=np.float32) == 0))


class PackagingTests(unittest.TestCase):
    def test_desktop_entry(self):
        from edtoxer_player.__main__ import desktop

        with TemporaryDirectory(prefix="player test ") as data:
            with patch.dict(os.environ, {"XDG_DATA_HOME": data}):
                desktop()
                entry = Path(data) / "applications/io.github.EdToxer.MusicPlayer.desktop"
                fields = dict(line.split("=", 1) for line in entry.read_text().splitlines() if "=" in line)
                self.assertTrue(Path(fields["Icon"]).is_file())
                self.assertTrue(fields["Exec"].endswith(" -m edtoxer_player"))
                desktop(remove=True)
                self.assertFalse(entry.exists())
