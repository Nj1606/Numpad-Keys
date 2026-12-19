#!/usr/bin/env bash
# Installs numpadkeys for the current user. Needs sudo once, for uinput/input-group permissions.
set -euo pipefail
cd "$(dirname "$0")"
PREFIX="$HOME/.local/share/numpadkeys"

echo "==> Creating virtualenv and installing"
python3 -m venv "$PREFIX/venv"
"$PREFIX/venv/bin/pip" install --quiet --upgrade pip
"$PREFIX/venv/bin/pip" install --quiet .
mkdir -p "$HOME/.local/bin"
ln -sf "$PREFIX/venv/bin/numpadkeys" "$HOME/.local/bin/numpadkeys"

echo "==> Permissions (sudo): uinput module, udev rule, 'input' group"
echo uinput | sudo tee /etc/modules-load.d/uinput.conf >/dev/null
sudo modprobe uinput
echo 'KERNEL=="uinput", GROUP="input", MODE="0660", OPTIONS+="static_node=uinput"' | sudo tee /etc/udev/rules.d/99-numpadkeys.rules >/dev/null
sudo udevadm control --reload-rules && sudo udevadm trigger
sudo usermod -aG input "$USER"

echo "==> systemd user service"
mkdir -p "$HOME/.config/systemd/user"
sed "s|@BIN@|$PREFIX/venv/bin/numpadkeys|" numpadkeys.service > "$HOME/.config/systemd/user/numpadkeys.service"
systemctl --user daemon-reload
systemctl --user enable numpadkeys.service

cat <<MSG

Done. Log out and back in (needed once for the 'input' group), then:
  numpadkeys detect      # find key names
  numpadkeys gui         # edit shortcuts (needs python3-tk)
  systemctl --user start numpadkeys
  journalctl --user -u numpadkeys -f
MSG
