# Local test build. The project owner has not chosen a distribution license.
%global appdir %{_libdir}/%{name}
%global appid io.github.EdToxer.MusicPlayer
%global audio_version 1.73
%global debug_package %{nil}

Name:           edtoxer-player
Version:        1.0.0~rc1
Release:        2%{?dist}
Summary:        Music Player for local MP3 files
License:        LicenseRef-Unspecified AND MIT
URL:            https://github.com/EdToxer/Music-player-Python
Source0:        edtoxer-player.tar.gz
Source1:        https://files.pythonhosted.org/packages/source/m/miniaudio/miniaudio-%{audio_version}.tar.gz
Source2:        %{appid}.desktop

BuildRequires:  gcc gcc-c++ python3-devel python3-cffi python3-setuptools
BuildRequires:  python3-numpy python3-mutagen python3-pyside6 qt6-qtsvg desktop-file-utils
Requires:       python(abi) = %{python3_version}
Requires:       python3-pyside6 >= 6.10
Requires:       python3-numpy python3-mutagen python3-cffi qt6-qtsvg pulseaudio-libs alsa-lib
Provides:       bundled(python3-miniaudio) = %{audio_version}

%description
Play and organize local MP3 files with album artwork, saved playlists
and a real-time five-band equalizer.

%prep
echo "6652da7e60fabde24d4f3b56c062d4be5f3bfb626818c5a2877f2c782d6e2c4f  %{SOURCE1}" | sha256sum -c -
%setup -q -n edtoxer-player -a 1

%build
cd miniaudio-%{audio_version}
%{python3} build_ffi_module.py

%install
root=%{buildroot}%{appdir}
install -d "$root/edtoxer_player" %{buildroot}%{_bindir}
install -pm644 edtoxer_player/*.py edtoxer_player/player.svg "$root/edtoxer_player/"
install -pm644 miniaudio-%{audio_version}/miniaudio.py "$root/"
install -pm755 miniaudio-%{audio_version}/_miniaudio*.so "$root/"
cat > %{buildroot}%{_bindir}/edtoxer-player <<'PY'
#!/usr/bin/python3 -I
import sys
sys.path.insert(0, "%{appdir}")
from edtoxer_player.__main__ import main
raise SystemExit(main())
PY
chmod 0755 %{buildroot}%{_bindir}/edtoxer-player
install -Dpm644 %{SOURCE2} %{buildroot}%{_datadir}/applications/%{appid}.desktop
install -Dpm644 packaging/fedora/README.md %{buildroot}%{_docdir}/%{name}/packaging/fedora/README.md
install -Dpm644 edtoxer_player/player.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/%{appid}.svg

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/%{appid}.desktop
mkdir test-install
cp test_player.py test-install/
cd test-install
export PYTHONPATH=%{buildroot}%{appdir}
export QT_QPA_PLATFORM=offscreen
export PYTHONDONTWRITEBYTECODE=1
%{python3} -m unittest -v test_player

%files
%doc README.md CHANGELOG.md
%{_docdir}/%{name}/packaging/
%license miniaudio-%{audio_version}/LICENSE
%{appdir}/
%{_bindir}/edtoxer-player
%{_datadir}/applications/%{appid}.desktop
%{_datadir}/icons/hicolor/scalable/apps/%{appid}.svg

%changelog
* Sat Dec 26 2026 EdToxer - 1.0.0~rc1-2
- Use the sunset and play button logo in the player and desktop launcher.

* Sat Dec 26 2026 EdToxer - 1.0.0~rc1-1
- Package Music Player and compile its private miniaudio binding.
