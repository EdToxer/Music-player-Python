#!/bin/sh
# Run in a disposable virtual environment outside the checkout.
set -eu
cd /tmp
python -m pip install /release/*.whl
python -m pip check
edtoxer-player --version
export XDG_DATA_HOME=/tmp/desktop-test
edtoxer-player --install-desktop
entry="$XDG_DATA_HOME/applications/io.github.EdToxer.MusicPlayer.desktop"
desktop-file-validate "$entry"
edtoxer-player --remove-desktop
test ! -e "$entry"
cp /release/test_player.py .
python -m unittest -v test_player
