#!/bin/bash
set -euo pipefail
root="$(mktemp -d)"
mkdir -p "$root"/{DEBIAN,opt,usr/share/applications,usr/share/icons/hicolor/scalable/apps}
cp -a dist/PromptFlowAI "$root/opt/"
cp assets/logo/mark.svg "$root/usr/share/icons/hicolor/scalable/apps/promptflow.svg"
cat > "$root/DEBIAN/control" <<EOF
Package: promptflow-ai
Architecture: $(dpkg --print-architecture)
Version: 0.1.5
Maintainer: PromptFlow AI
Depends: libportaudio2, libegl1, libxcb-cursor0, libxkbcommon0, libspeechd2
Description: Local voice and text prompt assistant
EOF
cat > "$root/usr/share/applications/promptflow.desktop" <<EOF
[Desktop Entry]
Name=PromptFlow AI
Exec=/opt/PromptFlowAI/PromptFlowAI
Icon=promptflow
Type=Application
Categories=Utility;
EOF
dpkg-deb --root-owner-group --build "$root" dist/PromptFlowAI.deb
