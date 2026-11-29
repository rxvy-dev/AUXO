"""Axo reads your build errors (from Aether) and says what they probably mean, in one line.

  explain(msg, lang="")       one problem's message → a short tip, or None if Axo has nothing to add
  build_tip(event, src)       an Aether "task" event → (mood, text) for Axo to say, or None
  lint_tip(event, seen)       an Aether "diagnostics" event → a code tip (new warnings only), or None

Everything here works offline. With Auxo AI on, bin/auxo-axo asks the model too, for errors Axo
doesn't know (ai_prompt builds the question).
"""
import os
import re

# where the C standard library keeps things (the usual "forgot the #include")
HEADERS = {
    "stdio.h": "printf scanf puts putchar getchar fopen fclose fprintf fscanf fgets fputs sprintf snprintf perror "
               "fread fwrite fseek ftell rewind getline remove rename EOF stdin stdout stderr FILE NULL",
    "stdlib.h": "malloc calloc realloc free exit atoi atof atol strtol strtod rand srand abs qsort bsearch system "
                "getenv EXIT_SUCCESS EXIT_FAILURE",
    "string.h": "strlen strcpy strncpy strcat strncat strcmp strncmp strchr strrchr strstr strtok memset memcpy "
                "memmove memcmp strdup",
    "math.h": "sqrt pow sin cos tan atan atan2 floor ceil round fabs log log10 exp fmod hypot M_PI",
    "stdbool.h": "bool true false",
    "ctype.h": "isalpha isdigit isspace isupper islower toupper tolower isalnum ispunct",
    "time.h": "time clock difftime localtime strftime time_t clock_t CLOCKS_PER_SEC",
    "unistd.h": "sleep usleep read write close fork getpid access",
    "stdint.h": "int8_t int16_t int32_t int64_t uint8_t uint16_t uint32_t uint64_t",
    "assert.h": "assert",
    "pthread.h": "pthread_create pthread_join pthread_mutex_lock pthread_mutex_unlock pthread_t",
}
HEADER_OF = {name: h for h, names in HEADERS.items() for name in names.split()}
CPP_STD = {"cout": "iostream", "cin": "iostream", "endl": "iostream", "cerr": "iostream", "string": "string",
           "vector": "vector", "map": "map", "unordered_map": "unordered_map", "set": "set", "sort": "algorithm",
           "max": "algorithm", "min": "algorithm", "swap": "utility", "make_pair": "utility", "pair": "utility",
           "unique_ptr": "memory", "shared_ptr": "memory", "make_unique": "memory", "thread": "thread",
           "function": "functional", "getline": "string", "to_string": "string", "stoi": "string"}
LINK_LIBS = {"m": "sqrt pow sin cos tan floor ceil round log exp fmod atan2 hypot",
             "pthread": "pthread_create pthread_join", "ncurses": "initscr endwin printw refresh getch mvprintw",
             "SDL2": "SDL_Init SDL_CreateWindow SDL_Quit"}
LIB_OF = {name: lib for lib, names in LINK_LIBS.items() for name in names.split()}

Q = r"[‘’'`\"]"          # gcc uses ‘ ’, clang ' ', rustc `
NQ = r"[^‘’'`\"]+"


def _name(m, i=1):
    return m.group(i).strip()


def _c(msg, lang):
    m = re.search(rf"implicit declaration of function {Q}({NQ}){Q}", msg)
    if m:
        f = _name(m)
        if f in HEADER_OF:
            return f"{f}() lives in <{HEADER_OF[f]}>. Add #include <{HEADER_OF[f]}> at the top."
        return f"{f}() is used before C knows about it. Declare it above main, or include its header."
    m = re.search(rf"(?:{Q}({NQ}){Q} undeclared|use of undeclared identifier {Q}({NQ}){Q}|"
                  rf"{Q}({NQ}){Q} was not declared in this scope|unknown type name {Q}({NQ}){Q})", msg)
    if m:
        name = next(g for g in m.groups() if g).strip()
        if lang.startswith("cpp") or "was not declared in this scope" in msg:
            base = name.split("::")[-1]
            if base in CPP_STD:
                return f"{base} is in the standard library: #include <{CPP_STD[base]}> and write std::{base}."
        if name in HEADER_OF:
            return f"{name} comes from <{HEADER_OF[name]}>. Add #include <{HEADER_OF[name]}> at the top."
        return f"Nothing called {name} exists here. A typo, or it's declared further down (or in a block that ended)."
    m = re.search(rf"undefined reference to {Q}({NQ}){Q}", msg)
    if m:
        f = _name(m)
        if f in LIB_OF:
            return f"{f} is in the {LIB_OF[f]} library: add -l{LIB_OF[f]} to the compile command."
        if f == "main":
            return "There's no main(). Every C program needs one: int main(void) { … }"
        return f"{f} is declared but never written (or its .c file isn't in the build)."
    if re.search(r"expected [‘'`]?;[’'`]? (before|after|at end)", msg):
        return "A ; is missing, usually at the end of the line before this one."
    if re.search(r"expected [‘'`]?\}[’'`]? at end of input|expected declaration or statement at end of input", msg):
        return "A { is never closed. Count your braces: the missing } is somewhere above."
    if re.search(r"expected [‘'`]?\)[’'`]?", msg):
        return "A ( is never closed on this line."
    m = re.search(rf"unused variable {Q}({NQ}){Q}", msg)
    if m:
        return f"{_name(m)} is never used. Use it or remove it."
    m = re.search(rf"unused parameter {Q}({NQ}){Q}", msg)
    if m:
        return f"The parameter {_name(m)} is never used. Fine if that's on purpose: (void){_name(m)}; silences it."
    if "control reaches end of non-void function" in msg or "non-void function does not return a value" in msg:
        return "This function promises a value but can reach the end without a return."
    m = re.search(rf"format {Q}(%\w+){Q} expects (?:an )?argument of type {Q}({NQ}){Q}, but argument \d+ has type {Q}({NQ}){Q}",
                  msg)
    if m:
        return f"{m.group(1)} wants {m.group(2)}, but you gave it {m.group(3)}. Change the % code or the value."
    if "may be used uninitialized" in msg or "is uninitialized when used" in msg:
        return "This variable is read before it's given a value. Set it when you declare it."
    if "makes pointer from integer without a cast" in msg or "makes integer from pointer" in msg:
        return "A number and a pointer got mixed up. Did you forget a & or a *?"
    if "incompatible pointer type" in msg:
        return "The pointer types don't match: check the * and & on this line."
    if "comparison between pointer and integer" in msg:
        return "Comparing a pointer to a number. For a character use 'a' (single quotes), not \"a\"."
    if "suggest parentheses around assignment used as truth value" in msg:
        return "= assigns, == compares. In an if you almost always want ==."
    if re.search(r"array subscript .* (is )?(above|outside) array bounds", msg):
        return "This reads past the end of the array. Arrays start at 0, so the last one is size - 1."
    if "segmentation fault" in msg.lower() or "core dumped" in msg.lower():
        return "Segfault: a bad pointer, or reading past an array. Debug (F5) stops on the exact line."
    m = re.search(rf"fatal error: ({NQ}\.h): No such file or directory", msg)
    if m:
        return f"{_name(m)} isn't installed. Find its package: xbps-query -Rs {_name(m).split('/')[-1][:-2]}"
    return None


def _python(msg):
    m = re.search(r"NameError: name '([^']+)' is not defined", msg)
    if m:
        return f"Python doesn't know {m.group(1)}. A typo, a missing import, or it's defined further down."
    m = re.search(r"ModuleNotFoundError: No module named '([^']+)'", msg)
    if m:
        mod = m.group(1).split(".")[0]
        return f"{mod} isn't installed. Try: sudo xbps-install python3-{mod}  (or pip install --user {mod} in a venv)"
    if "IndentationError" in msg or "TabError" in msg:
        return "The spaces at the start of a line are off. Python uses them for blocks: line them up."
    if re.search(r"SyntaxError: expected ':'", msg):
        return "A : is missing at the end of an if, for, while, def or class line."
    if "SyntaxError: '(' was never closed" in msg or "SyntaxError: unexpected EOF" in msg:
        return "A bracket is opened and never closed."
    if "can only concatenate str" in msg or "unsupported operand type(s) for +: 'int' and 'str'" in msg:
        return "Text and a number can't be added. Use str(n), or an f-string: f\"score: {n}\"."
    if "list index out of range" in msg:
        return "That index is past the end of the list. The last one is len(lst) - 1."
    m = re.search(r"KeyError: (.+)", msg)
    if m:
        return f"There's no {m.group(1).strip()} in that dict. Use d.get(key) to get None instead of an error."
    m = re.search(r"AttributeError: 'NoneType' object has no attribute '([^']+)'", msg)
    if m:
        return f"Something is None where you expected an object. Check what returned it before .{m.group(1)}."
    if "ZeroDivisionError" in msg:
        return "Dividing by zero. Check the number is not 0 first."
    if "SyntaxError" in msg:
        return "Python can't read this line. Look for a missing bracket, quote or : just before it."
    return None


def _rust(msg):
    m = re.search(r"cannot find (?:value|function|type|macro) `([^`]+)`", msg)
    if m:
        return f"Rust can't find {m.group(1)}. A typo, or it needs a `use` at the top."
    if "mismatched types" in msg:
        return "The types don't match. Rust doesn't convert for you: try .into(), as, or .to_string()."
    if "borrow of moved value" in msg or "value used here after move" in msg:
        return "That value was moved away already. Borrow it with & instead, or .clone() it."
    if "cannot borrow" in msg and "as mutable" in msg:
        return "It needs to be mutable: let mut name = …"
    m = re.search(r"unused variable: `([^`]+)`", msg)
    if m:
        return f"{m.group(1)} is never used. Prefix it with _ (_{m.group(1)}) if that's on purpose."
    return None


def _js(msg):
    m = re.search(r"ReferenceError: (\w+) is not defined", msg)
    if m:
        return f"{m.group(1)} doesn't exist here. A typo, or it's declared later or in another scope."
    if re.search(r"Cannot read propert(y|ies) of (undefined|null)", msg):
        return "Something is undefined. The element or value you're reading from isn't there (yet)."
    if "Unexpected token" in msg:
        return "JavaScript can't read this. Look for a missing bracket, comma or quote."
    return None


def _go(msg):
    m = re.search(r'"([^"]+)" imported and not used', msg)
    if m:
        return f"Go won't build with unused imports: remove \"{m.group(1)}\"."
    m = re.search(r"declared and not used: (\w+)|(\w+) declared (and|but) not used", msg)
    if m:
        return f"Go won't build with unused variables: use {next(g for g in m.groups() if g)} or remove it."
    return None


LANG_OF_EXT = {".c": "c", ".h": "c", ".cpp": "cpp", ".cc": "cpp", ".cxx": "cpp", ".hpp": "cpp", ".py": "python",
               ".rs": "rust", ".js": "js", ".mjs": "js", ".ts": "js", ".go": "go"}


def lang_of(path):
    return LANG_OF_EXT.get(os.path.splitext(path or "")[1].lower(), "")


def explain(msg, lang=""):
    """A short tip for one problem message, or None."""
    lang = (lang or "").lower()
    for f in ({"python": (_python,), "rust": (_rust,), "js": (_js,), "javascript": (_js,), "go": (_go,)}.get(lang)
              or (lambda m: _c(m, lang), _python, _rust, _js, _go)):
        tip = f(msg)
        if tip:
            return tip
    return None


def _where(p):
    return f"{os.path.basename(p.get('path') or '')}:{p.get('line')}" if p.get("path") else ""


def build_tip(ev, last_ok=None):
    """What Axo says about a finished Aether task. last_ok: how the previous one went (None: unknown)."""
    probs = ev.get("problems") or []
    errors = [p for p in probs if p.get("sev") == "error"] or probs
    if ev.get("ok"):
        if last_ok is False:
            return "celebrate", "Fixed it! It builds now."
        warns = [p for p in probs if p.get("sev") == "warning"]
        if warns:
            tip = explain(warns[0].get("msg", ""), lang_of(warns[0].get("path")))
            if tip:
                return "think", f"It works! One thing at {_where(warns[0])}: {tip}"
        return None
    if errors:
        p = errors[0]
        tip = explain(p.get("msg", ""), lang_of(p.get("path")))
        more = f" (+{len(errors) - 1} more)" if len(errors) > 1 else ""
        if tip:
            return "oops", f"{_where(p)}: {tip}{more}"
        return "oops", f"{_where(p)}: {p.get('msg', '')[:140]}{more}"
    # failed with no problem lines: a crash or a runtime error at the end of the output
    tail = "\n".join(ev.get("tail") or [])
    for line in reversed(ev.get("tail") or []):
        tip = explain(line)
        if tip:
            return "oops", tip
    if "Traceback" in tail:
        last = [ln for ln in ev.get("tail") or [] if ln.strip()]
        return "oops", f"Python stopped: {last[-1].strip()[:140] if last else 'see the output'}"
    return "oops", f"{ev.get('label') or 'That'} didn't work. The output panel says why."


def lint_tip(ev, seen):
    """A tip for a problem the editor just found while you type (each one once). seen: a set, kept by the caller."""
    for p in ev.get("problems") or []:
        key = (p.get("path"), p.get("msg"))
        if key in seen:
            continue
        seen.add(key)
        tip = explain(p.get("msg", ""), ev.get("lang") or lang_of(p.get("path")))
        if tip:
            return f"{_where(p)}: {tip}"
    return None


def ai_prompt(ev, source_lines=None):
    """The question for Auxo AI about a failed build (only used when AI is on)."""
    probs = ev.get("problems") or []
    first = (probs or [{}])[0]
    code = ""
    if source_lines:
        code = "\nThe code around it:\n" + "\n".join(source_lines)
    return ("A beginner's program failed to build or run. In ONE short sentence (under 30 words), say what's wrong "
            "and how to fix it. No preamble.\n"
            f"Error: {first.get('msg') or ' / '.join((ev.get('tail') or [])[-6:])}\n"
            f"File: {os.path.basename(first.get('path') or '')} line {first.get('line', '?')}{code}")
