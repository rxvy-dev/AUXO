#!/usr/bin/env python3
"""Auxo Games: the library (Steam, Lutris, Heroic, apps), Valve's file format, per-game settings,
Steam launch options, GE-Proton (offline parts), controllers, and the app offscreen.

  python3 tests/test-gamehub.py [--shots DIR]
"""
import importlib.machinery
import importlib.util
import io
import json
import os
import sqlite3
import shutil
import struct
import sys
import tempfile
import urllib.error
import zipfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(HERE, "packages/auxo-tools/files")
sys.path.insert(0, os.path.join(PKG, "lib"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["AUXO_LIB"] = os.path.join(PKG, "lib")
home = tempfile.mkdtemp()
os.environ["HOME"] = home
import auxo_gamehub as H  # noqa: E402

shots = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None
passed = failed = 0


def check(name, ok):
    global passed, failed
    print(("  \033[32m✓\033[0m " if ok else "  \033[31m✗\033[0m ") + name)
    passed, failed = passed + bool(ok), failed + (not ok)


# a Steam with two libraries, a tool, covers in both layouts
steam = os.path.join(home, ".local/share/Steam")
lib2 = os.path.join(home, "Games/SteamLibrary")
for d in (f"{steam}/steamapps", f"{lib2}/steamapps", f"{steam}/appcache/librarycache/570",
          f"{steam}/userdata/1234/config"):
    os.makedirs(d, exist_ok=True)
open(f"{steam}/steamapps/libraryfolders.vdf", "w").write(
    '"libraryfolders"\n{\n\t"0"\n\t{\n\t\t"path"\t\t"%s"\n\t}\n\t"1"\n\t{\n\t\t"path"\t\t"%s"\n\t}\n}\n' % (steam, lib2))
for lib, appid, name, size in ((steam, "570", "Dota 2", 40_000_000_000), (lib2, "1091500", "Cyberpunk 2077", 70_000_000_000),
                               (steam, "1493710", "Proton Experimental", 1)):
    open(f"{lib}/steamapps/appmanifest_{appid}.acf", "w").write(
        f'"AppState"\n{{\n\t"appid"\t\t"{appid}"\n\t"name"\t\t"{name}"\n\t"SizeOnDisk"\t\t"{size}"\n}}\n')
# Steam's own cover files (any bytes will do: the library only needs to find them)
for c in ("570/library_600x900.jpg", "1091500_library_600x900.jpg"):
    open(f"{steam}/appcache/librarycache/{c}", "wb").write(b"\xff\xd8\xff\xd9")
open(f"{steam}/userdata/1234/config/localconfig.vdf", "w").write(
    '"UserLocalConfigStore"\n{\n\t"Software"\n\t{\n\t\t"Valve"\n\t\t{\n\t\t\t"Steam"\n\t\t\t{\n\t\t\t\t"apps"\n'
    '\t\t\t\t{\n\t\t\t\t\t"570"\n\t\t\t\t\t{\n\t\t\t\t\t\t"LaunchOptions"\t\t"-novid"\n\t\t\t\t\t}\n\t\t\t\t}\n'
    '\t\t\t}\n\t\t}\n\t}\n}\n')
# Lutris and Heroic
os.makedirs(f"{home}/.local/share/lutris", exist_ok=True)
con = sqlite3.connect(f"{home}/.local/share/lutris/pga.db")
con.execute("create table games (id integer, name text, slug text, installed integer)")
con.executemany("insert into games values (?, ?, ?, ?)", [(3, "Celeste", "celeste", 1), (4, "Not Installed", "x", 0)])
con.commit()
con.close()
os.makedirs(f"{home}/.config/heroic/legendaryConfig/legendary", exist_ok=True)
json.dump({"Fortnite": {"app_name": "Fortnite", "title": "Fortnite", "install_size": 30_000_000_000}},
          open(f"{home}/.config/heroic/legendaryConfig/legendary/installed.json", "w"))
os.makedirs(f"{home}/.local/share/applications", exist_ok=True)
open(f"{home}/.local/share/applications/supertux2.desktop", "w").write(
    "[Desktop Entry]\nName=SuperTux\nExec=supertux2 %U\nIcon=supertux\nCategories=Game;ArcadeGame;\n")
open(f"{home}/.local/share/applications/steam.desktop", "w").write(
    "[Desktop Entry]\nName=Steam\nExec=steam %U\nCategories=Game;\n")


# emulated games: ~/Games/ROMs
R = os.path.join(home, "Games/ROMs")
for d in ("snes", "gba", "psx/ff7", "gamecube", "ps3/Demons Souls/PS3_GAME/USRDIR", "random", "bios"):
    os.makedirs(os.path.join(R, d), exist_ok=True)
for f in ("snes/Super Mario World (USA).sfc", "gba/Metroid Fusion (USA).gba", "gamecube/Super Mario Sunshine (USA).rvz",
          "ps3/Demons Souls/PS3_GAME/USRDIR/EBOOT.BIN", "random/notes.txt", "bios/scph5501.bin", "Tetris (World).gb",
          "psx/ff7/Final Fantasy VII (USA) (Disc 1).bin", "psx/ff7/Final Fantasy VII (USA) (Disc 2).bin"):
    open(os.path.join(R, f), "wb").write(b"\0" * 64)
for n in (1, 2):
    open(f"{R}/psx/ff7/Final Fantasy VII (USA) (Disc {n}).cue", "w").write(
        f'FILE "Final Fantasy VII (USA) (Disc {n}).bin" BINARY\n  TRACK 01 MODE2/2352\n')
open(f"{R}/psx/ff7/Final Fantasy VII (USA).m3u", "w").write(
    "Final Fantasy VII (USA) (Disc 1).cue\nFinal Fantasy VII (USA) (Disc 2).cue\n")

print("▲ Valve's KeyValues")
d = H.vdf_load('"a"\n{\n\t"b"\t\t"say \\"hi\\""\n\t// a comment\n\t"c"\n\t{\n\t\t"d"\t"1"\n\t}\n}\n')
check("nested keys, escaped quotes, comments", d == {"a": {"b": 'say "hi"', "c": {"d": "1"}}})
check("dump and load again: the same", H.vdf_load(H.vdf_dump(d)) == d)

print("▲ the library")
games = H.library(home)
names = [g["name"] for g in games]
check("Steam (both libraries), not Proton", "Dota 2" in names and "Cyberpunk 2077" in names
      and "Proton Experimental" not in names)
check("Lutris (installed only), Heroic, apps (not Steam itself)", "Celeste" in names and "Not Installed" not in names
      and "Fortnite" in names and "SuperTux" in names and "Steam" not in names)
dota = next(g for g in games if g["name"] == "Dota 2")
check("Steam covers, sizes and how to start them", dota["cover"].endswith("library_600x900.jpg")
      and dota["launch"] == ["steam", "steam://rungameid/570"] and dota["size"] == 40_000_000_000)
check("A to Z", names == sorted(names, key=str.lower))

print("▲ per-game settings")
check("GameMode on by default", H.profile_get(home, "steam:570")["gamemode"] is True)
H.profile_set(home, "steam:570", {**H.DEFAULT_PROFILE, "overlay": True, "fps": 144, "gamescope": True,
                                   "width": 1920, "height": 1080, "fsr": True})
p = H.profile_get(home, "steam:570")
argv, env = H.run_argv(p, ["%command%"], have=lambda x: True)
check("profile → gamemoderun gamescope -w 1920 -h 1080 -F fsr -r 144 -- game",
      argv[:2] == ["gamemoderun", "gamescope"] and "-F" in argv and argv[argv.index("-w") + 1] == "1920"
      and argv[-2:] == ["--", "%command%"])
check("…inside gamescope, gamescope's own overlay (--mangoapp), and the FPS cap",
      "--mangoapp" in argv and "MANGOHUD" not in env and env.get("DXVK_FRAME_RATE") == "144")
argv3, env3 = H.run_argv({**p, "gamescope": False}, ["%command%"], have=lambda x: True)
check("without gamescope: started with mangohud, so OpenGL games get it too",
      argv3 == ["gamemoderun", "mangohud", "%command%"] and env3.get("MANGOHUD") == "1")
argv2, _e = H.run_argv(p, ["game"], have=lambda x: False)
check("missing tools are just left out", argv2 == ["game"])
changed = H.steam_launch_option(home, "570", on=True)
lo = H.vdf_load(open(f"{steam}/userdata/1234/config/localconfig.vdf").read())
opt = lo["UserLocalConfigStore"]["Software"]["Valve"]["Steam"]["apps"]["570"]["LaunchOptions"]
check("Steam launch options get auxo-game-run (keeping yours)", changed and opt == "-novid auxo-game-run %command%")
check("…and it's backed up first", os.path.exists(f"{steam}/userdata/1234/config/localconfig.vdf.auxo-bak"))
H.steam_launch_option(home, "1091500", on=True)
lo = H.vdf_load(open(f"{steam}/userdata/1234/config/localconfig.vdf").read())
check("a game with no options yet gets just the wrapper",
      lo["UserLocalConfigStore"]["Software"]["Valve"]["Steam"]["apps"]["1091500"]["LaunchOptions"] == "auxo-game-run %command%")

print("▲ low-end PCs and laptops, and games that need help")
GBy = 1024 ** 3


def fake_pc(ram_gb, gpus, battery=False, plugged=True):
    """A /proc and /sys with this much RAM, these GPUs [(vendor id, driver, vram)], maybe a battery."""
    r = tempfile.mkdtemp()
    os.makedirs(f"{r}/proc")
    open(f"{r}/proc/meminfo", "w").write(f"MemTotal:       {ram_gb * 1024 * 1024} kB\nMemFree: 1 kB\n")
    for i, (vendor, driver, vram) in enumerate(gpus):
        d = f"{r}/sys/class/drm/card{i}/device"
        os.makedirs(d)
        os.makedirs(f"{r}/sys/class/drm/card{i}-eDP-1")
        open(f"{d}/vendor", "w").write(vendor + "\n")
        open(f"{d}/uevent", "w").write(f"DRIVER={driver}\nPCI_ID=1234:5678\n")
        if vram:
            open(f"{d}/mem_info_vram_total", "w").write(str(vram * GBy))
    if battery:
        for name, kind, extra in (("BAT0", "Battery", {}), ("AC", "Mains", {"online": "1" if plugged else "0"})):
            os.makedirs(f"{r}/sys/class/power_supply/{name}")
            open(f"{r}/sys/class/power_supply/{name}/type", "w").write(kind)
            for k, v in extra.items():
                open(f"{r}/sys/class/power_supply/{name}/{k}", "w").write(v)
    return r


laptop = H.hardware(fake_pc(8, [("0x8086", "i915", 0), ("0x10de", "nvidia", 4)], battery=True, plugged=False))
check("a laptop: 8 GB, Intel graphics + NVIDIA, on battery (connectors aren't GPUs)",
      laptop["laptop"] and laptop["on_battery"] and laptop["hybrid"] and len(laptop["gpus"]) == 2
      and round(laptop["ram"] / GBy) == 8 and laptop["gpus"][1]["vendor"] == "nvidia")
check("…low-end, and described in plain words", H.tier(laptop) == "low"
      and H.describe(laptop) == "Laptop · Intel graphics + NVIDIA · 8 GB RAM · low-end")
apu = H.hardware(fake_pc(16, [("0x1002", "amdgpu", 1)]))
big = H.hardware(fake_pc(32, [("0x1002", "amdgpu", 16)]))
mid = H.hardware(fake_pc(16, [("0x10de", "nvidia", 6)]))
check("AMD APU (1 GB set aside) is built-in graphics: low; 32 GB + a 16 GB card: fast; 6 GB card: mid",
      apu["gpus"][0]["integrated"] and H.tier(apu) == "low" and H.tier(big) == "high" and H.tier(mid) == "mid"
      and not big["laptop"])
s_lo = H.suggest(laptop)
check("low-end: gamescope at 720p, FSR, 30 FPS on battery, the NVIDIA card, a calm desktop",
      s_lo["gamescope"] and s_lo["fsr"] and (s_lo["width"], s_lo["height"]) == (1280, 720) and s_lo["fps"] == 30
      and s_lo["dgpu"] and s_lo["calm"])
check("…a fast PC is left alone", not H.suggest(big)["gamescope"] and H.suggest(big)["fps"] == 0
      and not H.suggest(big)["calm"])
check("…mid-range: 900p with FSR at 60", (H.suggest(mid)["width"], H.suggest(mid)["fps"]) == (1600, 60))
check("CS2 wants frames: no cap, no gamescope, even on a weak laptop",
      not H.suggest(laptop, "steam:730")["gamescope"] and H.suggest(laptop, "steam:730")["fps"] == 0)
check("the fast card: NVIDIA's PRIME offload; Mesa: DRI_PRIME; one GPU: nothing",
      H.dgpu_env(laptop)["__NV_PRIME_RENDER_OFFLOAD"] == "1"
      and H.dgpu_env(H.hardware(fake_pc(8, [("0x8086", "i915", 0), ("0x1002", "amdgpu", 4)]))) == {"DRI_PRIME": "1"}
      and H.dgpu_env(big) == {})
os.environ["WINEDLLOVERRIDES"] = "dinput8=n,b"
rargv, renv = H.run_argv({**s_lo, "gamemode": False}, ["%command%"], have=lambda x: True,
                         key="steam:1174180", hw=laptop)
check("RDR2: launcher fix (keeping your mod's override), shader-cache fix, NVIDIA crash fix, on the NVIDIA card",
      renv["WINEDLLOVERRIDES"] == "dinput8=n,b;version=n,b" and rargv[-1] == "-ignorepipelinecache"
      and renv["VKD3D_DISABLE_EXTENSIONS"] == "VK_NV_raw_access_chains" and renv["__VK_LAYER_NV_optimus"] == "NVIDIA_only")
del os.environ["WINEDLLOVERRIDES"]
_a, renv2 = H.run_argv(H.suggest(apu), ["%command%"], have=lambda x: True, key="steam:1174180", hw=apu)
check("…no NVIDIA fix on AMD, and fixes can be turned off", "VKD3D_DISABLE_EXTENSIONS" not in renv2
      and H.run_argv({"fixes": False}, ["g"], have=lambda x: False, key="steam:1174180")[0] == ["g"])
n305 = H.hardware(fake_pc(8, [("0x8086", "i915", 0)], battery=True, plugged=False))
cs_weak, _e = H.run_argv(H.suggest(n305, "steam:730"), ["%command%"], have=lambda x: False, key="steam:730", hw=n305)
cs_big, _e = H.run_argv(H.suggest(big, "steam:730"), ["%command%"], have=lambda x: False, key="steam:730", hw=big)
cs_own, _e = H.run_argv({}, ["%command%", "-w", "1920"], have=lambda x: False, key="steam:730", hw=n305)
check("CS2 on Intel graphics (an i3 laptop): 720p, no cap; a real graphics card: its own resolution; yours wins",
      cs_weak == ["%command%", "-nojoy", "-w", "1280", "-h", "720"] and cs_big == ["%command%", "-nojoy"]
      and cs_own.count("-w") == 1 and "1280" not in cs_own and H.weak_graphics(n305) and not H.weak_graphics(laptop))
_a, cs_env = H.run_argv({}, ["%command%"], have=lambda x: False, key="steam:730", hw=n305)
_a, cs_env_amd = H.run_argv({}, ["%command%"], have=lambda x: False, key="steam:730", hw=big)
check("CS2 on Intel graphics: the GPU-hang workaround (INTEL_DEBUG=stall); not on AMD",
      cs_env.get("INTEL_DEBUG") == "stall" and "INTEL_DEBUG" not in cs_env_amd)
os.makedirs(f"{steam}/config", exist_ok=True)
open(f"{steam}/config/config.vdf", "w").write(
    '"InstallConfigStore"\n{\n\t"Software"\n\t{\n\t\t"Valve"\n\t\t{\n\t\t\t"Steam"\n\t\t\t{\n'
    '\t\t\t\t"AutoUpdateWindowEnabled"\t\t"0"\n\t\t\t}\n\t\t}\n\t}\n}\n')
settings = f"{steam}/steamapps/compatdata/1174180/pfx/drive_c/users/steamuser/Documents/Rockstar Games/" \
           "Red Dead Redemption 2/Settings"
os.makedirs(settings)
open(f"{settings}/system.xml", "w").write("<rage__fwuiSystemSettingsCollection>\n  <API>kSettingAPI_Vulkan</API>\n"
                                          "</rage__fwuiSystemSettingsCollection>\n")
rdr2 = H.Game(id="1174180", name="Red Dead Redemption 2", source="steam", launch=["steam", "steam://rungameid/1174180"])
done, first = H.tune(home, rdr2, apu)
cfgv = H.vdf_load(open(f"{steam}/config/config.vdf").read())
tool = cfgv["InstallConfigStore"]["Software"]["Valve"]["Steam"]["CompatToolMapping"]["1174180"]
lo = H.vdf_load(open(f"{steam}/userdata/1234/config/localconfig.vdf").read())
check("one click on RDR2: this PC's settings, Steam starts it through Auxo, Proton picked (Steam's other settings kept)",
      H.profile_get(home, "steam:1174180")["gamescope"] and tool["name"] == "proton_experimental"
      and lo["UserLocalConfigStore"]["Software"]["Valve"]["Steam"]["apps"]["1174180"]["LaunchOptions"]
      == "auxo-game-run %command%" and "AutoUpdateWindowEnabled" in cfgv["InstallConfigStore"]["Software"]["Valve"]["Steam"]
      and "Proton: Proton Experimental" in done)
check("…DirectX 12 in its own settings on AMD (backed up), and what to expect the first time",
      "<API>kSettingAPI_DX12</API>" in open(f"{settings}/system.xml").read()
      and os.path.exists(f"{settings}/system.xml.auxo-bak") and "Rockstar launcher" in first
      and "DirectX 12 picked in its settings" in done)
os.makedirs(os.path.join(H.compat_dir(home), "GE-Proton10-4"), exist_ok=True)
H.tune(home, rdr2, laptop)
cfgv = H.vdf_load(open(f"{steam}/config/config.vdf").read())
check("…GE-Proton when you have it; Vulkan on NVIDIA",
      cfgv["InstallConfigStore"]["Software"]["Valve"]["Steam"]["CompatToolMapping"]["1174180"]["name"] == "GE-Proton10-4"
      and "<API>kSettingAPI_Vulkan</API>" in open(f"{settings}/system.xml").read())
shutil.rmtree(os.path.join(H.compat_dir(home), "GE-Proton10-4"))
H.profile_set(home, "defaults", H.suggest(laptop))
check("every game: this PC's settings unless it has its own", H.profile_get(home, "steam:999")["gamescope"]
      and H.profile_get(home, "steam:570")["fps"] == 144)
check("…but not emulators: they keep their full speed", not H.profile_get(home, "retro:snes/x.sfc")["gamescope"]
      and H.profile_get(home, "retro:snes/x.sfc")["fps"] == 0)
os.remove(os.path.join(home, H.CONFIG))
H.profile_set(home, "steam:570", {**H.DEFAULT_PROFILE, "overlay": True, "fps": 144, "gamescope": True,
                                   "width": 1920, "height": 1080, "fsr": True})

print("▲ GE-Proton and controllers")
os.makedirs(os.path.join(H.compat_dir(home), "GE-Proton9-20"), exist_ok=True)
os.makedirs(os.path.join(H.compat_dir(home), "GE-Proton10-4"), exist_ok=True)
check("installed versions, newest first", H.proton_installed(home)[0] in ("GE-Proton9-20", "GE-Proton10-4")
      and len(H.proton_installed(home)) == 2)
check("remove one", H.proton_remove(home, "GE-Proton9-20") and H.proton_installed(home) == ["GE-Proton10-4"])
check("remove stays inside compatibilitytools.d", not H.proton_remove(home, "../../..") and not H.proton_remove(home, "..")
      and not H.proton_remove(home, ".") and os.path.isdir(f"{steam}/steamapps"))
ev = struct.pack("IhBB", 1000, 1, 0x01, 3)
check("joystick events: button 3 down", H.js_event(ev) == ("button", 3, 1, False))
devs = os.path.join(home, "devices")
open(devs, "w").write('I: Bus=0003\nN: Name="Xbox Wireless Controller"\nH: Handlers=event17 js0\n\n'
                      'I: Bus=0011\nN: Name="AT Translated Set 2 keyboard"\nH: Handlers=sysrq kbd event3\n')
check("controllers from the kernel's list (not keyboards)", H.joysticks(devs) == [{"name": "Xbox Wireless Controller",
                                                                                  "js": "/dev/input/js0"}])


print("▲ emulators")
import auxo_emu as E  # noqa: E402
retro = {g["name"]: g for g in E.roms(home, apps=set())}
check("ROMs by system folder, and by file type in ROMs itself",
      set(retro) == {"Super Mario World", "Metroid Fusion", "Super Mario Sunshine", "Demons Souls", "Tetris",
                     "Final Fantasy VII"})
check("a multi-disc game is one game (its .m3u), not every .cue and .bin",
      retro["Final Fantasy VII"]["file"].endswith(".m3u"))
check("folder names: gamecube → GameCube in Dolphin; PS3 games are folders",
      retro["Super Mario Sunshine"]["system"] == "gc" and retro["Super Mario Sunshine"]["emulator"] == "Dolphin"
      and retro["Demons Souls"]["file"].endswith("EBOOT.BIN"))
smw = retro["Super Mario World"]
check("SNES starts in RetroArch with snes9x, full screen",
      smw["launch"][:3] == ["flatpak", "run", "org.libretro.RetroArch"] and smw["launch"][-1] == smw["file"]
      and smw["launch"][smw["launch"].index("-L") + 1].endswith("cores/snes9x_libretro.so"))
check("names without the tags", E.clean_name("Zelda (USA) (Rev 1) [!]") == "Zelda"
      and E.clean_name("Legend of Zelda, The - A Link to the Past (USA)") == "The Legend of Zelda: A Link to the Past")
urls = E.boxart_urls("snes", "Super Mario World (USA)")
check("box art: libretro-thumbnails, the file's own name first",
      urls[0] == "https://thumbnails.libretro.com/Nintendo%20-%20Super%20Nintendo%20Entertainment%20System/"
                 "Named_Boxarts/Super%20Mario%20World%20%28USA%29.png")
check("…then the same picture on libretro's GitHub", urls[1] ==
      "https://raw.githubusercontent.com/libretro-thumbnails/Nintendo_-_Super_Nintendo_Entertainment_System/master/"
      "Named_Boxarts/Super%20Mario%20World%20%28USA%29.png")
check("…with the characters it can't use replaced", "Q_A" in E.boxart_names("Q&A")[0])
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 40
asked = []


def fake(url):
    asked.append(url)
    if "Tetris%20%28USA%29" not in url:
        raise urllib.error.HTTPError(url, 404, "Not Found", None, None)
    return PNG


tetris = retro["Tetris"]
art = E.boxart(home, tetris, fetch=fake)
check("box art: tries the usual regions until one is there", art.endswith("gb/Tetris (World).png")
      and len(asked) >= 2 and open(art, "rb").read() == PNG)
n = len(asked)
check("…and only downloads it once", E.boxart(home, tetris, fetch=fake) == art and len(asked) == n)
check("no box art: remembered, not asked again",
      E.boxart(home, retro["Metroid Fusion"], fetch=lambda u: b"<html>") == ""
      and E.boxart(home, retro["Metroid Fusion"], fetch=fake) == "" and len(asked) == n)
hits = []


def blocked(url):
    hits.append(url)
    if "thumbnails.libretro.com" in url:
        raise urllib.error.URLError("unreachable")
    if "Metroid%20Fusion%20%28USA%29" not in url:
        raise urllib.error.HTTPError(url, 404, "Not Found", None, None)
    return PNG


os.remove(f"{home}/.cache/auxo/boxart/gba/Metroid Fusion (USA).none")
check("libretro's server down: the GitHub copy, and the server isn't asked again",
      E.boxart(home, retro["Metroid Fusion"], fetch=blocked).endswith("Metroid Fusion (USA).png")
      and sum("thumbnails.libretro.com" in u for u in hits) == 1)
check("not set up: says what's missing", "RetroArch isn't set up" in E.ready(home, "snes", apps=set())
      and "core is missing" in E.ready(home, "snes", apps={E.RA}))
steps = E.setup_steps(home, ["retroarch", "dolphin"])
check("set up: Flathub for you only, both apps, and they can see ~/Games",
      ["flatpak", "install", "--user", "-y", "--noninteractive", "flathub", E.RA, "org.DolphinEmu.dolphin-emu"] in steps
      and ["flatpak", "override", "--user", f"--filesystem={home}/Games", "org.DolphinEmu.dolphin-emu"] in steps)
ran = []


def zips(url):
    core = url.rsplit("/", 1)[1].replace("_libretro.so.zip", "")
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr(f"{core}_libretro.so", b"\x7fELF " + core.encode())
    return b.getvalue()


E.setup(home, ["retroarch"], log=lambda t: None, run=lambda a: ran.append(a) or 0, fetch=zips)
check("set up RetroArch: every core it needs", all(os.path.exists(E.core_path(home, c)) for c in E.retroarch_cores())
      and E.ready(home, "snes", apps={E.RA}) == "" and E.ready(home, "psx", apps={E.RA}) == "")
cfg = open(f"{home}/.var/app/{E.RA}/config/retroarch/retroarch.cfg").read()
check("…BIOS from ~/Games/ROMs/bios, full screen", f'system_directory = "{home}/Games/ROMs/bios"' in cfg
      and 'video_fullscreen = "true"' in cfg)
check("…and a folder for every system with a README", os.path.isdir(f"{R}/ps2") and os.path.isdir(f"{R}/switch")
      and "Auxo never downloads games" in open(f"{R}/README.txt").read())
os.makedirs(f"{home}/apps", exist_ok=True)
open(f"{home}/apps/{E.RA}.desktop", "w").write("[Desktop Entry]\nName=RetroArch\nExec=retroarch\nCategories=Game;Emulator;\n")
check("emulators aren't listed as games themselves", H.app_games(home, [f"{home}/apps"]) == [])

print("▲ real covers")
lib = {g["name"]: g for g in H.library(home)}
check("Steam games know where Steam's own cover is", lib["Cyberpunk 2077"]["art"][0].endswith(
      "/steam/apps/1091500/library_600x900.jpg"))
JPG = b"\xff\xd8\xff\xe0" + b"0" * 40
got = []


def store(url):
    got.append(url)
    if "storesearch" in url:
        return json.dumps({"items": [{"id": 9999, "name": "SuperTux Kart"}, {"id": 1234, "name": "SuperTux"}]}).encode()
    if "/apps/1234/library_600x900.jpg" in url:
        return JPG
    raise urllib.error.HTTPError(url, 404, "Not Found", None, None)


tux = H.fetch_cover(home, lib["SuperTux"], fetch=store)
check("no cover: found in Steam's store by its exact name", tux.endswith("covers/app/supertux2.jpg")
      and open(tux, "rb").read() == JPG and "storesearch" in got[0])
n = len(got)
again = {g["name"]: g for g in H.library(home)}["SuperTux"]
check("…kept, and used next time without asking", again["cover"] == tux and H.fetch_cover(home, again, fetch=store) == tux
      and len(got) == n)
check("nothing by that name: remembered, not asked again",
      H.fetch_cover(home, lib["Celeste"], fetch=store) == "" and H.fetch_cover(home, lib["Celeste"], fetch=store) == ""
      and sum("storesearch" in u for u in got) == 2)
os.makedirs(f"{home}/.config/heroic/store_cache", exist_ok=True)
json.dump({"library": [{"app_name": "Fortnite", "art_square": "https://cdn1.epicgames.com/fn-tall.jpg"}]},
          open(f"{home}/.config/heroic/store_cache/legendary_library.json", "w"))
fn = {g["name"]: g for g in H.library(home)}["Fortnite"]
check("Heroic games: Heroic's own cover", fn["art"] == ["https://cdn1.epicgames.com/fn-tall.jpg"]
      and H.fetch_cover(home, fn, fetch=lambda u: JPG).endswith("covers/heroic/Fortnite.jpg"))
for d in ("covers", "boxart"):
    shutil.rmtree(f"{home}/.cache/auxo/{d}/app", ignore_errors=True)

print("▲ the app (offscreen)")
os.environ["AUXO_OFFLINE"] = "1"
loader = importlib.machinery.SourceFileLoader("auxo_games_app", f"{PKG}/bin/auxo-games")
spec = importlib.util.spec_from_loader(loader.name, loader)
A = importlib.util.module_from_spec(spec)
loader.exec_module(A)
from PyQt6.QtWidgets import QApplication  # noqa: E402
app = QApplication([])
A.U.setup(app, 10.5)
w = A.Games()
w.resize(1280, 820)
w.show()
for _ in range(10):
    app.processEvents()
check("the library shows every game (and the emulated ones)", w.lib.grid.count() == 11)
w.lib.filters.buttons()[4].click()
app.processEvents()
check("the Emulated filter", w.lib.grid.count() == 6)
w.lib.filters.buttons()[0].click()
w.lib.search.setText("cyber")
check("search", w.lib.grid.count() == 1)
w.lib.search.setText("")
w.lib.grid.setCurrentRow(1)
app.processEvents()
check("picking one shows its settings", w.lib.current and w.lib.title.text() == w.lib.current["name"])
check("…a 'Make it run on this PC' button, and a top button for every game", w.lib.tuneb.text() == "Make it run on this PC"
      and any(b.text() == "Make every game run on this PC" for b in w.findChildren(A.QPushButton)))
w.lib.grid.setCurrentRow([g["name"] for g in w.lib.games].index("Dota 2"))
app.processEvents()
check("…no fixes line for a game that doesn't need any", w.lib.fixes.isHidden())
if shots:
    os.makedirs(shots, exist_ok=True)
    w.lib.grid.setCurrentRow([g["name"] for g in w.lib.games].index("Dota 2"))
    app.processEvents()
    w.grab().save(os.path.join(shots, "games-library.png"))
    w.lib.grid.setCurrentRow([g["name"] for g in w.lib.games].index("Super Mario World"))
    app.processEvents()
    w.grab().save(os.path.join(shots, "games-retro.png"))
    w.show_page("emulators")
    for _ in range(5):
        app.processEvents()
    w.grab().save(os.path.join(shots, "games-emulators.png"))
    w.show_page("controllers")
    w.grab().save(os.path.join(shots, "games-controllers.png"))
check("Emulators tab: a card per emulator", len(w.emu.cards) == 7 and w.emu.cards["retroarch"][0].text() in
      ("Ready", "Needs its cores", "Not set up"))
desk = open(f"{PKG}/applications/auxo-games.desktop").read()
check("in the menu with its icon", "Exec=auxo-games" in desk and "Game;" in desk
      and os.path.exists(f"{PKG}/share/icons/hicolor/scalable/apps/auxo-games.svg"))
print(f"\n{passed} passed, {failed} failed", flush=True)
os._exit(1 if failed else 0)
