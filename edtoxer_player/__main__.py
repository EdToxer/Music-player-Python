"""Entry point for the source checkout and the installed desktop application."""
import argparse
import os
from pathlib import Path
import sys

from . import __version__


def desktop(remove=False):
    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    target = data / "applications/io.github.EdToxer.MusicPlayer.desktop"
    if remove:
        target.unlink(missing_ok=True)
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    python = sys.executable
    for char in ('\\', '"', '$', '`'):
        python = python.replace(char, '\\' + char)
    python = python.replace('%', '%%').replace('\\', '\\\\')
    icon = Path(__file__).with_name("player.svg").resolve()
    target.write_text(f"""[Desktop Entry]
Type=Application
Name=Music Player
Comment=Play local MP3 files and playlists
Exec="{python}" -m edtoxer_player
Icon={icon}
Terminal=false
Categories=AudioVideo;Audio;Player;
""", encoding="utf-8")
    print(f"Installed {target}")


def main():
    parser = argparse.ArgumentParser(description="EdToxer Music Player")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_mutually_exclusive_group()
    commands.add_argument("--install-desktop", action="store_true", help="Add a Linux app menu entry")
    commands.add_argument("--remove-desktop", action="store_true", help="Remove the app menu entry")
    args = parser.parse_args()
    if args.install_desktop or args.remove_desktop:
        return desktop(args.remove_desktop)
    from .app import run
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
