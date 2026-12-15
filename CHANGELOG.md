# Changelog

## 5.10.6

### Installing with no internet, and Wi-Fi in the installer
- **Wi-Fi right in the installer.** "Connect to Wi-Fi…" used to open a connection editor (or a terminal with
  nmtui), which made no sense to a beginner. It now lists the networks in range with their signal, asks for the
  password, says plainly when it's wrong, and handles hidden networks. Work/school (802.1X) networks get told to
  connect after installing. The network you join is copied to the installed system, so it's online at first boot.
- **USB Wi-Fi adapters work when you plug them in**, also in the installer: a newly plugged adapter shows up in
  the list by itself within a few seconds. The kernel (6.18) has the drivers for nearly every adapter (Realtek
  rtw88/rtw89/rtl8xxxu, MediaTek mt76) and the firmware is on the ISO; `usb-modeswitch` is new, for the cheap
  adapters that first pretend to be a "driver CD". Existing installs get it with the next update.
- **The NVIDIA driver installs without internet.** It used to come only from Void's nonfree repo, so an RTX PC
  installed offline was left on nouveau, and on an RTX 4090 that could mean no desktop at all. The ISO now
  carries NVIDIA's current driver (RTX 20–50 and GTX 16) with the kernel headers and compiler it needs to build,
  as a small package repo. The installer lends it to the new system while installing, so it doesn't take space
  on your disk. GTX 600–10 cards still need internet for their older driver branch.


### Fixes
- **The App Store shows how far an install has got.** A Flathub app's first install (Sober, Spotify…) also
  downloads the runtime it needs, hundreds of MB, and the store showed nothing for minutes: flatpak holds its
  output back when it isn't in a terminal. Now each line arrives as flatpak prints it, the status line reads
  "Installing Sober… 23% · step 1 of 2 · 4.1 MB/s · 01:12 left" (saying when it's the one-time runtime), and the
  log keeps one progress line per step instead of hundreds. The log also no longer runs the command into
  flatpak's first words, which made a copied command fail.
- **Menus open on the monitor you're on.** Start (Windows and Retro), Launchpad, the launcher, quick settings,
  notifications, the power menu, wallpapers and screenshots used to open on your first monitor wherever you
  clicked. They now open on the monitor of the taskbar you clicked, or for keys, the monitor you're focused on.
  The volume and brightness pop-up follows you too.
- **Settings sometimes wouldn't open** (a "Not a directory: …/fonts/auxo/.uuid" error). fontconfig leaves a
  `.uuid` file in the folder that holds the fonts you added, and Settings read it as a font folder. It's
  skipped now, and a font folder that can't be read never stops Settings from opening.

### Resizing windows on a laptop
- **Super+Ctrl+arrow keys** make the focused window wider, narrower, taller or shorter, on every rice
  (Hyprland in every style, Sway and i3). The shortcuts list (Super+/) shows them.
- **Super+Alt and an ordinary drag** resizes a window on Hyprland. Super+right-drag needs the right button held
  down, which a touchpad can't really do.
- Window edges are easier to grab (20 pixels around the border, not just the 2-pixel line), and tapping the
  touchpad to click is on.

### Ten new wallpapers
- **Liquid** (warm colours melting behind glass, made for Liquid Glass), **Ribbon** (a blue fold of light, for
  the Windows style), **Hills** (pastel hills at dawn, for the Mac style), **Lakeside** (mountains at sunset in
  a still lake), **Orbit** (a ringed planet), **Circuit** (red traces, for gaming), **Lowpoly** (mountains in
  the blue hour), **Waves** (sunset layers), **Bokeh** (city lights out of focus) and **Monolith** (one line of
  light under the Auxo peak). All 2560×1440, all drawn from code in `branding/gen-wallpapers-510.py`.
- Ribbon, Circuit and Monolith follow your theme's colour like the other Auxo wallpapers; the scenes that are
  about their own colours (the sunset, the hills, the planet…) keep them.
- They sit right after the logo wallpapers in Settings → Look.

### Files dresses as Explorer or Finder
- **In the Windows style, Files is File Explorer**: back, forward, up and refresh beside a boxed address bar
  and the search, Explorer's command bar (New folder, Cut, Copy, Paste, Rename, Delete, View), and Recycle
  Bin and This PC in the sidebar.
- **In the Mac style, Files is Finder**: the folder's name in the toolbar with the view and search on the
  right, Favourites and Locations in the sidebar, and the path bar at the bottom.
- It switches as soon as you change styles, even while it's open; the Auxo style keeps its own look.

### Lock and login screens for every style
- **The Windows style** locks and logs in like Windows 11: the frosted wallpaper, the time on top, your big
  round picture, your name and a square-cornered password box (with the power menu bottom right, and the
  other people on this PC bottom left at the login screen).
- **The Mac style** like macOS: your wallpaper with a huge clock, then a small picture, your name and a glass
  "Enter Password" pill at the bottom (Sleep, Restart and Shut Down as round buttons at the login screen).
- **The Retro style** like Windows 98: a grey "Welcome to Auxo" box on teal, with a key, OK, Cancel and Shut Down.
- The Auxo style keeps its own. Switching styles changes the login screen too.

### Drivers
- **A Drivers app**, like Windows Update's drivers page: it looks at your graphics card(s), Wi-Fi, network,
  Bluetooth, sound, processor, fingerprint reader and printers, and says what's working and what still
  needs something, with one click each (or everything at once):
  - NVIDIA's own driver (with Wayland and every kernel); Vulkan and video decoding for AMD and Intel
  - Wi-Fi firmware, and Broadcom's driver for Broadcom Wi-Fi
  - Bluetooth (BlueZ and its service), Sound Open Firmware for newer laptops' speakers and microphones
  - the processor's microcode (Intel and AMD), fingerprint login (fprintd), printing (CUPS, HP and
    Gutenprint drivers, network printers)
- Settings → System → Graphics card has a button for it; `auxo-tweak hardware` / `hardware fix ID|all` from
  a terminal.

### Windows programs just work
- **Double-click an .exe or .msi** and Windows Programs opens it: installers install (what they install shows
  up in your apps), other programs open, and "Add it to my apps" gives them a menu entry with their own icon.
- **Every program gets its own Wine bottle**, so one program's fixes or mess never touch another's.
- **Games**: tick "It's a game" and it runs with GE-Proton (get it in Auxo Games → Proton) and shows up in
  Auxo Games' library.
- **Make it work better** puts in what most programs need: core fonts, the Visual C++ runtimes and DXVK
  (DirectX on Vulkan). Windows Programs in your apps lists them all: open, fix, see their files, remove.
- Wine comes with every desktop now (`auxo-tweak winapps on` puts it back); Bottles is in the App Store for
  more control.

### Auxo Browser, much better
- **The Auxo start page** for new tabs and home: your wallpaper, a big clock, search, shortcuts (+ adds one,
  right-click removes one) and Axo saying hi with a browser tip.
- **It dresses for your style**: Edge's look and new tab in the Windows style, Safari's in the Mac style (a
  centred address field, Favourites on Liquid Glass, the desktop showing through on Hyprland), Windows 98 in
  Retro, Auxo's own otherwise.
- **A modern layout**: slim rounded tabs (close buttons on hover), a floating address bar, and tabs down the
  side if you like (Settings → Desktop → Auxo Browser).
- **Faster**: the graphics card draws pages and decodes video, pages show sooner, scrolling is smooth.
- **Dark mode for every site** with Dark Reader (its button turns it off for one site).
- **Your search engine**: it asks the first time (DuckDuckGo, Google, Bing, Startpage, Brave or Ecosia), and
  it's what the address bar and the start page use. Change it in Settings → Desktop → Auxo Browser.

### Liquid Glass icons for every app
- **Every app's icon as frosted, coloured glass**: its own colours swirl inside the glass, the light catches
  the rim, and its logo floats on top in glowing white. Auxo's own apps have theirs hand-drawn; every other
  app's is made from its own icon on your PC (a logo on a coloured badge keeps the badge, faintly, under it).
- **Apps you install get theirs within seconds**: a small watcher runs while you're logged in (only new or
  changed apps are redrawn). `auxo-glassicons` does it by hand (`--force` redraws them all).
- On in the Mac style, and in any style with Look → Icons → Liquid Glass. Apps that give their icon as a
  file path instead of a name keep their own.

### New app icons
- **Every Auxo app has a new icon**, one family of 30: soft-cornered tiles lit like real objects (light from
  the top-left, a darker foot, a rim that catches the light), with symbols in two or three tones that sit
  up off the tile. Games, Music, Paint, Notes, Minesweeper, Axo Jump and Axo's Playroom joined the family
  (Axo himself is on Playroom and Jump).
- They still follow your theme (Look → Auxo app icons): your accent, white tiles in light mode, dark
  tiles with the Auxo Mono icons, squarer corners with the pixel shell.

### Report a problem
- **One file with everything someone needs to help you**: Settings → Health → Report a problem (or
  "Report a Problem" in your apps, or `auxo-report`). Say what went wrong and it collects your Auxo
  version, hardware, graphics drivers, displays, sound, disks, services, Auxo's health checks and the
  last lines of the logs that matter.
- Your user and computer names, MAC and IP addresses, e-mail addresses, disk IDs, Wi-Fi names and
  anything that looks like a password or key are blanked out first. Nothing is sent anywhere: the path
  is copied so you can drop the file in #help on the Auxo Discord.

## 5.10.4

### auxo-fetch, redrawn
- **The real Auxo logo**, traced from the logo itself: the peak, the trail and the floating dot, with the
  logo's own gradient in your accent (the trail glows brightest where it crosses the peak, like on the
  real one). Each character holds two colours, so it's twice as sharp as plain blocks.
- **The "auxo" wordmark** above your details, in the logo's near-white.
- **It draws itself in**: the logo rises from its bottom-left corner with a white-hot edge, the wordmark
  and your details type in, the memory and disk bars fill up, and a sheen runs across the peak. About
  a second, and only in a terminal it fits in (`--no-anim` or `AUXO_FETCH_ANIM=0` turns it off; piped,
  `NO_COLOR` and `--small` never animate).
- The biggest logo that fits your terminal (four sizes), keys that run down your accent, bars in the
  accent's gradient (amber, then red, when nearly full), and your terminal's 16 colours underneath.
- Accents whose two colours are close (Blood, Ice, Sakura, Gold) run their gradient a little further,
  so the trail still stands out from the peak.
- **The greeting in new terminals** (auxo-motd) has the same real logo, small.
- `branding/gen-fetch-art.py` remakes the terminal art from the logo files.

## 5.10.3

### The Windows and Mac styles, closer to the real thing
- **The Windows style is Windows 11's taskbar**: Windows 11's sizes and greys, the Search pill, Task View,
  your apps with the small pill under the open ones, hidden icons behind the ^, and network, sound and battery
  in one button. The clock and date (in your language's format) sit next to the bell.
- **Windows 11's quick settings** (network, sound and battery on the taskbar, or Super + C as in every style): toggle tiles
  with their names underneath (Wi-Fi, Bluetooth, Airplane mode, Energy saver, Night light, Do not disturb;
  the › lists networks), thin sliders for brightness and volume, and the battery and Settings along the bottom.
- **Windows 11's notification center** (the clock, or `auxo-shell notifs`): your notifications on top, today's date
  and the month underneath. Notifications and pop-ups look like Windows 11's too.
- **Start** in Windows 11's colours, corners and buttons.
- **The Mac style's Control Center is macOS's**: Wi-Fi, Bluetooth and the microphone together, Focus,
  Night Shift and a screenshot, Display and Sound sliders, and what's playing.
- **Every menu and panel in the Mac style is Liquid Glass**: Control Center, the menu bar's menus and
  right-click menus, Spotlight, the power menu, notifications, the dock. They're see-through with a rim
  that catches the light. Hyprland now frosts even the faintest parts, so turning See-through up
  (Settings → Windows & bar → Liquid Glass) still blurs.
- **Apps are Liquid Glass in the Mac style too**: About This PC and Auxo Settings let the desktop show
  through, frosted, as see-through as you set it, and every app's menus, drop-downs and tooltips do the
  same. (Hyprland only: elsewhere nothing would blur behind them, so they stay solid.)
- **Auxo Settings follows the style**: Windows 11's Settings in the Windows style (you at the top, "Find a
  setting", the accent pill), macOS's System Settings in the Mac style (search on top, a coloured tile for
  every page). It changes as soon as you switch styles.
- More of Tabler's icons in the shell (Bluetooth, airplane, leaf, Task View…); `branding/gen-tabler-subset.py`
  rebuilds the icon font from the icons the shell names.

## 5.10.2

### Games on low-end PCs and laptops
- **"Make it run on this PC"** in Auxo Games (one game) and **"Make every game run on this PC"** (all of
  them). Auxo looks at your RAM and graphics and picks settings that fit. On a low-end PC or laptop, the
  game renders at 720p in gamescope and FSR sharpens it up to your screen. Built-in graphics or a battery
  get a steady 30 FPS, and the desktop goes calm while you play (no blur, animations or notifications).
  A laptop with two graphics chips runs the game on the fast one, which games don't do by themselves.
- **Red Dead Redemption 2 without the tinkering**: one click picks Proton for it in Steam and fixes the
  Rockstar launcher hanging at sign-in. It also skips the stale shader cache that crashes it and works
  around the NVIDIA start-up crash on new drivers. After the first start it picks DirectX 12 on AMD and
  Vulkan elsewhere.
- **Counter-Strike 2**: kept uncapped and out of gamescope (it wants frames, and has FSR built in), on
  the fast graphics card. On built-in graphics (Intel UHD, AMD APUs) it starts at 720p, and Auxo says
  which in-game settings to turn down.
- **CS2 no longer crashes mid-match on Intel graphics** (VK_ERROR_DEVICE_LOST, sometimes freezing the
  whole screen): a known Intel driver GPU hang on Xe graphics; Auxo starts CS2 with the driver
  workaround (`INTEL_DEBUG=stall`) there.
- **Gaming mode shows full-screen games directly** (Hyprland's direct scanout), so the desktop doesn't
  redraw every frame of the game: a big help on built-in graphics.
- **The App Store's Discover page has over 100 apps**, with Sober (Roblox on Linux) and Vinegar (Roblox
  Studio) under Games. A new Browsers row has Chrome, Brave, Zen, LibreWolf, Edge, Vivaldi, Opera and
  Tor. There's more under Games, Create, Work, Chat & media and Tools: Vesktop, VS Code, ONLYOFFICE,
  Bitwarden, LocalSend, Flatseal, Mission Center and others. Search still finds every other Flathub app.
- `auxo-tweak gaming on` turns on compressed RAM swap (zram) on PCs with under 16 GB of RAM.
- From a terminal: `auxo-games pc`, `auxo-games tune rdr2 cs2`, `auxo-games tune --all`.

- **A system log that survives a reboot** (socklog, with the kernel's messages): when a game freezes the
  whole screen, `sudo tail -50 /var/log/socklog/kernel/current` shows afterwards what happened.

### Switching styles back to Auxo
- Going back to the Auxo style after another one kept that style's leftovers: Pixel's square pixel menus
  and font, Neon's monospaced font, and a bar layout instead of your island. Auxo now gets its own look
  back, and the layout you had on it (the island or your bar) comes back with it.

### Discord comes with Vencord
- **Discord means Vesktop now: Discord with Vencord** (themes, plugins, and screen sharing that works on
  Wayland). The installer's Discord box installs it. It's first in the App Store as "Discord (Vencord)", and
  `auxo-update` adds it once where Discord was installed. Discord's own app is still in the App Store.

### The Mac and Windows styles, closer to the real thing
- **About This PC**: in the Mac style, the logo menu opens a little glass window like About This Mac:
  your PC drawn (a laptop or a desktop), its name, processor, graphics, memory, storage and Auxo's
  version, with More Info…. In the Windows style, right-click Start and pick System for a Windows 11
  About page: Device specifications and Auxo specifications, each with Copy.
- **Menus look like the real ones**: macOS menus in the Mac style (glass, no icons, separators,
  shortcuts on the right, the row you point at filled with your accent), and the Apple menu has
  Sleep, Restart, Force Quit, Lock Screen and Log Out. Windows 11 menus in the Windows style, and
  right-clicking Start gives Windows' quick-link menu.
- **The Start menu uses Windows 11's own greys**, and Recommended has More ›.
- **Liquid Glass settings** (Settings → Windows & bar): Clear or Tinted (cloudy, frosted glass that's
  easier to read on), and sliders for how see-through, how frosted and how shiny the Mac style's
  menu bar, dock, menus, Launchpad and Spotlight are.

### Terminal text size
- **Ctrl + and Ctrl − make the text bigger or smaller in the terminal** (kitty), like in a browser; Ctrl 0
  puts it back. Settings → Look → Fonts → **Terminal text** sets it for good (kitty, foot, Alacritty).

### The bar and dock
- **Right-click a tray icon** (Discord, Steam…) for its own menu, with Quit. It works in every style; the Mac
  and Retro bars had no menu at all, and the others could miss it.
- **Pinning an app sticks**: it shows at once, and stays when you close the app.
- **The app name over a dock icon goes away** when you move off it, even after a right-click menu.

### App Store search works
- **Search showed no results at all.** Typing a search and pressing Enter starts two searches, and the
  second one crashed while clearing the first one's results. Fixed.
- Flathub results were missing too: flatpak only searches its own copy of Flathub's app list, and never
  fetched it. The App Store now fetches it (once a day), and the hand-picked apps always show up first
  (searching "roblox" finds Sober).

### A system keyring (Discord needs one)
- GNOME Keyring comes with every window-manager desktop and opens with your login password, so Discord,
  browsers, Wi-Fi and git can keep passwords. "Passwords and Keys" shows what's in it. `auxo-update` sets
  it up once on existing installs (log out and in after). `auxo-tweak keyring on|off|status`.
- **Discord said "no working keyring found" anyway.** Electron apps only look for a keyring on desktops
  they know by name (GNOME, KDE…), not Hyprland. Auxo now tells Discord, Vesktop, Slack, Signal,
  Obsidian, VS Code and other Electron apps from Flathub where it is. It does this at every login,
  after every update, and right after the App Store installs one.

### No more broken icons after a style switch
- Switching styles rebuilt the icon theme by deleting it first. The dock could look icons up in that
  moment and show a purple-and-black "missing" square for every app. The theme is now left alone when it
  hasn't changed, and swapped in whole when it has. The bar and dock restart cleanly after a style switch.
- **A style switch left the dock empty** (no pinned apps, no icons): the restarted shell was started
  without your session's settings. Hyprland itself starts it now, with everything it needs.
- **Flathub apps (Sober, Discord) missing from the app menu** after that: the shell now always looks in
  Flathub's app folder and uses the Auxo icon theme, however it was started.
- **Two taskbars on top of each other, and no pinned apps, after switching styles.** A style restarted the
  shell twice (once for the Auxo base under it), and the pins could be read before the shell had found
  your apps. Now one restart at a time, once per style switch, and the pins fill in as soon as the apps are
  found.

### Updates actually update Auxo's tools
- Every build of Auxo's tools had the same package version (5.10_1), so `auxo-update` thought there was
  nothing new and skipped them. Each build now has a newer version, so this release (and the 5.10.1
  fixes: chess, no welcome popup, the launchers) reaches installed systems.

## 5.10.1

### The live USB is a desktop again
- **The ISO boots into a live Hyprland desktop**, and Auxo Setup (the graphical installer) opens on it as a
  window. You can look around first: "Install Auxo" is pinned in the dock.
- **The whole desktop is on the ISO**, so installing works without internet (the installer copies it to
  the disk). The ISO is bigger because of it; GitHub gets it in parts if it ever passes 2 GB.
- No 3D (some VMs): the live desktop falls back to Sway in software. Boot with `auxo.text` for the text
  installer.

### Ten styles
- **Six new styles**: Neon (cyberpunk, glowing pink and cyan borders), Tiling (for the keyboard), Zen (calm
  and dark), Obsidian (black glass and red), Pixel (the pixel look over a pixel city) and Eclipse (black and
  white only). Each has its own bar and dock, window look, movement, wallpaper and boot menu.
- **You see what each style looks like**: real pictures in the installer and in Settings → Desktop.
- `auxo-tweak style neon` (and the rest) switches straight to one; your own bar comes back with the old styles.
- Picking Retro in the installer now gets a matching boot menu (it used to fail quietly).

### Windows and Mac launchers
- Windows style: a Windows 11 Start menu (Pinned, Recommended, All apps) and Windows-style search.
- Mac style: Launchpad from the dock, and Spotlight on Super.

### Fixes
- **3D chess**: clicks land on the piece or square you point at, and pieces move again. The square under
  the mouse is lit.
- **No Welcome window at every login** (it's still in the app menu). `auxo-update` takes the old autostart away.
- The text installer's header no longer runs into itself on narrow screens.

## 5.10 Ember

### The game overlay works
- **FPS, temperatures and usage now show in every game.** The overlay was turned on but never reached
  Steam games, because Steam had already started without it. Now:
  - Steam starts with the overlay, so every game it opens (Proton included) gets it.
  - Proton's container can't see the system fonts, so the overlay's font is copied into your home folder.
  - OpenGL games, emulators and gamescope get it too.
- **Settings shows whether it's working**, with a "Test it" button (a spinning cube with the overlay
  on top) and "Restart Steam" when Steam needs to pick it up.
- `auxo-tweak overlay check` says what's missing; `auxo-tweak overlay test` opens the test.
- `auxo-update` installs what the overlay needs (32-bit too) and turns it on again once.

### Auxo Setup: a new installer
- **The installer is now full screen and graphical, with no desktop needed.** The live USB starts it
  straight on the display: Axo floats beside it in 3D as your guide, in a dark room of glowing light
  columns, and talks you through each step.
- Seven steps: language, keyboard and time, the drive (you see what's on each one), the look (pick a style
  and a colour, and the whole screen, Axo included, changes to it), you, extras and apps, and a review.
- **Play chess with Axo while it installs.** The real board and pieces, three levels, and he reacts to every
  move. If the install finishes mid-game, you can finish the game first.
- Same install engine as before. The text installer is still there: "Use the text installer" on the first
  screen, the "graphics disabled" boot entry, or `auxo.text` on the kernel command line. It also starts by
  itself if the graphics can't.

### Your own fonts
- Use any font for Auxo: Settings → Look → Fonts has **Add a font file…** (a .ttf, .otf, or the .zip a font
  site gives you) and **Get a Google Font…** (any of the free fonts on fonts.google.com, by name).
- Once it's in, pick it for the interface (shell, bar, launcher, Auxo's apps, GTK and Qt apps) or the terminal.
- From a terminal: `auxo-tweak font get "Space Grotesk" --use ui`, `auxo-tweak font add ~/Downloads/MyFont.zip`,
  `auxo-tweak font use mono "JetBrains Mono"`, `auxo-tweak font list`, `auxo-tweak font remove NAME`.
- Upload a font your way: drop .ttf/.otf files (or a .zip) onto Settings, pick several at once (Regular,
  Bold, Italic…), or just double-click a font in the file manager to add it.
- Removing a font you're using brings Auxo's own font back.

### auxo-update shows what it's downloading
- At "Packages", `auxo-update` downloads Auxo's Hyprland (about 50 MB) and Auxo's tools. It now shows a
  progress bar and what it's getting, instead of a silent screen that looked frozen.
- It skips the download when nothing has changed since your last update, and gives up on a stalled
  connection instead of waiting forever.
- Ctrl+C stops the whole update, not just the download it was in the middle of.

### The volume popup always shows
- Changing the volume with the keys always shows the popup now, in Hyprland and Sway. `auxo-update` fixes
  your own config too.

### Nicer menus
- **App launcher:** tabs (All, Games, Internet, Media, Work, Create, System), a "Pinned & frequent" row, a bigger grid, and a
  footer with your picture, your name, how long you've been on, and settings, lock and power buttons.
  - Right-click an app to pin it or hide it.
  - Esc clears the search first. Tab switches tabs.
  - Search finds every app, even ones in another tab.
- **Quick settings:** your picture and name at the top, big round buttons, pill sliders for volume and
  brightness, a notification count with "Clear all", and "You're all caught up" when there's nothing new.
- **Power menu:** your picture, "See you soon", how long you've been on, big round buttons, and keys for
  each (L, S, E, R, P).
- **Menus inside Auxo apps** are rounded and themed, and so are drop-downs and tooltips.

### A better small auxo-fetch
- The real Auxo mark, drawn in your accent's gradient, with cleaner lines and colour swatches.

### Auxo app icons in your theme
- Auxo's own app icons take your accent's colours. Light mode gets white tiles with the symbol in your
  accent; Auxo Mono icons get dark tiles. The pixel shell gets squarer corners.
- Settings → Look → "Auxo's app icons follow the theme" (on by default). Turn it off for the original colours.
- The hand-drawn pixel-art icons (Chess, Paint, Music…) stay as drawn.

### Auxo Chess, ultrarealistic
- **A photoreal set:** a boxwood and ebony Staunton set, rendered in 3D, on a walnut or marble board.
  New games use it; the flat boards and pieces are still in Settings.
- **Play at Axo's table, in 3D:** press "3D view". Axo sits across the table from you as a real 3D robot,
  in your accent, with the Auxo sign glowing on the wall behind him. Drag to walk round, scroll to come
  closer, click a piece and then a square.
  - His face follows his mood: happy eyes, a frown, an "o" when you take his queen, a squint while he
    thinks with a hand on his chin. He blinks, looks at the piece you pick up, and hovers on his jet.
  - He moves his own pieces with his hands: he reaches over, lifts the piece and sets it down.
  - Taken pieces are put to the side: when he takes one of yours, his hand lifts it off the square and
    stands it in a row beside the board before he moves in; yours lift off and line up by you. They rock
    as they settle. Take a move back and they glide back.
  - **When he loses, he smashes the board.** He gets angry, rises, slams his fists down, and the board
    and every piece go flying, with real physics: they bounce off the table, off him, and roll onto the
    floor. Then he sulks. A new game (or a take-back) sets the table again.
  - When he wins he spins; a draw gets a shrug. What he says shows in a bubble by his head.
- **Salty Axo:** turn on "Salty Axo: he swears" in Chess settings and he curses his way through the game:
  trash talk on his moves, meltdowns when you take his queen, and a full-volume rage when he loses (in 3D he
  yells as his fists hit the board). Off by default.

### New wallpapers with the Auxo logo
- **3D renders:** obsidian, glass, chrome, neon and slate.
- **Scenes:** a bar with an "AUXO LINUX" LED sign, and an arcade with Auxo cabinets.
- **Pixel art:** a mountain peak, a city at night and a CRT screen.
- **Dark minimal:** a red line and a contour map.
- All of them are also downloadable from the
  [wallpapers release](https://github.com/rxvy-dev/AUXO/releases/tag/wallpapers-5.10).

### Wallpapers follow your theme
- **Change the theme and your wallpaper changes with it.** Every Auxo wallpaper has a version in every
  accent: the red neon, the glow and the lights turn your accent's colour, keeping the light, shadows and
  reflections. Pick Neon on the blue theme and it's blue; switch to emerald and it's green.
- The scenes made for one accent (Bloodmoon, Frost, Verdant…) become your new accent's scene when you
  change the theme. Picking one for another accent still gets you that one.
- Your own pictures are never touched. Turn it off in Settings → Look ("Auxo's wallpapers follow the theme")
  or with `auxo-tweak look set wall_theme=off`.

## 5.9 Drift

### Emulators in Auxo Games
- **Your old consoles, next to your Steam games:** put games in `~/Games/ROMs/<system>` (snes, gba, psx,
  gamecube, ps2, psp, 3ds, switch, ps3…) and they show up in the library with their box art (from
  libretro-thumbnails, downloaded once). A new "Emulated" filter shows only them.
- **A new Emulators tab** sets everything up in one click, from Flathub, just for you, with no password:
  - RetroArch for NES, SNES, N64, Game Boy, GBA, DS, Genesis, Master System and PlayStation, with the
    cores it needs
  - Dolphin (GameCube, Wii), PCSX2 (PS2), PPSSPP (PSP), Azahar (3DS), Ryujinx (Switch) and RPCS3 (PS3)
- **Real covers for every game:**
  - Steam: Steam's own art, downloaded if Steam hasn't yet.
  - Heroic and Lutris: their own art.
  - Other games: their cover from Steam's store, found by name.
  - Emulated games: real box art from libretro (or its GitHub copy if libretro's server is down). Wide
    boxes like SNES and N64 are shown whole.
- Game names read naturally: "Legend of Zelda, The - A Link to the Past (USA)" shows as "The Legend of
  Zelda: A Link to the Past".
- Games start full screen. GameMode, the overlay, the FPS cap and gamescope work for them too.
- Multi-disc games are one game (their .m3u), not a pile of .cue and .bin files.
- "Make the folders" sets up a folder for every system, with a README saying what goes where.
- BIOS files, keys and firmware go in `~/Games/ROMs/bios`. Auxo never downloads games, BIOS files or keys.
- In the launcher, type "emulators" or "retro games".

### Smooth and calm
- **New motion everywhere:**
  - Windows glide in and settle softly.
  - Workspaces slide.
  - The launcher, quick settings, menus and pop-ups grow gently out of where they open.
  - Notifications slide in from the side.
  - Fades ease in and out instead of popping.
- **Settings → Look → Animations** offers four choices: Smooth and calm (the default), Snappy, each
  style's own (the Windows, Mac and Retro styles keep their feel) or Off. Plasma follows it too.
- If you had animations on in 5.8, you get the calm motion on update.

## 5.8 Horizon

### A cleaner desktop
- **Clean and rounded:** the shell (bar, launcher, quick settings, power menu, menus, sliders)
  has soft corners, frosted panels and soft shadows. It uses Inter and smooth line icons, and
  everything springs open. The 5.6 pixel look is still one click away: Look → Themes → Pixel
  classic, or `auxo-tweak look set shell=pixel`.
- **A bar you build yourself:** a floating, rounded bar at the top (or bottom). Pick its pieces
  for the left, middle and right: the Auxo button, workspaces, the window title, clock, now
  playing, tray, Wi-Fi/sound/battery, notifications, CPU and memory, battery, power. Under it
  sits a dock with your pinned and open apps (size, magnify, hide until needed). Settings →
  Bar, dock & widgets. The island is still a choice.
- **Your main monitor:** pick it in Settings. The bar, dock, pop-ups and workspace 1 go there,
  and XWayland games see it as the primary screen.
- **No more auto lock or screen-off:** the screen never locks or turns off by itself unless you
  choose a time in Settings → Bar, dock & widgets → When you're away.
- **Themes:** twelve whole looks in one click (accent, wallpaper, light or dark, corners, icons):
  Summit, Aurora, Stargazing, Campfire, Rooftop, Slate, Paper, Synthwave, Frost, Toxic, Pixel
  classic, Eclipse. Settings → Look → Themes, or `auxo-tweak theme NAME`.
- **A new lock screen:** your wallpaper softly blurred, a big clock, your picture and name, a
  rounded password field, what's playing and the battery.

### Axo
- Axo isn't on your desktop any more: he has **his own room** (the Axo app). Pet him, give him
  a snack, make him dance or nap, dress him up, pick his pet and play his games. He remembers
  how happy, full and rested he is. "Let him hang out on my desktop" brings him back.
- **Five new wallpapers with Axo:** Stargazing, Campfire, Rooftop, Desk and Summit.
- **Axo does things for you, offline:** type in the launcher "dark mode", "volume 40",
  "open steam", "wifi off", "timer 10 minutes", "note buy milk", "next song", "how much space is
  left", "turn off auto lock"… No AI model, nothing in the background.

### New apps
- **Auxo Games:** every game in one place. Steam (every library), Lutris, Heroic and the games
  installed as apps, all with their covers. For each game: GameMode, the overlay, an FPS cap,
  gamescope with FSR (Steam games get them through their launch options). Plus GE-Proton
  (download, check and install, remove) and a live controller tester.
- **Auxo Notes:** notes and a to-do list, a "To do" desktop widget, and "note …" / "todo …"
  from the launcher.

### Fixes
- **"Permission denied" in Settings:** changing the accent (and other system settings) left
  files in your home owned by root, so the next Look change failed. Root commands now give
  them back, `auxo-update` repairs older installs, and Settings offers a one-click fix if it
  ever sees the error.

## 5.7 Aurora

### Play
- **Chess with Axo, rebuilt:** a real-looking board (walnut and maple, ebony, rosewood, marble or
  a green tournament board) with turned Staunton pieces lit from one side, each casting a
  shadow. Pieces slide and knock on the wood, there's a bar that shows who's ahead, a clock
  (blitz or rapid), arrows and circles with the right mouse button, and you can click any move
  to look back through the game. Save or copy the game as PGN, and see your record against each
  level. The old pixel board and pieces are still in Settings.
- **Axo Jump:** a pixel runner. Axo jumps bugs, and glitches once you get far.
- **Minesweeper**, with Axo as the face button. Easy, Medium and Hard; best times are kept.

### Axo
- **Outfits:** a cap, beanie, crown, Santa hat, wizard hat, headphones, shades, bow tie or
  scarf, all free in Settings → Axo. Or draw your own in Auxo Paint.
- **Pets:** a cat, a drone, a slime or a baby Axo sits with him and follows him around.

### New apps
- **Auxo Music:** plays the music in your Music folder: albums with their covers, artists,
  playlists and liked songs, a pixel visualizer, and it shows in the island and to Axo.
- **Auxo Paint:** a pixel editor. Make a wallpaper (scaled up sharp to fit your screen) or an
  outfit for Axo, drawn right on top of him.

### Desktop
- **Live wallpapers:** four animated pixel scenes: an aurora sky, rain on a city, a snowy peak
  and a day-and-night sky that follows the clock. Settings → Look → Live wallpaper.
- **Game overlay:** FPS and frame time, CPU and GPU temperature and load, RAM and VRAM, the clock
  and the battery, in your accent, in games from Steam, Lutris and Heroic. Right Shift + F12
  hides it. Settings → System → Game overlay, or `auxo-tweak overlay on`.
- **Auxo Mono icons:** Auxo's own one-colour line icons in your accent, for apps, folders, files
  and devices. A choice in Settings → Look → Icons; Papirus stays the default.

### Install and boot
- **Encrypted install:** tick "Encrypt the disk" (off by default). Everything but a small boot
  partition is encrypted with LUKS2, and the PC asks for the password once at every start.
- **Faster start:** new installs get an initramfs made for their own PC and a 2-second boot menu
  (`sudo auxo-tweak fastboot on` does the same on an older install).
- **Smaller ISO:** firmware for ARM boards and phones, which no PC loads, is left out.
- `auxo-update` adds what the new apps need on older installs.

## 5.6.1

### A sharper pixel look
- **Square pixel panels everywhere in the shell:** solid 2px outlines and a hard drop shadow in
  a dark shade of your accent, like windows on an old computer. No rounded corners, no glow.
- **Title bars:** the launcher and the screenshot panel get a pixel title bar.
- **Solid selections:** the chosen search result and power button are a solid block.
- **Tiles in the control center are keys:** they sit on a hard shadow and press down when you
  click them; "on" is solid accent.
- **The island** is square with a hard shadow; its glow and wobble are gone.

### Less noise
- **The launcher (Super)** is just search and your apps now: the apps you use most, then every
  app A to Z. The clock, CPU meter and calendar that repeated the bar are gone, and so are the
  quick-action buttons that repeated the apps. A small line shows what else the box does
  (= maths, > a command, ? ask Axo).
- **Power menu:** no "SEE YOU SOON" title; the chosen button gets an outline instead of
  filling with the accent.
- Buttons no longer bounce or glow when you point at them.
- **Plainer words** in Welcome, Files, the terminal greeting, the launcher's results, the sound
  panel and the boot menu styles. The terminal greeting shows your Auxo version instead of a
  tagline.
- **Boot menu and boot animation:** "Auxo GNU/Linux" and your version in plain text (the boot
  animation still said Bloodmoon, and spelled everything with spaces between the letters).
- **auxo-fetch:** the accent and "vpn off" lines are gone; the VPN line shows only when one is
  connected.

## 5.6

### A real login screen
- **Auxo now logs you in with SDDM and its own login screen** instead of the text login
  (greetd + tuigreet): the clock, your name and picture, a password box, the desktop to start
  and Sleep / Restart / Shut down, on your accent's wallpaper in your accent colour.
- **Fixed: some PCs (often laptops) started on a text login** (`auxo login:`) instead of the
  login screen. A text login ran on the first console and the login screen on the 7th; when the
  switch to the 7th didn't show, you were left on the text login. SDDM now has the first console
  to itself (Ctrl+Alt+F2…F6 still have text logins for emergencies).
- Existing installs move over on `auxo-update` (run it twice: the first run brings the new
  tools, the second switches the login). Or right away: `sudo auxo-tweak login sddm`.
  Prefer the text login? `sudo auxo-tweak login text`.
- Health (Settings, or `auxo-tweak doctor`) spots and fixes a text login on the first console.

### The installer
- **More room and more words.** The console font is smaller on big screens (about 190 columns
  on a 1080p screen instead of 137), and every page explains what it's asking.
- Wide screens show an **"About this choice"** panel next to every list: what btrfs, ext4 and
  xfs mean, what each desktop and layout is like, what the graphics and kernel options do.
- Review shows **what happens next** and how long it takes.
- A calmer look: a plain header with "Step 6 of 14", a grey highlight instead of a red bar, and
  red only where something matters.

### Apps
- **Settings, the App Store and Welcome have a new look (Eclipse):** Inter instead of the pixel
  font, soft corners, quieter colours and no more "// SECTION" labels. The pixel style stays in
  the Shell and the logo.
- The App Store: plain "Install" buttons, quiet source labels, and **Aether's own logo**.
- Settings shows the version you're running (it said Bloodmoon in 5.5).

### Wallpapers
- **Nine new wallpapers**, drawn from code like all of Auxo's art:
  - for work: **Slate**, **Contour** and **Paper** (light)
  - for every day: **Ridge**, **Aurora** and **Dunes**
  - for gaming: **Synthwave**, **Hexgrid** and **Nebula**
- They're first in Settings → Look → Wallpaper.

## 5.5.3

### Fixed
- **Clicking the speaker icon opens the sound controls again on Hyprland.** Right after the
  control center opened, Hyprland could report its click-outside-to-close grab as already gone,
  so the panel closed in the same instant and the click looked like it did nothing. Those early
  reports are ignored now (the grab is set up again), for the island and for the Windows/Mac
  popup.
- If the sound page still doesn't stay open for any reason, the **Sound app window opens
  instead**, so the speaker always gets you somewhere. **Right-click the speaker** for the Sound
  app window any time (`auxo-shell soundApp` does the same).

## 5.5.2

### Chess: seven levels
- Axo now plays at seven levels, weakest first:
  - **Noob**: he just learned how the pieces move ("I just learned how the horsey moves!")
  - **New to chess**: he sees a free piece now and then
  - **500 Elo**: he takes what's hanging, and blunders a lot
  - **Medium** (about 900), **Hard** (about 1300) and **Expert** (about 1600)
  - **Grandmaster**: Stockfish at full strength when it's installed
- Each level introduces himself differently, and Noob and New to chess Axo talk like new players.
- The Elo numbers are rough: they come from the levels playing each other
  (`python3 tests/test-chess.py --ladder`), not from games against rated people.
- Older settings with "easy" become "New to chess".
- `auxo-chess --level noob|beginner|500|medium|hard|expert|grandmaster`

## 5.5.1

### New: chess with Axo
- **Chess with Axo** (`auxo-chess`, in the app menu under Games, the Auxo menu → Learn, or ask Axo
  `?chess`). Pixel-art pieces, click or drag to move, and Axo answers in his speech bubble: he names
  his moves, gloats when he takes something ("Yoink! One knight."), complains when you do ("Hey!
  That was my rook!"), panics about his queen, calls check, and says so when he wins or loses.
- Five levels: Easy, Medium, Hard, Expert, and Grandmaster (Stockfish when it's installed). All the
  rules: castling, en passant, promotion (pick the piece, or auto-queen), checkmate, stalemate,
  repetition, the 50-move rule and not enough material.
- Settings: show where a piece can go, highlight the last move, show check, coordinates, board
  colours (your accent, classic wood, Retro 98, Eclipse), take-backs, hints, flip the board, how fast
  Axo moves, and whether he talks (here, or on the desktop too). A game you leave is still there next
  time.

### Fixed
- **Choosing the sound device works with every port of every card.** Headphones on the jack, each
  HDMI/DisplayPort on the graphics card, USB and Bluetooth are all listed, even when the sound card's
  profile hides them, and picking one switches the card's profile and port, makes it the default and
  moves what's already playing (it used to only switch between devices that were already active, and
  playing apps sometimes stayed where they were). Same in the Auxo Shell, `auxo-sound`, and the new
  `auxo-audio` (`auxo-audio use headphones`).

## 5.5.0 "Eclipse"

Auxo 5.5, codename **Eclipse**. Axo moves out of the terminal and onto your desktop, he learns to
help you code, and there's a new style straight out of 1998.

### Highlights
- **Axo lives on your desktop.** The pixel helper floats in a corner of the screen, walks along the
  tops of your windows, or sits in the bar next to the clock: you pick in **Settings → Axo** (or
  `auxo-axo mode corner|walk|bar|off`). He's drawn in your accent and animated:
  - sleepy, with Zzz, late at night, and a big yawn in the morning
  - excited while updates and installs run, with confetti when they finish
  - he hides while you play a game (or anything goes full screen)
  - he watches while you code, and dances when music plays
  - he says hello, and now and then a tip, in a pixel speech bubble (talk and tips can be turned off)
  Click him to ask something; right-click to say hi. Other programs can make him talk:
  `auxo-axo say "Backup done" celebrate`.
- **Ask Axo.** Press Super and type **?** and a question, like `?how do I change my wallpaper`. His
  answers show as you type, with the command or setting that does it (Enter runs it, or copies it
  when it needs filling in). He knows Auxo offline. Turn on Auxo AI (`sudo auxo-tweak ai on`, a small
  local model through Ollama, downloaded only then) and `auxo-axo ai on`, and he answers anything else
  too, still on your own PC.
- **Axo watches your builds in Aether.** [Aether](https://github.com/rxvy-dev/aether), rxvy's IDE, is
  in the App Store and the `dev` bundle (`sudo auxo-tweak aether on`). When a build fails, Axo points
  at the line and says what it probably means: the missing `#include <string.h>` for `strlen`,
  `-lm` for `sqrt`, a missing `;`, `std::cout`, a Python module that isn't installed, a Rust
  moved value, unused Go imports and more. While you type he mentions new warnings once (an unused
  variable…), and when the build passes again he celebrates. With Auxo AI on, he asks the model about
  errors he doesn't know. On by default: Aether's Preferences → Editor → "Axo watches my builds", or
  `auxo-axo aether off`. Nothing leaves your PC.
- **The retro style.** `auxo-tweak style retro` (or 98, or classic), or pick it in the installer and
  Settings:
  - a grey 3D taskbar with a **Start** button, quick launch, a button for every window, and the tray
    with the clock
  - a Start menu with the side banner, Programs (every app), Find, Ask Axo, Run and Shut Down
  - **blue title bars with _ □ ×** on every window (hyprbars, which Auxo now builds with Hyprland)
  - **Auxo-Retro**, a new 16-colour pixel icon set, drawn for Auxo
  - startup, click, notification and error **sounds**, synthesised for Auxo (no one else's), also as
    a freedesktop sound theme; `"sounds": false` in `~/.config/auxo/shell.json` turns them off
  - a teal wallpaper with the Auxo peak
- **The ISO is `eclipse-auxo-5.5.iso`.**

### Also
- Toast notifications no longer cover the taskbar in the Windows style.
- `auxo-update` also updates Aether when it's installed.

## 5.0.0 "Bloodmoon"

AUXO 5.0, codename **Bloodmoon**. AUXO 4 was a set of rices on top of other people's bars and menus.
AUXO 5 is its own desktop: the **Auxo Shell**, a new design language for every Auxo app, colours that
come from your wallpaper, and pixel type everywhere. Dark, sharp, blood red by default.

### Highlights
- **Auxo GNU/Linux.** The distro's full name, in `/etc/os-release`, `auxo-fetch`, the boot menu,
  the console and the installer.
- **A new installer, in C, on the console.** The ISO no longer starts a desktop: it boots straight
  into **auxo-tui**, a full-screen text installer written in C with ncurses. A big AUXO banner and
  pixel Axo greet you (Install, Wi-Fi, a shell, reboot, power off); then numbered steps in a sidebar
  walk you through language, keyboard (the console switches as you pick), time zone, disk (erase, or
  a partition of your own), desktop and layout, accent (the whole installer recolours as you move
  through them), graphics drivers, kernel and shell, apps, VPN, account and a last-chance review.
  Type to search any list; press **/** in Apps to search every package in the Void repositories.
  Axo explains each step and shares tips while it installs. It runs the same proven install engine.
- **A minimal ISO.** No desktop on the USB stick, so the ISO is much smaller and boots in seconds.
  The desktop you pick (Hyprland with the Auxo Shell, Sway, GNOME…) downloads during the install,
  so the installed system is exactly as full as before. Offline? You get a working console system
  and `sudo auxo-tweak desktop hyprland` later.
- **Graphics drivers in the installer.** It shows the GPUs it found and picks the driver: NVIDIA's
  own for GeForce/RTX cards (Hyprland needs it), Mesa for AMD and Intel. Or force NVIDIA, or open
  source only.
- **VPN setup in the installer.** Mullvad with just your account number (it makes a WireGuard key and
  adds a few servers; the number stays out of every log), or Proton VPN / any WireGuard `.conf` or
  OpenVPN `.ovpn` file from a USB stick. Optionally it connects at every startup.
- **Blender** is an install option, next to Steam, Discord, Flatpak and the rest, plus a list of
  apps (GIMP, Krita, OBS, LibreOffice, Godot…) and any other package by search.
- **A boot splash (Plymouth).** Your accent's pixel scene fades in, the Auxo peak draws itself line
  by line with a glow, then AUXO, GNU/LINUX and the scene's name (B L O O D M O O N, F R O S T…)
  appear over a thin progress line, with twinkling stars. It's remade whenever you change the
  accent. Plymouth runs from runit's first stage, never from the initramfs, and a watchdog closes it
  after 25 seconds whatever happens, so it can't hang a boot like splashes on Void used to.
  `sudo auxo-tweak bootanim text` keeps the console animation instead; `off` turns both off.
- **Birthdays and holidays.** Tell Auxo your birthday (in the installer, in Settings, or
  `auxo-tweak birthday 07-14`) and on the day Axo says happy birthday, confetti falls, the desktop
  wears a party scene, and you get a gift: a wallpaper with your name on it in Pictures/Wallpapers.
  New Year, Valentine's Day, Halloween and Christmas dress the desktop up too (fireworks, hearts,
  pumpkins and bats, snow and lit trees), and Pi Day and April Fools' get a word from Axo. Your own
  wallpaper comes back the next day. `auxo-tweak occasions off` turns it all off.
- **The Auxo menu: Super + Alt + Space.** Everything in one keyboard menu, in every rice: Learn,
  Capture, Toggle, Style, Setup, Install, Remove, Update, System, About. New with it: **screen
  recording** (Super + Alt + R, into ~/Videos), a **colour picker** (Super + Alt + C, the hex code
  goes to the clipboard), a mood picker (Super + Ctrl + Shift + Space), and **web apps**
  (`auxo-webapp add YouTube https://youtube.com`: a site as an app, with its own icon and menu entry).
- **Pick your speakers, headphones and microphone in the rices.** Click the volume icon (or the arrow
  next to the volume slider) for the Sound page: every output and input, and the volume of each app
  that's playing. `auxo-shell output headphones` switches from a key or a script.
- **Auxo Browser**: Firefox with uBlock Origin, no telemetry, strict tracking protection and
  HTTPS-only, wearing your accent. Every Firefox on Auxo is Auxo Browser: the telemetry, studies,
  experiments and crash-report switches are locked off for every profile, the windows say Auxo
  Browser, the new-tab page says AUXO BROWSER, and plain Firefox is gone from the menus (`firefox`
  opens Auxo Browser too). Its tabs, address bar and menus are recoloured from your palette
  every time it starts and whenever the accent changes. Your own `userChrome-user.css` is kept.
- **`axo`: lessons in the terminal.** Type `axo` and pixel Axo (lights in your accent) teaches
  `auxo-fetch`, `auxo-tweak`, moods, updates, apps, the keys, VPNs, snapshots and more, with
  "try it now?" for the harmless ones. `axo tip` gives a random tip.
- **The Mac layout looks like a Mac.** A thin frosted menu bar with the logo menu, the app's name in
  bold and File / Edit / View / Window / Help menus that work; the Control Center switch glyph and the
  date and time on the right. The dock is a frosted shelf with big icons, no tiles, a dot under open
  apps, the app's name over the one under the mouse, smoother magnification, Launchpad first and the
  Trash after a divider.
- **The Auxo Shell.** Auxo's own desktop shell, written in Quickshell (QML), replaces Waybar, wofi
  and mako on Hyprland:
  - **The island**: a black pill at the top of the screen. It shows the time and date, what's
    playing (with a live equaliser) and status icons, and it grows (springy animations) into volume
    and brightness OSDs, notifications, now playing and the control center.
  - **The command center** (press **Super**): search apps, files, settings pages and actions, do
    maths (`= 2^10`), run a command (`> htop`), search the web. With nothing typed it shows recent
    apps, quick actions, the time, media, CPU/RAM and a calendar.
  - **Control center** (Super+C): Wi-Fi (with a network list), Bluetooth, Do not disturb, Night
    light, Power mode, Microphone, volume and brightness sliders, media and notifications.
  - **Power menu** (Super+Shift+E), **wallpaper picker** and **screenshot tool** (Print: area,
    window or screen, with a timer; saved to Pictures/Screenshots, copied, and editable in Swappy).
  - **Three layouts**: *Auxo* (the island, a clean desktop; the default), *Windows* (taskbar, pinned
    apps, Start) and *Mac* (menu bar and dock). Switch in Settings → Desktop or with
    `auxo-tweak style auxo|windows|mac`. The keys are the same in all of them.
  - **The real Auxo logo is the launch button**: on the island, as the Windows Start button and in
    the Mac menu bar.
- **Colours from your wallpaper.** Pick a wallpaper and the shell, the Auxo apps and the lock screen
  take its colours within a second. Prefer a fixed colour? `auxo-tweak look set colors=accent`.
- **A world for every accent.** Each of the 13 accents has its own pixel-art scene, the way blood has
  Bloodmoon: **Void** (a ringed planet), **Abyss** (bubbles from the deep), **Verdant** (pine forest),
  **Dusk**, **Rosefall** (falling petals), **Tide** (the moon on the sea), **Eclipse**, **Toxic**
  (poison clouds), **Ember** (sparks), **Sakura** (a cherry tree), **Harvest** (a wheat field) and
  **Frost** (snow caps). Pick one in Settings → Look or the first-run setup, type *mood* in the
  command center, or `auxo-tweak mood frost` (an accent name works too).
- **The living sky.** On those scenes the stars twinkle and the odd shooting star goes by, and each
  has its own weather: snow falls in Frost, sparks rise in Ember, petals drift in Sakura and Rosefall,
  bubbles in Abyss, spores in Toxic and Verdant. It ticks a few times a second instead of animating
  every frame, so it costs next to nothing. Off: `"sky": false` in `~/.config/auxo/shell.json`.
- **Every app in your colours, not just Auxo's.** GTK 3 and GTK 4 (libadwaita) apps, Qt apps, folder
  icons and terminals all switch to the near-black Bloodmoon look in your accent (or your wallpaper's
  colours, if you chose that): Firefox, Thunar, file pickers, Kitty, Foot… Folders are Papirus in the
  colour nearest your accent. Off: Settings → Look → Every app, or `auxo-tweak look set apps=off`.
- **Auxo Files**, our own file manager: places, path pieces you can click, grid or list, search as
  you type (Enter searches every folder below), copy/cut/paste/rename/trash with the usual keys, drag
  and drop, a real Trash with restore, and copies that run in the background. It opens folders by
  default and on Super+E. Thunar is still installable.
- **Meet Axo**, the Auxo helper bot (glossy black, glowing red eyes, the Auxo peak on its chest). Axo
  explains every installer step, says what's wrong when something needs fixing, shares tips while
  Auxo installs, guides the first-run setup, gives tips in Welcome (click for another), and naps in
  empty folders in Auxo Files. Five moods: waving, happy, sleepy, thinking and oops.
- **A new first boot.** The boot menu is a pixel-art Auxo screen in your accent's scene, with the
  pixel fonts (made for GRUB, no tools needed). After installing, Welcome walks you through four
  steps: hello → layout (Auxo, Windows or Mac) → accent & scene → apps, then applies it all with one
  password.
- **Redesigned apps.** Settings, Welcome, the App Store and the installer share the new
  *Bloodmoon* look: near-black, sharp edges, pixel fonts and the pixel Auxo logo (the same one
  `auxo-fetch` draws), recolouring live with your wallpaper.
- **Pixel type everywhere.** Pixelify Sans for the interface, Departure Mono for code and the
  terminal, Pixelarticons for icons. All open-licensed and shipped with Auxo.
- **More accents.** **Blood** (the new default), Toxic, Ember, Sakura, Gold and Ice, on top of the
  AUXO 4 colours.
- **The live session is the island.** Boot the ISO and you're on the Auxo Shell, no login screen.
  Without 3D graphics (some VMs) `auxo-session` starts Sway with software rendering and runs the
  Auxo Shell there too, instead of a black screen.
- **Lock screen** (hyprlock) restyled: a huge pixel clock with an accent glow, square password box.
- **Pin apps** to the Windows taskbar and Mac dock: right-click an app, Settings → Taskbar &
  widgets, or `auxo-pins add|remove|move`.
- **Desktop widgets** are still there (clock, weather, now playing, system, calendar) in the new
  look, but off by default: the island already shows the time.
- **VPN in a few clicks: Mullvad and Proton VPN** through NetworkManager's WireGuard: Settings → VPN,
  or `auxo-tweak vpn mullvad [ACCOUNT] | proton | import FILE | on | off | check`.
- **Boot animation**: auxo-fetch's logo builds itself on the console with the codename and a
  progress sweep. It can never hang the boot. `auxo-tweak bootanim off|preview`.
- **GRUB themes**: Auxo (Bloodmoon pixel art in your accent's scene), Accent (the AUXO 4 look),
  Windows, Mac, Neon, Zen, Candy and Minimal (`auxo-tweak grub-theme NAME`). The installer matches the
  boot menu to the layout you pick.

### New
- **Every Auxo app has its own icon**: Settings, App Store, System Monitor, Tweak, Update, Welcome,
  the installer, Ask Auxo, VPN, Taskbar & Widgets and more. One family of rounded tiles, each in
  its own colours.
- **A new `auxo-fetch`**: the Auxo peak in your accent gradient, with sections for system, hardware
  and auxo. It shows your Hyprland layout, GPU and its driver, displays and refresh rates, CPU
  temperature, swap, battery and VPN. Slow lookups run side by side, so it's still instant. It also
  has `--small`, `--json` and `--no-logo`, fits narrow terminals, and outputs plain text when piped.
- New launchers: **VPN** and **Taskbar & Widgets** (they open the matching Settings page).
- Auxo Settings has two new pages, **Taskbar & widgets** and **VPN**, plus a boot menu theme picker
  and a boot animation switch under System.

### Improved
- **Faster defaults**: the right I/O scheduler for every disk (NVMe: none, SSD: mq-deadline, hard
  drive: BFQ), and fewer freezes when copying to USB sticks (smaller dirty-page batches). File
  metadata stays cached longer, the memory-map limit is higher for games, there are more inotify
  watches for editors, and fq_codel and TCP Fast Open are on. Override any of them from `/etc`.
- **Hyprland and Sway install offline.** Both are on the ISO, so the installer no longer needs the
  internet for them. Hyprland with the Auxo Shell (island layout) is the installer's default.
- **The installer lists Hyprland first**, with the three layouts previewed. The text installer shows them too.
- **The ISO is smaller.** KDE Plasma, SDDM, Konsole, Dolphin, Kate and the KDE frameworks they pulled
  in are gone.
- `auxo-tweak style` takes `island`/`bloodmoon` as names for the Auxo layout.

### Fixed
- **The old colourful bar at the top of Hyprland.** Changing the style, the mood or the look restarted
  Waybar even on desktops where the Auxo Shell replaced it, so the AUXO 4 bar showed up on top. Now
  only a Waybar that was already running is restarted.
- Foot terminal colours and fonts were ignored on foot 1.28 (it renamed `[colors]` to `[colors-dark]`).
- **The welcome app never opened on Hyprland, Sway or i3.** They don't run XDG autostart, so the
  first-login welcome was skipped. `auxo-autostart` now starts Auxo's own autostart entries on them.
- VPN configs are written to a private, randomly named folder, never a predictable path in `/tmp`
  (found by the new security scan).
- `auxo-update` quotes its package list, and the ISO's firmware cleanup can't expand to `/`
  (found by shellcheck).

### Removed
- **The live desktop on the ISO** (and the graphical installer there): the ISO boots to the text
  installer. `auxo-installer --gui` still works from a desktop.
- **KDE Plasma.** It's no longer on the ISO or offered by the installer and Settings. Existing
  Plasma installs keep working, but Auxo no longer themes them.
- The `polkit-kde-agent` dependency of the Hyprland rice (polkit-gnome does the job).
- The Neon, Zen and Candy styles and the classic AUXO 4 bar on Hyprland: the Auxo Shell, its three
  layouts and the moods replace them. Waybar, wofi and mako stay for Sway.

### Security & transparency
Some of you asked how you'd know if something bad got into AUXO. Now you can check:
- **[SECURITY.md](SECURITY.md)** explains how AUXO is built and what it connects to (no telemetry), and
  how to report a problem privately.
- **Every push is checked** by a new *Lint & security checks* workflow: shellcheck on every shell
  script, ruff on every Python file, bandit (a Python security scanner, failing on high-severity
  findings), and a guard against committed secrets or compiled binaries.
- **Signed build provenance**: each ISO and package carries a GitHub attestation proving which commit
  and workflow built it. Check yours with `gh attestation verify *-auxo-*.iso -R rxvy-dev/AUXO`.
- Every Hyprland layout is checked by Hyprland itself (`Hyprland --verify-config`) on each change.
- Over 600 automated tests. New in 5.0: `tests/test-features.py` (the shell, moods, the living sky,
  pins, widgets, VPN, boot animation, GRUB themes, live session, auxo-fetch, one logo everywhere).

### Install
The ISO is now named after its codename and version: **bloodmoon-auxo-5.0.iso**.

1. Download the ISO from the [releases page](https://github.com/rxvy-dev/AUXO/releases/latest).
2. Check it: `sha256sum -c *-auxo-*.iso.sha256` (and, if you have the GitHub CLI,
   `gh attestation verify *-auxo-*.iso -R rxvy-dev/AUXO`).
3. Write it to a USB stick (4 GB or more) with [Ventoy](https://www.ventoy.net),
   [balenaEtcher](https://etcher.balena.io), Rufus (DD mode) or
   `sudo dd if=bloodmoon-auxo-5.0.iso of=/dev/sdX bs=4M status=progress oflag=sync`.
4. Boot from the stick (Secure Boot off). The Auxo installer starts by itself on the console.
   No cable? Pick **Connect to Wi-Fi** first: the desktop downloads during the install.
5. Choose **Install Auxo GNU/Linux** and follow the numbered steps (arrow keys, Enter, Esc to go
   back; type to search). Nothing is changed until you confirm at the end.
6. Reboot, take out the stick, and log in to your new desktop. Open a terminal and type `axo`.

NVIDIA cards (RTX 20 series and newer included) get NVIDIA's driver during the install, so Hyprland
works on the first boot. Virtual machines: turn on 3D acceleration (VirtualBox: VMSVGA + *Enable 3D
Acceleration*; virt-manager: Virtio + *OpenGL*) for Hyprland. Without it, you get the Sway fallback.

**From 4.x:** `auxo-update` brings the new Auxo tools, apps and the Auxo Shell to your system. The new
installer and the minimal ISO only matter for new installs.

### Known issues
- Hyprland needs working 3D. In VMs without it, you get Sway (the reason is in
  `~/.cache/auxo-session.log`).
- Mullvad's account-number setup uses Mullvad's public WireGuard API. If Mullvad changes it, use the
  file from their website (*Use a file from the website* in Settings → VPN).
- The weather widget needs the internet, and guesses your city from your connection until you set one.

## 4.0.0 (in development)
**Auxo moves from Arch Linux to Void Linux.** The Arch-based 3.x line is kept on the
`arch` branch.

- Base: Void Linux with runit and xbps (no systemd). Services are runit services;
  `auxo-tweak` enables them by linking into the default runlevel.
- New installer: `auxo-installer`, a retro full-screen text installer replacing
  Calamares. Erase a disk (UEFI or BIOS) or use existing partitions for dual boot;
  btrfs with subvolumes, ext4 or xfs; offline install of Plasma; a review screen and
  nothing touched until you press Install.
- Kernels: Void's `linux`, `linux-lts` and `linux-mainline`. A kernel hook keeps your
  choice as the default GRUB entry after updates.
- New `auxo-tweak` commands: `nvidia` (picks nvidia / nvidia580 / nvidia470, back to
  nouveau, `prime-run`), `scheduler` (sched-ext via scx-loader), `power`, `firewall`
  (ufw), `dns` (NetworkManager), `cleanup` (cache, orphans, old kernels), `flatpak`, `repo`.
- Hyprland comes from the hyprland-void community repo (Void doesn't package it); the
  rice is back on `hyprland.conf` for that version.
- **Sound menu** (click the volume icon on the bar): pick speakers or headphones, volume and mute,
  your microphone, and a volume slider for every app that's playing. Replaces pavucontrol on the
  Hyprland, Sway and i3 rices; Liquid Glass on the Mac style, Windows-style above the taskbar.
- **Fixed: the cursor was almost invisible on Hyprland.** No cursor theme was set, so Hyprland used a faint fallback; Hyprland, Sway, i3, GTK and X11 apps now all use Adwaita (repaired on update).
- **Auxo App Store** (App Store in your menu, or `auxo-store`): hand-picked apps by category
  (Popular, Games, Create, Work, Chat & media, Tools), search across Void and Flathub, one-click
  install/remove, your installed apps, and Update everything. Adds Flathub for you in one click.
- **Gaming mode** (Super+G, or the button in the Control Center / Quick settings): blur, shadows,
  animations and gaps off, notifications held, performance power profile; off puts it all back.
- **System Monitor** (Ctrl+Shift+Esc): CPU per core, memory, GPU, network, temperatures, disks,
  and every app with End task / Force quit.
- **Window overview** (Super+Tab): every window by workspace, live thumbnails, type to filter,
  click to jump, × to close. Alt+Tab is still "next window".
- **Live wallpapers** (Auxo Settings → Look → Live wallpaper): a video or GIF as the wallpaper, or
  Day & night (new Lagoon night wallpaper) that fades between two pictures at set times.
- **Graphics card in Auxo Settings → System**: names your GPU, says which driver it needs, and sets
  up NVIDIA's driver in one click (Wayland, Steam's 32-bit libraries, every kernel), or adds
  prime-run on laptops with two GPUs.
- **Fixed: OpenGL and video decoding on AMD/Intel under Hyprland.** NVIDIA-only variables were set
  for everyone; they now only apply when the NVIDIA driver is set up (repaired on update).
- **The same keys on every rice**: Hyprland in all three styles, Sway and i3 share one key map.
- **Fixed: Hyprland didn't install.** Void doesn't package Hyprland, and the community repo Auxo
  used (hyprland-void) stopped being rebuilt in May 2025; Void has since moved on (libjxl 0.12,
  libdisplay-info 0.3 and its own newer hyprutils), so those packages no longer installed. Auxo now
  builds Hyprland 0.49 itself against current Void (`packages/hyprland`, rebuilt monthly by CI),
  ships it on the ISO, and `auxo-tweak` / `auxo-update` download it on older installs.
- **Fixed: Sway ignored your monitor settings.** A comment at the end of the `include` line (Sway and
  i3 only allow comments on their own line) made Sway skip the monitors file and show a config
  error at every login; Sway's touchpad block was rejected the same way. Updating repairs existing
  configs.
- **Fixed: changes from Auxo Settings didn't apply live** (monitors, Hyprland reloads, looks): the
  reload ran through `runuser`, which only works as root, so it silently did nothing when Settings
  ran it as you.
- **Mac and Windows styles in the installer's desktop list**, as their own choices, with previews.
  `auxo-tweak style mac|windows|auxo`, and `auxo-tweak rice mac` / `rice hyprland -mac` work too.
- **auxo-update updates Auxo's own tools**: every build now publishes them, so installed systems
  get fixes like these without reinstalling.
- **Graphical installer**: Install Auxo Linux in the live session now opens a graphical installer:
  your disks drawn as bars (what's on them now, and what Auxo will make of them), dual boot with
  existing partitions, desktop cards with Hyprland style previews (Auxo, Mac, Windows), accent
  colours that re-theme the installer as you pick, a password-strength meter, a summary page and a
  progress page with every step and the full log. It runs the same tested install engine as the
  text installer (as root, in the background), so both install exactly the same system.
  `sudo auxo-installer` still opens the text installer, which also asks for the Hyprland style now.
- **Mac-style Hyprland, in Liquid Glass**: a glass menu bar on top (▲ menu, app name, status
  icons), a glass dock, Spotlight-style search on Super+Space, an Applications panel with search
  and categories (Super+A or the dock's grid icon) and a Control Center (Wi-Fi, Bluetooth, Focus,
  dark mode, brightness, volume, now playing) behind the menu bar's toggle icon. Panels are
  frosted, see-through glass with a bright rim over Hyprland's vibrant blur. Light mode and a new
  Lagoon wallpaper. Pick it in Auxo Settings → Desktop → Style, or `sudo auxo-tweak rice hyprland-mac`.
- **Clipboard history, emoji picker, night light** on Hyprland and Sway: Super+Shift+V shows what
  you copied earlier (Super+V on the Windows style, like Windows), Super+. picks an emoji, and the
  Control Center / Quick settings have a Night light toggle (warmer colours), plus Clipboard and
  Emoji buttons. `auxo-clipboard clear` forgets the history.
- **Windows-style Hyprland**: a centred taskbar with Start, search, pinned and open apps, tray and
  a two-line clock; a Start menu (Pinned — right-click to pin/unpin —, All apps, Recommended recent
  files, your name and power); Quick settings from the taskbar's status icons; the Super key opens
  Start, Alt+F4, Alt+Tab, Super+Shift+S screenshots. New Bloom wallpaper.
  `sudo auxo-tweak rice hyprland-win`.
- Fixed: Waybar and polybar icons were blank on every rice (the icon characters had been lost
  from the config files). They're written as escapes now, and a test checks it.
- **Displays**: a new Auxo Settings page and `auxo-tweak monitors` for resolution, refresh rate,
  scale, rotation, VRR, layout (drag the screens) and which workspaces open on each screen,
  written into the Hyprland, Sway and i3 rices. Hyprland now uses each monitor's highest
  refresh rate by default (144 Hz monitors were stuck at 60).
- `auxo-keys` (Super+/ on Hyprland, Sway, i3): every keyboard shortcut in plain words, searchable.
- Fixed: the app launcher (wofi) on Hyprland and Sway had no Auxo colours: wofi resolves
  `@import` from the folder it's started in, so the colour file was never found. The import
  now uses the full path. Two Waybar icons came from Nerd Fonts (not installed) and showed as
  broken characters; they're Font Awesome icons now.
- Fixed: Hyprland's idle screen-off and workspace scrolling used a newer Hyprland syntax than the
  0.49 that Void users get, so they did nothing.
- Fixed: no sound. Void ships PipeWire switched off, and Auxo never turned it on. Every
  desktop (and the live ISO) now starts PipeWire at login with WirePlumber, the PulseAudio layer
  and ALSA routed through it (alsa-pipewire), as Void's handbook describes. i3 and Cinnamon now
  start with a D-Bus session, which PipeWire needs. `sudo auxo-tweak doctor --fix` repairs
  existing installs.
- **Steam and Discord come with Auxo**: the installer sets them up by default (online
  installs; untick them under Extras). Discord comes from Flathub: Void's own package is
  restricted (not redistributable), so xbps reported "discord not found in repository pool". Later: `sudo auxo-tweak gaming on`, `sudo auxo-tweak apps discord`.
- **Fixed: "wrong password" at the login screen.** The login screen (greetd) and Void's text
  login (agetty) both listened on tty1, so each got part of every keystroke and passwords came
  out wrong. The login screen now has its own console (tty7). Already installed? Press Ctrl+Alt+F2,
  log in there, run `sudo sed -i 's/^vt = 1$/vt = 7/' /etc/greetd/config.toml` and reboot
  (updating auxo-tools or `sudo auxo-tweak doctor --fix` does the same).
- `auxo-tweak doctor` (and **Health** in Auxo Settings): checks the login screen, services,
  networking, accounts, sudo, disk space and pending config updates; `--fix` repairs them.
- **Auxo AI**: a free assistant that runs on your PC (Ollama + a small model, your pick of
  three sizes). `sudo auxo-tweak ai on`, then `auxo-ai` or **Ask Auxo** in Auxo Settings. It
  knows Auxo's commands and your settings, and can run the fixes it suggests after you confirm.
- Look **presets** (Auxo, Glass, Minimal, Cozy, Retro, Lite): `auxo-tweak look preset lite`.
- **Share your rice**: `auxo-tweak look export` writes a `.auxorice` file; `look import` applies one.
- Auxo Settings: search box, Services (Bluetooth, printing, SSH, power profiles), snapshots
  (take one, list, roll back), maintenance (clean up, mirrors, Flathub, drivers).
- `auxo-tweak snapshots now` and `auxo-rollback --yes N`.
- **Auxo Settings** (`auxo-settings`, Super+I on the tiling desktops): a graphical app for
  everything below. Look (accent, light or dark, wallpaper, fonts, animations), Windows &
  bar (gaps, rounded corners, borders, blur, transparency, bar top or bottom, with a live
  preview), Desktop (switch between all desktops, re-apply the rice) and System (kernel,
  shell, power, DNS, NVIDIA, snapshots, firewall, zram, gaming mode, app bundles, update).
  It runs `auxo-tweak` underneath and asks for your password only for system changes.
- **One look for every desktop**: `auxo-tweak look set gaps=4 rounding=0 bar=bottom …`
  saves your choices in `~/.config/auxo/look.conf` and writes them into Hyprland, Sway, i3,
  Waybar, Polybar, picom, kitty, foot, Alacritty, GTK, Plasma, GNOME, Xfce, Cinnamon and
  Chrono. Your own config edits stay; the look file is loaded last.
- **Light mode**: `auxo-tweak mode light` (Auxo Light colour scheme for Plasma, light GTK
  and GNOME, lighter bars and terminals, accents darkened to stay readable).
- `auxo-tweak wallpaper FILE` (or `accent` for the Auxo wallpaper in your colour).
- **Every desktop is riced**: new Auxo rices for GNOME (no extensions needed — Papirus
  icons, Inter, dark style, your accent, Super+Enter terminal), Xfce and Cinnamon, set
  through their own settings so updates can't break them.
- **Chrono**, rxvy's own Wayland desktop (github.com/rxvy-dev/chrono), is now an Auxo
  desktop: `auxo-tweak desktop chrono`, or pick it in the installer. Built from a tested
  commit, with an Auxo theme generated in your accent.
- `auxo-tweak apps`: one-command bundles of popular apps (browsers, media, creative, office,
  dev, containers, chat, terminal, fun, tools).
- Fixed: the Waybar update counter used Arch's `checkupdates` (now `xbps-install -Mun`);
  the ISO lacked PyQt6's GUI modules (`python3-pyqt6-gui`, `-widgets`) that the welcome app
  needs; Fira Code replaces JetBrains Mono, which Void doesn't package.
- Cybervis comes preinstalled: matrix rain, audio spectrum, plasma, fire, warp and more in
  your terminal (`cybervis`, or Cybervis in the app menu). Compiled during the ISO build.
- Japanese, Chinese and Korean text now displays properly (noto-fonts-cjk-sans on the ISO).
- Auxo supports cancer research: the installer, the welcome app and (now and then) the
  terminal greeting point to the Terry Fox Foundation. `auxo-motd --give` has the link.
- New `auxo-motd`: a greeting in each new terminal with uptime, disk use, a reminder
  when the last `auxo-update` was a while ago, and a tip. `auxo-motd --off` hides it.
- There's a mountain hidden somewhere in Auxo. Climbers say the MOTD knows the way.
- No boot splash: the Plymouth theme and `auxo-tweak splash` are gone, and Plymouth is
  kept out of the initramfs (on runit nothing closes it, so boot sat on the splash forever).
- D-Bus starts elogind through its runit service instead of spawning a bare copy at boot.
- `auxo-update` for xbps: updates xbps first, snapshots before updating.
- ISO built with Void's void-mklive in a container: `./build.sh` works on any Linux
  with Docker or Podman.
- Removed: archiso profile, Calamares and its PKGBUILD, the AUR helper command
  (no AUR on Void; use Flatpak or xbps-src).

## 3.0.4
- Fixed: GNOME showed "Oh no! Something has gone wrong" / failed to start after
  install. GNOME is Wayland-only now and has to be started by its own login screen
  (GDM); the text login started it in a plain terminal session it can't use.
  GNOME installs now use GDM, remember your session, and skip GNOME's first-login
  wizard (the installer already asked those questions).
- New: **Auxo global theme for KDE Plasma.** A dark "Auxo Dark" colour scheme with
  your accent built in, Breeze Dark icons, the Auxo wallpaper and a floating,
  centred dock-style panel with the Auxo logo as the app menu. It's on by default for
  new Plasma installs (and the live session), follows `auxo-tweak accent`, and shows
  up in System Settings → Global Theme as "Auxo". `auxo-tweak rice kde` puts the
  Auxo theme and panel back (your old panel config is kept as `*.auxo-bak`).
- GNOME is now stock GNOME. The GNOME extensions and defaults from the 3.0.4 betas
  (Dash to Dock, Blur my Shell) stopped the normal GNOME session from starting, so
  they're gone, and installing GNOME removes them from systems that had them.
- `auxo-tweak accent` now changes the wallpaper straight away on every desktop:
  KDE Plasma, GNOME, Cinnamon, Xfce, Hyprland (hyprpaper is restarted), Sway and
  i3. Before, it only changed after logging out, or not at all under sudo.
- Fixed: installs could fail at the GRUB step when a kernel other than linux-zen
  or a shell other than zsh was picked. The installer now:
  - only makes your kernel the default boot entry if its image is really in `/boot`
    (and copies it there if the pacman hook missed it)
  - falls back to the stable kernel if your kernel fails to install, and to zsh if
    your shell fails, and tells you on the last page
  - test-runs `grub-mkconfig` before the bootloader step, and undoes the kernel
    default if that is what breaks it
  - writes GRUB output to `/var/log/auxo-install.log`
- `auxo-tweak kernel`: installs headers separately, so a headers problem no longer
  stops the kernel switch; never points GRUB at a missing kernel.
- `auxo-tweak shell`: completions/plugins are optional, so bash works offline.
- Live ISO: the normal boot entries no longer copy the whole system into RAM first
  (that looked like a black screen for minutes on some laptops). The separate
  *copy to RAM* entry still does, and now shows its progress.
- Live ISO: "Loading Auxo Linux..." shows while the kernel loads; removed a stray
  `%KERNEL_PARAMS%` from the boot entries.
- Installer: the slideshow no longer has a light frame around it.

## 3.0.3
- Fixed: black screen after install when a desktop other than KDE Plasma was chosen
  (on VMs and real hardware). Removing the live Plasma packages also removed the
  Breeze login theme, and SDDM then tried a Qt5 greeter Arch doesn't ship
  (`sddm-helper exited with 127`).
- Installed systems now use a text login screen (greetd + tuigreet) in your accent
  colour. It starts the desktop you picked; F3 in the login screen switches
  session. Works the same on every desktop, GPU and VM. The live ISO still uses SDDM.
- SDDM is never pointed at a theme that isn't installed.

## 3.0.2
- New: animated boot splash (Plymouth). The Auxo mark in your accent colour with a
  climber running up the trail, plus a boot progress bar. On by default for new
  installs; `auxo-tweak splash on|off|status`. Follows `auxo-tweak accent`.
- New: `auxo-tweak gaming on|off|status`. Steam, GameMode, MangoHud, gamescope,
  32-bit Vulkan drivers for your GPU, `vm.max_map_count` and split-lock tweaks,
  ntsync for Wine/Proton. `--no-steam`, and `off --purge` to remove the tools.
- Includes the 3.0.1 fixes (VM first-boot fix, disk flush, guest-tool pruning).

## 3.0.1
- Installer: installed systems now boot in VirtualBox and other VMs. `/boot` is
  no longer btrfs-compressed, so GRUB can always read the kernel and initramfs
  (fixes `premature end of file /@/boot/vmlinuz-linux` / `you need to load the
  kernel first` on first boot).
- Installer: everything is flushed to disk before the install finishes.
- `auxo-tweak drivers --prune`: keeps only the guest tools for the hypervisor
  you're running on (VirtualBox, QEMU/KVM or VMware) and removes them on real
  hardware.

## 3.0
- First public release.
