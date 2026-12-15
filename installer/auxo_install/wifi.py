"""Wi-Fi for the installer: NetworkManager through nmcli, and nothing else.

5.10.5: "Connect to Wi-Fi…" used to open nm-connection-editor (a settings editor, not a list of networks)
or a terminal with nmtui, which beginners found baffling. The installer now shows the networks itself.
This module is the plain part: the commands, and reading what nmcli prints.
"""
import re

NMCLI = "nmcli"

# what we run (the window runs them with QProcess, so it never freezes)
DEVICES = [NMCLI, "-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device"]
RADIO_ON = [NMCLI, "radio", "wifi", "on"]


def scan_cmd(rescan=True):
    """The networks in range. rescan=False reuses the last scan (quick, for the list's own refresh)."""
    return [NMCLI, "-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "device", "wifi", "list",
            "--rescan", "yes" if rescan else "no"]


def connect_cmd(ssid, password=None, hidden=False):
    argv = [NMCLI, "--wait", "45", "device", "wifi", "connect", ssid]
    if password:
        argv += ["password", password]
    if hidden:
        argv += ["hidden", "yes"]
    return argv


def forget_cmd(ssid):
    return [NMCLI, "connection", "delete", "id", ssid]


def split_terse(line):
    """nmcli -t separates fields with ':' and escapes ':' and '\\' inside them with a backslash."""
    out, cur, esc = [], [], False
    for ch in line:
        if esc:
            cur.append(ch)
            esc = False
        elif ch == "\\":
            esc = True
        elif ch == ":":
            out.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    out.append("".join(cur))
    return out


def parse_networks(text):
    """[{ssid, signal, secure, enterprise, active}], one per name (the strongest access point), the one
    you're on first, then by signal. Hidden networks (no name) are left out: "Other network…" is for them."""
    nets = {}
    for line in text.splitlines():
        f = split_terse(line)
        if len(f) < 4 or not f[1].strip():
            continue
        sec = f[3].strip()
        n = {"ssid": f[1], "signal": int(f[2]) if f[2].strip().isdigit() else 0,
             "secure": bool(sec) and sec != "--", "enterprise": "802.1X" in sec,
             "active": f[0].strip() == "*"}
        old = nets.get(n["ssid"])
        if old is None or n["signal"] > old["signal"]:
            n["active"] = n["active"] or bool(old and old["active"])
            nets[n["ssid"]] = n
        elif n["active"]:
            old["active"] = True
    return sorted(nets.values(), key=lambda n: (not n["active"], -n["signal"], n["ssid"].lower()))


def parse_devices(text):
    """{"wifi": [names of Wi-Fi adapters], "wifi_on": the network a Wi-Fi adapter is on (or None),
    "wired": True when a cable is connected}. A USB adapter plugged in later shows up here."""
    out = {"wifi": [], "wifi_on": None, "wired": False}
    for line in text.splitlines():
        f = split_terse(line)
        if len(f) < 4:
            continue
        dev, typ, state, conn = f[:4]
        if typ == "wifi":
            out["wifi"].append(dev)
            if state.startswith("connected") and conn and conn != "--":
                out["wifi_on"] = out["wifi_on"] or conn
        elif typ == "ethernet" and state.startswith("connected"):
            out["wired"] = True
    return out


def bars(signal):
    """▂▄▆█ with the strength filled in."""
    n = 1 + (signal >= 30) + (signal >= 55) + (signal >= 75)
    return "▂▄▆█"[:n] + "·" * (4 - n)


def explain(output, secure=True):
    """nmcli's error, in plain words."""
    o = output.lower()
    # a wrong password: "Secrets were required, but not provided"; too short: "…psk: property is invalid"
    if "secrets were required" in o or "no secrets" in o or ("psk" in o and "invalid" in o):
        return ("The password didn't work. Check it (capital letters count) and try again."
                if secure else "This network wants a password. Pick it again and type the password.")
    if "no network with ssid" in o or "not found" in o:
        return "That network isn't in range any more. Move closer to the router, or press Scan again."
    if "timeout" in o or "timed out" in o:
        return "The network didn't answer in time. Move closer to the router and try again."
    if "no wi-fi device" in o or "no suitable device" in o:
        return "No Wi-Fi adapter is ready. Plug in a USB Wi-Fi adapter or a network cable."
    if "not authorized" in o or "insufficient privileges" in o:
        return "Auxo wasn't allowed to change the network. Use the network icon in the top bar instead."
    last = [ln for ln in output.strip().splitlines() if ln.strip()]
    return re.sub(r"^Error:\s*", "", last[-1]) if last else "Couldn't connect."
