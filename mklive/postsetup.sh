#!/bin/sh
# void-mklive post-setup (-x): runs on the live root filesystem before its initramfs is built.
# $1 = path to the ISO's root filesystem
set -e
ROOTFS="$1"
run() { chroot "$ROOTFS" env AUXO_IN_INSTALLER=1 "$@"; }

run auxo-branding
mkdir -p "$ROOTFS/etc/auxo"
# system-wide Auxo defaults (accent, GRUB theme, console colours, MOTD)
run auxo-tweak accent blood --no-grub --no-initramfs || true

# ── AUXO 5.0: no live desktop. The text installer (auxo-tui) runs on tty1 as a runit service
#    (/etc/sv/auxo-installer) in place of the login prompt; the desktop you pick downloads during
#    the install. (mklive enables services before it copies the overlay, so the link is made here.)
rm -f "$ROOTFS/etc/runit/runsvdir/default/agetty-tty1"
ln -sf /etc/sv/auxo-installer "$ROOTFS/etc/runit/runsvdir/default/auxo-installer"
# no boot splash or console animation on the live USB: they'd draw over the installer on tty1
# (the installed system gets the splash: the installer runs `auxo-tweak bootanim on`)
sed -i '/^BOOTANIM=/d' "$ROOTFS/etc/auxo/auxo.conf"
echo 'BOOTANIM="off"' >> "$ROOTFS/etc/auxo/auxo.conf"
#    Every console is UTF-8, so the installer's box and block characters draw.
grep -q '^LANG=' "$ROOTFS/etc/locale.conf" 2>/dev/null || echo 'LANG=en_US.UTF-8' >> "$ROOTFS/etc/locale.conf"

# ── keep the ISO under 2 GB (one download, no split parts) ──
# 1. A small initramfs: mklive builds it with dracut -N, which packs firmware for every graphics
#    and network card. The live USB needs neither before it mounts its own image; drivers load
#    from the full system right after. (The installer deletes this file, so installed systems
#    build their initramfs the normal way.)
mkdir -p "$ROOTFS/etc/dracut.conf.d"
cat > "$ROOTFS/etc/dracut.conf.d/90-auxo-live.conf" <<'CONF'
# Auxo live ISO only — removed by the installer
omit_dracutmodules+=" drm nfs iscsi nbd nvdimm "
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
# 3. Docs and man pages for other languages (English stays; man works as normal)
rm -rf "$ROOTFS"/usr/share/doc/* "$ROOTFS"/usr/share/gtk-doc
for d in "$ROOTFS"/usr/share/man/*/; do
  case "$(basename "$d")" in man[0-9n]*) ;; *) rm -rf "$d" ;; esac
done
