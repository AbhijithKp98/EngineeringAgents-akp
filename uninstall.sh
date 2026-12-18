#!/usr/bin/env bash
# Removes the LaunchAgent so Paraphrase Bubble no longer starts at login.
set -euo pipefail
LABEL="com.paraphrasebubble.app"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"

launchctl unload "$PLIST" >/dev/null 2>&1 || true
rm -f "$PLIST"
echo "Removed. Paraphrase Bubble will no longer start automatically at login."
echo "(The app files and your saved settings in ~/.paraphrase_bubble.json are untouched.)"
