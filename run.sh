#!/bin/sh
set -eu
cd "$(dirname "$0")"
# Optional local libraries for minimal WSLg installations.
lib="$PWD/.venv/native/usr/lib/x86_64-linux-gnu"
if [ -d "$lib" ]; then
    export LD_LIBRARY_PATH="$lib:$lib/pulseaudio${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
    export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-xcb}"
fi
exec .venv/bin/python main.py "$@"
