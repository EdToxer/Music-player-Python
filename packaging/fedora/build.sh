#!/bin/sh
# Run in a Fedora build environment from a source checkout.
set -eu
cd "$(dirname "$0")/../.."
mkdir -p dist
work=$(mktemp -d "$PWD/dist/.rpmbuild-XXXXXXXX")
mkdir -p "$work/SOURCES" dist
tar -czf "$work/SOURCES/edtoxer-player.tar.gz" --transform='s,^,edtoxer-player/,' \
    edtoxer_player/*.py edtoxer_player/player.svg README.md CHANGELOG.md test_player.py packaging/fedora/README.md
cp packaging/fedora/*.desktop "$work/SOURCES/"
audio=miniaudio-1.73.tar.gz
if [ -n "${MINIAUDIO_SOURCE:-}" ]; then
    cp "$MINIAUDIO_SOURCE" "$work/SOURCES/$audio"
else
    curl -fsSL "https://files.pythonhosted.org/packages/source/m/miniaudio/$audio" -o "$work/SOURCES/$audio"
fi
rpmbuild --define "_topdir $work" --define "_rpmdir $PWD/dist" -bb packaging/fedora/edtoxer-player.spec
