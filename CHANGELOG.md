# Changelog

## 1.0.0rc1 (candidate for testing)

This is the first packaged release candidate for the desktop player.

- Choose a music folder from the player. It remembers the folder and scans subfolders for MP3s.
- Search the library, play filtered results, and save playlists across sessions.
- View track tags and album art in a compact window. The default landscape appears when artwork is missing.
- Stream audio with miniaudio, seek during playback or pause, and adjust five EQ bands in real time.
- Save sound and appearance settings, including automatic advance and artwork colors.
- Use the new sunset logo in the player and desktop launcher.
- Install the Fedora 45 RPM or a Python wheel with a desktop launcher. Use `edtoxer-player --version` to check the installed build.

### Upgrading from a checkout

Install the updated requirements or install the wheel in a separate environment.
Music files stay in place. Playlists use absolute paths, so moved tracks need to be added again.

### Before the stable release

- Try a clean install from the wheel in a Fedora Workstation desktop session.
- Open the app from the desktop menu. Check keyboard navigation, scaled displays and artwork.
- Listen through speakers and headphones. Check pause, seek, track transitions, volume, mute and EQ presets.
- Reopen the app and confirm the music folder, playlists and sound settings are retained.
- Confirm the distribution license and review dependency notices before publishing.
