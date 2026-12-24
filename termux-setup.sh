#!/data/data/com.termux/files/usr/bin/bash
set -e
pkg update -y
pkg install -y python termux-api curl
termux-setup-storage
echo "Install the Termux:API Android app separately, then run:"
echo "  python monitor.py"
echo "For a local repeating check every 5 minutes:"
echo "  while true; do python monitor.py; sleep 300; done"
