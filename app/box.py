"""The family's Box folder, through the Sprite's connector, so `desk` never holds a Box key.

The family is in charge from there. Every sticky note I may put on Dad's screen has a file in "Notes on his screen".
Delete the file and the note comes off, because I look in the folder before every visit. Fetch it back from the bin and
the note may return. Each repair is reported there too, and my notebook is kept up to date.

Nothing a visitor wrote goes in a report, and nor does anything the AI said, because it may quote the letter.
If Box is not connected or does not answer, the repair is finished all the same and the page doesn't claim it was filed.
"""
import json, os, re, secrets, subprocess, time, urllib.error, urllib.request
from notebook import NAME, cap

FOLDER, NOTES, NOTEBOOK = "Dad's computer", "Notes on his screen", "My notebook on Dad.txt"
MEMORY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "box_notes.json")       # {button: what its file says}, so I know which files should be there
SAFE = {"dad": "His letter says he likes it.", "junk": "He never asked for it.", "danger": "It isn't safe.", "not sure": "He may have wanted it like that. Ask him."}
base, folders, quiet = None, {}, set()


def report(at, seconds, changes, lines):
    """(file name, text) for one visit. `changes` as the repair sorted them."""
    groups = {}
    for c in changes:
        p, v = c["path"], c["verdict"]; name = re.sub(r"\.(json|txt|bin)$", "", p.split("/")[-1])
        if re.search(r"\.png(\.exe)?$", p): name = "photos"
        elif p.startswith("Documents/Letter to Joan "): name = "copies of his letter"
        why = SAFE[v] if c["by"] != "rule" else c["why"]
        g = groups.setdefault((v, name), [0, why]); g[0] += 1
    def part(title, *verdicts):
        rows = [f"- {f'{n} ' if name in ('photos', 'copies of his letter') else ''}{name}. {why}" for (v, name), (n, why) in sorted(groups.items()) if v in verdicts]
        return [title, *rows, ""] if rows else []
    t = time.gmtime(at); n = len(changes); day = f"{t.tm_mday} {time.strftime('%B', t)}"
    out = [f"What happened to Dad's computer, {day}, {time.strftime('%H:%M', t)} UTC", "",
           "He says he didn't touch anything. " + ("Nothing had changed." if not n else f"{'One thing' if n == 1 else f'{n} things'} had changed.") + f" It took me {round(seconds)} seconds.", "",
           *part("Removed because it wasn't safe. Please ring him about this:", "danger"), *part("Removed:", "junk"), *part("Kept:", "dad"), *part("Left alone:", "not sure"),
           "His letter to Joan is safe. I haven't copied any of it here.", ""]
    if lines: out += ["From my notebook:", *(f"- {l}" for l in lines), ""]
    return f"{time.strftime('%Y-%m-%d %H.%M.%S', t)} What happened.txt", "\n".join(out)


def gateway():
    global base
    if not base:
        out = subprocess.run(["sprite-env", "connectors", "list"], capture_output=True, text=True, check=True, timeout=10).stdout
        base = next((c["gateway_base_url"].rstrip("/") for c in json.loads(out)["connections"] if c.get("provider") == "box"), None)
    return base


def call(path, body=None, kind="application/json"):
    q = urllib.request.Request(gateway() + path, body, {"content-type": kind, "user-agent": "dads-computer/1.0"})
    with urllib.request.urlopen(q, timeout=6) as a: return json.load(a)


def clash(e):
    """Box answers 409 when a name is taken, and says by what."""
    got = json.load(e)["context_info"]["conflicts"]
    return (got[0] if isinstance(got, list) else got)["id"]


def folder(name, parent="0"):
    if name not in folders:
        try: folders[name] = call("/2.0/folders", json.dumps({"name": name, "parent": {"id": parent}}).encode())["id"]
        except urllib.error.HTTPError as e:
            if e.code != 409: raise
            folders[name] = clash(e)
        else:
            if name == NOTES and os.path.exists(MEMORY): os.remove(MEMORY)       # an empty new folder doesn't mean they binned every note
    return folders[name]


def family_folder(): return folder(FOLDER)
def notes_folder(): return folder(NOTES, family_folder())


def upload(name, text, where):
    """A new file, or a new version of it if there is one with this name."""
    def form(about):
        edge = secrets.token_hex(16); part = f'--{edge}\r\ncontent-disposition: form-data; name='
        return (f'{part}"attributes"\r\n\r\n{json.dumps(about)}\r\n{part}"file"; filename="report.txt"\r\ncontent-type: text/plain; charset=utf-8\r\n\r\n{text}\r\n--{edge}--\r\n').encode(), f"multipart/form-data; boundary={edge}"
    try: call("/upload/files/content", *form({"name": name, "parent": {"id": where()}}))
    except urllib.error.HTTPError as e:
        if e.code == 404: folders.clear(); return call("/upload/files/content", *form({"name": name, "parent": {"id": where()}}))      # somebody moved the folder: make it again
        if e.code != 409: raise
        call(f"/upload/files/{clash(e)}/content", *form({"name": name}))


def told():
    try: return json.load(open(MEMORY))
    except (FileNotFoundError, ValueError): return {}


def taken_down():
    """The buttons whose note the family has thrown away. If Box can't be asked, the last answer still stands."""
    global quiet
    try:
        if told() and gateway():
            there = {e["name"] for e in call(f"/2.0/folders/{notes_folder()}/items?fields=name&limit=1000")["entries"]}
            quiet = {b for b in told() if f"{cap(NAME[b])}.txt" not in there}
    except Exception as e: folders.clear(); print("  box, notes:", type(e).__name__, getattr(e, "code", ""), flush=True)
    return set(quiet)


def page(book, b):
    """What the family reads about one note."""
    now = f'On his screen now:\n\n"{book.note(b)}"' if b in book.up() else "There's no note about this on his screen just now."
    return f"{cap(NAME[b])}\n\n{now}\n\nDon't want me to put one up? Delete this file. I look here before every visit.\n"


def notes(book):
    """[file name, what the note says, its button] for every note on his screen."""
    return [[f"{cap(NAME[b])}.txt", book.note(b), b] for b in book.up()]


def file(name, text, book):
    """True once the report really is in the folder. `book` is the notebook."""
    try:
        if not gateway(): return False
        upload(name, text, family_folder)
    except Exception as e:
        print("  box:", type(e).__name__, getattr(e, "code", ""), flush=True); return False
    try:
        upload(NOTEBOOK, book.text(), family_folder); said = told()
        for b in [b for b in NAME if b in book.up() or b in said and b not in book.quiet]:
            if said.get(b) == page(book, b): continue
            upload(f"{cap(NAME[b])}.txt", page(book, b), notes_folder); said[b] = page(book, b)
            with open(MEMORY, "w") as f: json.dump(said, f)
    except Exception as e: print("  box, notebook:", type(e).__name__, getattr(e, "code", ""), flush=True)
    return True
