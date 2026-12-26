# Build the RPM

These commands are for developers on Fedora 45 x86_64. Run from the repository root.
For a prebuilt RPM, follow the installation instructions in the main README.

```sh
sudo dnf install rpm-build redhat-rpm-config gcc gcc-c++ python3-devel python3-cffi python3-setuptools python3-numpy python3-mutagen python3-pyside6 qt6-qtsvg desktop-file-utils curl tar gzip
./packaging/fedora/build.sh
```

The build script downloads the miniaudio 1.73 source archive. Set
`MINIAUDIO_SOURCE` to an absolute path to the archive to build offline.
The spec checks its SHA-256 digest, compiles the native binding, validates
the desktop entry and runs the tests using offscreen Qt and null audio.

The resulting unsigned package is in `dist/x86_64/`. The installed player
uses Fedora's Python and Qt packages. Its compiled audio extension and Python
modules are private to the application. Rebuild for another Python ABI.

The license for Music Player is undecided. The RPM uses
`LicenseRef-Unspecified` for the application and includes the MIT notice for
the bundled audio code. Review licensing and signing before distribution.
