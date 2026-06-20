#!/usr/bin/env bash
set -euo pipefail

REPO_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
SCRIPT_SRC="$REPO_DIR/bin/gamemax-sigma-display.py"
SERVICE_SRC="$REPO_DIR/systemd/gamemax-sigma-display.service"
UDEV_SRC="$REPO_DIR/udev/99-gamemax-sigma-display.rules"

mkdir -p "$HOME/.local/bin" "$HOME/.config/systemd/user"
install -m 0755 "$SCRIPT_SRC" "$HOME/.local/bin/gamemax-sigma-display.py"
install -m 0644 "$SERVICE_SRC" "$HOME/.config/systemd/user/gamemax-sigma-display.service"

if command -v pkexec >/dev/null 2>&1; then
  pkexec install -m 0644 "$UDEV_SRC" /etc/udev/rules.d/99-gamemax-sigma-display.rules
  pkexec udevadm control --reload-rules
  pkexec udevadm trigger
elif command -v sudo >/dev/null 2>&1; then
  sudo install -m 0644 "$UDEV_SRC" /etc/udev/rules.d/99-gamemax-sigma-display.rules
  sudo udevadm control --reload-rules
  sudo udevadm trigger
else
  echo "Need pkexec or sudo to install the udev rule" >&2
  exit 1
fi

systemctl --user daemon-reload
systemctl --user enable --now gamemax-sigma-display.service

if command -v loginctl >/dev/null 2>&1; then
  if loginctl show-user "$USER" -p Linger 2>/dev/null | grep -q 'Linger=no'; then
    echo
    echo "Tip: enable lingering for start-at-boot without interactive login:"
    echo "  sudo loginctl enable-linger $USER"
  fi
fi

echo
echo "Installed. Verify with:"
echo "  systemctl --user status gamemax-sigma-display.service"
echo "  journalctl --user -u gamemax-sigma-display.service -n 20 --no-pager"
