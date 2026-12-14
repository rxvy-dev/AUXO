"""Custom fonts for Auxo (5.10): add any font and use it everywhere.

  add(home, path)          a .ttf / .otf / .ttc file, or a .zip of them (what most font sites give you)
  google(home, name)       any Google Font by name ("Space Grotesk", "JetBrains Mono"), from Google's repo
  families(home)           the fonts you added: {family: [files]}
  installed()              every font on the system, by family
  remove(home, family)     a font you added

They go in ~/.local/share/fonts/auxo/FAMILY/, where every app finds them. Then pick one in Settings →
Look → Fonts, or `auxo-tweak font use ui|mono FAMILY`, and it's the font for the shell, the bar, the
launcher, Auxo's apps, GTK and Qt apps, and (mono) the terminal.
"""
import os
import re
import shutil
import subprocess  # nosec B404: fc-scan and fc-cache, fixed arguments
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile

DIR = ".local/share/fonts/auxo"
EXTS = (".ttf", ".otf", ".ttc", ".otc")
GOOGLE_RAW = os.environ.get("AUXO_GOOGLE_FONTS", "https://raw.githubusercontent.com/google/fonts/main") + "/{lic}/{slug}/"
GOOGLE_LICENSES = ("ofl", "apache", "ufl")


class FontError(Exception):
    pass


def _scan(path):
    """The family names in a font file (fc-scan), or [] if it isn't one."""
    try:
        out = subprocess.run(["fc-scan", "--format", "%{family[0]}\\n", path], capture_output=True, text=True,
                             timeout=20, check=False).stdout  # nosec B603 B607
    except (OSError, subprocess.SubprocessError):
        return []
    return sorted({ln.strip() for ln in out.splitlines() if ln.strip()})


def _safe(name):
    return re.sub(r"[^\w .+-]", "", name).strip()[:64] or "font"


def _refresh(home):
    try:
        subprocess.run(["fc-cache", "-f", os.path.join(home, DIR)], capture_output=True, timeout=120,
                       check=False)  # nosec B603 B607
    except (OSError, subprocess.SubprocessError):
        pass


def _own(home, path):
    """Made by root for you (auxo-tweak with --user): make it yours."""
    try:
        st = os.stat(home)
        for root, dirs, files in os.walk(path):
            for n in [root] + [os.path.join(root, x) for x in dirs + files]:
                os.chown(n, st.st_uid, st.st_gid)
        d = os.path.dirname(path)
        while d.startswith(home) and d != home:
            os.chown(d, st.st_uid, st.st_gid)
            d = os.path.dirname(d)
    except OSError:
        pass


def _install(home, files):
    """Put font files in your fonts folder, one folder per family; → the families added."""
    added = {}
    for f in files:
        fams = _scan(f)
        if not fams:
            continue
        fam = fams[0]
        dest = os.path.join(home, DIR, _safe(fam))
        os.makedirs(dest, exist_ok=True)
        shutil.copy2(f, os.path.join(dest, os.path.basename(f)))
        added.setdefault(fam, []).append(os.path.basename(f))
    if not added:
        raise FontError("no fonts in there (Auxo takes .ttf, .otf, .ttc, or a .zip of them)")
    for fam in added:
        _own(home, os.path.join(home, DIR, _safe(fam)))
    _refresh(home)
    return sorted(added)


def _fonts_in(path, tmp):
    if path.lower().endswith(EXTS):
        return [path]
    if zipfile.is_zipfile(path):
        out = []
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                name = os.path.basename(info.filename)
                if name.lower().endswith(EXTS) and not info.filename.startswith("__MACOSX") and info.file_size < 50_000_000:
                    target = os.path.join(tmp, name)
                    with z.open(info) as src, open(target, "wb") as dst:
                        shutil.copyfileobj(src, dst)
                    out.append(target)
        return out
    return []


def add(home, path):
    """A font file (or a .zip of them, or a web address of either) → the families now installed."""
    with tempfile.TemporaryDirectory() as tmp:
        if re.match(r"https://", path):
            name = os.path.basename(urllib.parse.urlparse(path).path) or "font"
            local = os.path.join(tmp, "download-" + name)
            _get(path, local)
            path = local
        if not os.path.isfile(path):
            raise FontError(f"{path}: no such file")
        files = _fonts_in(path, tmp)
        if not files:
            raise FontError(f"{os.path.basename(path)}: not a font (Auxo takes .ttf, .otf, .ttc, or a .zip of them)")
        return _install(home, files)


def _get(url, dest, limit=60_000_000):
    req = urllib.request.Request(url, headers={"User-Agent": "auxo-fonts", "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=40) as r, open(dest, "wb") as f:  # nosec B310: https only (checked)
        got = 0
        while True:
            chunk = r.read(65536)
            if not chunk:
                break
            got += len(chunk)
            if got > limit:
                raise FontError("that download is too big to be a font")
            f.write(chunk)


def google(home, name):
    """Any Google Font by its name → the families installed. Downloaded from Google's own font repository
    (github.com/google/fonts): free fonts you can use for anything. Its METADATA.pb lists the files."""
    slug = re.sub(r"[^a-z0-9]", "", name.lower())
    if not slug:
        raise FontError("which font? (a Google Fonts name, like \"Space Grotesk\")")
    meta = base = None
    for lic in GOOGLE_LICENSES:
        base = GOOGLE_RAW.format(lic=lic, slug=slug)
        try:
            req = urllib.request.Request(base + "METADATA.pb", headers={"User-Agent": "auxo-fonts"})
            with urllib.request.urlopen(req, timeout=30) as r:  # nosec B310: a fixed https address
                meta = r.read(1_000_000).decode("utf-8", "replace")
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                continue
            raise FontError(f"couldn't reach Google Fonts ({e.code})") from None
        except OSError as e:
            raise FontError(f"couldn't reach Google Fonts (offline?): {e}") from None
    if not meta:
        raise FontError(f"Google Fonts has no font called \"{name}\" (check the spelling on fonts.google.com)")
    names = list(dict.fromkeys(re.findall(r'^\s*filename:\s*"([^"/]+\.(?:ttf|otf))"', meta, re.M)))
    if not names:
        raise FontError(f"\"{name}\" has no font files to download")
    with tempfile.TemporaryDirectory() as tmp:
        files = []
        for n in names[:24]:
            dest = os.path.join(tmp, n)
            _get(base + urllib.parse.quote(n), dest)
            files.append(dest)
        return _install(home, files)


def _font_dirs(root):
    """(name, path, [font files]) for each font you added. Only folders count: fontconfig leaves its own
    files in here (.uuid), and Settings crashed reading one as a folder."""
    try:
        names = sorted(os.listdir(root))
    except OSError:
        return []
    out = []
    for d in names:
        path = os.path.join(root, d)
        if not os.path.isdir(path):
            continue
        try:
            files = sorted(f for f in os.listdir(path) if f.lower().endswith(EXTS))
        except OSError:
            continue
        out.append((d, path, files))
    return out


def families(home):
    """The fonts you added: {family: [files]}."""
    out = {}
    for d, path, files in _font_dirs(os.path.join(home, DIR)):
        if files:
            fams = _scan(os.path.join(path, files[0]))
            out[fams[0] if fams else d] = files
    return out


def installed():
    """Every font family on the system (fc-list)."""
    try:
        out = subprocess.run(["fc-list", "--format", "%{family[0]}\\n"], capture_output=True, text=True,
                             timeout=30, check=False).stdout  # nosec B603 B607
    except (OSError, subprocess.SubprocessError):
        return []
    return sorted({x.strip() for x in out.splitlines() if x.strip()}, key=str.lower)


def remove(home, family):
    """Take out a font you added → its family name, or None if you never added it."""
    root = os.path.join(home, DIR)
    want = family.strip().lower()
    for d, path, files in _font_dirs(root):
        fams = _scan(os.path.join(path, files[0])) if files else []
        if d.lower() == _safe(family).lower() or want in (f.lower() for f in fams):
            shutil.rmtree(path)
            _refresh(home)
            return fams[0] if fams else d
    return None
