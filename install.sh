#!/usr/bin/env bash
# Instalacja: grupa + reguła udev + polecenie, ikona i wpis w menu.
#
#   sudo ./install.sh                 # instalacja / aktualizacja
#   sudo ./install.sh --uninstall     # deinstalacja
#   PREFIX=/usr sudo ./install.sh     # inny prefix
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
Użycie: sudo $0 [--uninstall]

Zmienne środowiskowe:
  PREFIX   katalog instalacji (domyślnie /usr/local)
  PYTHON   interpreter Pythona (domyślnie python3)
EOF
}

if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
  usage
  exit 0
fi

if [ "$(id -u)" -ne 0 ]; then
  echo "Ten instalator wymaga uprawnień roota."
  echo "Uruchom: sudo $0"
  exit 1
fi

if [ "${1:-}" = "--uninstall" ]; then
  rm -f "$RULE" "$LINK" "$DESKTOP" "$ICON"
  if command -v udevadm >/dev/null; then
    udevadm control --reload-rules || true
    udevadm trigger --subsystem-match=hidraw || true
  fi
  command -v update-desktop-database >/dev/null && update-desktop-database "$SHARE_DIR/applications" || true
  echo "Odinstalowano regułę udev, polecenie, ikonę i wpis w menu."
  echo "Grupa '$GROUP' (jeśli została utworzona) pozostaje w systemie."
  exit 0
fi

# 0. Python 3.10+.
if ! "$PYTHON" - <<'PY'
import sys
raise SystemExit(0 if sys.version_info >= (3, 10) else 1)
PY
then
  echo "Wymagany jest Python 3.10+ (znaleziono: $("$PYTHON" --version 2>&1))."
  exit 1
fi

# 1. Grupa, do której należy urządzenie HID.
if ! getent group "$GROUP" >/dev/null; then
  groupadd --system "$GROUP"
  echo "Utworzono grupę systemową '$GROUP'."
fi

# 2. Dodaj użytkownika, który uruchomił sudo (jeśli to nie root).
TARGET_USER="${SUDO_USER:-}"
NEEDS_RELOGIN=0
if [ -n "$TARGET_USER" ] && [ "$TARGET_USER" != "root" ]; then
  if id -nG "$TARGET_USER" | tr ' ' '\n' | grep -qx "$GROUP"; then
    echo "Użytkownik $TARGET_USER należy już do grupy '$GROUP'."
  else
    usermod -aG "$GROUP" "$TARGET_USER"
    echo "Dodano $TARGET_USER do grupy '$GROUP' (zadziała po ponownym zalogowaniu)."
    NEEDS_RELOGIN=1
  fi
fi

# 3. Reguła udev.
install -m 0644 "$DIR/udev/99-dareu-ek87.rules" "$RULE"
if command -v udevadm >/dev/null; then
  udevadm control --reload-rules
  udevadm trigger --subsystem-match=hidraw || true
fi

# 4. Polecenie, ikona i wpis w menu.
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

# 5. Od razu nadaj uprawnienia istniejącym węzłom (bez czekania na replug).
for node in /dev/hidraw*; do
  [ -e "$node" ] || continue
  dev="$(readlink -f "/sys/class/hidraw/$(basename "$node")/device")"
  if [ -n "$dev" ] && [ -r "$dev/uevent" ] && grep -qi 'HID_ID=.*:0000260D:' "$dev/uevent"; then
    chgrp "$GROUP" "$node" 2>/dev/null || true
    chmod 0660 "$node" 2>/dev/null || true
  fi
done

echo
echo "Gotowe."
echo "  - reguła:    $RULE"
echo "  - polecenie: $LINK"
echo "  - panel:     $DESKTOP"

if [ "$NEEDS_RELOGIN" = "1" ]; then
  echo
  echo "WAŻNE: wyloguj się i zaloguj ponownie, aby zadziałało członkostwo w grupie."
  echo "Do tego czasu możesz używać: newgrp $GROUP"
fi

echo
echo "Sprawdź połączenie:  dareu-ek87 doctor"
echo "Panel graficzny:     dareu-ek87 gui"
echo
echo "Uwaga: jeśli urządzenie było podłączone przed instalacją,"
echo "odłącz i podłącz odbiornik ponownie (albo uruchom ponownie sesję)."
