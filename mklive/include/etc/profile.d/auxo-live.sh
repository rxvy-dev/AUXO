# shellcheck shell=sh
# Auxo live ISO hint on the other consoles (this file is removed by the installer)
if [ -e /etc/auxo/live ] && [ -t 1 ]; then
  printf '\n  \033[1;31mAuxo GNU/Linux\033[0m live: the installer is on the first console (\033[1mAlt+F1\033[0m), or run \033[1msudo auxo-installer\033[0m   Wi-Fi: \033[1mnmtui\033[0m\n\n'
fi
