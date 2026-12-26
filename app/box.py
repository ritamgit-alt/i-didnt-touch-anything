"""Files each repair report in the family's Box folder, through the Sprite's connector, so `desk` never holds a Box key.

Nothing a visitor wrote goes in a report, and nor does anything the AI said, because it may quote the letter.
If Box is not connected or does not answer, the repair is finished all the same and the page doesn't claim it was filed.
"""
import json, re, secrets, subprocess, time, urllib.error, urllib.request

FOLDER, NOTEBOOK = "Dad's computer", "My notebook on Dad.txt"
SAFE = {"dad": "His letter says he likes it.", "junk": "He never asked for it.", "danger": "It isn't safe.", "not sure": "He may have wanted it like that. Ask him."}
base = folder = None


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


def family_folder():
    global folder
    if not folder:
        try: folder = call("/2.0/folders", json.dumps({"name": FOLDER, "parent": {"id": "0"}}).encode())["id"]
        except urllib.error.HTTPError as e:
            if e.code != 409: raise
            folder = clash(e)
    return folder


def upload(name, text):
    """A new file, or a new version of it if there is one with this name."""
    def form(about):
        edge = secrets.token_hex(16); part = f'--{edge}\r\ncontent-disposition: form-data; name='
        return (f'{part}"attributes"\r\n\r\n{json.dumps(about)}\r\n{part}"file"; filename="report.txt"\r\ncontent-type: text/plain; charset=utf-8\r\n\r\n{text}\r\n--{edge}--\r\n').encode(), f"multipart/form-data; boundary={edge}"
    try: call("/upload/files/content", *form({"name": name, "parent": {"id": family_folder()}}))
    except urllib.error.HTTPError as e:
        if e.code != 409: raise
        call(f"/upload/files/{clash(e)}/content", *form({"name": name}))


def file(name, text, notebook):
    """True once the report really is in the folder."""
    global folder
    try:
        if not gateway(): return False
        try: upload(name, text)
        except urllib.error.HTTPError as e:
            if e.code != 404: raise
            folder = None; upload(name, text)                            # somebody moved the folder: make it again
    except Exception as e:
        print("  box:", type(e).__name__, getattr(e, "code", ""), flush=True); return False
    try: upload(NOTEBOOK, notebook)
    except Exception as e: print("  box, notebook:", type(e).__name__, getattr(e, "code", ""), flush=True)
    return True
