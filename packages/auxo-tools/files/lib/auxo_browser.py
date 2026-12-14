"""Auxo Browser: Firefox with Auxo's privacy settings, uBlock Origin and Dark Reader, wearing your style.

It is Firefox (Void's package), started by `auxo-browser` with its own profile in
~/.local/share/auxo-browser. Every time it starts (and whenever the accent changes) the profile is
remade from your desktop: userChrome.css in your accent and your style (Edge-like in the Windows
style, Safari-like with Liquid Glass in the Mac style, Auxo's own otherwise), the Auxo start page
(your wallpaper, a clock, search, shortcuts and Axo) for new tabs and home, the search engine you
picked, and Auxo's speed settings. Your choices live in ~/.config/auxo/browser.json.
System-wide rules (no telemetry, the add-ons) are Firefox policies: /etc/firefox/policies/policies.json.
"""
import html
import json
import os

PROFILE = ".local/share/auxo-browser"
UBLOCK = "uBlock0@raymondhill.net"
DARKREADER = "addon@darkreader.org"
SETTINGS = ".config/auxo/browser.json"
# key → (name, search URL with {q}); the first ones are built into Firefox
SEARCH = {
    "duckduckgo": ("DuckDuckGo", "https://duckduckgo.com/?q={q}"),
    "google": ("Google", "https://www.google.com/search?q={q}"),
    "bing": ("Bing", "https://www.bing.com/search?q={q}"),
    "startpage": ("Startpage", "https://www.startpage.com/sp/search?query={q}"),
    "brave": ("Brave Search", "https://search.brave.com/search?q={q}"),
    "ecosia": ("Ecosia", "https://www.ecosia.org/search?q={q}"),
}
SEARCH_BLURB = {"duckduckgo": "private, no tracking", "google": "the biggest index", "bing": "Microsoft's",
                "startpage": "Google's results, privately", "brave": "its own index, private",
                "ecosia": "plants trees with its ads"}
DEFAULTS = {"search": "", "vertical_tabs": False, "start_page": True}
TILES = [("YouTube", "https://www.youtube.com"), ("GitHub", "https://github.com"), ("Reddit", "https://www.reddit.com"),
         ("Wikipedia", "https://www.wikipedia.org"), ("Auxo", "https://auxolinux.com"),
         ("Auxo Discord", "https://discord.gg/XbQ66dH5a7"), ("Gmail", "https://mail.google.com"),
         ("Twitch", "https://www.twitch.tv")]
TIPS = ["Ctrl+L jumps to the address bar.", "Ctrl+Shift+T brings back the tab you just closed.",
        "Middle-click a link to open it in a new tab.", "Ctrl+Shift+P opens a private window.",
        "Dark Reader's button turns dark mode off for one site.", "uBlock Origin's button lets one site show its ads.",
        "Right-click a shortcut here to remove it; + adds one.", "Ctrl+T, then just type: it searches with your engine.",
        "Settings → Desktop → Auxo Browser changes the search engine.", "Ctrl+D bookmarks the page you're on."]


def load_settings(home):
    try:
        with open(os.path.join(home, SETTINGS)) as f:
            got = json.load(f)
    except (OSError, ValueError):
        got = {}
    out = dict(DEFAULTS)
    out.update({k: v for k, v in got.items() if k in DEFAULTS})
    if out["search"] not in SEARCH:
        out["search"] = ""
    return out


def save_settings(home, settings):
    path = os.path.join(home, SETTINGS)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump({k: settings.get(k, v) for k, v in DEFAULTS.items()}, f, indent=2)


def style_of(home):
    """The desktop style the browser dresses for: windows, mac, retro or auxo."""
    try:
        with open(os.path.join(home, ".config/auxo/shell.json")) as f:
            layout = json.load(f).get("layout", "auxo")
    except (OSError, ValueError, AttributeError):
        layout = "auxo"
    return layout if layout in ("windows", "mac", "retro") else "auxo"


def policies():
    return {"policies": {
        "DisableTelemetry": True,
        "DisableFirefoxStudies": True,
        "DisablePocket": True,
        "DisableFeedbackCommands": True,
        "DontCheckDefaultBrowser": True,
        "OverrideFirstRunPage": "",
        "OverridePostUpdatePage": "",
        "NoDefaultBookmarks": True,
        "FirefoxHome": {"Pocket": False, "SponsoredPocket": False, "SponsoredTopSites": False,
                        "Snippets": False, "Locked": False},
        "FirefoxSuggest": {"SponsoredSuggestions": False, "ImproveSuggest": False, "Locked": False},
        "UserMessaging": {"ExtensionRecommendations": False, "FeatureRecommendations": False,
                          "MoreFromMozilla": False, "SkipOnboarding": True, "Locked": False},
        "EnableTrackingProtection": {"Value": True, "Cryptomining": True, "Fingerprinting": True,
                                     "EmailTracking": True, "Locked": False},
        "HttpsOnlyMode": "enabled",
        "ExtensionSettings": {
            UBLOCK: {"installation_mode": "force_installed",
                     "install_url": "https://addons.mozilla.org/firefox/downloads/latest/ublock-origin/latest.xpi"},
            # dark mode for every site (its button turns it off for one site, or altogether)
            DARKREADER: {"installation_mode": "normal_installed",
                         "install_url": "https://addons.mozilla.org/firefox/downloads/latest/darkreader/latest.xpi"},
        },
        "SearchEngines": {"Default": "DuckDuckGo"},
        "Preferences": {
            # lets the profile's userChrome.css (Auxo's colours) load
            "toolkit.legacyUserProfileCustomizations.stylesheets": {"Value": True, "Status": "default"},
            "browser.aboutConfig.showWarning": {"Value": False, "Status": "default"},
        },
    }}


SPEED = {
    # the GPU draws pages, canvases and video (VA-API: the graphics card decodes video, not the CPU)
    "gfx.webrender.all": True, "gfx.canvas.accelerated": True, "media.ffmpeg.vaapi.enabled": True,
    "media.hardware-video-decoding.enabled": True, "gfx.canvas.accelerated.cache-size": 512,
    "gfx.content.skia-font-cache-size": 20,
    # pages show sooner and the network waits less
    "content.notify.interval": 100000, "network.http.pacing.requests.enabled": False,
    "network.dnsCacheExpiration": 3600, "network.ssl_tokens_cache_capacity": 10240,
    "network.http.max-persistent-connections-per-server": 10, "image.mem.decode_bytes_at_a_time": 32768,
    "media.memory_cache_max_size": 65536, "browser.sessionstore.interval": 60000,
    # smooth, natural scrolling
    "general.smoothScroll": True, "general.smoothScroll.msdPhysics.enabled": True,
    "apz.overscroll.enabled": True, "mousewheel.default.delta_multiplier_y": 120,
}


def user_js(settings=None, style="auxo", start_url="", glass=False):
    """Auxo Browser's defaults (you can still change any of them; they're set again at the next start)."""
    settings = settings or DEFAULTS
    prefs = {
        "toolkit.legacyUserProfileCustomizations.stylesheets": True,
        "browser.startup.page": 3,                              # restore the last session
        "browser.newtabpage.activity-stream.showSponsored": False,
        "browser.newtabpage.activity-stream.showSponsoredTopSites": False,
        "browser.newtabpage.activity-stream.feeds.section.topstories": False,
        "browser.urlbar.suggest.quicksuggest.sponsored": False,
        "browser.contentblocking.category": "strict",
        "privacy.globalprivacycontrol.enabled": True,
        "privacy.donottrackheader.enabled": True,
        "dom.security.https_only_mode": True,
        "network.cookie.cookieBehavior": 5,                      # total cookie protection
        "datareporting.healthreport.uploadEnabled": False,
        "datareporting.policy.dataSubmissionEnabled": False,
        "app.shield.optoutstudies.enabled": False,
        "browser.discovery.enabled": False,
        "extensions.pocket.enabled": False,
        "browser.tabs.firefox-view": False,
        # the modern layout: a slim, rounded toolbar; tabs down the side if you like
        "sidebar.revamp": True,
        "sidebar.verticalTabs": bool(settings.get("vertical_tabs")),
        "browser.uidensity": 0,
        "browser.compactmode.show": True,
        "browser.toolbars.bookmarks.visibility": "never",       # Ctrl+Shift+B shows your bookmarks
        "browser.tabs.inTitlebar": 1,
        "browser.theme.toolbar-theme": 0,                        # dark
        "browser.theme.content-theme": 0,
        "ui.systemUsesDarkTheme": 1,
        "layout.css.prefers-color-scheme.content-override": 0,
        "widget.use-xdg-desktop-portal.file-picker": 1,
        "browser.shell.checkDefaultBrowser": False,
        "layout.css.backdrop-filter.enabled": True,             # the glass on the start page
        "browser.tabs.allow_transparent_browser": bool(glass),  # Liquid Glass: the desktop shows through
        **SPEED,
    }
    if start_url and settings.get("start_page", True):          # the Auxo start page: home and new tabs
        prefs["browser.startup.homepage"] = start_url
        prefs["auxo.newtab.url"] = start_url
    else:
        prefs["auxo.newtab.url"] = ""
    name, url = SEARCH.get(settings.get("search") or "duckduckgo")
    prefs["auxo.search.name"], prefs["auxo.search.url"] = name, url
    lines = ["// Auxo Browser defaults (written by auxo-browser; your changes in about:config win until next start)"]
    for k, v in prefs.items():
        lines.append(f'user_pref("{k}", {json.dumps(v)});')
    return "\n".join(lines) + "\n"


def _alpha(hex_colour, a):
    h = hex_colour.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r}, {g}, {b}, {a})"


def _style_colours(p, style, glass):
    """bg (tab strip), bar (toolbar), field (address bar), tab (the open tab), fg, line, radius — per style."""
    fg, acc = p.get("fg", "#ecebee"), p.get("accent", "#e11d2e")
    if style == "windows":                                    # Edge on Windows 11: neutral greys, pill address bar
        return {"bg": "#1c1c1c", "bar": "#2b2b2b", "field": "#1f1f1f", "tab": "#2b2b2b", "fg": "#ffffff",
                "muted": "#a0a0a0", "line": "rgba(255,255,255,.07)", "radius": "8px", "field_radius": "999px",
                "hover": "rgba(255,255,255,.06)"}
    if style == "mac":                                        # Safari: one glass bar, a centred address field
        a = glass if glass else 0.96
        return {"bg": f"rgba(30,30,32,{a})", "bar": "transparent", "field": "rgba(255,255,255,.08)",
                "tab": "rgba(255,255,255,.12)", "fg": "#f5f5f7", "muted": "#a1a1a6", "line": "rgba(255,255,255,.08)",
                "radius": "8px", "field_radius": "10px", "hover": "rgba(255,255,255,.07)"}
    if style == "retro":                                      # Windows 98: grey, square, bevelled
        return {"bg": "#c0c0c0", "bar": "#c0c0c0", "field": "#ffffff", "tab": "#c0c0c0", "fg": "#000000",
                "muted": "#404040", "line": "#808080", "radius": "0px", "field_radius": "0px", "hover": "#d4d4d4"}
    bg, bg2, bg3 = p.get("bg", "#08080a"), p.get("bg2", "#111114"), p.get("bg3", "#1a191d")
    return {"bg": bg, "bar": bg2, "field": bg, "tab": bg3, "fg": fg, "muted": p.get("muted", "#8a8590"),
            "line": p.get("line", "#2a282e"), "radius": "8px", "field_radius": "10px", "hover": _alpha(fg, 0.07),
            "acc": acc}


def user_chrome(p, style="auxo", glass=None):
    """The browser's own UI in your style and accent: the tab strip, the toolbar, the address bar, menus."""
    c = _style_colours(p, style, glass)
    acc, acc2, accfg = p.get("accent", "#e11d2e"), p.get("accent2", "#ff5a3c"), p.get("accentFg", "#ffffff")
    if style == "retro":
        acc, acc2, accfg = "#000080", "#1084d0", "#ffffff"
    bg, bar, field, tab, fg, line, hover = c["bg"], c["bar"], c["field"], c["tab"], c["fg"], c["line"], c["hover"]
    r, fr = c["radius"], c["field_radius"]
    css = f"""/* Auxo Browser — generated by auxo-browser from ~/.config/auxo/palette.json (style {style}, accent {acc}).
   Don't edit: it's rewritten when the browser starts or the accent changes. Your own rules go in userChrome-user.css. */
@import url("userChrome-user.css");
:root {{
  --auxo-bg: {bg}; --auxo-bar: {bar}; --auxo-fg: {fg}; --auxo-line: {line};
  --auxo-accent: {acc}; --auxo-accent2: {acc2}; --auxo-accent-fg: {accfg};
  --lwt-accent-color: {bg} !important;
  --lwt-text-color: {fg} !important;
  --toolbar-bgcolor: {bar} !important;
  --toolbar-color: {fg} !important;
  --toolbar-field-background-color: {field} !important;
  --toolbar-field-focus-background-color: {field} !important;
  --toolbar-field-color: {fg} !important;
  --toolbar-field-focus-border-color: {acc} !important;
  --toolbarbutton-hover-background: {hover} !important;
  --toolbarbutton-active-background: {_alpha(acc, 0.30) if acc.startswith("#") else hover} !important;
  --toolbarbutton-border-radius: {r} !important;
  --tab-selected-bgcolor: {tab} !important;
  --tab-selected-textcolor: {fg} !important;
  --tab-border-radius: {r} !important;
  --tab-min-height: 32px !important;
  --arrowpanel-background: {bg if style != "mac" else "rgba(36,36,38,.96)"} !important;
  --arrowpanel-color: {fg} !important;
  --arrowpanel-border-color: {line} !important;
  --arrowpanel-border-radius: {"12px" if style != "retro" else "0px"} !important;
  --urlbar-box-bgcolor: {tab} !important;
  --focus-outline-color: {acc} !important;
  --button-primary-bgcolor: {acc} !important;
  --button-primary-hover-bgcolor: {acc2} !important;
  --button-primary-color: {accfg} !important;
  --color-accent-primary: {acc} !important;
  --chrome-content-separator-color: transparent !important;
  --sidebar-background-color: {bg} !important;
  --sidebar-text-color: {fg} !important;
}}
#navigator-toolbox {{ background: {bg} !important; border-bottom: none !important; }}
#TabsToolbar, #titlebar {{ background: transparent !important; }}
#nav-bar {{ background: {bar} !important; border-top: none !important; box-shadow: none !important; padding: 3px 6px !important; }}
#PersonalToolbar {{ background: {bar} !important; }}
/* slim tabs: the close button shows on hover */
.tabbrowser-tab {{ padding-inline: 2px !important; }}
.tab-background {{ border-radius: {r} !important; margin-block: 4px !important; }}
.tab-background[selected] {{ background: {tab} !important; box-shadow: {"inset 0 2px 0 " + acc if style == "auxo" else "0 1px 3px rgba(0,0,0,.25)"} !important; }}
.tabbrowser-tab:not([selected]):hover .tab-background {{ background: {hover} !important; }}
.tabbrowser-tab:not([selected], :hover) .tab-close-button {{ opacity: 0 !important; }}
.tab-throbber[busy], .tab-loading-burst {{ color: {acc} !important; fill: {acc} !important; }}
/* the floating address bar */
#urlbar-background {{ border: 1px solid {line} !important; border-radius: {fr} !important; background: {field} !important; }}
#urlbar[focused] #urlbar-background {{ border-color: {acc} !important; box-shadow: 0 0 0 3px {_alpha(acc, 0.25) if acc.startswith("#") else "transparent"} !important; }}
#urlbar ::selection {{ background: {acc} !important; color: {accfg} !important; }}
.urlbarView-row[selected] {{ background: {_alpha(acc, 0.22) if acc.startswith("#") else hover} !important; border-radius: 8px !important; }}
#identity-box .identity-box-button:hover, #tracking-protection-icon-container:hover {{ background: {hover} !important; }}
#downloads-indicator-progress-inner, .toolbarbutton-badge {{ background-color: {acc} !important; color: {accfg} !important; }}
menupopup, panel {{ --panel-background: {bg if style != "mac" else "rgba(36,36,38,.96)"} !important; --panel-color: {fg} !important;
                    --panel-border-radius: {"10px" if style != "retro" else "0px"} !important; }}
"""
    if style == "windows":
        css += """/* Edge: the open tab joins the toolbar below it */
.tab-background[selected] { border-radius: 8px 8px 0 0 !important; margin-bottom: 0 !important; box-shadow: none !important; }
#urlbar-background { border-color: transparent !important; }
#nav-bar { border-radius: 0 !important; }
"""
    elif style == "mac":
        css += f"""/* Safari: one glass bar, the address field in the middle */
#nav-bar {{ background: transparent !important; }}
#urlbar-container {{ max-width: 720px !important; margin-inline: auto !important; }}
#urlbar:not([breakout-extend]) #urlbar-input {{ text-align: center !important; }}
#urlbar-background {{ border-color: transparent !important; }}
#navigator-toolbox {{ border-bottom: 1px solid rgba(255,255,255,.06) !important; }}
#tabbrowser-tabpanels, #appcontent {{ background: transparent !important; }}
"""
    elif style == "retro":
        css += """/* Windows 98: raised buttons and a sunken address field */
#urlbar-background { border: 2px inset #ffffff !important; }
.tab-background[selected] { border: 2px outset #ffffff !important; border-bottom: none !important; }
toolbarbutton:hover > .toolbarbutton-icon { border: 1px outset #ffffff !important; }
* { font-family: "W95FA", "Pixelify Sans", sans-serif !important; }
"""
    return css


def user_content(p):
    """The new-tab page and Firefox's own pages in the Auxo colours."""
    bg, bg2, fg, acc = p.get("bg", "#08080a"), p.get("bg2", "#111114"), p.get("fg", "#ecebee"), p.get("accent", "#e11d2e")
    return f"""/* Auxo Browser — generated by auxo-browser. Your own rules: userContent-user.css */
@import url("userContent-user.css");
@-moz-document url-prefix("about:home"), url-prefix("about:newtab"), url-prefix("about:privatebrowsing") {{
  body {{ --newtab-background-color: {bg} !important; --newtab-background-color-secondary: {bg2} !important;
          --newtab-text-primary-color: {fg} !important; --newtab-primary-action-background: {acc} !important;
          background: {bg} !important; }}
  /* Auxo Browser, not Firefox: the wordmark and logo on the new-tab page */
  .logo-and-wordmark .logo, .logo-and-wordmark .wordmark, .logo-and-wordmark-wrapper .logo,
  .logo-and-wordmark-wrapper .wordmark {{ display: none !important; }}
  .logo-and-wordmark, .logo-and-wordmark-wrapper {{ justify-content: center !important; }}
  .logo-and-wordmark::after, .logo-and-wordmark-wrapper::after {{
    content: "AUXO BROWSER"; font: 700 34px "Pixelify Sans", sans-serif; letter-spacing: 6px; color: {acc}; }}
  .search-handoff-button, .search-inner-wrapper input {{ border-radius: 10px !important; }}
}}
@-moz-document url-prefix("about:") {{
  :root {{ --in-content-page-background: {bg} !important; --in-content-box-background: {bg2} !important;
          --in-content-primary-button-background: {acc} !important; --color-accent-primary: {acc} !important; }}
}}
"""


def start_page(p, style="auxo", wallpaper=None, settings=None, name="", axo="/usr/share/auxo/axo/axo-happy.png"):
    """The Auxo start page (new tabs and home): your wallpaper, a clock, your search engine, shortcuts and Axo.
    One self-contained file; your shortcuts are kept by the page itself (+ adds, right-click removes)."""
    settings = settings or DEFAULTS
    eng_name, eng_url = SEARCH.get(settings.get("search") or "duckduckgo")
    acc, acc2 = p.get("accent", "#e11d2e"), p.get("accent2", "#ff5a3c")
    bg = p.get("bg", "#08080a")
    wall = f"url('file://{html.escape(wallpaper)}')" if wallpaper and os.path.exists(wallpaper) else "none"
    tiles = json.dumps([{"name": n, "url": u} for n, u in TILES])
    tips = json.dumps(TIPS)
    font = {"windows": "'Inter', 'Segoe UI', sans-serif", "mac": "'Inter', -apple-system, sans-serif",
            "retro": "'W95FA', 'Pixelify Sans', sans-serif"}.get(style, "'Inter', sans-serif")
    clock_font = {"auxo": "'Pixelify Sans', 'Departure Mono', monospace", "retro": "'W95FA', monospace"}.get(style, font)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>New Tab</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
:root {{ --acc: {acc}; --acc2: {acc2}; --bg: {bg}; color-scheme: dark; }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; height: 100%; }}
body {{ font-family: {font}; color: #fff; background: var(--bg) {wall} center / cover no-repeat fixed;
        display: flex; flex-direction: column; align-items: center; overflow: hidden; }}
body::before {{ content: ""; position: fixed; inset: 0; z-index: -1; pointer-events: none;
                background: radial-gradient(ellipse at 50% 35%, rgba(0,0,0,.05), rgba(0,0,0,.55)); }}
main {{ margin-top: 15vh; width: min(760px, 92vw); display: flex; flex-direction: column; align-items: center; gap: 28px; }}
#clock {{ font: 600 clamp(64px, 11vw, 128px)/1 {clock_font}; letter-spacing: -2px; text-shadow: 0 4px 30px rgba(0,0,0,.4); }}
#date {{ margin-top: -18px; font-size: 18px; opacity: .85; text-shadow: 0 2px 10px rgba(0,0,0,.5); }}
form {{ width: 100%; position: relative; }}
#q {{ width: 100%; font: 17px {font}; color: #fff; padding: 16px 22px 16px 52px; outline: none;
      border-radius: 999px; border: 1px solid rgba(255,255,255,.18); background: rgba(20,20,26,.55);
      backdrop-filter: blur(24px) saturate(1.4); box-shadow: 0 10px 40px rgba(0,0,0,.35); }}
#q:focus {{ border-color: var(--acc); box-shadow: 0 0 0 4px color-mix(in srgb, var(--acc) 35%, transparent), 0 10px 40px rgba(0,0,0,.35); }}
#q::placeholder {{ color: rgba(255,255,255,.6); }}
form svg {{ position: absolute; left: 20px; top: 50%; transform: translateY(-50%); opacity: .75; z-index: 1; pointer-events: none; }}
#tiles {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(96px, 1fr)); gap: 14px; width: 100%; }}
.tile {{ display: flex; flex-direction: column; align-items: center; gap: 8px; padding: 14px 6px 10px; border-radius: 16px;
         color: #fff; text-decoration: none; font-size: 13px; background: rgba(20,20,26,.45);
         backdrop-filter: blur(20px) saturate(1.3); border: 1px solid rgba(255,255,255,.10); transition: transform .15s, background .15s; }}
.tile:hover {{ transform: translateY(-3px); background: rgba(40,40,50,.6); border-color: color-mix(in srgb, var(--acc) 60%, transparent); }}
.tile .ic {{ width: 44px; height: 44px; border-radius: 12px; display: grid; place-items: center; font-weight: 700; font-size: 20px;
             background: linear-gradient(135deg, var(--acc), var(--acc2)); overflow: hidden; }}
.tile .ic img {{ width: 30px; height: 30px; }}
.tile span {{ max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.add .ic {{ background: rgba(255,255,255,.12); font-weight: 400; font-size: 28px; }}
#axo {{ position: fixed; left: 24px; bottom: 20px; display: flex; align-items: flex-end; gap: 10px; }}
#axo img {{ width: 72px; filter: drop-shadow(0 6px 16px rgba(0,0,0,.45)); }}
#bubble {{ max-width: 300px; padding: 10px 14px; border-radius: 14px 14px 14px 4px; font-size: 14px;
           background: rgba(20,20,26,.7); backdrop-filter: blur(18px); border: 1px solid rgba(255,255,255,.12); margin-bottom: 40px; }}
#engine {{ position: fixed; right: 20px; bottom: 16px; font-size: 12px; opacity: .55; }}
/* the Windows style: Edge's new tab */
body.windows #q {{ border-radius: 24px; background: rgba(255,255,255,.92); color: #1b1b1b; border-color: transparent; }}
body.windows #q::placeholder {{ color: #6b6b6b; }}
body.windows form svg {{ filter: invert(1); }}
body.windows .tile {{ background: rgba(32,32,32,.72); border-radius: 8px; }}
body.windows .tile .ic {{ border-radius: 8px; background: #ffffff; color: #1b1b1b; }}
/* the Mac style: Safari's Favourites on Liquid Glass */
body.mac main {{ padding: 28px 30px 30px; border-radius: 28px; background: rgba(40,40,46,.28); width: min(820px, 92vw);
                 backdrop-filter: blur(40px) saturate(1.6); border: 1px solid rgba(255,255,255,.18);
                 box-shadow: inset 0 1px 0 rgba(255,255,255,.25), 0 20px 60px rgba(0,0,0,.35); }}
body.mac #tiles::before {{ content: "Favourites"; grid-column: 1 / -1; font-weight: 700; font-size: 20px; }}
body.mac .tile {{ background: transparent; border: none; backdrop-filter: none; }}
body.mac .tile .ic {{ width: 64px; height: 64px; border-radius: 16px; box-shadow: inset 0 1px 0 rgba(255,255,255,.35);
                      background: linear-gradient(160deg, rgba(255,255,255,.35), rgba(255,255,255,.08)); }}
body.mac .tile .ic img {{ width: 40px; height: 40px; }}
body.mac #q {{ border-radius: 12px; }}
/* the Retro style: Windows 98 */
body.retro #q, body.retro .tile, body.retro #bubble {{ border-radius: 0; background: #c0c0c0; color: #000; backdrop-filter: none;
  border: 2px outset #fff; box-shadow: none; }}
body.retro #q {{ border-style: inset; background: #fff; }}
body.retro .tile .ic {{ border-radius: 0; }}
</style></head>
<body class="{style}">
<main>
  <div style="text-align:center"><div id="clock">--:--</div></div>
  <div id="date"></div>
  <form id="f" action="{html.escape(eng_url.split('?')[0])}" autocomplete="off">
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>
    <input id="q" autofocus placeholder="Search with {html.escape(eng_name)} or type a web address">
  </form>
  <div id="tiles"></div>
</main>
<div id="axo"><img src="file://{html.escape(axo)}" alt=""><div id="bubble"></div></div>
<div id="engine">Searching with {html.escape(eng_name)}</div>
<script>
const ENGINE = {json.dumps(eng_url)}, NAME = {json.dumps(name)}, TIPS = {tips}, DEFAULT_TILES = {tiles};
const pad = n => String(n).padStart(2, "0");
function tick() {{
  const d = new Date();
  document.getElementById("clock").textContent = d.toLocaleTimeString([], {{hour: "numeric", minute: "2-digit"}}).replace(/\\s?[AP]M$/i, "");
  document.getElementById("date").textContent = d.toLocaleDateString([], {{weekday: "long", month: "long", day: "numeric"}});
}}
tick(); setInterval(tick, 1000);
const h = new Date().getHours();
const hello = (h < 5 ? "Up late" : h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening") + (NAME ? ", " + NAME : "") + "!";
document.getElementById("bubble").innerHTML = "<b>" + hello + "</b><br>" + TIPS[Math.floor(Math.random() * TIPS.length)];
document.getElementById("f").addEventListener("submit", e => {{
  e.preventDefault();
  const v = document.getElementById("q").value.trim();
  if (!v) return;
  const web = /^(https?:\\/\\/)?[\\w-]+(\\.[\\w-]+)+(:\\d+)?(\\/\\S*)?$/.test(v) && !/\\s/.test(v);
  location.href = web ? (/^https?:/.test(v) ? v : "https://" + v) : ENGINE.replace("{{q}}", encodeURIComponent(v));
}});
function load() {{ try {{ return JSON.parse(localStorage.getItem("auxo-tiles")) || DEFAULT_TILES; }} catch (e) {{ return DEFAULT_TILES; }} }}
function save(t) {{ try {{ localStorage.setItem("auxo-tiles", JSON.stringify(t)); }} catch (e) {{}} }}
function draw() {{
  const box = document.getElementById("tiles"), tiles = load();
  box.innerHTML = "";
  tiles.forEach((t, i) => {{
    const a = document.createElement("a");
    a.className = "tile"; a.href = t.url; a.title = t.url;
    const host = (() => {{ try {{ return new URL(t.url).origin; }} catch (e) {{ return ""; }} }})();
    a.innerHTML = '<div class="ic">' + (t.name[0] || "?").toUpperCase() + '</div><span></span>';
    a.querySelector("span").textContent = t.name;
    if (host) {{
      const img = new Image();
      img.onload = () => {{ const ic = a.querySelector(".ic"); ic.textContent = ""; ic.appendChild(img); }};
      img.src = host + "/favicon.ico";
    }}
    a.addEventListener("contextmenu", e => {{
      e.preventDefault();
      if (confirm("Remove " + t.name + " from your shortcuts?")) {{ tiles.splice(i, 1); save(tiles); draw(); }}
    }});
    box.appendChild(a);
  }});
  const add = document.createElement("a");
  add.className = "tile add"; add.href = "#"; add.innerHTML = '<div class="ic">+</div><span>Add</span>';
  add.addEventListener("click", e => {{
    e.preventDefault();
    let url = prompt("Web address for the new shortcut:");
    if (!url) return;
    if (!/^https?:/.test(url)) url = "https://" + url;
    const name = prompt("Its name:", new URL(url).hostname.replace(/^www\\./, "")) || url;
    tiles.push({{name, url}}); save(tiles); draw();
  }});
  box.appendChild(add);
}}
draw();
</script>
</body></html>
"""


def profile_dir(home):
    return os.path.join(home, PROFILE)


def write_profile(home, p, write_file=None, style=None, wallpaper=None, glass=None, name=""):
    """Make (or refresh) the Auxo Browser profile: your style, accent, start page and search. Returns its folder."""
    d = profile_dir(home)
    settings = load_settings(home)
    style = style or style_of(home)

    def w(path, text):
        if write_file:
            write_file(path, text)
        else:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write(text)
    start = f"{d}/auxo-start/index.html"
    w(start, start_page(p, style, wallpaper, settings, name))
    w(f"{d}/user.js", user_js(settings, style, f"file://{start}", glass=bool(glass) and style == "mac"))
    w(f"{d}/chrome/userChrome.css", user_chrome(p, style, glass if style == "mac" else None))
    w(f"{d}/chrome/userContent.css", user_content(p))
    for own in ("userChrome-user.css", "userContent-user.css"):     # yours: never overwritten
        if not os.path.exists(f"{d}/chrome/{own}"):
            w(f"{d}/chrome/{own}", "/* your own rules for the Auxo Browser */\n")
    return d


def desktop(home):
    """What the browser dresses for: {wallpaper, glass (the Liquid Glass see-through, Mac style on Hyprland), name}."""
    out = {"wallpaper": None, "glass": None, "name": ""}
    try:
        import auxo_look
        import auxo_theme
        look = auxo_look.load(home)
        look["_home"] = home
        out["wallpaper"] = auxo_look.wallpaper(look, auxo_theme.current())
    except Exception:
        pass
    try:
        import auxo_ui
        g = auxo_ui.mac_glass()
        out["glass"] = g and g["alpha"]
    except Exception:
        pass
    try:
        import pwd
        me = pwd.getpwuid(os.getuid())
        out["name"] = ((me.pw_gecos.split(",")[0] or me.pw_name).split() or [""])[0]
    except (KeyError, ImportError):
        pass
    return out


def refresh_theme(home, p, write_file=None):
    """Called when the accent changes: only for people who have used the browser already."""
    if os.path.isdir(profile_dir(home)):
        write_profile(home, p, write_file, **desktop(home))
        return True
    return False


# ── system-wide: every Firefox on Auxo is Auxo Browser ────────────────────────────────────────
# Firefox reads defaults/pref/*.js at start; general.config.filename points it at auxo.cfg, which
# runs with full rights: it locks the telemetry switches (so nothing, not even about:config or
# another profile, turns them back on) and names the windows "Auxo Browser".
FIREFOX_DIR = "/usr/lib/firefox"
AUTOCONFIG_JS = """// Auxo Browser: load auxo.cfg (installed by auxo-tools)
pref("general.config.filename", "auxo.cfg");
pref("general.config.obscure_value", 0);
pref("general.config.sandbox_enabled", false);
"""
LOCKED = {
    # telemetry, studies, experiments and crash reports: off, for good
    "toolkit.telemetry.enabled": False, "toolkit.telemetry.unified": False, "toolkit.telemetry.archive.enabled": False,
    "toolkit.telemetry.server": "data:,", "toolkit.telemetry.newProfilePing.enabled": False,
    "toolkit.telemetry.shutdownPingSender.enabled": False, "toolkit.telemetry.updatePing.enabled": False,
    "toolkit.telemetry.bhrPing.enabled": False, "toolkit.telemetry.firstShutdownPing.enabled": False,
    "toolkit.telemetry.coverage.opt-out": True, "toolkit.coverage.opt-out": True, "toolkit.coverage.endpoint.base": "",
    "datareporting.healthreport.uploadEnabled": False, "datareporting.policy.dataSubmissionEnabled": False,
    "datareporting.usage.uploadEnabled": False,
    "app.shield.optoutstudies.enabled": False, "app.normandy.enabled": False, "app.normandy.api_url": "",
    "messaging-system.rsexperimentloader.enabled": False, "nimbus.rollouts.enabled": False,
    "breakpad.reportURL": "", "browser.tabs.crashReporting.sendReport": False,
    "browser.crashReports.unsubmittedCheck.autoSubmit2": False,
    "browser.ping-centre.telemetry": False, "browser.newtabpage.activity-stream.feeds.telemetry": False,
    "browser.newtabpage.activity-stream.telemetry": False, "browser.urlbar.eventTelemetry.enabled": False,
    "dom.private-attribution.submission.enabled": False, "browser.discovery.enabled": False,
    "extensions.webcompat-reporter.enabled": False, "browser.newtabpage.activity-stream.showSponsored": False,
    "browser.newtabpage.activity-stream.showSponsoredTopSites": False,
    "browser.urlbar.suggest.quicksuggest.sponsored": False, "extensions.pocket.enabled": False,
    "app.update.auto": False,                              # xbps updates it (auxo-update)
}


def auxo_cfg():
    lines = ["// Auxo Browser (auxo-tools): Firefox with no telemetry, named Auxo Browser. Don't edit: it's replaced on update.",
             "// The first line of this file is skipped by Firefox, so it's a comment."]
    for k, v in LOCKED.items():
        lines.append(f"lockPref({json.dumps(k)}, {json.dumps(v)});")
    lines.append("""
// the Auxo start page in new tabs (auxo-browser sets auxo.newtab.url in the Auxo profile)
try {
  const url = Services.prefs.getStringPref("auxo.newtab.url", "");
  if (url) {
    const { AboutNewTab } = ChromeUtils.importESModule("resource:///modules/AboutNewTab.sys.mjs");
    AboutNewTab.newTabURL = url;
  }
} catch (e) {}

// the search engine you picked (auxo.search.name / .url; ones Firefox doesn't have are added). Firefox's
// search service is ready once the first window is up, so this waits for it. (Newer Firefox keeps it in a
// module; older ones in Services.search.)
try {
  const name = Services.prefs.getStringPref("auxo.search.name", "");
  const url = Services.prefs.getStringPref("auxo.search.url", "");
  if (name) {
    const pick = async () => {
      let search = null;
      try {
        search = ChromeUtils.importESModule("moz-src:///toolkit/components/search/SearchService.sys.mjs").SearchService;
      } catch (e) { search = Services.search; }
      await search.init();
      let engine = search.getEngineByName(name);
      if (!engine && url) {
        try { await search.addUserEngine({ name: name, url: url.replace("{q}", "{searchTerms}") }); }
        catch (e) { try { await search.addUserEngine(name, url.replace("{q}", "%s"), ""); } catch (e2) {} }
        engine = search.getEngineByName(name);
      }
      if (engine) {
        const why = (search.CHANGE_REASON && search.CHANGE_REASON.USER) || Ci.nsISearchService.CHANGE_REASON_UNKNOWN;
        await search.setDefault(engine, why);
        await search.setDefaultPrivate(engine, why);
      }
    };
    let done = false;
    Services.obs.addObserver(() => { if (!done) { done = true; pick().catch(() => {}); } }, "browser-delayed-startup-finished");
  }
} catch (e) {}

// every window says Auxo Browser, not Mozilla Firefox
try {
  const NAME = "Auxo Browser";
  const rename = win => {
    try {
      const root = win.document.documentElement;
      if (root.getAttribute("windowtype") !== "navigator:browser") return;
      for (const [attr, text] of [["data-title-default", NAME], ["data-title-private", NAME + " (private)"],
                                  ["data-content-title-default", "CONTENTTITLE \u2014 " + NAME],
                                  ["data-content-title-private", "CONTENTTITLE \u2014 " + NAME + " (private)"]]) {
        root.setAttribute(attr, text);
      }
      root.removeAttribute("data-l10n-id");
      if (win.gBrowser && win.gBrowser.updateTitlebar) win.gBrowser.updateTitlebar();
    } catch (e) {}
  };
  Services.obs.addObserver(subject => rename(subject), "browser-delayed-startup-finished");
} catch (e) {}
""")
    return "\n".join(lines) + "\n"


FIREFOX_ENTRY = """[Desktop Entry]
# Auxo hides plain Firefox: it opens Auxo Browser (the same Firefox, with Auxo's profile)
Type=Application
Name=Firefox
Exec=auxo-browser %u
Icon=auxo-browser
NoDisplay=true
MimeType=text/html;x-scheme-handler/http;x-scheme-handler/https;
"""
FIREFOX_WRAPPER = """#!/bin/sh
# Auxo: `firefox` opens Auxo Browser (the real binary is /usr/lib/firefox/firefox)
exec auxo-browser "$@"
"""
