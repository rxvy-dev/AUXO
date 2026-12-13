"""App bundles: one click installs a set of well-liked apps from Void's repositories."""
APP_BUNDLES = {
    "browsers": ("Firefox and Chromium", ["firefox", "chromium"]),
    "media": ("Video and music players: mpv, VLC, Celluloid", ["mpv", "vlc", "celluloid"]),
    "creative": ("GIMP, Krita, Inkscape, Kdenlive, OBS Studio, Audacity, Blender, darktable",
                 ["gimp", "krita", "inkscape", "kdenlive", "obs", "audacity", "blender", "darktable"]),
    "office": ("LibreOffice, Thunderbird, Okular, KeePassXC", ["libreoffice", "thunderbird", "okular", "keepassxc"]),
    "dev": ("Compilers and tools: base-devel, git, CMake, Ninja, GDB, Clang, Python pip, Node.js, Rust, Go, Aether, VS Code (OSS), Neovim, lazygit",
            ["base-devel", "git", "cmake", "ninja", "gdb", "clang", "python3-pip", "nodejs", "rust", "cargo", "go",
             "aether", "vscode", "neovim", "lazygit"]),
    "containers": ("Podman, Docker and Docker Compose", ["podman", "docker", "docker-compose"]),
    # 5.10.2: Discord means Vesktop: Discord with Vencord (themes, plugins, screen sharing that works on Wayland)
    "discord": ("Discord with Vencord (Vesktop, from Flathub)", ["vesktop"]),
    "vencord": ("Discord with Vencord (Vesktop, from Flathub)", ["vesktop"]),
    "discord-official": ("Discord's own app (from Flathub)", ["discord"]),
    "chat": ("Discord with Vencord, Telegram, Element, HexChat (Discord comes from Flathub)",
             ["vesktop", "telegram-desktop", "element-desktop", "hexchat"]),
    "terminal": ("btop, htop, fastfetch, ncdu, tldr, bat, eza, fzf, ripgrep, zoxide",
                 ["btop", "htop", "fastfetch", "ncdu", "tldr", "bat", "eza", "fzf", "ripgrep", "zoxide"]),
    "fun": ("Terminal toys: cmatrix, asciiquarium, sl, cowsay, fortune, figlet, cava",
            ["cmatrix", "asciiquarium", "sl", "cowsay", "fortune-mod", "figlet", "cava"]),
    "tools": ("qBittorrent, Syncthing, GParted, virt-manager + QEMU", ["qbittorrent", "syncthing", "gparted", "virt-manager", "qemu"]),
}
NONFREE_APPS = set()     # apps that need Void's nonfree repo
# Apps Void doesn't ship as a ready package: Void's discord is restricted=yes (it may not be
# redistributed, so it's never in the binary repos and xbps says "not found in repository pool").
# These come from Flathub instead.
FLATPAK_APPS = {"discord": "com.discordapp.Discord", "vesktop": "dev.vencord.Vesktop"}
