# shellcheck shell=sh
# Auxo live ISO: the installer starts by itself on the first console (this file is removed by the installer)
if [ -e /etc/auxo/live ] && [ -t 1 ]; then
  if [ "$(tty)" = /dev/tty1 ] && [ -z "${AUXO_NO_INSTALLER:-}" ] && [ ! -e /tmp/.auxo-tui-started ]; then
    : > /tmp/.auxo-tui-started   # once: "Open a shell" in the installer comes back here
    # a readable font on big screens (the kernel's 8×16 font makes 240 tiny columns at 1080p)
    cols=$(stty size 2>/dev/null | cut -d' ' -f2)
    if [ "${cols:-0}" -ge 200 ]; then sudo setfont ter-v28b 2>/dev/null
    elif [ "${cols:-0}" -ge 150 ]; then sudo setfont ter-v22b 2>/dev/null; fi
    sudo auxo-installer
  fi
  printf '\n  \033[1;31mAuxo GNU/Linux\033[0m live — install: \033[1msudo auxo-installer\033[0m   Wi-Fi: \033[1mnmtui\033[0m   other consoles: Alt+F2…F6\n\n'
fi
