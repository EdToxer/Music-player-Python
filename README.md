<img src="edtoxer_player/player.svg" alt="" width="88" height="88">

# Music Player

A lightweight desktop player for local MP3 files. Built with PySide6,
miniaudio for streaming, NumPy for equalization and Mutagen for metadata.

**1.0.0rc1** is a test build for Linux desktops. See the [changes and remaining checks](CHANGELOG.md).
The player works with local MP3 files. It does not need a streaming service or account.

## Install on Fedora 45 (x86_64)

With the test RPM in your current directory, run this single command.

```sh
sudo dnf install ./edtoxer-player-1.0.0~rc1-2.fc45.x86_64.rpm
```

Open **Music Player** from the applications menu. DNF installs the runtime
dependencies. No manual Python setup or launcher registration is necessary.
To uninstall, run `sudo dnf remove edtoxer-player`.

The RPM is an unsigned local test build. It targets Fedora 45 on x86_64.
See [Build the RPM](packaging/fedora/README.md) to create it from this checkout.
Interactive testing on Fedora Workstation is still pending.

## Optional wheel installation on Linux

For a per-user installation without the RPM, run these commands one line at
a time from the directory containing the wheel. The launcher uses the
virtual environment, so keep it in place.

```sh
venv="$HOME/.local/share/edtoxer-player/venv"
python3 -m venv "$venv"
"$venv/bin/python" -m pip install ./edtoxer_player-1.0.0rc1-py3-none-any.whl
"$venv/bin/edtoxer-player" --install-desktop
```

If switching from this installation to the RPM, remove the old user
launcher with `"$venv/bin/edtoxer-player" --remove-desktop` first.

## Run from the source checkout

From the repository directory, with Python 3.10+ and a graphical desktop:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
./run.sh
```

On minimal Ubuntu installations, install missing desktop dependencies
if needed before creating the virtual environment:

```sh
sudo apt install python3-venv libpulse0 libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 libxcb-shape0 libxkbcommon-x11-0
```

## Listen

Open a folder with **Ctrl+O** or the top-right folder button. The player
remembers your choice. In WSL, Windows music folders are typically under
`/mnt/c/Users/<username>/Music`.

- The library includes MP3 files in the selected folder and its subfolders.
- The player reads ID3 titles and artists, falling back to `Artist - Title.mp3`.
- Embedded artwork takes priority over `cover.jpg`, `cover.png`, `folder.jpg`
  and `folder.png` in the same directory. The background and controls pick
  up colors from the cover. A built-in landscape appears when no art is available.
- Press Space to play or pause and Ctrl+Left / Ctrl+Right to change tracks.
- Click or drag the timeline after starting playback to seek, even while paused.
  MP3 seek positions can be approximate.
- Previous and Next wrap around the queue. Shuffle keeps the current track.
- Repeat replays the current track. Click the speaker to mute or restore volume.
- Unreadable tracks are skipped. If audio is unavailable, check your output
  device and press Play again.

## Sound and settings

Open the sliders button or press **Ctrl+E** or **Ctrl+,** in the main window.
Choose Flat, Bass boost, Vocals, Bright or Warm, or set each of the five
bands from −12 to +12 dB. Changes apply during playback. Turn off the EQ
to compare with the original sound. Lower the playback volume if positive
gains cause distortion on loud recordings.

The player remembers the EQ, automatic advance and artwork color settings.
Volume is saved on exit unless you turn that option off. Repeat takes priority
over automatic advance. Use Left and Right to seek five seconds, Up and Down
to change volume by five percentage points, and M to mute or unmute.

## Library and playlists

Open **Library** with **Ctrl+F**. Search by title, artist, album or filename.
Search ignores case and matches all words. Tags load in small batches while
the window is visible. Reopen the music folder to refresh its contents.

- Double-click a song or select one and click **Play**. The player queues
  the visible tracks starting at that song. Clearing the search or editing
  a playlist leaves the current queue intact.
- Select songs with Ctrl or Shift, then choose **Add to playlist** to
  create a playlist or add to an existing one. Duplicate paths are skipped.
- Switch between **All tracks** and saved playlists using the dropdown.
  **Remove** takes selected songs out of a playlist. Use **•••** to rename
  or delete the playlist. These actions leave your files untouched.
- Playlists are stored locally in Qt settings under EdToxer/MusicPlayer.
  They reference absolute paths and can include songs from different folders.
  If a file moves, remove its old entry and add it again.

## Build a wheel and source archive

```sh
.venv/bin/python -m pip install build
.venv/bin/python -m build
```

The generated files are in `dist/`.

## Test

```sh
.venv/bin/python -m unittest -v
```

Tests use temporary silent MP3 files, offscreen Qt and miniaudio's null output by default.
Set `TEST_PULSE=1` to test with a working PulseAudio server.
