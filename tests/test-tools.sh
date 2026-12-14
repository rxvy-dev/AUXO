#!/usr/bin/env bash
# Exercises auxo-tweak / auxo-fetch against a throw-away fake Void root
# (no root, no xbps needed: commands are printed instead of run).
#   ./tests/test-tools.sh
set -uo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)
PKG="$HERE/packages/auxo-tools/files"
ROOT=$(mktemp -d /tmp/auxo-fakeroot.XXXX)
[ -n "${AUXO_KEEP:-}" ] || trap 'rm -rf "$ROOT"' EXIT
export AUXO_ROOT="$ROOT" AUXO_DRY_RUN=1 AUXO_LIB="$PKG/lib"
T="$PKG/bin/auxo-tweak"
pass=0; fail=0
ok()   { printf '  \e[32m✓\e[0m %s\n' "$1"; pass=$((pass+1)); }
bad()  { printf '  \e[31m✗\e[0m %s\n' "$1"; fail=$((fail+1)); }
# pipefail off inside a check: `cmd | grep -q x` stops reading at the match, and a cmd still writing then
# dies of SIGPIPE, which pipefail would count as a failure (it happens under load)
check() { local r; set +o pipefail; eval "$2"; r=$?; set -o pipefail; if [ "$r" = 0 ]; then ok "$1"; else bad "$1"; fi; }
mark_installed() { mkdir -p "$ROOT/var/db/xbps/.auxo-test"; for p in "$@"; do : > "$ROOT/var/db/xbps/.auxo-test/$p"; done; }
unmark() { for p in "$@"; do rm -f "$ROOT/var/db/xbps/.auxo-test/$p"; done; }
enabled() { [ -L "$ROOT/etc/runit/runsvdir/default/$1" ]; }

# ── fake Void system ──
mkdir -p "$ROOT"/etc/default "$ROOT"/etc/greetd "$ROOT"/etc/runit/runsvdir/default "$ROOT"/usr/bin \
         "$ROOT"/usr/share/{wallpapers,auxo,sddm/themes/breeze} "$ROOT"/boot/grub "$ROOT"/home/alex
cp "$PKG"/share/wallpapers/* "$ROOT/usr/share/wallpapers/"
cp -r "$PKG"/share/auxo/. "$ROOT/usr/share/auxo/"
install -Dm644 "$PKG/etc/auxo/auxo.conf" "$ROOT/etc/auxo/auxo.conf"
printf 'root:x:0:0::/root:/bin/bash\nalex:x:1000:1000::/home/alex:/bin/bash\n_greeter:x:964:964::/var/lib/_greeter:/usr/bin/nologin\n' > "$ROOT/etc/passwd"
cat > "$ROOT/etc/default/grub" <<'EOF'
GRUB_DEFAULT=0
GRUB_TIMEOUT=5
GRUB_DISTRIBUTOR="Void"
GRUB_CMDLINE_LINUX_DEFAULT="loglevel=4"
GRUB_TERMINAL_OUTPUT=console
#GRUB_THEME="/path/to/gfxtheme"
EOF
touch "$ROOT/usr/bin/sddm" "$ROOT/usr/share/sddm/themes/breeze/metadata.desktop"
ln -s /etc/sv/dhcpcd "$ROOT/etc/runit/runsvdir/default/dhcpcd"
ln -s /etc/sv/sddm "$ROOT/etc/runit/runsvdir/default/sddm"
ln -s /etc/sv/agetty-tty1 "$ROOT/etc/runit/runsvdir/default/agetty-tty1"
mkdir -p "$ROOT/etc/sv/agetty-tty1" "$ROOT/etc/sv/sddm" "$ROOT/etc/sv/greetd"
cp -r "$PKG/share/sddm/themes/auxo" "$ROOT/usr/share/sddm/themes/auxo"
mark_installed linux kde-plasma konsole dolphin kate sddm zsh xbps

echo "▲ core: xbps + runit helpers"
out=$(python3 -c "
import sys; sys.path.insert(0, '$PKG/lib')
import auxo_core as c
c.xbps_install('zsh', 'fish-shell', 'fish-shell')
c.sv_enable('sshd'); c.sv_disable('dhcpcd')
")
check "installs only what's missing, once"   "echo \"\$out\" | grep -qx '\\[dry-run\\] xbps-install -y fish-shell'"
check "syncs the repo index + updates xbps"  "echo \"\$out\" | grep -q 'xbps-install -S\$' && echo \"\$out\" | grep -q 'xbps-install -uy xbps'"
check "enable = link into the runlevel"      "[ \$(readlink $ROOT/etc/runit/runsvdir/default/sshd) = /etc/sv/sshd ]"
check "disable = remove the link"            "! enabled dhcpcd"
rm -f "$ROOT/etc/runit/runsvdir/default/sshd"

echo "▲ accent"
# 5.0's default wallpaper is Bloodmoon; these checks are about the accent wallpaper, so pick that
"$T" look set wallpaper=accent --user alex --no-apply >/dev/null 2>&1 || true
out=$("$T" accent rose --user alex --no-grub 2>&1); echo "$out" | sed 's/^/    /'
check "auxo.conf records accent"            "grep -q 'ACCENT=\"rose\"' $ROOT/etc/auxo/auxo.conf"
check "GRUB theme written with rose accent" "grep -q '#fb7185' $ROOT/usr/share/grub/themes/auxo/theme.txt"
check "GRUB background: the accent's pixel scene"  "cmp -s $ROOT/usr/share/grub/themes/auxo/background.png $ROOT/usr/share/wallpapers/auxo-mood-rosefall.png"
check "GRUB selection pixmaps are PNGs"      "file $ROOT/usr/share/grub/themes/auxo/select_c.png | grep -q 'PNG image'"
check "/etc/default/grub → GRUB_THEME"       "grep -q '^GRUB_THEME=\"/usr/share/grub/themes/auxo/theme.txt\"' $ROOT/etc/default/grub"
check "/etc/default/grub → gfxterm"          "grep -q '^GRUB_TERMINAL_OUTPUT=\"gfxterm\"' $ROOT/etc/default/grub && [ \$(grep -c GRUB_TERMINAL_OUTPUT $ROOT/etc/default/grub) = 1 ]"
check "login screen: SDDM with the Auxo theme"   "grep -q '^Current=auxo' $ROOT/etc/sddm.conf.d/10-auxo.conf && grep -q '^DisplayServer=x11' $ROOT/etc/sddm.conf.d/10-auxo.conf"
check "login screen in rose, on the rose scene"  "grep -q '^accent=#fb7185' $ROOT/usr/share/sddm/themes/auxo/theme.conf.user && grep -q 'background=/usr/share/wallpapers/auxo-mood-rosefall.png' $ROOT/usr/share/sddm/themes/auxo/theme.conf.user"
check "the SDDM theme is Qt 6 and plain QtQuick" "grep -q '^QtVersion=6' $PKG/share/sddm/themes/auxo/metadata.desktop && ! grep -q 'import QtQuick.Controls\|import SddmComponents' $PKG/share/sddm/themes/auxo/Main.qml"
check "MOTD has truecolor accent"            "grep -q '38;2;251;113;133' $ROOT/etc/motd"
check "user colour files"                    "grep -q 'rgb(fb7185)' $ROOT/home/alex/.config/auxo/colors-hyprland.conf"
check "user wallpaper symlink"               "[ \$(readlink $ROOT/home/alex/.config/auxo/wallpaper.png) = /usr/share/wallpapers/auxo-mood-rosefall.png ]"
check "KDE accent in kdeglobals"             "grep -q 'AccentColor=251,113,133' $ROOT/home/alex/.config/kdeglobals"
check "session-apply autostart"              "test -f $ROOT/home/alex/.config/autostart/auxo-session-apply.desktop"
"$T" accent emerald --user alex --no-grub >/dev/null 2>&1
check "accent switch keeps kdeglobals tidy"  "[ \$(grep -c AccentColor $ROOT/home/alex/.config/kdeglobals) = 1 ] && grep -q '52,211,153' $ROOT/home/alex/.config/kdeglobals"
check "invalid accent rejected"              "! \"$T\" accent purple >/dev/null 2>&1"
printf 'insmod gfxterm\nset theme=/usr/share/grub/themes/auxo/theme.txt\n' > "$ROOT/boot/grub/grub.cfg"
out=$("$T" accent cyan --user alex 2>&1)
check "no grub-mkconfig once theme is wired" "! echo \"\$out\" | grep -q grub-mkconfig"
rm "$ROOT/boot/grub/grub.cfg"
GB=$(mktemp -d); printf '#!/bin/sh\n' > "$GB/grub-mkconfig"; chmod +x "$GB/grub-mkconfig"   # grub isn't on every test machine
out=$(PATH="$GB:$PATH" "$T" accent cyan --user alex 2>&1); rm -rf "$GB"
check "first theme setup rebuilds grub.cfg under a lock" "echo \"\$out\" | grep -q 'flock -w 120 /run/lock/auxo-grub.lock grub-mkconfig'"
"$T" accent emerald --user alex --no-grub >/dev/null 2>&1

echo "▲ desktop hyprland --replace (Auxo's own Hyprland packages)"
mkdir -p "$ROOT/etc/xbps.d"; echo "repository=https://raw.githubusercontent.com/Makrennel/hyprland-void/repository-x86_64-glibc" > "$ROOT/etc/xbps.d/20-hyprland.conf"
mkdir -p "$ROOT/var/lib/auxo/hyprland-repo"; : > "$ROOT/var/lib/auxo/hyprland-repo/x86_64-repodata"   # what the ISO ships
out=$("$T" desktop hyprland --user alex --replace 2>&1); echo "$out" | sed 's/^/    /' | head -8
check "uses Auxo's local Hyprland repository"  "grep -qx 'repository=/var/lib/auxo/hyprland-repo' $ROOT/etc/xbps.d/20-hyprland.conf"
check "the dead hyprland-void repo is replaced" "! grep -q Makrennel $ROOT/etc/xbps.d/20-hyprland.conf && ! grep -rq Makrennel $PKG/bin $PKG/lib/auxo_desktops.py --exclude=auxo_desktops.py"
check "no signing key to accept"               "! echo \"\$out\" | grep -q 'signing key'"
check "every build is a newer package version, so auxo-update installs it" "v=\$(PRINT_VERSION=1 $HERE/packages/build-xbps.sh) && echo \"\$v\" | grep -qx \"\$(sed 's/[.]/[.]/g' $HERE/VERSION)[.][0-9]\\{8,\\}\" && grep -q 'auxo-tools-\${PKGVER}_' $HERE/packages/build-xbps.sh && grep -q 'auxo-installer-\${PKGVER}_' $HERE/packages/build-xbps.sh"
check "auxo-fetch-repo is packaged and parses" "sh -n $PKG/libexec/auxo-fetch-repo && grep -q auxo-fetch-repo $HERE/packages/build-xbps.sh"
FR=$(mktemp -d); mkdir -p "$FR/src"; printf 'x' > "$FR/src/a-1_1.x86_64.xbps"; printf 'r' > "$FR/src/x86_64-repodata"; tar -cf "$FR/p.tar" -C "$FR/src" .
check "auxo-fetch-repo makes a local repo from an archive" "PATH=\"$FR/bin:\$PATH\" sh $PKG/libexec/auxo-fetch-repo file://$FR/p.tar $FR/repo && [ -f $FR/repo/a-1_1.x86_64.xbps ] && [ -f $FR/repo/x86_64-repodata ]"
# 5.10: an unchanged archive isn't downloaded again; a stalled one gives up; Ctrl+C stops auxo-update
PORT=$(( 20000 + RANDOM % 20000 ))
( cd "$FR" && exec python3 -m http.server "$PORT" --bind 127.0.0.1 >/dev/null 2>&1 ) & HTTP=$!
sleep 1
sh "$PKG/libexec/auxo-fetch-repo" "http://127.0.0.1:$PORT/p.tar" "$FR/web" test >/dev/null 2>&1
check "…from the web, remembering its date"           "[ -f $FR/web/a-1_1.x86_64.xbps ] && [ -f $FR/web.stamp ]"
check "…and not downloading it again when unchanged"  "sh $PKG/libexec/auxo-fetch-repo http://127.0.0.1:$PORT/p.tar $FR/web test 2>&1 | grep -q 'already the newest'"
kill "$HTTP" 2>/dev/null
check "downloads say what they are, with timeouts"   "grep -q -- '--speed-limit' $PKG/libexec/auxo-fetch-repo && grep -q -- '--progress-bar' $PKG/libexec/auxo-fetch-repo && grep -q \"Auxo's Hyprland (about 50 MB)\" $PKG/bin/auxo-update"
check "Ctrl+C stops the whole update"                 "grep -q \"trap .*exit 130' INT\" $PKG/bin/auxo-update"
rm -rf "$FR"
check "installs hyprland + session base"     "echo \"\$out\" | grep -E 'xbps-install -y .*hyprland' | grep -q elogind"
check "skips packages already installed"     "! echo \"\$out\" | grep -E 'xbps-install -y .* konsole( |$)' >/dev/null"
check "enables dbus, elogind, NetworkManager" "enabled dbus && enabled elogind && enabled NetworkManager"
check "dhcpcd handed over to NetworkManager" "! enabled dhcpcd"
check "Plasma is gone from the desktops"     "! python3 -c \"import sys; sys.path.insert(0,'$PKG/lib'); from auxo_desktops import DESKTOPS; sys.exit('plasma' not in DESKTOPS)\""
check "SDDM on, greetd off"                  "enabled sddm && ! enabled greetd"
check "SDDM gets tty1: no text login there"  "! enabled agetty-tty1"
check "rice copied: hyprland.conf (0.49 syntax)" "grep -q 'source = ~/.config/auxo/colors-hyprland.conf' $ROOT/home/alex/.config/hypr/hyprland.conf"
check "rice uses the polkit launcher"        "grep -q 'exec-once = auxo-polkit-agent' $ROOT/home/alex/.config/hypr/hyprland.conf"
check "hyprpaper 0.7 syntax"                 "grep -q '^preload = ~/.config/auxo/wallpaper.png' $ROOT/home/alex/.config/hypr/hyprpaper.conf"
check "the shell's colours are written"       "python3 -c 'import json,sys; p=json.load(open(sys.argv[1])); sys.exit(not p[\"accent\"].startswith(\"#\"))' $ROOT/home/alex/.config/auxo/palette.json"
check "login starts Hyprland via auxo-session (D-Bus + Sway fallback)" "grep -q '^Session=/usr/share/wayland-sessions/auxo.desktop' $ROOT/var/lib/sddm/state.conf && grep -q '^Exec=auxo-session hyprland' $PKG/share/sessions/wayland/auxo.desktop && grep -q 'dbus-run-session Hyprland' $PKG/bin/auxo-session && grep -q 'WLR_RENDERER=pixman' $PKG/bin/auxo-session"
check "you're the user it shows"             "grep -q '^User=alex' $ROOT/var/lib/sddm/state.conf"
check "auxo.conf DESKTOP=hyprland"           "grep -q 'DESKTOP=\"hyprland\"' $ROOT/etc/auxo/auxo.conf"
mkdir -p "$ROOT/home/alex/.config/hypr"; echo "-- old" > "$ROOT/home/alex/.config/hypr/hyprland.lua"
"$T" rice hyprland --user alex >/dev/null 2>&1
check "re-applying keeps a backup"           "test -f $ROOT/home/alex/.config/hypr/hyprland.conf.auxo-bak"
check "old Lua config from Arch Auxo parked" "test -f $ROOT/home/alex/.config/hypr/hyprland.lua.auxo-bak && ! test -f $ROOT/home/alex/.config/hypr/hyprland.lua"

echo "▲ desktop i3 / sway / gnome / none"
"$T" desktop i3 --user alex >/dev/null 2>&1
check "i3 config + polybar launch exec"      "test -x $ROOT/home/alex/.config/polybar/launch.sh && grep -q colors-i3 $ROOT/home/alex/.config/i3/config"
check "i3 starts with a D-Bus session"       "grep -q '^Session=/usr/share/xsessions/auxo-i3.desktop' $ROOT/var/lib/sddm/state.conf && grep -q '^Exec=dbus-run-session i3' $PKG/share/sessions/x11/auxo-i3.desktop"
"$T" desktop sway --user alex >/dev/null 2>&1
check "sway config"                          "grep -q colors-sway $ROOT/home/alex/.config/sway/config && grep -q 'sway/workspaces' $ROOT/home/alex/.config/waybar/config.jsonc"
check "sway uses the polkit launcher"        "grep -q 'exec auxo-polkit-agent' $ROOT/home/alex/.config/sway/config"
check "mako config generated w/ accent"      "grep -q 'border-color=#34d399' $ROOT/home/alex/.config/mako/config"
mkdir -p "$ROOT/etc/dconf/db/local.d"; printf '[org/gnome/shell]\n' > "$ROOT/etc/dconf/db/local.d/00-auxo"
out=$("$T" desktop gnome --user alex 2>&1)
check "GNOME: gnome-core + gdm"              "echo \"\$out\" | grep -E 'xbps-install -y ' | grep -q 'gnome-core' && echo \"\$out\" | grep -E 'xbps-install -y ' | grep -q ' gdm'"
check "GNOME uses GDM, greetd off"           "enabled gdm && ! enabled greetd"
check "GDM remembers the GNOME session"      "grep -q 'Session=gnome' $ROOT/var/lib/AccountsService/users/alex"
check "old GNOME rice cleaned up"            "[ ! -e $ROOT/etc/dconf/db/local.d/00-auxo ]"
"$T" desktop none --user alex >/dev/null 2>&1
check "none → no display manager"            "! enabled gdm && ! enabled greetd && ! enabled sddm"
check "none → the text login on tty1 again"  "enabled agetty-tty1"

echo "▲ Qt colours (kdeglobals: Qt apps read it on every desktop)"
"$T" accent rose --no-grub --no-initramfs --user alex >/dev/null 2>&1
K="$ROOT/home/alex/.config/kdeglobals"
check "colours written for first login"      "grep -q '^\\[Colors:Window\\]' $K && grep -q '^\\[Colors:Header\\]\\[Inactive\\]' $K"
check "no Plasma theme shipped (5.0)"        "[ ! -e $PKG/share/plasma ] && ! grep -q 'share/plasma' $HERE/packages/build-xbps.sh"

echo "▲ live wallpaper change per desktop"
FB="$ROOT/fakebin"; mkdir -p "$FB"
for b in hyprctl hyprpaper swaymsg feh i3-msg gsettings plasma-apply-wallpaperimage plasma-apply-colorscheme xfconf-query makoctl; do printf '#!/bin/sh\n' > "$FB/$b"; chmod +x "$FB/$b"; done
sa() { local o; o=$(XDG_CURRENT_DESKTOP="$1" PATH="$FB:$PATH" "$T" session-apply --accent emerald 2>&1); printf '%s\n' "$o"; }
check "KDE: Auxo colour scheme + accent"     "sa KDE | grep -q 'plasma-apply-colorscheme --accent-color .#34d399. AuxoDark'"
check "KDE: plasma wallpaper"                "sa KDE | grep -q 'plasma-apply-wallpaperimage /usr/share/wallpapers/auxo-mood-verdant.png'"
check "GNOME: gsettings picture-uri"         "sa GNOME | grep -q 'org.gnome.desktop.background picture-uri file:///usr/share/wallpapers/auxo-mood-verdant.png'"
check "Hyprland: hyprpaper restarted"        "sa Hyprland | grep -q 'hyprctl dispatch exec hyprpaper'"
check "Sway: output bg"                      "sa sway | grep -q \"swaymsg output '\\*' bg /usr/share/wallpapers/auxo-mood-verdant.png fill\""
check "i3: feh"                              "sa i3 | grep -q 'feh --no-fehbg --bg-fill /usr/share/wallpapers/auxo-mood-verdant.png'"

echo "▲ shell / kernel"
unmark fish-shell
out=$("$T" shell fish --user alex 2>&1)
check "fish = fish-shell on Void + chsh"     "echo \"\$out\" | grep -q 'xbps-install -y fish-shell' && echo \"\$out\" | grep -q 'chsh -s /usr/bin/fish alex'"
printf '# stub\n' > "$ROOT/home/alex/.zshrc"
"$T" shell zsh --user alex >/dev/null 2>&1
check "zsh: Auxo zshrc replaces the stub"    "grep -q auxo/shell/prompt.zsh $ROOT/home/alex/.zshrc && grep -q 'stub' $ROOT/home/alex/.zshrc.auxo-bak"
check "fish config seeded"                   "grep -q prompt.fish $ROOT/home/alex/.config/fish/config.fish"
out=$("$T" shell bash --user alex 2>&1); "$T" shell bash --user alex >/dev/null 2>&1
check "bash prompt sourced once"             "[ \$(grep -c prompt.bash $ROOT/home/alex/.bashrc) = 1 ]"
out=$("$T" kernel linux-lts --no-grub 2>&1)
check "kernel: LTS meta + headers"           "echo \"\$out\" | grep -q 'xbps-install -y linux-lts\$' && echo \"\$out\" | grep -q 'xbps-install -y linux-lts-headers'"
check "kernel: default = versioned image"    "grep -q 'GRUB_TOP_LEVEL=\"/boot/vmlinuz-6.12.0_1\"' $ROOT/etc/default/grub"
check "kernel: auxo.conf KERNEL"             "grep -q 'KERNEL=\"linux-lts\"' $ROOT/etc/auxo/auxo.conf"
check "invalid kernel rejected"              "! \"$T\" kernel linux-zen >/dev/null 2>&1"

echo "▲ kernel hook (49-auxo-default-kernel)"
H="$PKG/etc/kernel.d/post-install/49-auxo-default-kernel"
HK="$ROOT/hooktest"; mkdir -p "$HK/bin" "$HK/boot"
printf '#!/bin/sh\necho "linux6.12>=0_1"\necho "linux-base>=0_1"\n' > "$HK/bin/xbps-query"; chmod +x "$HK/bin/xbps-query"
printf 'KERNEL="linux-lts"\n' > "$HK/auxo.conf"; printf 'GRUB_TOP_LEVEL="/boot/vmlinuz-6.12.0_1"\n' > "$HK/grub"; touch "$HK/boot/vmlinuz-6.12.9_1"
sed -e "s|/etc/auxo/auxo.conf|$HK/auxo.conf|; s|/etc/default/grub|$HK/grub|; s|/boot/vmlinuz-|$HK/boot/vmlinuz-|g" "$H" > "$HK/hook"
PATH="$HK/bin:$PATH" sh "$HK/hook" linux6.12 6.12.9_1
check "hook follows an LTS update"           "grep -q 'GRUB_TOP_LEVEL=\"$HK/boot/vmlinuz-6.12.9_1\"' $HK/grub && [ \$(grep -c GRUB_TOP_LEVEL $HK/grub) = 1 ]"
touch "$HK/boot/vmlinuz-6.18.2_1"; PATH="$HK/bin:$PATH" sh "$HK/hook" linux6.18 6.18.2_1
check "hook ignores other kernels"           "grep -q 'vmlinuz-6.12.9_1' $HK/grub"

echo "▲ drivers / nvidia"
out=$(AUXO_TEST_GPU="10de:2684 NVIDIA RTX 4090" "$T" drivers 2>&1)
check "Turing+ → nvidia (open modules)"      "echo \"\$out\" | grep -q 'NVIDIA GPU → nvidia\$'"
check "nonfree repo enabled first"           "echo \"\$out\" | grep -q 'xbps-install -y void-repo-nonfree'"
check "driver + headers for each kernel"     "echo \"\$out\" | grep -q 'xbps-install -y nvidia' && [ -e $ROOT/var/db/xbps/.auxo-test/linux-headers ] && [ -e $ROOT/var/db/xbps/.auxo-test/linux-lts-headers ]"
check "modeset written"                      "grep -q 'nvidia_drm modeset=1' $ROOT/etc/modprobe.d/auxo-nvidia.conf"
check "initramfs rebuilt with dracut"        "echo \"\$out\" | grep -q 'dracut --regenerate-all --force'"
out=$(AUXO_TEST_GPU="10de:1b80 NVIDIA GTX 1080" "$T" nvidia on 2>&1)
check "Pascal → nvidia580"                   "echo \"\$out\" | grep -q 'xbps-install -y nvidia580'"
out=$(AUXO_TEST_GPU="10de:1180 NVIDIA GTX 680" "$T" nvidia status 2>&1)
check "Kepler → nvidia470"                   "echo \"\$out\" | grep -q 'fits        nvidia470'"
check "too-old GPU refused politely"         "! AUXO_TEST_GPU='10de:0640 NVIDIA 9500GT' \"$T\" nvidia on >/dev/null 2>&1"
out=$("$T" nvidia off 2>&1)
check "nvidia off → nouveau"                 "[ ! -e $ROOT/etc/modprobe.d/auxo-nvidia.conf ] && grep -q 'NVIDIA=\"nouveau\"' $ROOT/etc/auxo/auxo.conf"
"$T" nvidia prime >/dev/null 2>&1
check "prime-run installed"                  "test -x $ROOT/usr/local/bin/prime-run && grep -q __NV_PRIME_RENDER_OFFLOAD=1 $ROOT/usr/local/bin/prime-run"
mark_installed qemu-ga spice-vdagent virtualbox-ose-guest open-vm-tools
out=$(AUXO_TEST_VIRT=kvm AUXO_TEST_GPU="1234:0001 QXL" "$T" drivers --prune 2>&1)
check "VM prune: keeps qemu tools on KVM"    "enabled qemu-ga && enabled spice-vdagentd && ! echo \"\$out\" | grep -q 'xbps-remove.*qemu-ga'"
check "VM prune: drops other hypervisors"    "echo \"\$out\" | grep -q 'xbps-remove -y -R virtualbox-ose-guest' && echo \"\$out\" | grep -q 'xbps-remove -y -R open-vm-tools'"
unmark qemu-ga spice-vdagent virtualbox-ose-guest open-vm-tools

out=$(AUXO_TEST_GPU="8086:a780 Intel UHD" "$T" drivers 2>&1)
check "drivers still finish if microcode fails" "echo \"\$out\" | grep -q 'drivers done'"

echo "▲ scheduler / power"
out=$("$T" scheduler lavd --mode gaming 2>&1)
check "scx + scx-loader installed"           "echo \"\$out\" | grep -q 'xbps-install -y scx scx-loader'"
check "loader config: lavd, Gaming"          "grep -q 'default_sched = \"scx_lavd\"' $ROOT/etc/scx_loader.toml && grep -q 'default_mode = \"Gaming\"' $ROOT/etc/scx_loader.toml"
check "scx-loader service enabled"           "enabled scx-loader && enabled dbus"
check "loader config is valid TOML"          "python3 -c 'import tomllib,sys; tomllib.load(open(sys.argv[1],\"rb\"))' $ROOT/etc/scx_loader.toml"
"$T" scheduler off >/dev/null 2>&1
check "scheduler off"                        "! enabled scx-loader"
check "unknown scheduler rejected"           "! \"$T\" scheduler bogus >/dev/null 2>&1"
out=$("$T" power performance 2>&1)
check "power profile daemon on"              "enabled power-profiles-daemon && grep -q 'POWER=\"performance\"' $ROOT/etc/auxo/auxo.conf"

echo "▲ firewall / dns"
out=$("$T" firewall on 2>&1)
check "ufw: deny in, allow out, enabled"     "echo \"\$out\" | grep -q 'ufw default deny incoming' && echo \"\$out\" | grep -q 'ufw default allow outgoing' && enabled ufw"
"$T" firewall off >/dev/null 2>&1
check "firewall off"                         "! enabled ufw"
"$T" dns quad9 >/dev/null 2>&1
check "DNS: NetworkManager global servers"   "grep -q '^servers=9.9.9.9,149.112.112.112' $ROOT/etc/NetworkManager/conf.d/50-auxo-dns.conf && grep -q 'global-dns-domain' $ROOT/etc/NetworkManager/conf.d/50-auxo-dns.conf"
"$T" dns auto >/dev/null 2>&1
check "DNS: auto removes the override"       "[ ! -e $ROOT/etc/NetworkManager/conf.d/50-auxo-dns.conf ]"

echo "▲ cleanup / flatpak / mirrors / repo"
out=$("$T" cleanup 2>&1)
check "cleanup: cache + orphans"             "echo \"\$out\" | grep -q 'xbps-remove -Ooy'"
check "cleanup: old kernels via vkpurge"     "echo \"\$out\" | grep -q 'vkpurge rm all'"
out=$("$T" flatpak on 2>&1)
check "flatpak + flathub"                    "echo \"\$out\" | grep -q 'xbps-install -y flatpak' && echo \"\$out\" | grep -q 'remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo'"
out=$("$T" mirrors --url https://mirrors.example.org/voidlinux 2>&1)
check "mirrors: xmirror --set"               "echo \"\$out\" | grep -q 'xmirror -s https://mirrors.example.org/voidlinux'"
out=$("$T" repo multilib 2>&1)
check "repo multilib (+ multilib-nonfree)"   "echo \"\$out\" | grep -q 'xbps-install -y void-repo-multilib void-repo-multilib-nonfree'"

echo "▲ snapshots / zram"
out=$("$T" snapshots on --no-now --no-grub --description test 2>&1)
check "snapper config for /"                 "grep -q 'SUBVOLUME=\"/\"' $ROOT/etc/snapper/configs/root"
check "SNAPPER_CONFIGS=root"                 "grep -q 'SNAPPER_CONFIGS=\"root\"' $ROOT/etc/conf.d/snapper"
check "cron (timeline) + grub-btrfs on"      "enabled cronie && enabled grub-btrfs"
check "first snapshot taken"                 "echo \"\$out\" | grep -q 'snapper --no-dbus -c root create -d test'"
check "snapshots refused on ext4"            "! AUXO_TEST_FSTYPE=ext4 \"$T\" snapshots on >/dev/null 2>&1"
"$T" snapshots off >/dev/null 2>&1
check "snapshots off"                        "! enabled grub-btrfs && grep -q 'SNAPSHOTS=\"off\"' $ROOT/etc/auxo/auxo.conf"
"$T" zram on >/dev/null 2>&1
check "zramen: zstd, half of RAM"            "grep -q 'ZRAM_COMP_ALGORITHM=zstd' $ROOT/etc/sv/zramen/conf && grep -q 'ZRAM_SIZE=50' $ROOT/etc/sv/zramen/conf && enabled zramen"
"$T" zram off >/dev/null 2>&1
check "zram off"                             "! enabled zramen"

echo "▲ no boot splash"
check "ISO ships no plymouth"                "! grep -qx plymouth $HERE/mklive/packages.txt"
check "D-Bus starts elogind through runit"   "grep -q '^Exec=/usr/libexec/auxo/elogind-activate' $PKG/share/dbus-1/system-services/org.freedesktop.login1.service && sh -n $PKG/libexec/elogind-activate && grep -q 'sv -w 15 start elogind' $PKG/libexec/elogind-activate"
check "login1 override is packaged first"    "grep -q 'usr/local/share/dbus-1/system-services' $HERE/packages/build-xbps.sh && grep -q 'libexec/elogind-activate' $HERE/packages/build-xbps.sh"
check "initramfs never gets plymouth"        "grep -q '^omit_dracutmodules+=\" plymouth \"' $PKG/dracut/90-auxo-no-plymouth.conf && grep -q 'dracut.conf.d/\"' $HERE/packages/build-xbps.sh"
check "the splash runs from runit, with a watchdog" "grep -q 'plymouthd --mode=boot' $PKG/etc/runit/core-services/03-auxo-splash.sh && grep -q 'sleep 25; plymouth quit' $PKG/etc/runit/core-services/03-auxo-splash.sh && grep -q 'plymouth quit' $PKG/etc/runit/core-services/99-auxo-splash-quit.sh && grep -q 'core-services/\*.sh' $HERE/packages/build-xbps.sh"
out=$(AUXO_DRY_RUN=1 "$T" bootanim on 2>&1)
check "bootanim on: the Plymouth splash" "echo \"\$out\" | grep -q 'splash'"

echo "▲ permissions: a root command never leaves your home root-owned"
check "fix-permissions + every root command gives the home back" "grep -q 'def give_home_back' $PKG/lib/auxo_core.py && grep -q '_give_homes_back(args)' $T && grep -q 'fix-permissions' $PKG/bin/auxo-update"
if [ "$(id -u)" = 0 ] && id nobody >/dev/null 2>&1; then
  FR=$(mktemp -d); mkdir -p "$FR/home/nobody/.local/share/icons/Auxo/places" "$FR/home/nobody/.local/share/Steam/big"
  touch "$FR/home/nobody/.local/share/icons/Auxo/places/folder.svg" "$FR/home/nobody/.zshrc" "$FR/home/nobody/.local/share/Steam/big/x"
  n=$(AUXO_ROOT="$FR" AUXO_DRY_RUN='' python3 -c "import sys; sys.path.insert(0,'$PKG/lib'); import auxo_core as c; print(c.give_home_back('nobody'))")
  check "root-owned icons and dotfiles go back to the user (Steam's folder is left alone)" "[ \"\$(stat -c %U $FR/home/nobody/.local/share/icons/Auxo/places/folder.svg)\" = nobody ] && [ \"\$(stat -c %U $FR/home/nobody/.zshrc)\" = nobody ] && [ \"\$(stat -c %U $FR/home/nobody/.local/share/Steam/big/x)\" = root ] && [ $n -ge 4 ]"
  rm -rf "$FR"
fi
echo "▲ 5.8: the bar, the dock, the main monitor, idle"
SJ="$ROOT/home/alex/.config/auxo/shell.json"
"$T" bar set right=clock,status,power position=bottom floating=off --user alex >/dev/null 2>&1
check "bar set: pieces, position, floating"      "python3 -c \"import json; b=json.load(open('$SJ'))['bar']; assert b['right']==['clock','status','power'] and b['position']=='bottom' and b['floating'] is False\""
check "unknown pieces are refused"               "! \"$T\" bar set left=banana --user alex 2>/dev/null"
"$T" dock size=60 autohide=on --user alex >/dev/null 2>&1
"$T" bar layout island --user alex >/dev/null 2>&1
check "dock settings and the island layout keep the bar" "python3 -c \"import json; c=json.load(open('$SJ')); assert c['dock']['size']==60 and c['dock']['autohide'] and c['layout']=='auxo' and c['bar']['position']=='bottom'\""
"$T" primary DP-2 --bar primary --user alex >/dev/null 2>&1
check "main monitor: shell.json + Hyprland (workspace 1, cursor, XWayland primary)" "grep -q '\"primary\": \"DP-2\"' $SJ && grep -q 'monitor:DP-2' $ROOT/home/alex/.config/auxo/primary-hyprland.conf && grep -q 'xrandr --output DP-2 --primary' $ROOT/home/alex/.config/auxo/primary-hyprland.conf"
mkdir -p "$ROOT/home/alex/.config/hypr"
"$T" idle --lock never --screen never --user alex >/dev/null 2>&1
check "idle: never lock, never blank (no listeners)" "! grep -q listener $ROOT/home/alex/.config/hypr/hypridle.conf && grep -q 'LOCK=\"0\"' $ROOT/home/alex/.config/auxo/idle.conf"
"$T" idle --lock 10 --screen 15 --user alex >/dev/null 2>&1
check "idle: lock after 10, screen off after 15"  "grep -q 'timeout = 600' $ROOT/home/alex/.config/hypr/hypridle.conf && grep -q 'timeout = 900' $ROOT/home/alex/.config/hypr/hypridle.conf"
check "the desktops start auxo-idle, and the rice's default never locks" "grep -q 'exec-once = auxo-idle' $PKG/share/auxo/rices/hyprland/hypr/hyprland.conf && grep -q '^exec auxo-idle' $PKG/share/auxo/rices/sway/sway/config && ! grep -q listener $PKG/share/auxo/rices/hyprland/hypr/hypridle.conf"
check "Axo isn't on the desktop by default"       "python3 -c \"import sys; sys.path.insert(0,'$PKG/lib'); import auxo_axo; assert auxo_axo.DEFAULTS['mode']=='off'\""
echo "▲ 5.8: the theme gallery"
"$T" theme campfire --user alex >/dev/null 2>&1
LK=$(python3 -c "import sys; sys.path.insert(0,'$PKG/lib'); import auxo_look; print(auxo_look.path('/home/alex'))")
check "theme campfire: wallpaper and corners" "grep -q 'auxo-axo-campfire.png' $ROOT$LK && grep -q 'rounding=\"22\"' $ROOT$LK"
if [ "$(id -u)" = 0 ]; then
  check "theme campfire as root: its amber accent too" "grep -q 'ACCENT=\"amber\"' $ROOT/etc/auxo/auxo.conf"
fi
check "every theme's wallpaper ships"            "python3 -c \"import sys,os; sys.path.insert(0,'$PKG/lib'); import auxo_themes as T; assert all(os.path.exists('$PKG/share/wallpapers/'+w) for _n,_d,_a,w,_l in T.THEMES.values())\""
"$T" accent blood >/dev/null 2>&1
echo "▲ 5.8: the lock screen"
"$T" look set shell=rounded --user alex >/dev/null 2>&1
LOCK="$ROOT/home/alex/.config/auxo/lock-hyprland.conf"
check "rounded: a pill password field, the clock, what's playing" "grep -q 'rounding = -1' $LOCK && grep -q 'font_family = Inter Light' $LOCK && grep -q playerctl $LOCK"
"$T" look set shell=pixel --user alex >/dev/null 2>&1
check "pixel: the 5.6 lock screen"               "grep -q 'Pixelify Sans Bold' $LOCK && grep -q 'rounding = 0' $LOCK"
"$T" look set shell=rounded --user alex >/dev/null 2>&1
check "the rice's hyprlock.conf just loads it"   "grep -q 'source = ~/.config/auxo/lock-hyprland.conf' $PKG/share/auxo/rices/hyprland/hypr/hyprlock.conf"
echo "▲ auxo-update: Hyprland built for Void's older libraries doesn't block the update"
UP=$(mktemp -d)
mkdir -p "$UP/bin" "$UP/xbps.d"
cat > "$UP/bin/xbps-install" <<'FAKE'
#!/bin/sh
echo "$*" >> "$UPD/log"
case " $* " in
  *" -f"*" hyprgraphics imlib2 "*) case " $* " in *" -fn "*) exit 0 ;; esac; touch "$UPD/fixed"; exit 0 ;;
  *" -f"*" hyprgraphics "*)   # the newer libjxl breaks a Void package still built for the old one
     echo "imlib2-1.13.0_1: broken, unresolvable shlib \`libjxl.so.0.12'"; exit 1 ;;
esac
[ -e "$UPD/fixed" ] && exit 0
echo "hyprgraphics-0.1.3_50: broken, unresolvable shlib \`libjxl.so.0.12'"
echo "hyprgraphics-0.1.3_50: broken, unresolvable shlib \`libjxl_threads.so.0.12'"
echo "ERROR: Transaction aborted due to unresolved shlibs."
exit 1
FAKE
printf '#!/bin/sh\nexit 0\n' > "$UP/bin/xbps-query"
printf '#!/bin/sh\necho "$1" > "$UPD/fetched"; mkdir -p "$2"; touch "$2/hyprgraphics-0.1.3_50.x86_64.xbps"\n' > "$UP/fetch"
chmod +x "$UP/bin/"* "$UP/fetch"
{ echo 'step() { :; }; note() { echo "NOTE: $*"; }; SUDO=; yes=()'
  echo "FETCH=$UP/fetch; RELEASES=rxvy-dev/AUXO; HREPO=$UP/hrepo; XBPSD=$UP/xbps.d"
  sed -n '/^step "Packages"/,/^# Auxo.s own tools aren.t in Void/p' "$PKG/bin/auxo-update"
  echo 'echo UPDATED'; } > "$UP/run.sh"
out=$(UPD=$UP PATH="$UP/bin:$PATH" bash "$UP/run.sh" 2>&1)
check "fetches Auxo's newest Hyprland before updating"  "grep -q 'releases/latest/download/hyprland-x86_64.tar' $UP/fetched && grep -q 'repository=$UP/hrepo' $UP/xbps.d/20-hyprland.conf && head -1 $UP/log | grep -q '^-Su'"
check "a held-back Hyprland package: Auxo's build put back (with what else needs the newer library), then the update goes on" "grep -q -- '^-f -R $UP/hrepo hyprgraphics imlib2\$' $UP/log && tail -1 $UP/log | grep -q '^-Su' && echo \"\$out\" | grep -q UPDATED && echo \"\$out\" | grep -q 'hyprgraphics (Hyprland) was built for'"
check "every Hyprland build gets a newer revision"      "grep -q 's/^revision=.*/revision=\$REV/' $HERE/packages/hyprland/build.sh"
rm -rf "$UP"

echo "▲ 5.10: Auxo's app icons follow the theme"
mkdir -p "$ROOT/usr/share/icons/hicolor/scalable/apps"
cp "$PKG/share/icons/hicolor/scalable/apps/auxo-settings.svg" "$PKG/share/icons/hicolor/scalable/apps/auxo-playroom.svg" "$ROOT/usr/share/icons/hicolor/scalable/apps/"
"$T" look set app_icons=theme --user alex >/dev/null 2>&1
AI="$ROOT/home/alex/.local/share/icons/hicolor/scalable/apps"
check "a themed copy in your own icon folder, in the accent" "grep -q 'auxo-appicons: themed copy' $AI/auxo-settings.svg && ! grep -q '#8b5cf6' $AI/auxo-settings.svg"
check "Axo's dark tile is kept as drawn"       "! test -f $AI/auxo-playroom.svg"
"$T" look set mode=light --user alex >/dev/null 2>&1
check "light mode: a white tile"                 "grep -q 'stop-color=\"#ffffff\"' $AI/auxo-settings.svg"
"$T" look set app_icons=original --user alex >/dev/null 2>&1
check "original: the copies go"                  "! test -f $AI/auxo-settings.svg"
"$T" look set mode=dark --user alex >/dev/null 2>&1

echo "▲ 5.10: the volume popup"
check "volume keys always show the popup (also at 100%, 0 and muted)" "[ \$(grep -c 'DEFAULT_AUDIO_SINK@.*; auxo-shell osd volume$' $PKG/share/auxo/rices/hyprland/hypr/hyprland.conf) = 3 ] && [ \$(grep -c 'DEFAULT_AUDIO_SINK@.*; auxo-shell osd volume$' $PKG/share/auxo/rices/sway/sway/config) = 3 ]"
check "auxo-update fixes the keys in your own config" "grep -q 'auxo-shell osd volume/' $PKG/bin/auxo-update"

echo "▲ 5.9: smooth and calm animations"
LH="$ROOT/home/alex/.config/auxo/look-hyprland.conf"
check "calm by default: windows glide in, workspaces slide" "grep -q 'animations=\"calm\"' $ROOT$LK && grep -q 'bezier = glide' $LH && grep -q 'workspaces, 1, 5.5, settle, slide' $LH"
check "the shell moves calmly too"              "grep -q '\"motion\": \"calm\"' $ROOT/home/alex/.config/auxo/palette.json"
"$T" look set animations=snappy --user alex >/dev/null 2>&1
check "snappy: quick, with a little bounce"     "grep -q 'bezier = snap' $LH && grep -q '\"motion\": \"snappy\"' $ROOT/home/alex/.config/auxo/palette.json"
"$T" look set animations=on --user alex >/dev/null 2>&1
check "each style's own: no override"           "! grep -q bezier $LH && grep -q 'enabled = true' $LH"
"$T" look set animations=off --user alex >/dev/null 2>&1
check "off"                                     "grep -q 'enabled = false' $LH"
sed -i '/animations:/d; s/^animations=.*/animations="on"/' "$ROOT$LK"
check "5.8 look files (animations on) become calm" "AUXO_ROOT=$ROOT python3 -c \"import sys; sys.path.insert(0,'$PKG/lib'); import auxo_look; assert auxo_look.load('/home/alex')['animations']=='calm'\""
"$T" look set animations=calm --user alex >/dev/null 2>&1
check "the main rice is calm on its own"        "grep -q 'bezier = glide' $PKG/share/auxo/rices/hyprland/hypr/hyprland.conf"
echo "▲ fast boot"
"$T" fastboot on --no-initramfs --no-grub >/dev/null 2>&1
check "fastboot on: hostonly + zstd initramfs"  "grep -q 'hostonly=\"yes\"' $ROOT/etc/dracut.conf.d/10-auxo-fastboot.conf && grep -q zstd $ROOT/etc/dracut.conf.d/10-auxo-fastboot.conf"
check "…and a 2 s boot menu"                    "grep -q '^GRUB_TIMEOUT=2' $ROOT/etc/default/grub"
"$T" fastboot off --no-initramfs --no-grub >/dev/null 2>&1
check "fastboot off puts it back"               "! test -f $ROOT/etc/dracut.conf.d/10-auxo-fastboot.conf && grep -q '^GRUB_TIMEOUT=5' $ROOT/etc/default/grub"
echo "▲ Auxo Mono icons"
"$T" look set icons=mono --user alex >/dev/null 2>&1
MONO="$ROOT/home/alex/.local/share/icons/Auxo-Mono"
check "look icons mono writes the theme"        "test -f $MONO/index.theme && grep -q 'Inherits=Papirus-Dark' $MONO/index.theme"
check "drawn in the accent, for apps and places" "test -f $MONO/scalable/apps/auxo-settings.svg && test -e $MONO/scalable/places/folder-music.svg && test -L $MONO/scalable/apps/kitty.svg && grep -q \"\$(python3 -c 'import sys; sys.path.insert(0,\"'$PKG/lib'\"); import auxo_palette, json; print(json.load(open(\"'$ROOT/home/alex/.config/auxo/palette.json'\"))[\"accent\"])')\" $MONO/scalable/apps/auxo-settings.svg"
check "GTK and Qt use it"                       "grep -q 'gtk-icon-theme-name=Auxo-Mono' $ROOT/home/alex/.config/gtk-3.0/settings.ini && grep -q 'icon_theme=Auxo-Mono' $ROOT/home/alex/.config/qt6ct/qt6ct.conf"
"$T" look set icons=papirus --user alex >/dev/null 2>&1
check "back to Papirus removes it"              "! test -d $MONO"
echo "▲ game overlay"
mkdir -p "$ROOT/usr/share/applications"
printf '[Desktop Entry]\nName=Steam\nExec=/usr/bin/steam %%U\n' > "$ROOT/usr/share/applications/steam.desktop"
mkdir -p "$ROOT/usr/share/fonts/inter" "$ROOT/home/alex/.config/autostart"
echo "font" > "$ROOT/usr/share/fonts/inter/InterVariable.ttf"
printf '[Desktop Entry]\nName=Steam\nExec=/usr/bin/steam %%U -silent\n' > "$ROOT/home/alex/.config/autostart/steam.desktop"
out=$("$T" overlay on --user alex --position top-right 2>&1)
MH="$ROOT/home/alex/.config/MangoHud/MangoHud.conf"
check "overlay on installs MangoHud (and vkcube, to test it)" "echo \"\$out\" | grep -q 'xbps-install -y MangoHud Vulkan-Tools'"
check "all four stat groups, in Auxo's look"   "( for k in fps frametime cpu_temp gpu_temp ram vram time battery 'position=top-right' 'round_corners=8'; do grep -q \"\$k\" $MH || exit 1; done )"
check "its font sits in your home (Steam's games can't see /usr/share/fonts)" "grep -q '^font_file=/home/alex/.config/MangoHud/auxo-rounded.ttf' $MH && test -f $ROOT/home/alex/.config/MangoHud/auxo-rounded.ttf"
check "Steam starts games with it"             "grep -q '^Exec=env MANGOHUD=1 /usr/bin/steam %U' $ROOT/home/alex/.local/share/applications/steam.desktop"
check "…also when Steam starts with the computer" "grep -q '^Exec=env MANGOHUD=1 /usr/bin/steam %U -silent' $ROOT/home/alex/.config/autostart/steam.desktop"
mkdir -p "$ROOT/proc/4242"
echo steam > "$ROOT/proc/4242/comm"; printf 'HOME=/home/alex\0' > "$ROOT/proc/4242/environ"
check "a Steam started without it: asks for a restart" "python3 -c \"import sys,os; sys.path.insert(0,'$PKG/lib'); import auxo_overlay as O; assert O.steam_state(os.getuid())=='restart'; assert any('restart Steam' in t for ok,t in O.check('/home/alex', os.getuid(), installed=lambda p: True))\""
printf 'HOME=/home/alex\0MANGOHUD=1\0' > "$ROOT/proc/4242/environ"
check "…and knows when Steam has it"           "python3 -c \"import sys,os; sys.path.insert(0,'$PKG/lib'); import auxo_overlay as O; assert O.steam_state(os.getuid())=='on'\""
rm -rf "$ROOT/proc"
check "status"                                  "\"$T\" overlay status --user alex | grep -q 'on, top-right'"
"$T" accent ember --user alex >/dev/null 2>&1
check "follows the accent"                     "grep -q 'accent=ember' $MH"
"$T" overlay off --user alex >/dev/null 2>&1
check "overlay off removes it"                 "! test -f $MH && ! test -f $ROOT/home/alex/.local/share/applications/steam.desktop && grep -q 'OVERLAY=\"off\"' $ROOT/etc/auxo/auxo.conf"
check "…and puts Steam's own start-up entry back" "grep -q '^Exec=/usr/bin/steam %U -silent$' $ROOT/home/alex/.config/autostart/steam.desktop && ! grep -q X-Auxo $ROOT/home/alex/.config/autostart/steam.desktop && ! ls $ROOT/home/alex/.config/MangoHud/auxo-*.ttf 2>/dev/null"
unmark MangoHud
echo "▲ gaming"
out=$(AUXO_TEST_GPU="1002:744c AMD RX 7900" "$T" gaming on --user alex 2>&1)
check "nonfree + multilib repos enabled"     "( for r in nonfree multilib multilib-nonfree; do [ -e $ROOT/var/db/xbps/.auxo-test/void-repo-\$r ] || exit 1; done )"
check "gaming stack + Steam 32-bit deps"     "echo \"\$out\" | grep -q 'xbps-install -y gamemode MangoHud gamescope steam libgcc-32bit'"
check "AMD 32-bit Vulkan"                    "echo \"\$out\" | grep -q 'mesa-vulkan-radeon-32bit'"
check "sysctl + ntsync"                      "grep -q 'vm.max_map_count = 2147483642' $ROOT/etc/sysctl.d/80-auxo-gaming.conf && grep -q '^ntsync' $ROOT/etc/modules-load.d/auxo-gaming.conf"
check "enough RAM: zram left alone"            "! grep -q 'ZRAM=\"on\"' $ROOT/etc/auxo/auxo.conf"
out=$(AUXO_TEST_RAM=8589934592 "$T" gaming on --no-steam 2>&1)
check "8 GB: compressed RAM swap turned on for big games, and the low-end tip" "grep -q 'ZRAM=\"on\"' $ROOT/etc/auxo/auxo.conf && echo \"\$out\" | grep -q 'auxo-games tune --all'"
"$T" zram off >/dev/null 2>&1
out=$("$T" gaming on --no-steam 2>&1)
check "--no-steam leaves Steam out"          "! echo \"\$out\" | grep -q ' steam'"
"$T" gaming off --purge >/dev/null 2>&1
check "gaming off removes tweaks"            "! test -f $ROOT/etc/sysctl.d/80-auxo-gaming.conf && grep -q 'GAMING=\"off\"' $ROOT/etc/auxo/auxo.conf"

echo "▲ auxo-motd (terminal greeting)"
M="$PKG/bin/auxo-motd"; MH=$(mktemp -d)
mm() { HOME=$MH XDG_STATE_HOME=$MH/state XDG_CONFIG_HOME=$MH/config USER=alex AUXO_MOTD_SEED=3 "$M" "$@" 2>&1; }
out=$(mm)
check "greets the user"                      "echo \"\$out\" | grep -qE 'Good (morning|afternoon|evening), alex|Up late, alex'"
check "shows a tip"                          "echo \"\$out\" | grep -q 'tip:\\|✦'"
check "suggests auxo-update when never run"  "echo \"\$out\" | grep -q 'never updated with auxo-update'"
mkdir -p $MH/state/auxo && touch -d '20 days ago' $MH/state/auxo/last-update
out=$(mm); check "nudges when the last update is old"   "echo \"\$out\" | grep -q 'last update 20 days ago · time for auxo-update'"
touch $MH/state/auxo/last-update
out=$(mm); check "quiet when updated today"             "echo \"\$out\" | grep -q 'last update today' && ! echo \"\$out\" | grep -q 'time for'"
mm --off >/dev/null
check "--off hides it"                       "[ -z \"\$(mm)\" ]"
mm --on >/dev/null
out=$(mm); check "--on brings it back"                  "echo \"\$out\" | grep -q alex"
check "no colour codes when not a terminal"  "! echo \"\$out\" | grep -q $'\\033'"
check "survives a closed pipe"               "mm | head -c1 >/dev/null; [ \${PIPESTATUS[0]} = 0 ]"
check "summit hint exists but stays rare"    "python3 -c 'import random,sys; sys.argv=[\"x\"]; exec(open(\"$M\").read().split(\"def main\")[0]); n=sum(tip(random.Random(i))[1]==\"hint\" for i in range(2000)); sys.exit(0 if 20<n<200 else 1)'"
check "cancer research reminder ~1 in 4"     "python3 -c 'import random,sys; sys.argv=[\"x\"]; exec(open(\"$M\").read().split(\"def main\")[0]); n=sum(tip(random.Random(i))[1]==\"give\" for i in range(2000)); sys.exit(0 if 380<n<620 else 1)'"
check "--give links the Terry Fox Foundation" "mm --give | grep -q 'https://terryfox.org/?form=GENERAL'"
check "shells run it in new terminals"       "grep -q auxo-motd $PKG/share/auxo/shell/prompt.zsh && grep -q auxo-motd $PKG/share/auxo/shell/prompt.bash && grep -q auxo-motd $PKG/share/auxo/shell/prompt.fish"
check "zshrc no longer runs auxo-fetch too"  "! grep -q 'auxo-fetch --small' $PKG/share/auxo/shell/zshrc"
rm -rf $MH

echo "▲ cybervis (compiled into its own package)"
ST=$(mktemp -d)
if command -v cc >/dev/null; then
  STAGE_ONLY=1 "$HERE/packages/build-xbps.sh" "$ST" >/dev/null 2>&1
  check "cybervis compiles"                  "[ -x $ST/cybervis/usr/bin/cybervis ]"
  check "cybervis runs (help)"               "$ST/cybervis/usr/bin/cybervis help 2>&1 | grep -q 'Terminal Spectral Engine'"
  check "cybervis is in the app menu"        "grep -q '^Exec=cybervis' $ST/cybervis/usr/share/applications/cybervis.desktop && grep -q '^Terminal=true' $ST/cybervis/usr/share/applications/cybervis.desktop"
else
  echo "  (no C compiler — skipping the cybervis build)"
fi
rm -rf "$ST"
check "ISO ships cybervis, not the CJK font"  "sed 's/#.*//' $HERE/mklive/packages.txt | grep -qx cybervis && ! sed 's/#.*//' $HERE/mklive/packages.txt | grep -qx noto-fonts-cjk-sans"
check "a system log that survives a reboot (socklog, the kernel's too)" "grep -qx socklog-unix $HERE/mklive/services.txt && grep -qx nanoklogd $HERE/mklive/services.txt && grep -qx socklog-void $HERE/mklive/packages.txt && grep -q 'socklog-on' $PKG/bin/auxo-update"
check "ISO: the whole Hyprland desktop (5.10.1: live desktop), no login screen running" "for p in hyprland quickshell sway sddm firefox kitty python3-pyqt6; do sed 's/#.*//' $HERE/mklive/packages.txt | grep -qx \$p || exit 1; done && ! grep -qxE 'sddm|greetd' $HERE/mklive/services.txt && grep -qx elogind $HERE/mklive/services.txt"
check "ISO: installer, Wi-Fi + VPN tools, the console system" "for p in auxo-installer ncurses NetworkManager wireguard-tools openvpn zsh snapper terminus-font; do sed 's/#.*//' $HERE/mklive/packages.txt | grep -qx \$p || exit 1; done"
check "ISO: no NetworkManager-openvpn (350 MB of GTK and media libraries; fetched when needed)" "! sed 's/#.*//' $HERE/mklive/packages.txt | grep -qx NetworkManager-openvpn"
check "ISO: firmware the kernel never loads is left out, and auxo-update puts it back" "grep -q '535.113.01' $HERE/mklive/postsetup.sh && grep -q 'seen\[\$1\]++' $HERE/mklive/postsetup.sh && grep -q firmware-restored $PKG/bin/auxo-update"
check "live: the desktop on tty1, Setup on it; Hyprland's repo rides along; the installer cleans it all up" "grep -q 'auxo-session hyprland' $HERE/mklive/include/etc/profile.d/auxo-live.sh && [ -x $HERE/mklive/include/usr/local/bin/auxo-live-install ] && grep -q 'BOOTANIM=.off.' $HERE/mklive/postsetup.sh && grep -q 'etc/sv/auxo-installer' $HERE/installer/auxo_install/plan.py && grep -q 'auxo-live-install' $HERE/installer/auxo_install/plan.py && grep -q 'hyprland-repo' $HERE/scripts/build-iso-inner.sh && ! grep -q 'initial_session' $HERE/mklive/postsetup.sh && grep -q 'GETTY_ARGS=\"--noclear -a anon\"' $HERE/mklive/postsetup.sh"
check "live initramfs config is removed on install" "grep -q '90-auxo-live.conf' $HERE/installer/auxo_install/plan.py && grep -q '90-auxo-live.conf' $HERE/mklive/postsetup.sh"
check "package list has no stray comments"   "! sed 's/#.*//' $HERE/mklive/packages.txt | xargs | grep -q '#'"
check "ISO build installs a compiler"        "grep -q 'xbps-install -y .* gcc' $HERE/scripts/build-iso-inner.sh"

echo "▲ look engine (auxo-tweak look / mode / wallpaper)"
A="$ROOT/home/alex"; LC="$A/.config/auxo"
"$T" desktop hyprland --user alex >/dev/null 2>&1
"$T" look set gaps=16 rounding=4 border=3 blur=off bar=bottom ui_font="Fira Sans" font_size=11 --user alex --no-apply >/dev/null 2>&1
check "look.conf saved"                       "grep -q '^gaps=\"16\"' $LC/look.conf && grep -q '^ui_font=\"Fira Sans' $LC/look.conf"
check "Hyprland look: gaps, rounding, border" "grep -q 'gaps_out = 32' $LC/look-hyprland.conf && grep -q 'rounding = 4' $LC/look-hyprland.conf && grep -q 'border_size = 3' $LC/look-hyprland.conf"
check "Hyprland look: blur off"               "grep -A2 'blur' $LC/look-hyprland.conf | grep -q 'enabled = false'"
check "rice loads the look file last"         "tail -3 $A/.config/hypr/hyprland.conf | grep -q 'look-hyprland.conf'"
check "Sway + i3 look files"                  "grep -q 'gaps outer' $LC/look-sway && grep -q 'default_border pixel 3' $LC/look-i3"
check "waybar moved to the bottom"            "grep -q '\"position\": \"bottom\"' $A/.config/waybar/config.jsonc"
check "waybar CSS uses the font + radius"     "grep -q 'Fira Sans' $LC/look.css && grep -q '4px' $LC/look.css"
check "invalid values are refused"            "! \"$T\" look set gaps=500 --user alex --no-apply >/dev/null 2>&1 && ! \"$T\" look set colour=red --user alex --no-apply >/dev/null 2>&1"
check "look --json is valid"                  "\"$T\" look --json --user alex | python3 -m json.tool >/dev/null"
"$T" mode light --user alex --no-apply >/dev/null 2>&1
check "light mode: lighter colours"           "grep -q '^mode=\"light' $LC/look.conf && grep -qi 'f5f5f8\|fafafa\|ffffff' $LC/colors.css"
"$T" wallpaper /usr/share/wallpapers/auxo-cyan.png --user alex --no-apply >/dev/null 2>&1
check "wallpaper follows the choice"          "[ \$(readlink $LC/wallpaper.png) = /usr/share/wallpapers/auxo-cyan.png ]"
check "missing wallpaper refused"             "! \"$T\" wallpaper /nope.png --user alex >/dev/null 2>&1"
# 5.10: an Auxo wallpaper follows the theme (needs Pillow, as the Auxo shell has)
if python3 -c "import PIL" 2>/dev/null; then
  python3 -c "from PIL import Image, ImageDraw; im = Image.new('RGB', (160, 90), (5, 4, 5)); ImageDraw.Draw(im).line((30, 80, 80, 10, 130, 80), fill=(235, 30, 45), width=8); im.save('$ROOT/usr/share/wallpapers/auxo-logo-test.jpg')"
  "$T" wallpaper /usr/share/wallpapers/auxo-logo-test.jpg --user alex >/dev/null 2>&1
  "$T" accent cyan --user alex --no-grub >/dev/null 2>&1
  check "change the theme: the wallpaper turns your accent"  "[ \$(readlink $LC/wallpaper.png) = /home/alex/.cache/auxo/walls/cyan/auxo-logo-test.jpg ] && [ -s $A/.cache/auxo/walls/cyan/auxo-logo-test.jpg ]"
  "$T" look set wall_theme=off --user alex >/dev/null 2>&1
  check "…turn it off: the original again"                   "[ \$(readlink $LC/wallpaper.png) = /usr/share/wallpapers/auxo-logo-test.jpg ]"
  "$T" look set wall_theme=on --user alex --no-apply >/dev/null 2>&1
  "$T" wallpaper /usr/share/wallpapers/auxo-mood-frost.png --user alex >/dev/null 2>&1
  check "pick a scene made for another accent: you get it"  "[ \$(readlink $LC/wallpaper.png) = /usr/share/wallpapers/auxo-mood-frost.png ]"
  "$T" accent emerald --user alex --no-grub >/dev/null 2>&1
  check "…change the theme: it becomes that accent's scene" "[ \$(readlink $LC/wallpaper.png) = /usr/share/wallpapers/auxo-mood-verdant.png ]"
fi
"$T" look reset --user alex --no-apply >/dev/null 2>&1
check "reset brings the defaults back"        "grep -q 'gaps_out = 16' $LC/look-hyprland.conf && ! grep -q '^mode=\"light' $LC/look.conf"
"$T" mood toxic --user alex --no-apply >/dev/null 2>&1
check "mood: wallpaper + colours from it"     "grep -q 'auxo-mood-toxic.png' $LC/look.conf && grep -q '^colors=\"wallpaper' $LC/look.conf"
check "every app themed: GTK 3/4 css + qt6ct"   "grep -q 'AUXO 5 Bloodmoon' $A/.config/gtk-3.0/gtk.css && grep -q accent_bg_color $A/.config/gtk-4.0/gtk.css && grep -q 'style=Fusion' $A/.config/qt6ct/qt6ct.conf"
"$T" look set apps=off --user alex --no-apply >/dev/null 2>&1
check "apps=off takes the app theme back out"  "grep -q '^apps=\"off' $LC/look.conf && [ ! -e $A/.config/gtk-3.0/gtk.css ]"
"$T" look set apps=on --user alex --no-apply >/dev/null 2>&1
check "mood: list + unknown refused"          "\"$T\" mood --user alex | grep -q frost && ! \"$T\" mood pastel --user alex >/dev/null 2>&1"
check "mood wallpapers ship (pixel art, 2K)"  "python3 -c 'import struct,sys; sys.exit(0 if all(struct.unpack(\">II\", open(\"$PKG/share/wallpapers/auxo-mood-\"+m+\".png\",\"rb\").read()[16:24])==(2560,1440) for m in (\"toxic\",\"frost\",\"ember\",\"void\",\"sakura\")) else 1)'"
"$T" look reset --user alex --no-apply >/dev/null 2>&1

echo "▲ session rices (GNOME / Xfce / Cinnamon) + Chrono"
out=$("$T" rice gnome --user alex 2>&1)
check "GNOME rice needs no extensions"        "! echo \"\$out\" | grep -qi 'gnome-extensions\|enabled-extensions'"
out=$(PATH="$FB:$PATH" AUXO_HOME="$A" XDG_CURRENT_DESKTOP=GNOME "$T" session-apply --rice 2>&1)
check "GNOME: dark, Inter, accent, terminal key" "echo \"\$out\" | grep -q 'color-scheme prefer-dark' && echo \"\$out\" | grep -q 'font-name' && echo \"\$out\" | grep -q 'auxo-terminal'"
out=$(PATH="$FB:$PATH" AUXO_HOME="$A" XDG_CURRENT_DESKTOP=XFCE "$T" session-apply --rice 2>&1)
check "Xfce: xfconf theme, fonts, panel"      "echo \"\$out\" | grep -q 'xfconf-query -c xsettings' && echo \"\$out\" | grep -q 'xfwm4' && echo \"\$out\" | grep -q 'xfce4-panel'"
out=$(PATH="$FB:$PATH" AUXO_HOME="$A" XDG_CURRENT_DESKTOP=X-Cinnamon "$T" session-apply --rice 2>&1)
check "Cinnamon: gsettings theme + wallpaper" "echo \"\$out\" | grep -q 'org.cinnamon' && echo \"\$out\" | grep -q 'picture-uri'"
out=$("$T" desktop chrono --user alex 2>&1)
check "Chrono: wlroots 0.20 + Qt6 build deps" "echo \"\$out\" | grep -E 'xbps-install -y ' | grep -q 'wlroots0.20-devel' && echo \"\$out\" | grep -E 'xbps-install -y ' | grep -q 'qt6-declarative-devel'"
check "Chrono: built from the pinned commit"  "echo \"\$out\" | grep -q 'chrono checkout --quiet --force 48590c6' && echo \"\$out\" | grep -q 'cmake --install'"
check "Chrono: the login screen starts chrono-session" "grep -q 'auxo-chrono.desktop' $ROOT/var/lib/sddm/state.conf && grep -q '^Exec=chrono-session' $PKG/share/sessions/wayland/auxo-chrono.desktop && grep -q 'DESKTOP=\"chrono\"' $ROOT/etc/auxo/auxo.conf"
check "Chrono: Auxo theme in your accent"     "grep -q '^name = Auxo' $A/.config/chrono/themes/auxo.theme && grep -q '^theme = auxo' $A/.config/chrono/chrono.conf"
printf '[general]\nterminal = alacritty\n' > "$A/.config/chrono/chrono.conf"
"$T" look set bar=top --user alex --no-apply >/dev/null 2>&1
check "Chrono: keeps your settings, follows the bar" "grep -q 'terminal = alacritty' $A/.config/chrono/chrono.conf && grep -q '^position = top' $A/.config/chrono/chrono.conf"

echo "▲ login screen + doctor"
ln -sf /etc/sv/agetty-tty1 "$ROOT/etc/runit/runsvdir/default/agetty-tty1"
out=$("$T" doctor 2>&1)
check "doctor spots a text login next to SDDM" "echo \"\$out\" | grep -q 'start on a text login'"
check "doctor --json is valid"                "\"$T\" doctor --json | python3 -m json.tool >/dev/null"
"$T" doctor --fix >/dev/null 2>&1
check "doctor --fix frees tty1 for SDDM"      "! enabled agetty-tty1 && enabled sddm"
# the old text login (greetd) is still there for anyone who wants it
mark_installed greetd tuigreet; touch "$ROOT/usr/bin/tuigreet"
"$T" login text --user alex >/dev/null 2>&1
check "login text: greetd on, SDDM off, tty1 back" "enabled greetd && ! enabled sddm && enabled agetty-tty1 && grep -q 'LOGIN=\"text\"' $ROOT/etc/auxo/auxo.conf"
check "greetd uses tty7, not agetty's tty1" "grep -q '^vt = 7' $ROOT/etc/greetd/config.toml"
sed -i 's/^vt = 7/vt = 1/' "$ROOT/etc/greetd/config.toml"
out=$("$T" doctor 2>&1)
check "doctor spots the tty1 clash"           "echo \"\$out\" | grep -q 'both use tty1'"
"$T" doctor --fix >/dev/null 2>&1
check "doctor --fix moves the text login"     "grep -q '^vt = 7' $ROOT/etc/greetd/config.toml"
sed -i 's/^vt = 7/vt = 1/' "$ROOT/etc/greetd/config.toml"
( cd "$ROOT" && sed -n "/^case/,/^esac/p" "$HERE/packages/build-xbps.sh" | sed "s/\${ACTION:-\$1}/post/" | sh )
check "package update repairs old installs"   "grep -q '^vt = 7' $ROOT/etc/greetd/config.toml"
"$T" login sddm --user alex >/dev/null 2>&1
check "login sddm: back to the Auxo login screen" "enabled sddm && ! enabled greetd && ! enabled agetty-tty1 && grep -q 'LOGIN=\"sddm\"' $ROOT/etc/auxo/auxo.conf"
check "auxo-update moves old installs to SDDM once" "grep -q 'auxo-tweak login sddm' $PKG/bin/auxo-update && grep -q 'conf LOGIN' $PKG/bin/auxo-update"
check "auxo-update adds what 5.7's apps need" "grep -q python3-pyqt6-multimedia $PKG/bin/auxo-update"
rm -f "$ROOT/usr/bin/tuigreet"; unmark greetd tuigreet

echo "▲ sound (PipeWire)"
prev=$(grep '^DESKTOP=' "$ROOT/etc/auxo/auxo.conf" | cut -d'"' -f2)
out=$(AUXO_TEST_ONLINE=1 "$T" desktop sway --user alex 2>&1)
check "desktop switch links WirePlumber + Pulse" "echo \"\$out\" | grep -q 'ln -s /usr/share/examples/wireplumber/10-wireplumber.conf /etc/pipewire/pipewire.conf.d/10-wireplumber.conf' && echo \"\$out\" | grep -q '20-pipewire-pulse.conf'"
check "PipeWire autostarts + ALSA goes through it" "echo \"\$out\" | grep -q 'ln -s /usr/share/applications/pipewire.desktop /etc/xdg/autostart/pipewire.desktop' && echo \"\$out\" | grep -q '99-pipewire-default.conf'"
check "alsa-pipewire installed with every desktop" "[ -e $ROOT/var/db/xbps/.auxo-test/alsa-pipewire ] && python3 -c \"import sys; sys.path.insert(0,'$PKG/lib'); from auxo_desktops import DESKTOPS as D; sys.exit(not all('alsa-pipewire' in d['packages'] for k,d in D.items() if d['packages']))\""
check "tiling rices start PipeWire themselves" "grep -q '^exec-once = pipewire' $PKG/share/auxo/rices/hyprland/hypr/hyprland.conf && grep -q '^exec pipewire' $PKG/share/auxo/rices/sway/sway/config && grep -q '^exec --no-startup-id pipewire' $PKG/share/auxo/rices/i3/i3/config"
check "i3 + Cinnamon get a D-Bus session"    "python3 -c \"import sys; sys.path.insert(0,'$PKG/lib'); from auxo_desktops import DESKTOPS as D; sys.exit(not all('dbus-run-session' in D[k]['cmd'] for k in ('i3','cinnamon','sway')))\""
check "auxo-tui is built into the installer package" "grep -q 'installer/tui/auxo-tui.c' $HERE/packages/build-xbps.sh && grep -q 'ncurses-devel' $HERE/scripts/build-iso-inner.sh"
check "doctor checks sound"                  "\"$T\" doctor --json | python3 -c 'import json,sys; sys.exit(\"sound\" not in [c[\"id\"] for c in json.load(sys.stdin)])'"
sed -i "s/^DESKTOP=.*/DESKTOP=\"$prev\"/" "$ROOT/etc/auxo/auxo.conf"

echo "▲ monitors"
mkdir -p "$ROOT/sys/class/drm/card1-DP-1" "$ROOT/sys/class/drm/card1-HDMI-A-1"
echo connected > "$ROOT/sys/class/drm/card1-DP-1/status"; printf '2560x1440\n1920x1080\n' > "$ROOT/sys/class/drm/card1-DP-1/modes"
echo connected > "$ROOT/sys/class/drm/card1-HDMI-A-1/status"; printf '1920x1080\n' > "$ROOT/sys/class/drm/card1-HDMI-A-1/modes"
out=$(env -u WAYLAND_DISPLAY -u DISPLAY "$T" monitors --user alex 2>&1)
check "monitors lists connected screens"     "echo \"\$out\" | grep -q DP-1 && echo \"\$out\" | grep -q HDMI-A-1"
"$T" monitors set DP-1 mode=2560x1440@144 scale=1.25 position=0x0 vrr=on workspaces=1-5 --user alex >/dev/null 2>&1
"$T" monitors set HDMI-A-1 position=2048x0 rotate=90 workspaces=5-9 --user alex >/dev/null 2>&1
MH="$A/.config/auxo/monitors-hyprland.conf"
check "Hyprland: mode, position, scale, VRR"  "grep -q 'monitor = DP-1, 2560x1440@144, 0x0, 1.25, vrr, 1' $MH"
check "Hyprland: rotation + workspaces"       "grep -q 'monitor = HDMI-A-1, highrr, 2048x0, auto, transform, 1' $MH && grep -q 'workspace = 5, monitor:HDMI-A-1, default:true' $MH"
check "a workspace moves to its new screen"   "! grep -q 'workspace = 5, monitor:DP-1' $MH"
check "Sway: output + workspace lines"        "grep -q 'output DP-1 enable mode 2560x1440@144Hz scale 1.25 position 0 0 adaptive_sync on' $A/.config/auxo/monitors-sway && grep -q 'workspace 6 output HDMI-A-1' $A/.config/auxo/monitors-sway"
check "i3: xrandr script"                     "grep -q 'xrandr --output HDMI-A-1 --auto --pos 2048x0 --rotate right' $A/.config/auxo/monitors-xrandr.sh && [ -x $A/.config/auxo/monitors-xrandr.sh ]"
check "rices include the monitor files"       "grep -q 'source = ~/.config/auxo/monitors-hyprland.conf' $PKG/share/auxo/rices/hyprland/hypr/hyprland.conf && grep -q 'include ~/.config/auxo/monitors-sway' $PKG/share/auxo/rices/sway/sway/config && grep -q 'include ~/.config/auxo/monitors-i3' $PKG/share/auxo/rices/i3/i3/config"
check "Hyprland default: highest refresh rate" "grep -q '^monitor = , highrr, auto, auto' $PKG/share/auxo/rices/hyprland/hypr/hyprland.conf"
check "bad values refused"                    "! \"$T\" monitors set DP-1 rotate=45 --user alex >/dev/null 2>&1 && ! \"$T\" monitors set DP-1 scale=9 --user alex >/dev/null 2>&1"
check "turning every screen off is refused"   "! \"$T\" monitors set DP-1 enabled=off --user alex >/dev/null 2>&1 || ! \"$T\" monitors set HDMI-A-1 enabled=off --user alex >/dev/null 2>&1"
"$T" monitors reset --user alex >/dev/null 2>&1
check "reset goes back to automatic"          "! grep -q '^monitor = DP-1' $MH && [ -f $MH ]"
check "monitors --json is valid"              "env -u WAYLAND_DISPLAY -u DISPLAY \"$T\" monitors --json --user alex | python3 -m json.tool >/dev/null"
# Sway and i3 allow comments only on their own line: "include x   # note" is an error and the
# monitor file is skipped (a real bug in 4.0). Same for one-line { a; b } blocks.
check "Sway/i3 configs: no comments after a command" "! grep -nE '^[[:space:]]*[^#[:space:]].*[[:space:]]#[[:space:]]' $PKG/share/auxo/rices/sway/sway/config $PKG/share/auxo/rices/i3/i3/config"
check "Hyprland configs: no one-line { … } blocks"   "! grep -nE '\\{[^}]*\\}' $PKG/share/auxo/rices/hyprland*/hypr/*.conf"
check "Sway/i3 configs: no one-line { a; b } blocks" "! grep -nE '\\{[^}]*;[^}]*\\}' $PKG/share/auxo/rices/sway/sway/config $PKG/share/auxo/rices/i3/i3/config"
check "monitor include lines are exact"       "grep -qx 'include ~/.config/auxo/monitors-sway' $PKG/share/auxo/rices/sway/sway/config && grep -qx 'include ~/.config/auxo/monitors-i3' $PKG/share/auxo/rices/i3/i3/config"
if command -v sway >/dev/null 2>&1; then
  SH=$(mktemp -d); cp -r "$A/.config" "$SH/"; rm -f "$SH/.config/auxo/wallpaper.png"; cp "$PKG/share/wallpapers/auxo-bloodmoon.png" "$SH/.config/auxo/wallpaper.png"
  check "Sway itself accepts the rice's config" "HOME=$SH XDG_RUNTIME_DIR=\$(mktemp -d) WLR_BACKENDS=headless WLR_RENDERER=pixman WLR_LIBINPUT_NO_DEVICES=1 sway -C -c $PKG/share/auxo/rices/sway/sway/config >/tmp/sway-check.log 2>&1"
fi
# run(..., user=X) must not wrap in runuser unless we're root: runuser refuses, so applying
# monitors/looks from Auxo Settings (which runs as you) silently did nothing (a real bug in 4.0)
check "session D-Bus found from the compositor's environment" "python3 -c \"
import os, sys, tempfile; sys.path.insert(0, '$PKG/lib'); import auxo_theme as t
d = tempfile.mkdtemp(); os.makedirs(d + '/4242')
open(d + '/4242/comm', 'w').write('Hyprland\\n')
open(d + '/4242/environ', 'wb').write(b'HOME=/h\\0DBUS_SESSION_BUS_ADDRESS=unix:path=/tmp/dbus-XYZ\\0HYPRLAND_INSTANCE_SIGNATURE=abc\\0')
e = t._session_proc_env(os.getuid(), {'Hyprland'}, proc=d)
sys.exit(not (e.get('DBUS_SESSION_BUS_ADDRESS') == 'unix:path=/tmp/dbus-XYZ' and e.get('HYPRLAND_INSTANCE_SIGNATURE') == 'abc' and 'HOME' not in e))\""
check "switching style refreshes the running desktop (Waybar only if it ran)" "grep -q 'def refresh_session' $T && grep -q 'pgrep -x waybar >/dev/null || exit 0; pkill -x waybar' $T"
check "commands run as you aren't wrapped in runuser" "python3 -c \"
import os, sys, subprocess; sys.path.insert(0, '$PKG/lib'); os.environ.pop('AUXO_DRY_RUN', None)
import auxo_core as c, pwd
c.DRY = False; me = pwd.getpwuid(os.getuid()).pw_name; seen = []
c.subprocess.run = lambda cmd, **k: (seen.append(cmd), subprocess.CompletedProcess(cmd, 0, ''))[1]
os.geteuid = lambda: 1000; c.run(['swaymsg', 'reload'], check=False, user='alex')
os.geteuid = lambda: 0; c.run(['swaymsg', 'reload'], check=False, user='alex')
sys.exit(not (seen[0] == ['swaymsg', 'reload'] and seen[1][:3] == ['runuser', '-u', 'alex']))\""

echo "▲ Hyprland styles = Auxo Shell layouts (5.0)"
"$T" rice hyprland-mac --user alex >/dev/null 2>&1
check "base rice + Mac style on top"          "grep -q 'Mac style' $A/.config/hypr/style.conf && grep -q 'source = ~/.config/hypr/style.conf' $A/.config/hypr/hyprland.conf"
check "Mac: the shell draws a menu bar + dock" "grep -q '\"layout\": \"mac\"' $A/.config/auxo/shell.json"
check "Mac look preset applied"               "grep -q 'gaps=\"10\"' $A/.config/auxo/look.conf && grep -q 'border=\"1\"' $A/.config/auxo/look.conf"
check "style remembered"                      "grep -q 'RICE_HYPRLAND=\"hyprland-mac\"' $ROOT/etc/auxo/auxo.conf"
check "Mac style: dark, Lagoon at night"      "grep -q 'mode=\"dark\"' $A/.config/auxo/look.conf && readlink $A/.config/auxo/wallpaper.png | grep -q auxo-lagoon-night"
"$T" rice hyprland-win --user alex >/dev/null 2>&1
check "Windows: the shell draws a taskbar"    "grep -q '\"layout\": \"windows\"' $A/.config/auxo/shell.json"
check "Super opens the command center, Alt+F4 closes" "grep -q 'bindr = SUPER, SUPER_L, exec, auxo-shell launcher' $A/.config/hypr/hyprland.conf && grep -q 'bind = \$mod, A, exec, auxo-shell launcher' $A/.config/hypr/hyprland.conf && grep -q 'ALT, F4, killactive' $A/.config/hypr/hyprland.conf"
check "style remembered (win)"                "grep -q 'RICE_HYPRLAND=\"hyprland-win\"' $ROOT/etc/auxo/auxo.conf"
check "no Waybar, mako or wofi on Hyprland any more" "! grep -qE '^exec-once = (waybar|mako|auxo-bar)' $PKG/share/auxo/rices/hyprland/hypr/hyprland.conf && ! grep -rq 'wofi --show' $PKG/share/auxo/rices/hyprland*/hypr/"
check "the shell starts at login"             "grep -q '^exec-once = auxo-shell' $PKG/share/auxo/rices/hyprland/hypr/hyprland.conf"
check "Windows: keeps the shared keys (V floats, Shift+V clipboard)" "! grep -qE 'unbind = \$mod, (V|D)$|unbind = \$mod SHIFT, S' $A/.config/hypr/style.conf && grep -q 'bind = \$mod SHIFT, V, exec, auxo-clipboard' $A/.config/hypr/hyprland.conf"
check "clipboard history kept on every Wayland rice" "grep -q 'wl-paste --watch cliphist store' $PKG/share/auxo/rices/hyprland/hypr/hyprland.conf && grep -q 'wl-paste --watch cliphist store' $PKG/share/auxo/rices/sway/sway/config"
check "Super+Shift+V / Super+. on Hyprland and Sway" "grep -q 'SHIFT, V, exec, auxo-clipboard' $PKG/share/auxo/rices/hyprland/hypr/hyprland.conf && grep -q 'mod+period exec rofimoji' $PKG/share/auxo/rices/sway/sway/config"
check "cliphist, rofimoji, gammastep installed with the WMs" "python3 -c \"import sys; sys.path.insert(0,'$PKG/lib'); from auxo_desktops import WAYLAND_WM as W; sys.exit(not {'cliphist','rofimoji','gammastep'} <= set(W))\""
check "auxo-clipboard parses"                  "sh -n $PKG/bin/auxo-clipboard"
out=$(env -u WAYLAND_DISPLAY -u DISPLAY AUXO_HOME="$A" "$PKG/bin/auxo-keys" --wm hyprland --print 2>&1)
check "auxo-keys names them"                   "echo \"\$out\" | grep -q 'Clipboard history' && echo \"\$out\" | grep -q 'Emoji picker' && echo \"\$out\" | grep -q 'Command center'"
# `pkill -f X || X` kills the shell running it (its command line contains X): the menu never opened
GM=$(mktemp -d); mkdir -p "$GM/bin"
for c in hyprctl makoctl powerprofilesctl notify-send; do printf '#!/bin/sh\necho "%s $*" >> %s/calls\n[ "%s $1" = "powerprofilesctl get" ] && echo balanced\nexit 0\n' "$c" "$GM" "$c" > "$GM/bin/$c"; chmod +x "$GM/bin/$c"; done
gm() { env PATH="$GM/bin:$PATH" XDG_RUNTIME_DIR="$GM" HYPRLAND_INSTANCE_SIGNATURE=x sh $PKG/bin/auxo-gamemode "$@"; }
gm on; check "Gaming mode on: effects off, DND, performance" "[ \"\$(gm status)\" = on ] && grep -q 'animations:enabled 0' $GM/calls && grep -q 'makoctl mode -a do-not-disturb' $GM/calls && grep -q 'powerprofilesctl set performance' $GM/calls"
: > "$GM/calls"; gm
check "Gaming mode toggles off and restores"   "[ \"\$(gm status)\" = off ] && grep -q 'hyprctl reload' $GM/calls && grep -q 'makoctl mode -r do-not-disturb' $GM/calls && grep -q 'powerprofilesctl set balanced' $GM/calls"
rm -rf "$GM"
"$T" rice hyprland --user alex >/dev/null 2>&1
check "Hyprland: no NVIDIA variables without the NVIDIA driver" "grep -q 'source = ~/.config/auxo/hyprland-gpu.conf' $A/.config/hypr/hyprland.conf && ! grep -q '^env = .*nvidia' $A/.config/hypr/hyprland.conf && ! grep -q '^env' $A/.config/auxo/hyprland-gpu.conf"
AUXO_TEST_GPU="10de:2c02 NVIDIA GeForce RTX 5080" "$T" nvidia on >/dev/null 2>&1
check "nvidia on: Hyprland gets NVIDIA's settings" "grep -q '__GLX_VENDOR_LIBRARY_NAME,nvidia' $A/.config/auxo/hyprland-gpu.conf && grep -q 'no_hardware_cursors = true' $A/.config/auxo/hyprland-gpu.conf"
check "RTX 50 cards get the current driver"  "AUXO_TEST_GPU='10de:2c02 RTX 5080' \"$T\" nvidia status --json | python3 -c 'import json,sys; d=json.load(sys.stdin); sys.exit(d[\"fits\"] != \"nvidia\")'"
"$T" nvidia off >/dev/null 2>&1
check "nvidia off: NVIDIA settings removed again" "! grep -q '^env' $A/.config/auxo/hyprland-gpu.conf"
check "a real cursor theme on Hyprland, Sway, GTK, X11" "grep -q 'XCURSOR_THEME,Adwaita' $PKG/share/auxo/rices/hyprland/hypr/hyprland.conf && grep -q 'hyprctl setcursor Adwaita' $PKG/share/auxo/rices/hyprland/hypr/hyprland.conf && grep -q 'xcursor_theme Adwaita' $PKG/share/auxo/rices/sway/sway/config && grep -q 'gtk-cursor-theme-name=Adwaita' $A/.config/gtk-3.0/settings.ini && grep -q 'Inherits=Adwaita' $A/.icons/default/index.theme"
check "no pavucontrol in the rices (the shell has sound controls)" "! grep -rq pavucontrol $PKG/share/auxo/rices"
check "same keys on every rice (3 Hyprland styles, Sway, i3)" "python3 $HERE/tests/keymap-parity.py >/dev/null"
check "no self-killing 'pkill -f X || X' launchers"  "! grep -rnE 'pkill -f [^|]*\\|\\|' $PKG/share/auxo/rices $PKG/bin"
check "press-again closes only the app, not its shell" "python3 -c \"
import os, sys, tempfile, subprocess; sys.path.insert(0, '$PKG/lib'); import auxo_shell as S
d = tempfile.mkdtemp()
for pid, argv in (('7001', b'sh\\0-c\\0auxo-launcher --style windows\\0'), ('7002', b'python3\\0/usr/bin/auxo-launcher\\0--style\\0windows\\0')):
    os.makedirs(f'{d}/{pid}'); open(f'{d}/{pid}/cmdline', 'wb').write(argv)
killed = []; S.os.kill = lambda pid, sig: killed.append(pid)
sys.exit(not (S.close_running('auxo-launcher', proc=d) and killed == [7002]))\""
out=$(QT_QPA_PLATFORM=offscreen AUXO_HOME="$A" python3 "$HERE/tests/test-shell.py" 2>&1); rc=$?
echo "$out" | sed 's/^/    /' | tail -3
check "launcher + control center (offscreen)" "[ $rc = 0 ]"
"$T" rice hyprland --user alex >/dev/null 2>&1
check "back to the Auxo style (the island you had before Mac and Windows)"   "! grep -q 'Mac style' $A/.config/hypr/style.conf && grep -q '\"layout\": \"auxo\"' $A/.config/auxo/shell.json && grep -q 'RICE_HYPRLAND=\"hyprland\"' $ROOT/etc/auxo/auxo.conf"

"$T" bar layout island --user alex >/dev/null 2>&1
"$T" bar set position=top right=clock,power --user alex >/dev/null 2>&1
"$T" style pixel --user alex >/dev/null 2>&1
check "Pixel: the pixel menus and font"     "grep -q 'shell=\"pixel\"' $A/.config/auxo/look.conf && grep -q 'Pixelify Sans' $A/.config/auxo/look.conf"
"$T" style zen --user alex >/dev/null 2>&1
"$T" style mac --user alex >/dev/null 2>&1
"$T" style auxo --user alex >/dev/null 2>&1
check "Pixel → Zen → Mac → Auxo: the island and your own top bar back, no pixel menus or font" "grep -q '\"layout\": \"auxo\"' $A/.config/auxo/shell.json && python3 -c \"import json,sys; c=json.load(open('$A/.config/auxo/shell.json')); sys.exit(not (c['bar']['position']=='top' and c['bar']['right']==['clock','power'] and 'saved_bar' not in c and 'saved_layout' not in c))\" && grep -q 'shell=\"rounded\"' $A/.config/auxo/look.conf && ! grep -q 'Pixelify Sans' $A/.config/auxo/look.conf && grep -q 'rounding=\"12\"' $A/.config/auxo/look.conf"
"$T" bar layout bar --user alex >/dev/null 2>&1

echo "▲ system keyring (Discord needs one)"
mkdir -p "$ROOT/etc/pam.d"
printf '#%%PAM-1.0\nauth\t\tinclude\t\tsystem-login\naccount\t\tinclude\t\tsystem-login\npassword\tinclude\t\tsystem-login\nsession\t\tinclude\t\tsystem-login\n' > "$ROOT/etc/pam.d/sddm"
printf 'password\trequired\tpam_unix.so sha512 shadow\n' > "$ROOT/etc/pam.d/passwd"
out=$("$T" keyring on 2>&1)
check "keyring on: GNOME Keyring, libsecret, Passwords and Keys (installed with the desktop already)" "echo \"\$out\" | grep -q 'keyring on' && ( for p in gnome-keyring libsecret seahorse; do [ -e $ROOT/var/db/xbps/.auxo-test/\$p ] || exit 1; done )"
check "unlocked by the login password: auth after auth, session at the end, password with passwd" "sed -n 3p $ROOT/etc/pam.d/sddm | grep -q '^-auth .*pam_gnome_keyring.so$' && tail -1 $ROOT/etc/pam.d/sddm | grep -q 'pam_gnome_keyring.so auto_start' && grep -q '^-password .*pam_gnome_keyring.so use_authtok' $ROOT/etc/pam.d/passwd"
"$T" keyring on >/dev/null 2>&1
check "…only once, however often"          "[ \$(grep -c pam_gnome_keyring $ROOT/etc/pam.d/sddm) = 2 ]"
"$T" keyring off >/dev/null 2>&1
check "keyring off takes the PAM lines out" "! grep -q pam_gnome_keyring $ROOT/etc/pam.d/sddm $ROOT/etc/pam.d/passwd"
check "every rice starts it, and it comes with every window-manager desktop" "grep -q '^exec-once = auxo-keyring' $PKG/share/auxo/rices/hyprland/hypr/hyprland.conf && grep -q '^exec auxo-keyring' $PKG/share/auxo/rices/sway/sway/config && grep -q 'auxo-keyring' $PKG/share/auxo/rices/i3/i3/config && python3 -c \"import sys; sys.path.insert(0,'$PKG/lib'); import auxo_desktops as D; sys.exit(not {'gnome-keyring','libsecret'} <= set(D.COMMON_WM))\" && sh -n $PKG/bin/auxo-keyring && grep -q 'keyring-on' $PKG/bin/auxo-update"
rm -f "$ROOT/etc/pam.d/sddm" "$ROOT/etc/pam.d/passwd"

echo "▲ keyboard shortcuts (auxo-keys)"
out=$(env -u WAYLAND_DISPLAY -u DISPLAY AUXO_HOME="$A" "$PKG/bin/auxo-keys" --wm hyprland --print 2>&1)
check "lists the Hyprland shortcuts in words" "echo \"\$out\" | grep -q 'Super+Enter *Terminal' && echo \"\$out\" | grep -q 'Super+1…9 *Go to workspace 1–9'"
check "Super+/ opens it on every tiling rice" "grep -q 'slash, exec, pkill wofi || auxo-keys' $PKG/share/auxo/rices/hyprland/hypr/hyprland.conf && grep -q 'mod+slash exec auxo-keys' $PKG/share/auxo/rices/sway/sway/config && grep -q 'mod+slash exec --no-startup-id auxo-keys' $PKG/share/auxo/rices/i3/i3/config"

echo "▲ presets / sharing a rice / snapshots / AI"
"$T" look preset retro --user alex --no-apply >/dev/null 2>&1
check "preset retro: square, no blur, mono UI" "grep -q 'rounding=\"0\"' $LC/look.conf && grep -q 'blur=\"off\"' $LC/look.conf && grep -q 'ui_font=\"Fira Code\"' $LC/look.conf"
check "unknown preset refused"                "! \"$T\" look preset nope --user alex --no-apply >/dev/null 2>&1"
"$T" look export /home/alex/r.auxorice --name "Alex test" --user alex >/dev/null 2>&1
check "export writes a rice file"             "grep -q '^name = Alex test' $A/r.auxorice && grep -q '^rounding = 0' $A/r.auxorice"
"$T" look reset --user alex --no-apply >/dev/null 2>&1
out=$("$T" look import /home/alex/r.auxorice --user alex --no-apply 2>&1)
check "import brings the rice back"           "grep -q 'rounding=\"0\"' $LC/look.conf && echo \"\$out\" | grep -q 'Alex test'"
printf 'hello\n' > "$A/bad.auxorice"
check "a non-rice file is refused"            "! \"$T\" look import /home/alex/bad.auxorice --user alex --no-apply >/dev/null 2>&1"
rm -rf "$ROOT/etc/snapper"
check "snapshot now needs snapshots on"       "! \"$T\" snapshots now >/dev/null 2>&1"
mkdir -p "$ROOT/etc/snapper/configs"; : > "$ROOT/etc/snapper/configs/root"
check "snapshot now runs snapper create"      "\"$T\" snapshots now --description test 2>&1 | grep -q 'snapper --no-dbus -c root create -d test'"
out=$("$T" ai on --model small 2>&1)
check "ai on: Ollama into /usr/local"         "echo \"\$out\" | grep -q 'ollama.com/download/ollama-linux-amd64.tar.zst' && echo \"\$out\" | grep -q 'tar --zstd -x -C'"
check "ai on: runit service as its own user"  "grep -q 'chpst -u ollama:ollama /usr/local/bin/ollama serve' $ROOT/etc/sv/ollama/run && enabled ollama"
check "ai on: pulls the small model"          "echo \"\$out\" | grep -q 'ollama pull llama3.2:1b' && grep -q 'AI_MODEL=\"llama3.2:1b\"' $ROOT/etc/auxo/auxo.conf"
"$T" ai off >/dev/null 2>&1
check "ai off stops it"                       "! enabled ollama && grep -q 'AI=\"off\"' $ROOT/etc/auxo/auxo.conf"
# auxo-ai against a stand-in Ollama server
PORT=$((20000 + RANDOM % 20000))
python3 - "$PORT" <<'PY' &
import http.server, json, sys
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b'{"version":"0"}')
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        ok = body["messages"][0]["role"] == "system" and "Void" in body["messages"][0]["content"]
        self.send_response(200); self.end_headers()
        for piece in (["Use ", "auxo-tweak service bluetooth on"] if ok else ["no system prompt"]):
            self.wfile.write((json.dumps({"message": {"content": piece}, "done": False}) + "\n").encode())
        self.wfile.write(b'{"done": true}\n')
http.server.HTTPServer(("127.0.0.1", int(sys.argv[1])), H).handle_request(); 
http.server.HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
PY
SRV=$!; sleep 0.6
out=$(OLLAMA_HOST=127.0.0.1:$PORT AUXO_TWEAK="$T" timeout 20 "$PKG/bin/auxo-ai" --plain "bluetooth?" 2>&1)
check "auxo-ai streams an answer with Auxo context" "echo \"\$out\" | grep -q 'Use auxo-tweak service bluetooth on'"
kill $SRV 2>/dev/null
out=$(OLLAMA_HOST=127.0.0.1:1 "$PKG/bin/auxo-ai" "hi" 2>&1); rc=$?
check "auxo-ai explains how to turn it on"    "[ $rc = 2 ] && echo \"\$out\" | grep -q 'sudo auxo-tweak ai on'"

echo "▲ app bundles"
out=$("$T" apps 2>&1)
check "apps lists the bundles"                "echo \"\$out\" | grep -q creative && echo \"\$out\" | grep -q dev"
out=$(AUXO_TEST_ONLINE=1 "$T" apps media fun 2>&1)
check "apps installs a bundle"                "echo \"\$out\" | grep -E 'xbps-install -y ' | grep -q 'mpv' && echo \"\$out\" | grep -E 'xbps-install -y ' | grep -q cmatrix"
out=$(AUXO_TEST_ONLINE=1 "$T" apps discord 2>&1)
check "apps discord: Discord with Vencord (Vesktop) from Flathub" "echo \"\$out\" | grep -q 'flatpak remote-add --system --if-not-exists flathub' && echo \"\$out\" | grep -q 'flatpak install --system -y --noninteractive flathub dev.vencord.Vesktop' && ! echo \"\$out\" | grep -E 'xbps-install -y ' | grep -qwE 'discord|vesktop'"
out=$(AUXO_TEST_ONLINE=1 "$T" apps discord-official 2>&1)
check "apps discord-official: Discord's own app (Void's is restricted)" "echo \"\$out\" | grep -q 'flathub com.discordapp.Discord' && ! echo \"\$out\" | grep -E 'xbps-install -y ' | grep -qw discord"
out=$(AUXO_TEST_ONLINE=1 "$T" apps chat 2>&1)
check "apps chat: xbps for the rest, Flathub for Discord (Vencord)" "echo \"\$out\" | grep -E 'xbps-install -y ' | grep -q telegram-desktop && echo \"\$out\" | grep -q 'flathub dev.vencord.Vesktop'"
check "no bundle asks xbps for a restricted package" "python3 -c \"import sys; sys.path.insert(0,'$PKG/lib'); from auxo_apps import APP_BUNDLES, FLATPAK_APPS; sys.exit(any(p=='discord' and p not in FLATPAK_APPS for _,(d,ps) in APP_BUNDLES.items() for p in ps))\""
check "unknown bundle refused"                "! \"$T\" apps nope >/dev/null 2>&1"
check "Settings app + menu entry ship"        "python3 -m py_compile $PKG/bin/auxo-settings && grep -q '^Exec=auxo-settings' $PKG/applications/auxo-settings.desktop"
check "installed systems still get the PyQt6 apps" "python3 -c \"import sys; sys.path.insert(0,'$PKG/lib'); from auxo_desktops import DESKTOPS as D; sys.exit('python3-pyqt6-widgets' not in D['hyprland']['packages'])\""

echo "▲ info / fetch / scripts"
out=$("$T" info 2>&1); echo "$out" | sed 's/^/    /' | head -6
check "info shows settings"                  "echo \"\$out\" | grep -q 'desktop    chrono' && echo \"\$out\" | grep -q 'kernel     linux-lts'"
out=$(AUXO_ROOT=/ "$PKG/bin/auxo-fetch" --accent amber 2>&1)
check "fetch prints the system summary"     "echo \"\$out\" | grep -q ' os ' && echo \"\$out\" | grep -q 'kernel'"
check "fetch --json is valid"                "AUXO_ROOT=/ \"$PKG/bin/auxo-fetch\" --json | python3 -m json.tool >/dev/null"
check "no pacman/systemctl left in the tools" "! grep -rnIE 'pacman|systemctl|mkinitcpio|archiso' $PKG/bin $PKG/lib $PKG/etc --exclude-dir=__pycache__ | grep -v 'Never suggest' | grep -q ."
check "shell scripts parse"                  "bash -n $PKG/bin/auxo-update && bash -n $PKG/bin/auxo-rollback && sh -n $PKG/bin/auxo-branding && sh -n $PKG/bin/auxo-polkit-agent && bash -n $PKG/share/auxo/shell/prompt.bash"

echo "▲ custom fonts (5.10)"
FONT=$(fc-list --format '%{file}\n' 2>/dev/null | grep -E '\.ttf$' | head -1)
if [ -n "$FONT" ] && command -v fc-scan >/dev/null; then
  FAM=$(fc-scan --format '%{family[0]}\n' "$FONT" | head -1)
  FD=$(mktemp -d); cp "$FONT" "$FD/"; (cd "$FD" && python3 -c "import zipfile,glob; z=zipfile.ZipFile('f.zip','w'); [z.write(f) for f in glob.glob('*.ttf')]; z.close()")
  FDIR=$ROOT/home/alex/.local/share/fonts/auxo
  check "font add takes the .zip a font site gives you" "\"$T\" font add $FD/f.zip --user alex --no-apply >/dev/null 2>&1 && ls \"$FDIR\"/*/*.ttf >/dev/null 2>&1"
  cp "$FONT" "$FD/Second.ttf"
  check "font add takes several files at once"  "\"$T\" font add \"$FONT\" $FD/Second.ttf --user alex --no-apply 2>&1 | grep -q \"added $FAM\""
  check "font list shows it"                    "\"$T\" font list --user alex 2>&1 | grep -q \"$FAM\""
  check "font use ui sets the interface font"   "\"$T\" font use ui \"$FAM\" --user alex --no-apply >/dev/null 2>&1 && grep -q \"^ui_font=\\\"$FAM\\\"\" $ROOT$LK"
  check "a font that isn't there is refused"    "! \"$T\" font use ui 'Nope Sans Zz' --user alex --no-apply >/dev/null 2>&1"
  check "something that isn't a font is refused" "! \"$T\" font add $ROOT/etc/passwd --user alex >/dev/null 2>&1"
  check "removing it brings Inter back"         "\"$T\" font remove \"$FAM\" --user alex --no-apply >/dev/null 2>&1 && grep -q '^ui_font=\"Inter\"' $ROOT$LK && [ -z \"\$(ls -A $FDIR)\" ]"
  # any Google Font by name: METADATA.pb lists the files (a stand-in server here)
  mkdir -p "$FD/g/ofl/testsans"; cp "$FONT" "$FD/g/ofl/testsans/TestSans[wght].ttf"
  printf 'name: "Test Sans"\nfonts {\n  filename: "TestSans[wght].ttf"\n}\n' > "$FD/g/ofl/testsans/METADATA.pb"
  PORT=$(( 20000 + RANDOM % 20000 ))
  ( cd "$FD/g" && exec python3 -m http.server "$PORT" --bind 127.0.0.1 >/dev/null 2>&1 ) & HTTP=$!
  sleep 1
  check "font get fetches a Google Font by name, and --use uses it" "AUXO_GOOGLE_FONTS=http://127.0.0.1:$PORT \"$T\" font get 'Test Sans' --use mono --user alex --no-apply >/dev/null 2>&1 && grep -q \"^mono_font=\\\"$FAM\\\"\" $ROOT$LK"
  check "a name Google doesn't have says so"    "AUXO_GOOGLE_FONTS=http://127.0.0.1:$PORT \"$T\" font get 'Nope Zz' --user alex 2>&1 | grep -q 'no font called'"
  kill "$HTTP" 2>/dev/null
  "$T" font remove "$FAM" --user alex --no-apply >/dev/null 2>&1
  rm -rf "$FD"
else
  echo "    (no .ttf fonts or fontconfig on this machine: skipped)"
fi
check "double-clicking a font opens Auxo's font installer" "grep -q '^font/ttf=auxo-font-install.desktop' $PKG/etc/xdg/mimeapps.list && grep -q 'Exec=auxo-settings --add-font %F' $PKG/applications/auxo-font-install.desktop"
check "Settings has the add-a-font buttons"     "grep -q 'Get a Google Font…' $PKG/bin/auxo-settings && grep -q 'def font_add_file' $PKG/bin/auxo-settings"

echo
printf '%d passed, %d failed\n' "$pass" "$fail"
(( fail == 0 ))
