"""Filesystem discovery and playback order, independent of Qt."""
import os
import random
from pathlib import Path


def discover(folder):
    # Report an inaccessible root but tolerate inaccessible subdirectories.
    with os.scandir(folder):
        pass
    return sorted(
        (Path(root) / name for root, _, files in os.walk(folder)
         for name in files if name.lower().endswith(".mp3") and (Path(root) / name).is_file()),
        key=lambda path: (path.name.casefold(), str(path)),
    )


class Playlist:
    def __init__(self, tracks, index=0):
        self.original = list(tracks)
        self.tracks = self.original.copy()
        self.index = index

    @property
    def current(self):
        return self.tracks[self.index] if self.tracks else None

    def move(self, step):
        if self.tracks:
            self.index = (self.index + step) % len(self.tracks)

    def shuffle(self, enabled):
        current = self.current
        if current is None:
            return
        if enabled:
            self.tracks.remove(current)
            random.shuffle(self.tracks)
            self.tracks.insert(0, current)
        else:
            self.tracks = self.original.copy()
        self.index = self.tracks.index(current)
