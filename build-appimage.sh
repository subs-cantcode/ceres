#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

rm -rf build dist AppDir

.build-venv/bin/pyinstaller \
  --noconfirm --clean --windowed \
  --name ceres \
  --add-data "theme.qss:." \
  --add-data "ceres.png:." \
  main.py

mkdir -p AppDir/usr/bin
cp -r dist/ceres/* AppDir/usr/bin/
cp ceres.png AppDir/ceres.png

printf '#!/bin/sh\nHERE="$(dirname "$(readlink -f "$0")")"\nexec "$HERE/usr/bin/ceres" "$@"\n' > AppDir/AppRun
chmod +x AppDir/AppRun

printf '[Desktop Entry]\nType=Application\nName=Ceres\nComment=Hub for every known AI\nExec=ceres\nIcon=ceres\nTerminal=false\nCategories=Network;Chat;\nStartupNotify=true\nStartupWMClass=Ceres\n' > AppDir/ceres.desktop

appimagetool AppDir Ceres-x86_64.AppImage
echo "Done: Ceres-x86_64.AppImage"