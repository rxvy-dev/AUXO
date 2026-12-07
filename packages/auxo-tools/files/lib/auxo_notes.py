"""Auxo Notes: notes and a to-do list, kept in one small JSON file
(~/.local/share/auxo/notes.json). The app, the launcher ("note …", "todo …"), Axo and the desktop
widget all use this.
"""
import json
import os
import time
import uuid

PATH = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "auxo", "notes.json")


def load(path=None):
    try:
        data = json.load(open(path or PATH))
        if isinstance(data, dict):
            data.setdefault("notes", [])
            data.setdefault("todos", [])
            return data
    except (OSError, ValueError):
        pass
    return {"notes": [], "todos": []}


def save(data, path=None):
    path = path or PATH
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, path)


def new_id():
    return uuid.uuid4().hex[:10]


def add_note(data, text, title=""):
    text = text.strip()
    title = title.strip() or (text.split("\n", 1)[0][:60] if text else "New note")
    n = {"id": new_id(), "title": title, "text": text, "pinned": False, "updated": time.time()}
    data["notes"].insert(0, n)
    return n


def add_todo(data, text):
    t = {"id": new_id(), "text": text.strip(), "done": False, "added": time.time()}
    data["todos"].append(t)
    return t


def find(items, ident):
    return next((x for x in items if x["id"] == ident), None)


def sorted_notes(data):
    return sorted(data["notes"], key=lambda n: (not n.get("pinned"), -n.get("updated", 0)))


def open_todos(data):
    return [t for t in data["todos"] if not t.get("done")]
