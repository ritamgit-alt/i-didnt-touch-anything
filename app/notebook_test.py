"""The notebook, the family's report and the Box calls. Runs anywhere, with a pretend Box."""
import json, os, sys, tempfile, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import box
from notebook import Notebook
bad = 0
def ok(name, good, got=""):
    global bad; bad += not good; print("PASS" if good else "FAIL", name, "" if good else got)
S, P = "Shopping Buddy.json", "Dancing Penguins.json"
n = Notebook(); a = n.learn([[S, "junk"], ["Recipes.txt", "dad"]]); ok("first time is written down", a == ["Shopping Buddy: first time. I've written it down."] and not n.up(), a)
a = n.learn([[S, "junk"]]); ok("second time gets a note", "put a note" in a[0] and n.files() == {"Notes/shopping.txt": b"Dad: he isn't your buddy."}, a)
a = n.learn([[P, "junk"]]); ok("left alone", any("left it alone" in x for x in a) and n.page["shopping"]["left"] == 1, a)
a = n.learn([[S, "junk"]]); ok("ignored: firmer note", "3rd time" in a[0] and "firmer" in a[0] and n.note("shopping") == "I did leave a note, Dad.", a)
for _ in range(3): a = n.learn([[S, "danger"]])
ok("runs out of notes", "running out" in a[0] and n.note("shopping") == "That's 6 times now, Dad.", a)
a = n.learn([[S, "dad"]]); ok("his letter takes the note down", "taken my note down" in a[0] and "shopping" not in n.up(), a)
ok("and it takes two more to get it back", (n.learn([[S, "junk"]]), n.up())[1] == [] and (n.learn([[S, "junk"]]), n.up())[1] == ["shopping"])
m = Notebook([[[f, "junk"] for f in ("YOU WON.txt", "Remote Helper.json", "Virus Zapper 3000.json", "The Bank (new number).txt", "FREE MEMORY.bin")]] * 2)
ok("three notes at most, three lines at most", len(m.up()) == 3 and len(m.learn([[S, "junk"], [P, "junk"], ["YOU WON.txt", "junk"], ["FREE MEMORY.bin", "junk"]])) == 3)
ok("same history, same notebook", Notebook([[[S, "junk"]]] * 5).text() == Notebook([[[S, "junk"]]] * 5).text()); ok("ordinals", [Notebook([[[S, "junk"]]] * k).learn([[S, "junk"]])[0].split(": ")[1].split()[0] for k in (10, 11, 12, 20, 21)] == ["11th", "12th", "13th", "21st", "22nd"])

SECRET = "my SECRET toolbar"
ch = [{"path": "Programs/Shopping Buddy.json", "verdict": "dad", "why": f"He loves {SECRET}", "by": "qwen"}, {"path": "Programs/Remote Helper.json", "verdict": "danger", "why": "This let a stranger see his screen.", "by": "rule"},
      *({"path": f"Pictures/{i}.png.exe", "verdict": "dad", "why": "Put back.", "by": "rule"} for i in range(8)), {"path": "Settings/text size.txt", "verdict": "not sure", "why": SECRET, "by": "fixed list"}]
name, text = box.report(1798285052, 12.8, ch, ["Shopping Buddy: 3rd time."]); ok("report never repeats the AI or the letter", "SECRET" not in text and "8 photos" in text and "11 things" in text and "13 seconds" in text, text)

Q = Notebook([[[S, "junk"], [P, "junk"]]] * 3); Q.quiet = {"shopping"}; a = Q.learn([[S, "junk"]])
ok("a note the family took down stays down", Q.up() == ["penguins"] and "The family took my note down" in " ".join(a), a)

box.MEMORY = os.path.join(tempfile.mkdtemp(), "notes.json"); names, files, log, mode = {}, {}, [], {"down": False}      # names: id -> (parent, name)
class Box(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, code, x): b = json.dumps(x).encode(); self.send_response(code); self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def add(self, parent, name):
        taken = next((i for i, n in names.items() if n == (parent, name)), None)
        if taken: self.out(409, {"context_info": {"conflicts": [{"id": taken}] if parent == "0" else {"id": taken}}}); return None
        i = str(len(log) + 100); names[i] = (parent, name); return i
    def do_GET(self):
        log.append("GET " + self.path)
        if mode["down"]: return self.out(503, {})
        i = self.path.split("/")[3]; assert self.path.startswith("/2.0/folders/")
        self.out(200, {"entries": [{"name": n} for p, n in names.values() if p == i]}) if i in names else self.out(404, {})
    def do_POST(self):
        body = self.rfile.read(int(self.headers["content-length"])); log.append("POST " + self.path)
        if mode["down"]: return self.out(503, {})
        if self.path == "/2.0/folders":
            q = json.loads(body); i = self.add(q["parent"]["id"], q["name"]); return i and self.out(201, {"id": i})
        edge = self.headers["content-type"].split("boundary=")[1].encode(); parts = body.split(b"--" + edge)[1:-1]
        about = json.loads(parts[0].split(b"\r\n\r\n", 1)[1]); data = parts[1].split(b"\r\n\r\n", 1)[1][:-2].decode()
        if b'name="attributes"' not in parts[0]: return self.out(400, {"code": "metadata_after_file_contents"})
        if self.path == "/upload/files/content":
            if about["parent"]["id"] not in names: return self.out(404, {})
            i = self.add(about["parent"]["id"], about["name"])
            if not i: return
        else: i = self.path.split("/")[3]; assert names[i][1] == about["name"]
        files[about["name"]] = data; self.out(201, {"entries": [{}]})
srv = ThreadingHTTPServer(("127.0.0.1", 0), Box); threading.Thread(target=srv.serve_forever, daemon=True).start(); url = f"http://127.0.0.1:{srv.server_port}"
def bin_(name): i = next(i for i, n in names.items() if n[1] == name); return i, names.pop(i)
book = Notebook([[[S, "junk"], [P, "junk"]]] * 2); SB, PG = "Shopping Buddy.txt", "The penguins.txt"
box.gateway = lambda: None; ok("no Box connected: not filed, no fuss", box.file(name, text, book) is False and box.taken_down() == set() and not log)
box.gateway = lambda: url; ok("files the report, the notebook and a page for each note", box.file(name, text, book) and files[name] == text and files[box.NOTEBOOK] == book.text() and "he isn't your buddy" in files[SB] and PG in files, list(files))
n = len(log); box.file("second.txt", "é 🎄", book); ok("only what changed is sent again", files["second.txt"] == "é 🎄" and len(log) - n == 3, log[n:])
ok("all notes there: none taken down", box.taken_down() == set())
i, was = bin_(SB); book.quiet = box.taken_down(); ok("the family bins a note and it comes off his screen", book.quiet == {"shopping"} and list(book.files()) == ["Notes/penguins.txt"])
book.learn([[S, "junk"], [P, "junk"]]); box.file("third.txt", "x", book); ok("and I don't put it back", (SB not in [n for _, n in names.values()]) and "I did leave a note" in files[PG])
mode["down"] = True; ok("Box down: the last answer stands", box.taken_down() == {"shopping"} and box.file("fifth.txt", "x", book) is False and "fifth.txt" not in files); mode["down"] = False
names[i] = was; book.quiet = box.taken_down(); ok("fetched back from the bin, the note may return", book.quiet == set() and "Notes/shopping.txt" in book.files())
book.learn([[S, "dad"]]); box.file("fourth.txt", "x", book); ok("a page says when the note is down", "no note about this" in files[SB], files[SB])
box.folders.clear(); ok("finds the folders again after a restart", box.file("sixth.txt", "x", book) and len([1 for p, n in names.values() if n == box.FOLDER]) == 1)
bin_(box.FOLDER); ok("and makes a new one if the family moved it", box.file("seventh.txt", "x", book) and "seventh.txt" in files)
for i in [i for i, n in names.items() if n[1] == box.NOTES or n[1].startswith(("Shopping", "The peng"))]: names.pop(i)
box.folders.clear(); ok("moving the folder doesn't silence every note", box.taken_down() == set() and box.file("eighth.txt", "x", book) and PG in [n for _, n in names.values()])

# the safety record, with a pretend WorkOS that is as strict about the shape as the real one says it is
import trail
sent, orgs, seen = [], {}, {"down": False, "shape": None}
class Work(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, code, x): b = json.dumps(x).encode(); self.send_response(code); self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self): i = orgs.get(self.path.split("/")[-1]); self.out(200, {"id": i}) if i else self.out(404, {})
    def do_POST(self):
        q = json.loads(self.rfile.read(int(self.headers["content-length"])))
        if seen["down"]: return self.out(503, {})
        if self.path == "/organizations": orgs[q["external_id"]] = "org_1"; return self.out(201, {"id": "org_1"})
        if self.path.endswith("/schemas"): seen["shape"] = q; return self.out(201, {"version": 1})
        kinds = {t["type"]: set(t.get("metadata", {}).get("properties", {})) for t in seen["shape"]["targets"]}; e = q["event"]
        good = q["organization_id"] == "org_1" and all(set(t.get("metadata", {})) <= kinds[t["type"]] for t in e["targets"]) and set(e["metadata"]) <= set(seen["shape"]["metadata"]["properties"]) and all(isinstance(x, str) for x in e["metadata"].values())
        if self.headers["idempotency-key"] not in [k for k, _ in sent]: sent.append((self.headers["idempotency-key"], e))
        self.out(200 if good else 400, {"success": good})
wrk = ThreadingHTTPServer(("127.0.0.1", 0), Work); threading.Thread(target=wrk.serve_forever, daemon=True).start()
trail.gateway = lambda: None; ok("no WorkOS connected: not logged, no fuss", trail.log("r-1", 1798285052, 7.1, ch, "good-1") is False and not sent)
trail.gateway = lambda: f"http://127.0.0.1:{wrk.server_port}"; trail.setup(); ok("logs a repair, one line for each thing that had changed", trail.log("r-1", 1798285052, 7.1, ch, "good-1") and len(sent[0][1]["targets"]) == len(ch) + 1 and sent[0][1]["metadata"]["result"] == "repaired")
ok("never the letter, nor what the AI said about it", "SECRET" not in json.dumps(sent)); ok("sent twice, logged once", trail.log("r-1", 1798285052, 7.1, ch, "good-1") and len(sent) == 1)
ok("a failed repair is logged as one", trail.log("r-2", 1798285052, 7.1, ch, "good-1", False) and sent[1][1]["metadata"]["result"].startswith("failed"))
seen["down"] = True; ok("WorkOS down: it says it isn't logged", trail.log("r-3", 1798285052, 7.1, ch, "good-1") is False)
print("all passed" if not bad else f"{bad} FAILED"); sys.exit(bool(bad))
