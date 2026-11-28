#!/usr/bin/env python3
"""Auxo Files: the file operations (trash, restore, copy, move, never overwrite) and the window
(navigate, search, copy/paste, new folder, trash view), offscreen in a throwaway home."""
import importlib.machinery
import importlib.util
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = f"{HERE}/packages/auxo-tools/files"
home = tempfile.mkdtemp(prefix="auxo-files-")
os.environ.update(HOME=home, QT_QPA_PLATFORM="offscreen", AUXO_LIB=f"{PKG}/lib", XDG_DATA_HOME=f"{home}/.local/share")
for d in ("Documents", "Downloads", "Pictures", "Projects/auxo"):
    os.makedirs(f"{home}/{d}")
for f, text in (("notes.txt", "hi"), ("Documents/plan.md", "# plan"), ("Projects/auxo/main.c", "int main(){}"),
                (".secret", "x")):
    open(f"{home}/{f}", "w").write(text)

passed = failed = 0


def check(name, ok):
    global passed, failed
    print(("  \033[32m✓\033[0m " if ok else "  \033[31m✗\033[0m ") + name)
    passed, failed = passed + bool(ok), failed + (not ok)


loader = importlib.machinery.SourceFileLoader("auxo_files", f"{PKG}/bin/auxo-files")
spec = importlib.util.spec_from_loader("auxo_files", loader)
F = importlib.util.module_from_spec(spec)
loader.exec_module(F)

print("▲ file operations")
check("never overwrite: name (2), name (3)", F.unique(home, "notes.txt") == "notes (2).txt"
      and F.unique(home, "Documents") == "Documents (2)")
out = F.copy_into([f"{home}/notes.txt", f"{home}/Projects"], f"{home}/Downloads")
check("copy files and folders", os.path.exists(f"{home}/Downloads/notes.txt")
      and os.path.exists(f"{home}/Downloads/Projects/auxo/main.c") and os.path.exists(f"{home}/notes.txt") and len(out) == 2)
F.copy_into([f"{home}/notes.txt"], f"{home}/Downloads")
check("copying again makes a numbered copy", os.path.exists(f"{home}/Downloads/notes (2).txt"))
F.copy_into([f"{home}/Downloads/notes (2).txt"], f"{home}/Documents", move=True)
check("move", os.path.exists(f"{home}/Documents/notes (2).txt") and not os.path.exists(f"{home}/Downloads/notes (2).txt"))
try:
    F.copy_into([f"{home}/Projects"], f"{home}/Projects/auxo")
    check("a folder can't go inside itself", False)
except OSError:
    check("a folder can't go inside itself", True)
name = F.trash(f"{home}/Downloads/notes.txt")
info = open(f"{home}/.local/share/Trash/info/{name}.trashinfo").read()
check("trash: FreeDesktop layout (files/ + info/ with the original path)",
      os.path.exists(f"{home}/.local/share/Trash/files/{name}") and f"Path={home}/Downloads/notes.txt" in info
      and not os.path.exists(f"{home}/Downloads/notes.txt"))
dest = F.restore(name)
check("restore puts it back where it was", dest == f"{home}/Downloads/notes.txt" and os.path.exists(dest)
      and not os.path.exists(f"{home}/.local/share/Trash/info/{name}.trashinfo"))
check("sidebar: home folders, Trash, file system", [p for _i, _l, p in F.places()][:1] == [home]
      and "trash://" in [p for _i, _l, p in F.places()] and F.places()[-1][2] == "/")

print("▲ the window")
from PyQt6.QtWidgets import QApplication  # noqa: E402
app = QApplication.instance() or QApplication([])


def spin(t=0.4):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(0.02)


w = F.Files(home)
w.show()
spin(0.8)
names = sorted(w.proxy.data(w.proxy.index(r, 0, w.grid.rootIndex())) for r in range(w.proxy.rowCount(w.grid.rootIndex())))
check("lists the folder, folders first, hidden files hidden", names and ".secret" not in names and "Documents" in names)
first = w.proxy.data(w.proxy.index(0, 0, w.grid.rootIndex()))
check("folders come first", os.path.isdir(os.path.join(home, first)))
w.toggle_hidden()
spin()
check("Ctrl+H shows hidden files", any(w.proxy.data(w.proxy.index(r, 0, w.grid.rootIndex())) == ".secret"
                                       for r in range(w.proxy.rowCount(w.grid.rootIndex()))))
w.toggle_hidden()
w.go(f"{home}/Documents")
spin()
check("open a folder: path pieces + title", w.cwd == f"{home}/Documents" and "Documents" in w.windowTitle())
w.back()
spin()
check("back", w.cwd == home)
w.forward()
spin()
check("forward", w.cwd == f"{home}/Documents")
w.up()
spin()
check("up", w.cwd == home)
w.search.setText("note")
spin()
check("search as you type filters the folder", w.proxy.rowCount(w.grid.rootIndex()) == 1)
w.search.setText("main")
w.deep_search()
check("Enter searches every folder below", w.results.count() >= 1
      and any("main.c" in w.results.item(i).text() for i in range(w.results.count())))
w.search.clear()
w.go(home)
spin()
w.clip, w.clip_cut = [f"{home}/notes.txt"], False
from PyQt6.QtGui import QClipboard  # noqa: E402,F401
app.clipboard().clear()
w.go(f"{home}/Pictures")
spin()
w.paste()
spin(1.0)
check("paste copies into the open folder (in the background)", os.path.exists(f"{home}/Pictures/notes.txt"))
F.QInputDialog.getText = staticmethod(lambda *a, **k: ("Wallpapers", True))
w.new_folder()
spin()
check("new folder", os.path.isdir(f"{home}/Pictures/Wallpapers"))
w.go("trash://")
spin()
check("Trash view lists trashed files", w.views.currentWidget() is w.trash_view and w.trash_bar.isVisible())
os.makedirs(f"{home}/Empty")
w.go(f"{home}/Empty")
spin(0.6)
check("an empty folder shows Axo napping", w.empty.isVisible() and "empty" in w.empty_text.text())
w.go(home)
spin(0.6)
check("Axo leaves when there are files", not w.empty.isVisible())
w.set_view(1)
w.go(home)
spin()
check("list view (Ctrl+2) keeps working", w.views.currentWidget() is w.list)

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
