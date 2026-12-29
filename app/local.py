"""The real front desk and the real desktop on one ordinary computer, with folders instead of Sprites and recorded AI answers.

For trying the page without using up a round: python3 local.py [port] [down]. "down" means the AI doesn't answer.
"""
import contextlib, io, json, os, shutil, sys, tempfile, threading
from http.server import ThreadingHTTPServer
top = tempfile.mkdtemp(); PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8096; DOWN = "down" in sys.argv
import desktop as t, desk, box, dad_side as d, memory, sorter, sprites as s, trail, voice
homes = {n: f"{top}/{n}" for n in (s.DAD, s.PRACTICE)}; saves = f"{top}/saves"; os.makedirs(homes[s.DAD]); t.ROOT = homes[s.DAD] + "/Dad"; on = [True]
lock = threading.RLock()


def run(name, script, *args):
    with lock:
        if script == d.SEED: t.seed(); on[0] = True; return "ok"
        if script == d.LET_IN: t.penguins(); return "ok"
        if script == d.ANSWERS: return t.state() if on[0] else None
        if script == d.PRESS:
            for path, body in json.loads(args[0]): assert t.finish_letter(body["line"]) if path == "/line" else t.BUTTONS[path[4:]]() is None
            return "ok"
        old, home, out, sys.argv, os.environ["HOME"] = sys.argv, os.environ["HOME"], io.StringIO(), ["-", *args], homes[name]
        try:
            with contextlib.redirect_stdout(out): exec(script, {})
        finally: sys.argv, os.environ["HOME"] = old, home
        return json.loads(out.getvalue())


def copy(a, b): shutil.rmtree(b, ignore_errors=True); shutil.copytree(a, b)
def restore(name, i):
    with lock: copy(f"{saves}/{i}", homes[name]); on[0] = True
def unplug(): on[0] = False
s.run, s.restore, s.save, s.fork_to_practice, s.destroy_practice = run, restore, lambda n, i: copy(homes[n], f"{saves}/{i}"), lambda i: copy(f"{saves}/{i}", homes[s.PRACTICE]), lambda: None
os.sync = lambda: None; t.BUTTONS["unplug"] = unplug; t.BUTTONS["fill"] = lambda: t.put("Desktop/FREE MEMORY.bin", b"\0" * 2_000_000)

said = {k.lower(): v for k, v in json.load(open(os.path.join(desk.HERE, "answers.json")))["answers"].items()}
def sort(changes, letter):
    line = letter.split("Christmas was ")[1].split(".\n")[0].lower()
    if not changes or DOWN: return ([], None) if not changes else (None, "down")
    got = said.get(line) or said["those dancing penguins" if "penguin" in line else "my new shopping buddy" if "shopping buddy" in line else "the grandkids singing"]      # a guess, for sentences the AI never saw
    return [tuple(got[c["path"]]) for c in changes], "qwen/qwen3.8-27b" if line in said else "a pretend AI"
voice.speak = lambda text: open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "audio", "vm1.mp3"), "rb").read()
practice = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "practice.json")))
def similar(line): return [{**c, "score": 0.5} for c in practice if c["about"] == ("penguins" if "penguin" in line else "shopping") and c["kind"] == "likes"][:4]      # crude, but it needs no Pinecone
memory.similar = similar; sorter.sort = sort; box.gateway = trail.gateway = lambda: None


class Dad(t.Page):
    def do_GET(self): return super().do_GET() if on[0] else self.close()
    def do_POST(self): return super().do_POST() if on[0] else self.close()
    def close(self): self.close_connection = True; self.connection.close()


if __name__ == "__main__":
    real = desk.HERE; desk.HERE = top                                          # nobody's visits: keep them out of the real history
    for f in ("desk.html", "audio", "replay"): os.symlink(os.path.join(real, f), os.path.join(top, f))
    dad = ThreadingHTTPServer(("127.0.0.1", 0), Dad); threading.Thread(target=dad.serve_forever, daemon=True).start(); desk.DAD_HOST = f"127.0.0.1:{dad.server_port}"
    threading.Thread(target=desk.desk.work, daemon=True).start(); print("front desk on", PORT, flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), desk.Page).serve_forever()
