# shellcheck shell=sh
# Auxo live ISO (this file is removed by the installer).
# 5.10.1: the live user is logged in on tty1 by void-mklive; start the live desktop there. Hyprland,
# or Sway drawn in software when there's no 3D (auxo-session). If no desktop starts, or you booted with
# auxo.text, the text installer runs instead. Other consoles get a hint.
if [ -e /etc/auxo/live ] && [ -t 1 ]; then
  if [ "$(tty)" = /dev/tty1 ] && [ -z "${WAYLAND_DISPLAY:-}${DISPLAY:-}" ] && [ "$(id -u)" != 0 ]; then
    if ! grep -qw auxo.text /proc/cmdline; then
      echo "auxo: starting the live desktop" | sudo -n tee /dev/ttyS0 >/dev/null 2>&1
      auxo-session hyprland
      echo "auxo: the live desktop stopped (see ~/.cache/auxo-session.log)" | sudo -n tee /dev/ttyS0 >/dev/null 2>&1
      tail -n 25 "$HOME/.cache/auxo-session.log" 2>/dev/null | sed 's/^/auxo-session: /' | sudo -n tee /dev/ttyS0 >/dev/null 2>&1
    fi
    echo "auxo: starting the installer (text) on tty1" | sudo -n tee /dev/ttyS0 >/dev/null 2>&1
    sudo auxo-installer --tui
    echo "auxo: the installer exited (code $?)" | sudo -n tee /dev/ttyS0 >/dev/null 2>&1
  else
    printf '\n  \033[1;31mAuxo GNU/Linux\033[0m live: the desktop is on the first console (\033[1mAlt+F1\033[0m), or run \033[1msudo auxo-installer\033[0m   Wi-Fi: \033[1mnmtui\033[0m\n\n'
  fi
fi
