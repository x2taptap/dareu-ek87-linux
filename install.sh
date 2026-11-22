#!/usr/bin/env bash
# Installation: group + udev rule + command, icon and menu entry.
#
#   sudo ./install.sh                 # install / update
#   sudo ./install.sh --uninstall     # uninstall
#   PREFIX=/usr sudo ./install.sh     # custom prefix
#
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PREFIX="${PREFIX:-/usr/local}"
BIN_DIR="$PREFIX/bin"
SHARE_DIR="$PREFIX/share"
RULE=/etc/udev/rules.d/99-dareu-ek87.rules
LINK="$BIN_DIR/dareu-ek87"
DESKTOP="$SHARE_DIR/applications/dareu-ek87.desktop"
ICON="$SHARE_DIR/icons/hicolor/scalable/apps/dareu-ek87.svg"
GROUP=dareu
PYTHON="${PYTHON:-python3}"

usage() {
  cat <<EOF
Usage: sudo $0 [--uninstall]

Environment variables:
  PREFIX   installation directory (default /usr/local)
  PYTHON   Python interpreter (default python3)
EOF
}

if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
  usage
  exit 0
fi

if [ "$(id -u)" -ne 0 ]; then
  echo "This installer requires root privileges."
  echo "Run: sudo $0"
  exit 1
fi

if [ "${1:-}" = "--uninstall" ]; then
  rm -f "$RULE" "$LINK" "$DESKTOP" "$ICON"
  if command -v udevadm >/dev/null; then
    udevadm control --reload-rules || true
    udevadm trigger --subsystem-match=hidraw || true
  fi
  command -v update-desktop-database >/dev/null && update-desktop-database "$SHARE_DIR/applications" || true
  echo "Removed the udev rule, command, icon and menu entry."
  echo "The '$GROUP' group (if created) remains in the system."
  exit 0
fi

# 0. Python 3.10+.
if ! "$PYTHON" - <<'PY'
import sys
raise SystemExit(0 if sys.version_info >= (3, 10) else 1)
PY
then
  echo "Python 3.10+ is required (found: $("$PYTHON" --version 2>&1))."
  exit 1
fi

# 1. Group that owns the HID device.
if ! getent group "$GROUP" >/dev/null; then
  groupadd --system "$GROUP"
  echo "Created system group '$GROUP'."
fi

# 2. Add the user who invoked sudo (unless it is root).
TARGET_USER="${SUDO_USER:-}"
NEEDS_RELOGIN=0
if [ -n "$TARGET_USER" ] && [ "$TARGET_USER" != "root" ]; then
  if id -nG "$TARGET_USER" | tr ' ' '\n' | grep -qx "$GROUP"; then
    echo "User $TARGET_USER is already a member of '$GROUP'."
  else
    usermod -aG "$GROUP" "$TARGET_USER"
    echo "Added $TARGET_USER to '$GROUP' (takes effect after logging in again)."
    NEEDS_RELOGIN=1
  fi
fi

# 3. udev rule.
install -m 0644 "$DIR/udev/99-dareu-ek87.rules" "$RULE"
if command -v udevadm >/dev/null; then
  udevadm control --reload-rules
  udevadm trigger --subsystem-match=hidraw || true
fi

# 4. Command, icon and menu entry.
chmod +x "$DIR/bin/dareu-ek87"
install -d "$BIN_DIR"
ln -sf "$DIR/bin/dareu-ek87" "$LINK"
install -Dm0644 "$DIR/packaging/dareu-ek87.svg" "$ICON"
install -Dm0644 "$DIR/packaging/dareu-ek87.desktop" "$DESKTOP"
if command -v gtk-update-icon-cache >/dev/null; then
  gtk-update-icon-cache -f -t "$SHARE_DIR/icons/hicolor" >/dev/null 2>&1 || true
fi
if command -v update-desktop-database >/dev/null; then
  update-desktop-database "$SHARE_DIR/applications" >/dev/null 2>&1 || true
fi

# 5. Fix permissions on existing nodes right away (no replug needed).
for node in /dev/hidraw*; do
  [ -e "$node" ] || continue
  dev="$(readlink -f "/sys/class/hidraw/$(basename "$node")/device")"
  if [ -n "$dev" ] && [ -r "$dev/uevent" ] && grep -qi 'HID_ID=.*:0000260D:' "$dev/uevent"; then
    chgrp "$GROUP" "$node" 2>/dev/null || true
    chmod 0660 "$node" 2>/dev/null || true
  fi
done

echo
echo "Done."
echo "  - rule:      $RULE"
echo "  - command:   $LINK"
echo "  - panel:     $DESKTOP"

if [ "$NEEDS_RELOGIN" = "1" ]; then
  echo
  echo "IMPORTANT: log out and back in for the group membership to take effect."
  echo "Until then you can use: newgrp $GROUP"
fi

echo
echo "Check the connection:  dareu-ek87 doctor"
echo "Web panel:           dareu-ek87 gui"
echo
echo "Note: if the device was connected before installation,"
echo "unplug and plug the receiver again (or start a new session)."
