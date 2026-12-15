#!/bin/sh
# void-mklive post-setup (-x): runs on the live root filesystem before its initramfs is built.
# $1 = path to the ISO's root filesystem
set -e
ROOTFS="$1"
run() { chroot "$ROOTFS" env AUXO_IN_INSTALLER=1 "$@"; }

run auxo-branding
mkdir -p "$ROOTFS/etc/auxo"
# the live desktop: Hyprland with the Auxo Shell
printf 'DESKTOP=hyprland\nRICE_HYPRLAND=hyprland\n' >> "$ROOTFS/etc/auxo/auxo.conf"
# system-wide Auxo defaults (accent, GRUB theme, console colours, MOTD)
run auxo-tweak accent blood --no-grub --no-initramfs || true

# ── 5.10.1: a live desktop again. void-mklive makes the live user (anon) at boot from /etc/skel and logs
#    it in on tty1; /etc/profile.d/auxo-live.sh then starts Hyprland there (auxo-session falls back to Sway
#    in software when there's no 3D), and Auxo Setup opens on it (/etc/xdg/autostart/auxo-live-install.desktop).
#    Boot with auxo.text for the text installer on the console instead.
#    The rice goes into /etc/skel through a throwaway user whose home is /etc/skel.
run useradd -M -d /etc/skel -s /bin/sh auxoskel
run auxo-tweak rice sway --user auxoskel || true
run auxo-tweak rice hyprland --user auxoskel
run env HOME=/etc/skel AUXO_HOME=/etc/skel auxo-pins refresh --no-reload || true
run userdel auxoskel || true
grep -rlI '/etc/skel' "$ROOTFS/etc/skel" 2>/dev/null | while read -r f; do sed -i 's|/etc/skel|/home/anon|g' "$f"; done
find "$ROOTFS/etc/skel" -name '*.auxo-bak' -delete
chown -R root:root "$ROOTFS/etc/skel"
# "Install Auxo" first in the dock / taskbar
mkdir -p "$ROOTFS/etc/skel/.config/auxo"
pins="$ROOTFS/etc/skel/.config/auxo/bar-pins"
if [ -f "$pins" ]; then { echo auxo-install.desktop; grep -v '^auxo-install.desktop$' "$pins"; } > "$pins.new" && mv "$pins.new" "$pins"
else echo auxo-install.desktop > "$pins"; fi
chmod +x "$ROOTFS/usr/local/bin/auxo-live-install"
# log the live user in on tty1. void-mklive only does it with live.autologin on the kernel line, and
# Auxo's boot menu doesn't pass it: without this, tty1 sat at "login:" and no desktop started.
# (The installer takes the "-a anon" out again on the installed system.)
sed -i 's/^GETTY_ARGS=.*/GETTY_ARGS="--noclear -a anon"/' "$ROOTFS/etc/sv/agetty-tty1/conf"
grep -q -- '-a anon' "$ROOTFS/etc/sv/agetty-tty1/conf" || echo 'GETTY_ARGS="--noclear -a anon"' >> "$ROOTFS/etc/sv/agetty-tty1/conf"
# no boot splash on the live USB
sed -i '/^BOOTANIM=/d' "$ROOTFS/etc/auxo/auxo.conf"
echo 'BOOTANIM="off"' >> "$ROOTFS/etc/auxo/auxo.conf"
#    Every console is UTF-8, so the text installer's box and block characters draw.
grep -q '^LANG=' "$ROOTFS/etc/locale.conf" 2>/dev/null || echo 'LANG=en_US.UTF-8' >> "$ROOTFS/etc/locale.conf"

# sound in the live session: PipeWire's config links (packages ship them as examples)
for pair in \
  "/etc/pipewire/pipewire.conf.d/10-wireplumber.conf:/usr/share/examples/wireplumber/10-wireplumber.conf" \
  "/etc/pipewire/pipewire.conf.d/20-pipewire-pulse.conf:/usr/share/examples/pipewire/20-pipewire-pulse.conf" \
  "/etc/alsa/conf.d/50-pipewire.conf:/usr/share/alsa/alsa.conf.d/50-pipewire.conf" \
  "/etc/alsa/conf.d/99-pipewire-default.conf:/usr/share/alsa/alsa.conf.d/99-pipewire-default.conf"; do
  link=${pair%%:*}; target=${pair#*:}
  if [ -e "$ROOTFS$target" ] && [ ! -e "$ROOTFS$link" ]; then
    mkdir -p "$ROOTFS$(dirname "$link")"; ln -s "$target" "$ROOTFS$link"
  fi
done

# ── keep the ISO lean (5.10.1: the size matters less now the desktop is on it, but nothing here is used) ──
# 1. A small initramfs: mklive builds it with dracut -N, which packs firmware for every graphics
#    and network card. The live USB needs neither before it mounts its own image; drivers load
#    from the full system right after. (The installer deletes this file, so installed systems
#    build their initramfs the normal way.)
mkdir -p "$ROOTFS/etc/dracut.conf.d"
cat > "$ROOTFS/etc/dracut.conf.d/90-auxo-live.conf" <<'CONF'
# Auxo live ISO only — removed by the installer
omit_dracutmodules+=" drm nfs iscsi nbd nvdimm "
CONF
# AUXO 5.7.1: the live initramfs only has to find the USB stick (or DVD) and mount the image: no LVM,
# RAID, encryption, btrfs/xfs, network filesystems or server storage cards (the full system has them all)
cat >> "$ROOTFS/etc/dracut.conf.d/90-auxo-live.conf" <<'CONF'
omit_dracutmodules+=" lvm mdraid dmraid multipath crypt btrfs nvmf fcoe fcoe-uefi lunmask resume cifs "
omit_drivers+=" ocfs2 gfs2 ceph cifs smb.* nfs.* sunrpc drbd lpfc qla2xxx qla4xxx bfa csiostor qedf qedi fnic be2iscsi "
omit_drivers+=" mac80211 cfg80211 xfs btrfs f2fs nilfs2 jfs ib_.* rdma_.* "
CONF
if [ -z "${AUXO_KEEP_INITRD_NET:-}" ]; then
  echo 'omit_dracutmodules+=" network network-manager kernel-network-modules qemu-net "' \
    >> "$ROOTFS/etc/dracut.conf.d/90-auxo-live.conf"
fi
# 2. Firmware for datacenter network cards (servers only; no desktop or laptop uses these).
#    `sudo xbps-install -f linux-firmware-network` puts them back if you ever need them.
fw="$ROOTFS/usr/lib/firmware"
for f in mellanox liquidio qed qlogic netronome cxgb3 cxgb4 bnx2x myri10ge* vxge slicoss tehuti tigon 3com \
         hfi1_* "ql2*.bin*" "cbfw*.bin*" "ct2fw*.bin*" "ctfw*.bin*" "phanfw.bin*" ixp4xx intel/ice; do
  rm -rf "${fw:?}"/$f
done
# 2b. AUXO 5.7: firmware for ARM boards and phones (Snapdragon, i.MX, Rockchip, Amlogic, MediaTek
#     Chromebook chips, Mali/PowerVR) and server-only parts. An x86-64 PC never loads these.
for f in qcom arm imx meson rockchip nxp dpaa2 inside-secure powervr vpu amphion cnm "s5p-*" "qat_*" \
         mrvl/prestera "mediatek/mt81*" "mediatek/mt83*" "mediatek/mt86*" "mediatek/mt88*" "mediatek/mt89*"; do
  rm -rf "${fw:?}"/$f
done
# 2c. AUXO 5.7.1: firmware this kernel would never load.
#     NVIDIA: nouveau loads the r570 GSP firmware first (and needs it for RTX 50); r535 is a fallback.
rm -f "$fw"/nvidia/*/gsp/*535.113.01*
#     Intel Wi-Fi: the driver asks for the newest version it knows first, so keep only the newest numbered
#     file for each chip (and every "-cNNN" one, for newer kernels). auxo-update puts the full set back once.
if [ -d "$fw/intel/iwlwifi" ]; then
  ( cd "$fw/intel/iwlwifi"
    ls ./*.ucode* | sed -nE 's/^(.*)-([0-9]+)\.ucode(\.zst|\.xz)?$/\1 \2 &/p' | sort -k1,1 -k2,2nr \
      | awk 'seen[$1]++ { print $3 }' | xargs -r rm -f )
fi
#     Wi-Fi 7 chips for routers and access points
rm -rf "$fw"/mediatek/mt7996 "$fw"/mediatek/mt7992 "$fw"/mediatek/mt7990
# 2d. Translations: the languages the installer offers stay, the rest go (packages bring them back
#     when they update).
for d in "$ROOTFS"/usr/share/locale/*/; do
  case "$(basename "$d")" in
    en|en_GB|en_CA|en_AU|de|fr|fr_CA|es|es_MX|it|pt|pt_BR|nl|sv|nb|no|da|fi|pl|cs|hu|ro|tr|el|ru|uk|ja|ko|\
    zh_CN|zh_TW|he|ar|hi) ;;
    *) rm -rf "$d" ;;
  esac
done
rm -rf "$ROOTFS"/usr/share/info/*
# 3. Docs and man pages for other languages (English stays; man works as normal)
rm -rf "$ROOTFS"/usr/share/doc/* "$ROOTFS"/usr/share/gtk-doc
for d in "$ROOTFS"/usr/share/man/*/; do
  case "$(basename "$d")" in man[0-9n]*) ;; *) rm -rf "$d" ;; esac
done

# ── 5.10.5: the NVIDIA driver without internet ──
# An RTX 20-50 / GTX 16 PC installed with no internet got no NVIDIA driver (it comes from Void's nonfree
# repo): nouveau instead, and on a 4090 no desktop at all. The ISO now carries NVIDIA's current branch and
# what DKMS needs to build it for this kernel (headers, compiler), as a small package repo holding only
# what the live system doesn't already have. auxo-tweak installs from it when there's no internet
# (auxo_core.use_offline_repo); the installer lends it to the new system while it installs, so it doesn't
# stay on the disk. Older cards (GTX 600-10) still need internet for their branch.
offline="$ROOTFS/var/lib/auxo/offline-repo"
mirror="https://${AUXO_VOID_MIRROR:-repo-default.voidlinux.org}/current"
kernels=$(xbps-query -r "$ROOTFS" -l | awk '{print $2}' | sed -nE 's/^(linux[0-9]+\.[0-9]+)-[0-9].*/\1/p' | sort -u)
headers=$(for k in $kernels; do printf '%s-headers ' "$k"; done)
mkdir -p "$offline"
# -D: download only, resolved against the live system's own package list; -i: only these two repos
# shellcheck disable=SC2086
if xbps-install -r "$ROOTFS" -i -S -D -y -c "$offline" -R "$mirror" -R "$mirror/nonfree" \
     void-repo-nonfree nvidia $headers && ls "$offline"/nvidia-[0-9]*.xbps >/dev/null 2>&1; then
  rm -f "$offline"/*.sig2                       # a local repo isn't signature-checked; they're just size
  xbps-rindex -a "$offline"/*.xbps
  echo "offline driver repo: $(ls "$offline"/*.xbps | wc -l) packages, $(du -sh "$offline" | cut -f1) ($headers)"
  ls -S "$offline"/*.xbps | head -15 | while read -r f; do echo "  $(du -h "$f" | cut -f1)  $(basename "$f")"; done
else
  echo "warning: couldn't put the NVIDIA driver on the ISO; installs without internet will use nouveau" >&2
  rm -rf "$offline"
fi
# the nonfree index fetched above isn't the live system's business (it's re-fetched if you enable nonfree)
rm -rf "$ROOTFS"/var/db/xbps/https___*nonfree*     # a folder (xbps keeps each repo's index in one)
