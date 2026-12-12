#!/usr/bin/env bash
# Builds ParaphraseBubble.app and packages it into ParaphraseBubble.dmg
set -euo pipefail
cd "$(dirname "$0")"

APP_NAME="ParaphraseBubble"
DIST_DIR="dist"
BUILD_DIR="build"

rm -rf "$DIST_DIR" "$BUILD_DIR" "${APP_NAME}.spec"

python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt pyinstaller

pyinstaller \
  --noconfirm \
  --windowed \
  --name "$APP_NAME" \
  --icon "assets/icon.png" \
  --add-data "assets:assets" \
  --add-data "clipboard_store.py:." \
  --hidden-import "pynput.keyboard._darwin" \
  --hidden-import "pynput.mouse._darwin" \
  paraphrase_bubble.py

# Package into a .dmg
DMG_PATH="${DIST_DIR}/${APP_NAME}.dmg"
rm -f "$DMG_PATH"
hdiutil create \
  -volname "$APP_NAME" \
  -srcfolder "${DIST_DIR}/${APP_NAME}.app" \
  -ov \
  -format UDZO \
  "$DMG_PATH"

echo "Built: ${DIST_DIR}/${APP_NAME}.app and ${DMG_PATH}"
