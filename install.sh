#!/usr/bin/env bash
# Installs Paraphrase Bubble to run automatically at every login, via a
# macOS LaunchAgent (the standard way to auto-start a user app at login).
set -euo pipefail
cd "$(dirname "$0")"

APP_DIR="$(pwd)"
LABEL="com.paraphrasebubble.app"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
LOG_DIR="$HOME/Library/Logs/ParaphraseBubble"
SUPPORT_DIR="$HOME/Library/Application Support/ParaphraseBubble"
VENV_DIR="$SUPPORT_DIR/venv"

echo "Setting up a virtual environment and installing dependencies…"
mkdir -p "$SUPPORT_DIR" "$LOG_DIR"
cp "$APP_DIR/paraphrase_bubble.py" "$APP_DIR/clipboard_store.py" "$APP_DIR/schema_validator.py" "$SUPPORT_DIR/"
rm -rf "$SUPPORT_DIR/assets"
if [ -d "$APP_DIR/assets" ]; then
  cp -R "$APP_DIR/assets" "$SUPPORT_DIR/assets"
fi
python3 -m venv "$VENV_DIR"
"$VENV_DIR/bin/pip" install --quiet --upgrade pip
"$VENV_DIR/bin/pip" install --quiet -r requirements.txt
chflags -R nohidden "$VENV_DIR" 2>/dev/null || true

cat > "$PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>$VENV_DIR/bin/python</string>
    <string>$SUPPORT_DIR/paraphrase_bubble.py</string>
  </array>
  <key>WorkingDirectory</key>
  <string>$SUPPORT_DIR</string>
  <key>RunAtLoad</key>
  <true/>
  <key>KeepAlive</key>
  <false/>
  <key>ProcessType</key>
  <string>Interactive</string>
  <key>StandardOutPath</key>
  <string>$LOG_DIR/out.log</string>
  <key>StandardErrorPath</key>
  <string>$LOG_DIR/err.log</string>
</dict>
</plist>
PLIST

# Reload if it was already installed
launchctl unload "$PLIST" >/dev/null 2>&1 || true
launchctl load "$PLIST"

echo
echo "Installed. Paraphrase Bubble will now start automatically every time you log in."
echo "It was just started now too — look for the bubble on screen."
echo
echo "First run needs two one-time macOS permissions for Python"
echo "(System Settings > Privacy & Security):"
echo "  - Accessibility"
echo "  - Input Monitoring"
echo "If the bubble doesn't respond to clicks/hotkey yet, grant those, then run:"
echo "  ./uninstall.sh && ./install.sh"
echo
echo "To stop autostart later, run: ./uninstall.sh"
