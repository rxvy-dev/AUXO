<p align="center">
  <img src="branding/logo/auxo-logo-icon-512.png" width="110" alt="Auxo Linux logo">
</p>

<h1 align="center">Auxo GNU/Linux</h1>

<p align="center">
  <b>Void Linux, set up the way you want it.</b><br>
  A rolling distro on a Void base with runit and xbps. Pick your desktop, kernel, shell and accent
  colour in a graphical installer (or a retro text one), then change any of them later with one command. No reinstall.
</p>

[![Featured on LinuxLinks](https://www.linuxlinks.com/badges/linuxlinks-badge-black.png)](https://www.linuxlinks.com/)

<p align="center">
  <a href="https://auxolinux.com">Website</a> ·
  <a href="https://auxolinux.com/download/">Download</a> ·
  <a href="https://auxolinux.com/docs/">Docs</a> ·
  <a href="https://discord.gg/XbQ66dH5a7">Discord</a> ·
  <a href="CHANGELOG.md">Changelog</a>
</p>

---

> **Auxo 4.0 moves from Arch to Void Linux.** Auxo 3.x (Arch-based, Calamares installer) is kept
> on the [`arch`](../../tree/arch) branch.

## What it is

Auxo is Void underneath: Void's repositories, `xbps`, runit and the Void docs all work as normal.
On top it adds:

- **`auxo-installer`**, a graphical installer (keyboard, language, time zone, disk, desktop and Hyprland style,
  accent, kernel, shell, account, extras) that shows a summary and changes nothing until you press Install.
  The same installer runs as a full-screen text installer with `sudo auxo-installer`
- **`auxo-tweak`**, which changes any of those choices after install. The installer calls the same
  commands, so changing something later gives the same result as a fresh install
- **Auxo Settings**, a graphical app for the same things: accent, light or dark, wallpaper, fonts,
  gaps, corners, blur, the bar, switching desktops, and system switches, with a live preview
- **bootable btrfs snapshots**, taken before every update, with `auxo-rollback` to make one your system again

```bash
auxo-tweak desktop hyprland           # switch your whole desktop
auxo-tweak accent rose                # recolour GRUB, login, prompt, terminals, bars
auxo-tweak mode light                 # light or dark, on every desktop
auxo-tweak look set gaps=4 rounding=0 bar=bottom   # your own rice, on every desktop
auxo-tweak apps creative dev          # popular app bundles in one go
auxo-tweak look preset lite           # Auxo, glass, minimal, cozy, retro, mac or lite
auxo-tweak style windows              # Hyprland styles: windows | mac | auxo | neon | zen | candy
auxo-pins add firefox                 # pin an app to the taskbar / dock (or right-click it in Start)
auxo-widgets add weather calendar     # desktop widgets: clock, weather, music, system, calendar
auxo-tweak vpn mullvad                # Mullvad or Proton VPN in a few clicks (or: vpn import FILE.conf)
auxo-tweak grub-theme neon            # boot menu: auxo | windows | mac | neon | zen | candy | minimal
auxo-clipboard                        # clipboard history (Super+Shift+V on Hyprland/Sway)
auxo-tweak monitors set DP-1 mode=2560x1440@144 scale=1.25 workspaces=1-5
auxo-tweak doctor --fix               # find and repair common problems
auxo-tweak ai on && auxo-ai           # Auxo AI: a free assistant that runs on your PC
auxo-tweak kernel linux-lts           # swap kernels (stays the default boot entry after updates)
auxo-tweak nvidia on                  # the right NVIDIA driver for your card
auxo-tweak scheduler lavd --mode gaming   # sched-ext CPU scheduler
auxo-tweak gaming on                  # Steam, GameMode, MangoHud, gamescope + tweaks
auxo-update                           # snapshot → xbps → Flatpak
auxo-rollback --list                  # list snapshots
```

## Features

| | |
|---|---|
| **Live session** | Boots straight into the Auxo Shell on Hyprland. Without 3D graphics (some VMs), `auxo-session` falls back to Sway with software rendering (still running the Auxo Shell) instead of a black screen. |
| **Installer** | The live ISO boots into a **live Hyprland desktop** and **Auxo Setup**, the graphical installer, opens on it (the whole desktop is on the ISO, so it installs offline). **auxo-tui**, written in C with ncurses, is the text installer (`auxo.text` at boot, or when there's no graphics): Numbered steps, pixel Axo, live accent preview, a package search, GPU drivers (NVIDIA too), VPN setup (Mullvad, Proton, any WireGuard/OpenVPN file) and Blender. Erase a disk (UEFI or BIOS) or use existing partitions to dual boot. btrfs (with subvolumes), ext4 or xfs. Other desktops (GNOME, Xfce…) download during the install. |
| **The Auxo Shell** | Auxo's own desktop shell (Quickshell/QML): the **island** at the top (clock, now playing, status, OSDs, notifications), the **command center** on Super (apps, files, settings, maths, commands, web), a control center, power menu, wallpaper picker and screenshot tool. Four layouts: **Auxo** (island), **Windows** (taskbar), **Mac** (menu bar + dock) and **Retro** (a 1998 taskbar and Start menu, blue title bars, 16-colour pixel icons and Auxo's own sounds), same keys. Colours come from your wallpaper; **moods** (`auxo-tweak mood`) recolour everything in one click, and the stars on Auxo's pixel wallpapers twinkle. Hyprland 0.49 is built by Auxo from source (`packages/hyprland`), since Void doesn't package it. |
| **Every app, your colours** | GTK, Qt, folder icons and terminals follow your accent; 13 accents, each with its own pixel-art world (Bloodmoon, Frost, Sakura, Eclipse…) and living-sky weather. **Auxo Files** is the file manager; Welcome's first-run setup gets you from install to your own desktop in four steps. |
| **Axo, on your desktop** | Axo, the pixel helper, lives in a corner, walks on your windows or sits in the bar (Settings → Axo). He gets sleepy at night, excited during updates, hides while you play, watches while you code and dances to music. Press Super and type **?** to ask him anything (offline; with Auxo AI, everything). In [Aether](https://github.com/rxvy-dev/aether), rxvy's IDE, he points at build errors and says how to fix them. In a terminal, **`axo`** teaches `auxo-fetch`, `auxo-tweak`, moods, VPNs and the rest. |
| **Auxo Browser** | Firefox with uBlock Origin, no telemetry and your accent on its tabs and address bar. |
| **Pinned apps & widgets** | Pin and unpin apps on the taskbar, dock or bar (right-click in Start / Launchpad or on a pin, or `auxo-pins`). Desktop widgets: clock, weather, now playing, system stats and calendar (`auxo-widgets`). |
| **VPN** | Mullvad (with your account number) and Proton VPN (free plan too) in a few clicks, or any WireGuard/OpenVPN file, through NetworkManager. Auxo Settings → VPN or `auxo-tweak vpn`. |
| **Boot** | An Auxo boot animation that can't hang the boot, and 7 GRUB themes (`auxo-tweak grub-theme`). |
| **8 desktop choices, all riced** | Hyprland and Sway (on the ISO), i3, GNOME, Xfce and Cinnamon with **Auxo rices**, [Chrono](https://github.com/rxvy-dev/chrono) (rxvy's own Wayland desktop, built from source with an Auxo theme), or no desktop. KDE Plasma was dropped in 5.0. |
| **One accent, everywhere** | 7 accents applied to the GRUB theme, login screen, MOTD, zsh/fish/bash prompts, kitty/foot/alacritty, waybar/polybar, mako/dunst, Qt apps and the GNOME accent, and the wallpaper changes straight away on every desktop. |
| **Your own rice** | One set of look settings (light/dark, wallpaper, interface and terminal fonts, gaps, rounded corners, borders, blur, transparency, animations, bar top or bottom) applied to every desktop, from Auxo Settings or `auxo-tweak look`. Saved in `~/.config/auxo/look.conf`; your own config edits stay. |
| **Auxo AI** | A free, private assistant that runs on your PC (Ollama with a 1.3, 2 or 5 GB model). It knows every `auxo-tweak` command and your settings, and can run the fixes it suggests after you confirm. `auxo-ai` in a terminal, or **Ask Auxo** in Auxo Settings. |
| **Self-repair** | `auxo-tweak doctor` (Health in Auxo Settings) checks the login screen, services, network, accounts, sudo and disk space, and `--fix` repairs what it can. |
| **Kernels** | Void's `linux`, `linux-lts` or `linux-mainline`. A kernel hook keeps your pick as the default GRUB entry after every update. |
| **NVIDIA** | `auxo-tweak nvidia on` picks `nvidia` (Turing and newer, open kernel modules), `nvidia580` (Maxwell–Volta) or `nvidia470` (Kepler) from Void's nonfree repo, with DKMS for every installed kernel. `nvidia prime` adds `prime-run` for laptops. |
| **Performance** | Tuned defaults (the right I/O scheduler per disk, no copy stalls, game-ready memory maps), sched-ext CPU schedulers through `scx-loader` (`lavd`, `bpfland`, `flash`, `cosmos`, `rusty`) with gaming/low-latency/power-save modes, power profiles, zram. |
| **Time-travel snapshots** | Flat btrfs layout (`@ @home @log @cache @snapshots`). snapper snapshots before every `auxo-update` and hourly, grub-btrfs makes them bootable, and `auxo-rollback` turns one back into your live system. `/home` is never touched. |
| **Network & security** | `auxo-tweak firewall on` (ufw), `auxo-tweak dns cloudflare\|quad9\|google` (NetworkManager, every connection), VPNs. Every build is linted, security-scanned and signed: see [SECURITY.md](SECURITY.md). |
| **Gaming** | `auxo-tweak gaming on`: nonfree + multilib repos, Steam with its 32-bit libraries, GameMode, MangoHud, gamescope, `vm.max_map_count`, split-lock and ntsync tweaks, zram under 16 GB. Auxo Games: **Make it run on this PC** (low-end PCs and laptops: 720p + FSR, a steady FPS, the fast graphics card, a calm desktop) and one-click fixes for Red Dead Redemption 2 and Counter-Strike 2 (`auxo-games tune rdr2`). |
| **Housekeeping** | `auxo-tweak cleanup` (package cache, orphans, old kernels via `vkpurge`), `auxo-tweak flatpak on` (Flathub), `auxo-tweak mirrors` (xmirror). |
| **runit** | No systemd. Services are runit services in `/etc/sv`; Auxo enables them by linking into the default runlevel, the Void way. |

## The tools (`packages/auxo-tools`)

| Tool | What it does |
|---|---|
| `auxo-settings` | The graphical settings app (Super+I on Hyprland/Sway/i3), with search: Look (presets, share your rice), Windows & bar, Desktop, Displays, Taskbar & widgets, VPN, System (services, snapshots, boot, maintenance, apps), Health, Ask Auxo. Runs `auxo-tweak` underneath; asks for your password only for system changes. |
| `auxo-tweak` | Menu + CLI: `accent`, `mode`, `look`, `wallpaper`, `apps`, `ai`, `doctor`, `desktop`, `rice`, `style`, `vpn`, `grub-theme`, `bootanim`, `kernel`, `shell`, `drivers`, `nvidia`, `scheduler`, `power`, `firewall`, `dns`, `snapshots`, `gaming`, `flatpak`, `cleanup`, `mirrors`, `zram`, `repo`, `service`, `info`. Asks for sudo by itself when needed. |
| `auxo-keys` | Every keyboard shortcut of your Hyprland, Sway or i3 setup in plain words (Super+/). |
| `auxo-ai` | Auxo AI in the terminal: `auxo-ai` to chat, or `auxo-ai "question"`. |
| `auxo-update` | Snapshots, updates xbps itself and then every package, updates Flatpak, then reports new config files, orphans and whether to reboot. `-y` |
| `auxo-rollback` | Pick a snapshot and make it your live system again. `--list`, or pass a snapshot number. |
| `auxo-fetch` | A fast system summary in your accent colour: style, GPU + driver, displays, temperatures, VPN. `--json`, `--small`, `--no-logo` |
| `auxo-pins` | The apps pinned to the taskbar / dock / bar: `add`, `remove`, `move`, `list`. |
| `auxo-widgets` | Desktop widgets: `add`, `remove`, `place`, `city`, `list`. |
| `auxo-session` | Starts Hyprland from the login screen, with the Sway fallback when there's no 3D. |
| `auxo-motd` | The greeting in each new terminal: your accent logo, uptime, disk, when you last updated, and a tip. `--off` / `--on` |
| `auxo-welcome` | First-run hub. In the live session it opens the installer; on an installed system it offers accent, drivers, snapshots and updates. |
| `auxo-installer` | The installer (`installer/`): graphical in the live desktop, text with `sudo`. Shipped on the live ISO only. |
| `cybervis` | [Cybervis](https://github.com/rxvy-dev/cybervis), a terminal visualizer (matrix rain, plasma, fire, warp…), compiled into its own package from `packages/cybervis/`. |

Full command reference: **[auxolinux.com/docs](https://auxolinux.com/docs/)**

## Repository layout

```
auxo/
├── build.sh                    # ./build.sh  →  out/CODENAME-auxo-VERSION.iso (eclipse-auxo-5.5.iso) (any distro)
├── VERSION
├── mklive/                     # the live ISO: package list, services, overlay files, post-setup
├── installer/                  # auxo-installer: config, disks, plan (pure), runner, curses TUI
├── packages/
│   ├── build-xbps.sh           # builds auxo-tools + auxo-installer .xbps packages into a local repo
│   └── auxo-tools/files/       # auxo-tweak & friends, rices, accents, icons, wallpapers
├── branding/                   # logo/ (official logo files), gen-assets.py
├── scripts/
│   ├── build-iso-inner.sh      # what build.sh runs inside the Void container
│   ├── test-vm.sh              # boot the ISO in QEMU (UEFI or --bios) with a 40 GB virtual disk
│   └── smoke-test.sh           # headless boot test with a screenshot
├── tests/                      # tool + installer tests (no root, no Void needed)
├── website/                    # auxolinux.com generator
└── .github/workflows/build-iso.yml   # CI: tests → ISO → boot it in QEMU → upload
```

## Build the ISO

On **any Linux distro** (Arch, Debian/MX/Ubuntu, Fedora, Void, …):

```bash
./build.sh                                # asks for sudo
./scripts/test-vm.sh out/*-auxo-*.iso
```

No Docker needed: `build.sh` downloads Void's statically linked `xbps`, sets up a small Void
system in `out/void-root` (once) and builds inside it with `chroot`. It only needs `sudo`,
`curl` or `wget`, `tar` and `xz`, and about 15 GB free. Alternatives: `./build.sh --docker`
(Void's official container) or `sudo ./build.sh --native` on a Void host.

The live session is Hyprland, so the build needs Auxo's Hyprland packages: it downloads the newest
published ones (or uses `out/hyprland-x86_64.tar` if it's there).

The build packages `auxo-tools` and `auxo-installer` as `.xbps` files in a local repository,
then runs Void's own ISO builder, [void-mklive](https://github.com/void-linux/void-mklive)
(pinned to a tested commit), with the package list in `mklive/packages.txt`.

## Tests

```bash
./tests/test-tools.sh            # auxo-tweak against a fake Void root (commands are printed, not run)
python3 tests/test-installer.py  # installer plans + a full walkthrough of the real TUI in a virtual terminal
python3 tests/test-installer-gui.py  # the graphical installer offscreen, through to a dry-run install
python3 tests/test-shell.py      # Launchpad / Start menu / Control Center offscreen
python3 tests/test-settings.py   # Auxo Settings offscreen: every page, clicks, the commands it runs
python3 tests/test-features.py   # 5.0: pins, widgets, VPN, boot animation, GRUB themes, styles, auxo-fetch
./scripts/smoke-test.sh out/*.iso   # boots the real ISO headless and takes a screenshot
```

## How an install works

The installer follows the same sequence as Void's own installer, then applies Auxo's choices
through `auxo-tweak`:

partition (GPT: EFI + root, or BIOS boot + root) → format → mount (btrfs subvolumes, uncompressed
`/boot`) → copy the live system (rsync) → fstab by UUID → remove the live user and live-only files →
hostname, locale, time zone, keyboard → your account (root locked, sudo for wheel) →
**auxo-tweak** `accent / shell / kernel / desktop / style / grub-theme / drivers / zram / extras` →
dracut → GRUB (UEFI with a fallback copy, or BIOS) → first snapshot → done.

## Website

```bash
cd website && python3 build-site.py            # → site/
python3 build-site.py --preview                # → preview/ with flat links
```

## Contributing

Bug reports, ideas and pull requests are welcome. Open an issue, or come and chat in the
[Discord](https://discord.gg/XbQ66dH5a7). Please run both test suites before sending a PR.

## Credits

Auxo Linux is made by **rxvy**, with AI assistance for a lot of the code. Built on
[Void Linux](https://voidlinux.org) and [void-mklive](https://github.com/void-linux/void-mklive);
Hyprland packages from [hyprland-void](https://github.com/Makrennel/hyprland-void).
Auxo is not affiliated with the Void Linux project.
