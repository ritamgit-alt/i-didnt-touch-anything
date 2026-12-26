"""The notebook, the family's report and the Box calls. Runs anywhere, with a pretend Box."""
import json, sys, threading, time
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

files, log, mode = {}, [], {"down": False}
class Box(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, code, x): b = json.dumps(x).encode(); self.send_response(code); self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        body = self.rfile.read(int(self.headers["content-length"])); log.append(self.path)
        if mode["down"]: return self.out(503, {})
        if self.path == "/2.0/folders":
            if "folder" in files: return self.out(409, {"context_info": {"conflicts": [{"id": "7"}]}})
            files["folder"] = 1; return self.out(201, {"id": "7"})
        edge = self.headers["content-type"].split("boundary=")[1].encode(); parts = body.split(b"--" + edge)[1:-1]
        about = json.loads(parts[0].split(b"\r\n\r\n", 1)[1]); data = parts[1].split(b"\r\n\r\n", 1)[1][:-2].decode()
        if b'name="attributes"' not in parts[0]: return self.out(400, {"code": "metadata_after_file_contents"})
        if self.path == "/upload/files/content":
            if about["parent"]["id"] != "7": return self.out(404, {})
            if about["name"] in files: return self.out(409, {"context_info": {"conflicts": {"id": "f-" + str(list(files).index(about["name"]))}}})
        else: assert about["name"] == list(files)[int(self.path.split("/")[3][2:])]
        files[about["name"]] = data; self.out(201, {"entries": [{}]})
srv = ThreadingHTTPServer(("127.0.0.1", 0), Box); threading.Thread(target=srv.serve_forever, daemon=True).start(); url = f"http://127.0.0.1:{srv.server_port}"
real = box.gateway; box.gateway = lambda: None; ok("no Box connected: not filed, no fuss", box.file(name, text, "n") is False and not log)
box.gateway = lambda: url; ok("files the report and the notebook", box.file(name, text, "one") and files[name] == text and files[box.NOTEBOOK] == "one")
ok("the notebook gets new versions", box.file("second.txt", "é 🎄", "two") and files[box.NOTEBOOK] == "two" and files["second.txt"] == "é 🎄")
box.folder = None; ok("finds the folder again after a restart", box.file("third.txt", "x", "three") and box.folder == "7")
box.folder = "gone"; ok("and after someone moves it", box.file("fourth.txt", "x", "four") and box.folder == "7")
mode["down"] = True; ok("Box down: says it was not filed", box.file("fifth.txt", "x", "five") is False and "fifth.txt" not in files)
print("all passed" if not bad else f"{bad} FAILED"); sys.exit(bool(bad))
