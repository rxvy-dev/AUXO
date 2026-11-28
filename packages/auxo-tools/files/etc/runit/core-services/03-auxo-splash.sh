# shellcheck shell=sh
# Auxo boot splash (sourced by runit stage 1, after udev so the graphics card is there).
# Plymouth runs from here, not from the initramfs: on Void nothing closes an initramfs splash.
# 99-auxo-splash-quit.sh closes it at the end of stage 1, and a watchdog closes it after 25 s
# whatever happens, so it can never hold up a boot.
# Off: sudo auxo-tweak bootanim off (or text), or boot with auxo.noanim / nosplash.
auxo_splash_mode=$(sed -n 's/^BOOTANIM="\{0,1\}\([a-z]*\)"\{0,1\}$/\1/p' /etc/auxo/auxo.conf 2>/dev/null | tail -n 1)
case " $(cat /proc/cmdline 2>/dev/null) " in *" auxo.noanim "*|*" nosplash "*) auxo_splash_mode=off ;; esac
if [ "${auxo_splash_mode:-on}" != off ] && [ "$auxo_splash_mode" != text ] && command -v plymouthd >/dev/null 2>&1 \
   && [ -f /usr/share/plymouth/themes/auxo/auxo.script ]; then
    mkdir -p /run/plymouth
    if plymouthd --mode=boot --attach-to-session --kernel-command-line="$(cat /proc/cmdline) splash" 2>/dev/null; then
        plymouth show-splash 2>/dev/null
        : > /run/auxo-splash
        ( sleep 25; plymouth quit 2>/dev/null ) </dev/null >/dev/null 2>&1 &
    fi
fi
unset auxo_splash_mode
