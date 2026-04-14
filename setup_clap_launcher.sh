#!/usr/bin/env bash
set -e

echo "=== Clap Launcher Setup ==="

# Check for Python 3
if ! command -v python3 &>/dev/null; then
  echo "ERROR: python3 not found. Install it from https://python.org or via Homebrew: brew install python"
  exit 1
fi

# Install Python dependencies
echo "Installing Python dependencies..."
pip3 install sounddevice numpy --quiet

echo ""
echo "Done! Run the launcher with:"
echo "  python3 $(dirname "$0")/clap_launcher.py"
echo ""
echo "To run it in the background (silently):"
echo "  nohup python3 $(dirname "$0")/clap_launcher.py > /tmp/clap_launcher.log 2>&1 &"
echo ""
echo "To auto-start at login, run:"
echo "  bash $(dirname "$0")/install_autostart.sh"
