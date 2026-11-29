"""Sound devices and app volumes for auxo-sound, through pactl (works on PipeWire via
pipewire-pulse). `runner` is swappable so tests can feed fake pactl output."""
import json
import re
import subprocess


def _run(argv, timeout=4):
    try:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""


def _volume(obj):
    """Average volume % of a pactl JSON object (sink/source/sink-input)."""
    vols = []
    for ch in (obj.get("volume") or {}).values():
        m = re.match(r"\s*(\d+)%", str(ch.get("value_percent", "")))
        if m:
            vols.append(int(m.group(1)))
    return round(sum(vols) / len(vols)) if vols else 0


def _nice(name, desc):
    """A friendlier device name: 'Family 17h HD Audio Controller Analog Stereo' → 'Analog Stereo'..."""
    d = desc or name
    d = re.sub(r"^(Built-in Audio|.*?HD Audio Controller|.*?High Definition Audio Controller)\s*", "Built-in ", d)
    return d.strip() or name


def _card_name(card):
    """'Starship/Matisse HD Audio Controller' → 'Built-in audio'; the HDMI-only one on a graphics
    card → 'Graphics card'; USB and the rest keep their names."""
    desc = card.get("properties", {}).get("device.description", "") or card.get("name", "")
    if re.search(r"(HD|High Definition) Audio Controller|^Built-in Audio", desc):
        ports = [p.lower() for p in (card.get("ports") or {})]
        if ports and all("hdmi" in p or "displayport" in p or "iec958" in p for p in ports):
            return "Graphics card"
        return "Built-in audio"
    return desc


class Audio:
    def __init__(self, runner=None):
        self.run = runner or _run

    def _list(self, what):
        rc, out = self.run(["pactl", "--format=json", "list", what])
        try:
            return json.loads(out) if rc == 0 and out.strip() else []
        except ValueError:
            return []

    def _default(self, what):
        rc, out = self.run(["pactl", f"get-default-{what}"])
        return out.strip() if rc == 0 else ""

    def outputs(self):
        default = self._default("sink")
        return [{"name": s["name"], "label": _nice(s["name"], s.get("description")), "volume": _volume(s),
                 "muted": bool(s.get("mute")), "default": s["name"] == default,
                 "headphones": "headphone" in json.dumps(s.get("ports", [])).lower()
                 and "headphone" in str(s.get("active_port", "")).lower()}
                for s in self._list("sinks")]

    def inputs(self):
        default = self._default("source")
        return [{"name": s["name"], "label": _nice(s["name"], s.get("description")), "volume": _volume(s),
                 "muted": bool(s.get("mute")), "default": s["name"] == default}
                for s in self._list("sources") if not s["name"].endswith(".monitor")
                and (s.get("monitor_source") in (None, "", "n/a") or s.get("properties", {}).get("device.class") != "monitor")]

    def apps(self):
        out = []
        for a in self._list("sink-inputs"):
            p = a.get("properties", {})
            name = p.get("application.name") or p.get("media.name") or "App"
            if p.get("application.id") == "org.PulseAudio.pavucontrol":
                continue
            out.append({"index": a["index"], "label": name, "detail": p.get("media.name", ""),
                        "icon": p.get("application.icon_name") or p.get("application.process.binary") or "audio-x-generic",
                        "volume": _volume(a), "muted": bool(a.get("mute"))})
        return out

    # ── devices, the way people think of them ─────────────────────────────────────────────────
    # A sound card has several outputs (speakers, headphones, HDMI 1/2/3…), but only the ones of
    # its current *profile* show up as sinks: HDMI on a graphics card, or the headphone jack, often
    # aren't in the list at all. choices() lists every output (or input) you could pick, across
    # all cards; use() switches the profile, the port and the default for you, and moves what's
    # playing over.
    def cards(self):
        return self._list("cards")

    @staticmethod
    def _owns(card, dev):
        """Is the sink/source `dev` on `card`?"""
        cp, dp = card.get("properties", {}), dev.get("properties", {})
        if cp.get("object.id") and str(cp.get("object.id")) == str(dp.get("device.id", "")):
            return True
        if cp.get("api.alsa.card") and str(cp.get("api.alsa.card")) == str(dp.get("api.alsa.card", dp.get("alsa.card", ""))):
            return True
        tail = card.get("name", "").split(".", 1)[-1]
        return bool(tail) and dev.get("name", "").split(".", 1)[-1].startswith(tail)

    def choices(self, kind="sink"):
        """[{id, label, current, active, card, profile, port, device}], every output (kind "sink")
        or input ("source") you can pick. id is what use() takes."""
        out_dir = kind == "sink"
        devs = [d for d in self._list("sinks" if out_dir else "sources") if not d["name"].endswith(".monitor")
                and (d.get("properties", {}).get("device.class") != "monitor")]
        default = self._default(kind)
        cards = self.cards()
        res, seen = [], set()
        for c in cards:
            cname = _card_name(c)
            profiles = c.get("profiles") or {}
            active = c.get("active_profile", "")
            mine = [d for d in devs if self._owns(c, d)]
            for pname, port in (c.get("ports") or {}).items():
                low = pname.lower()
                is_out = "output" in low or low.startswith("[out]")
                is_in = "input" in low or low.startswith("[in]")
                if is_out != out_dir or (not is_out and not is_in):
                    continue
                if port.get("availability") == "not available":
                    continue                      # nothing plugged in there
                usable = [p for p in port.get("profiles", []) if (profiles.get(p) or {}).get("available", True)
                          and (profiles.get(p) or {}).get("sinks" if out_dir else "sources", 1)]
                if not usable:
                    continue
                # keep the current profile when it has this port; otherwise the best one that does,
                # preferring profiles that also keep the other direction (output+input)
                prof = active if active in usable else max(
                    usable, key=lambda p: ((profiles.get(p) or {}).get("sources" if out_dir else "sinks", 0) > 0,
                                           (profiles.get(p) or {}).get("priority", 0)))
                dev = next((d for d in mine if any(pp.get("name") == pname for pp in d.get("ports", []))), None)
                label = port.get("description") or pname
                cur = bool(dev) and dev["name"] == default and (dev.get("active_port") in (pname, None, ""))
                res.append({"id": f"port|{c['name']}|{prof}|{pname}", "label": f"{label} · {cname}",
                            "current": cur, "active": bool(dev), "card": c["name"], "profile": prof, "port": pname,
                            "device": dev["name"] if dev else "", "type": port.get("type", "")})
                if dev:
                    seen.add(dev["name"])
        # devices that don't belong to a card with ports (Bluetooth on some setups, virtual/null sinks)
        for d in devs:
            if d["name"] in seen:
                continue
            res.append({"id": f"dev|{d['name']}", "label": _nice(d["name"], d.get("description")),
                        "current": d["name"] == default, "active": True, "card": "", "profile": "", "port": "",
                        "device": d["name"], "type": ""})
        # one current at most (a card with two ports on one sink: the active port)
        return res

    def use(self, choice_id, kind="sink", wait=None):
        """Switch to a choice: the card's profile, the port, the default, and move what's playing."""
        import time
        wait = wait or time.sleep
        if choice_id.startswith("dev|"):
            self.set_default(kind, choice_id[4:])
            return choice_id[4:]
        _p, card, prof, port = choice_id.split("|", 3)
        c = next((c for c in self.cards() if c.get("name") == card), None)
        if c and c.get("active_profile") != prof:
            self.run(["pactl", "set-card-profile", card, prof])
        dev = None
        for _ in range(20):                       # the new sink takes a moment to show up
            c = next((c for c in self.cards() if c.get("name") == card), c)
            devs = [d for d in self._list("sinks" if kind == "sink" else "sources") if c and self._owns(c, d)]
            dev = next((d for d in devs if any(pp.get("name") == port for pp in d.get("ports", []))), None)
            if dev:
                break
            wait(0.1)
        if not dev:
            return ""
        if dev.get("active_port") != port:
            self.run(["pactl", f"set-{kind}-port", dev["name"], port])
        self.set_default(kind, dev["name"])
        return dev["name"]

    # ── changes ──
    def set_default(self, kind, name):
        self.run(["pactl", f"set-default-{kind}", name])
        if kind == "sink":                     # move what's playing to the new output too
            for a in self.apps():
                self.run(["pactl", "move-sink-input", str(a["index"]), name])
        else:
            for r in self._list("source-outputs"):
                self.run(["pactl", "move-source-output", str(r["index"]), name])

    def set_volume(self, kind, target, pct):
        cmd = {"sink": "set-sink-volume", "source": "set-source-volume", "app": "set-sink-input-volume"}[kind]
        self.run(["pactl", cmd, str(target), f"{max(0, min(150, int(pct)))}%"])

    def set_mute(self, kind, target, muted):
        cmd = {"sink": "set-sink-mute", "source": "set-source-mute", "app": "set-sink-input-mute"}[kind]
        self.run(["pactl", cmd, str(target), "1" if muted else "0"])
