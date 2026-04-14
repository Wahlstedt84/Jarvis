#!/usr/bin/env bash
# Installs a launchd agent so clap_launcher starts automatically at login.

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PYTHON="$(command -v python3)"
PLIST_LABEL="com.jarvis.claplauncher"
PLIST_PATH="$HOME/Library/LaunchAgents/${PLIST_LABEL}.plist"

cat > "$PLIST_PATH" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>${PLIST_LABEL}</string>

  <key>ProgramArguments</key>
  <array>
    <string>${PYTHON}</string>
    <string>${SCRIPT_DIR}/clap_launcher.py</string>
  </array>

  <key>RunAtLoad</key>
  <true/>

  <key>KeepAlive</key>
  <true/>

  <key>StandardOutPath</key>
  <string>/tmp/clap_launcher.log</string>

  <key>StandardErrorPath</key>
  <string>/tmp/clap_launcher.log</string>
</dict>
</plist>
EOF

# Load it now
launchctl unload "$PLIST_PATH" 2>/dev/null || true
launchctl load -w "$PLIST_PATH"

echo "Auto-start installed and running!"
echo "Logs: tail -f /tmp/clap_launcher.log"
echo ""
echo "To uninstall:"
echo "  launchctl unload ~/Library/LaunchAgents/${PLIST_LABEL}.plist"
echo "  rm ~/Library/LaunchAgents/${PLIST_LABEL}.plist"
