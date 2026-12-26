"""The front desk: the public page, the queue, and the agent that puts Dad's computer right.

Runs on `desk`. One visitor at a time gets Dad's computer, because a restore would wipe everybody's work.
A visitor's line is shown only to them. It is never logged, but it stays in the save taken before each repair,
because a front desk has no permission to delete saves. Delete those by hand when the contest is over.
"""
import collections, hashlib, http.client, itertools, json, mimetypes, os, random, secrets, threading, time, traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote
import box, dad_side as d, repair as r, sorter, sprites as s
from line import clean
from notebook import Notebook

HERE = os.path.dirname(os.path.abspath(__file__))
DAD_HOST = "http--dads-computer--default.sprite.internal"
PLAY, ADMIRE, GONE = 30, 60, 20                          # seconds to ruin it, to enjoy the repair, and before we call a player gone
LOST = 90                                                # someone waiting gets longer: browsers let a hidden tab speak once a minute
PER_HOUR, PER_DAY, MAX_QUEUE = 3, int(os.environ.get("ROUNDS_A_DAY", 40)), 12
SALT = secrets.token_bytes(16)                           # visitors are only counted, never recorded


class Desk:
    def __init__(self):
        self.lock = threading.RLock()
        self.queue, self.now = collections.OrderedDict(), None
        self.starts, self.day, self.today = collections.defaultdict(list), today(), rounds_today()
        self.pressing = threading.Lock()                 # held while a button is being pressed on Dad's computer
        self.ready, self.good, self.good_id, self.since_save, self.n = False, None, None, 0, 0
        self.boot = int(time.time())
        self.book, self.notes = Notebook(h["items"] for h in history() if h.get("items") and "steps" in h), {}     # rounds from before there was a notebook have no "steps"

    # --- visitors ---
    def join(self, line, who):
        with self.lock:
            t, day = time.time(), today()
            if day != self.day: self.day, self.today = day, 0; self.starts.clear()
            mine = self.starts[who] = [x for x in self.starts[who] if t - x < 3600]
            if who and len(mine) >= PER_HOUR: return None, "You have been Dad three times this hour. Let him have a sit down."
            if self.today >= PER_DAY: return None, "He has had enough visitors for one day."
            if len(self.queue) >= MAX_QUEUE: return None, "There is a long queue to be Dad."
            mine.append(t); self.today += 1; key = secrets.token_urlsafe(18)
            self.queue[key] = {"key": key, "line": line, "phase": "waiting", "seen": t, "looked": False, "day": day, "voicemail": random.randint(1, 5), "events": [], "stop": threading.Event()}
            return key, None

    def look(self, key):
        with self.lock:
            v = self.now if self.now and self.now["key"] == key else self.queue.get(key)
            if not v: return {"phase": "over"}
            v["seen"], v["looked"] = time.time(), True; out = {k: v[k] for k in ("phase", "line", "events")}
            if v["phase"] == "waiting": out["ahead"] = 0 if v is self.now else list(self.queue).index(key) + bool(self.now); out["ready"] = self.ready
            if v["phase"] == "playing": out["left"] = max(0, round(v["until"] - time.time()))
            if v["phase"] in ("repairing", "done"): out["voicemail"] = v["voicemail"]
            return out

    def playing(self, key): v = self.now; return bool(v and v["key"] == key and v["phase"] == "playing" and time.time() < v["until"])
    def owns(self, key): v = self.now; return bool(v and v["key"] == key)
    def enough(self, key):
        if self.owns(key) and self.now["phase"] in ("playing", "done"): self.now["stop"].set()

    # --- the computer ---
    def fresh(self):
        """Tidy computer and a new good save. Only the last 100 saves are kept, so this repeats well before that."""
        s.run(s.DAD, d.SEED); r.wait_for_desktop(s.DAD)
        self.n += 1; new = f"good-{self.boot}-{self.n}"; good = r.good_save(new)
        self.good_id, self.good, self.since_save = new, good, 0          # only once the save really exists

    def tidy(self):
        s.destroy_practice(); s.restore(s.DAD, self.good_id); r.wait_for_desktop(s.DAD); self.since_save += 1
        if self.since_save < 40: return
        try: self.fresh()
        except Exception:
            if self.since_save >= 80: raise
            traceback.print_exc(); s.restore(s.DAD, self.good_id); r.wait_for_desktop(s.DAD)      # the old save is still good

    def put_notes(self):
        """Stick the notebook's advice on Dad's screen. Real files, so a restore wipes them and they are put back each time."""
        new = self.book.files(); r.write(s.DAD, new, [p for p in self.notes if p not in new]); self.notes = new

    def ready_again(self): self.tidy(); self.put_notes()

    def until_done(self, job):
        """Nobody gets Dad's computer until this has worked."""
        for wait in itertools.chain((5, 20), itertools.repeat(60)):
            try: job(); self.ready = True; return
            except Exception: self.ready = False; traceback.print_exc(); time.sleep(wait)

    def next_visitor(self):
        """The first in the queue who is there right now. People who have left give their round back."""
        t = time.time()
        for k in [k for k, v in self.queue.items() if t - v["seen"] > LOST]:
            if self.queue.pop(k)["day"] == self.day: self.today = max(0, self.today - 1)
        k = next((k for k, v in self.queue.items() if v["looked"] and t - v["seen"] < GONE), None)
        return self.queue.pop(k) if k else None

    def work(self):
        self.until_done(lambda: (s.destroy_practice(), self.fresh(), self.put_notes())); print("ready", self.good_id, flush=True)
        while True:
            with self.lock: self.now = self.next_visitor()
            if not self.now: time.sleep(0.3); continue
            try: self.round(self.now)
            except Exception: traceback.print_exc(); self.now["events"].append({"step": "broken", "put_back": False}); self.now["phase"] = "done"; time.sleep(8)
            with self.lock: self.now["line"] = ""; self.now["phase"] = "over"
            self.until_done(self.ready_again)
            with self.lock: self.now = None

    def round(self, v):
        def wait(seconds):
            end = time.time() + seconds
            while time.time() < end and not v["stop"].is_set() and time.time() - v["seen"] < GONE: time.sleep(0.1)
            v["stop"].clear()
        s.run(s.DAD, d.PRESS, json.dumps([["/line", {"line": v["line"]}]]))
        with self.lock: v["until"] = time.time() + PLAY; v["phase"] = "playing"
        wait(PLAY)
        with self.lock: v["phase"] = "repairing"
        with self.pressing: pass                                         # let a last-second press finish first
        t0 = time.time(); self.n += 1; note = {"round": self.n, "steps": {}}; changes = []
        def tell(step, info): v["events"].append({"step": step, **info}); note["steps"][step] = round(time.time() - t0, 1)
        try:
            for step, info in r.repair(self.good, self.good_id, f"r-{self.boot}-{self.n}", sorter.sort, self.notes):
                if step == "sorted": changes = info["changes"]; note.update(model=info["model"], items=[[c["path"].split("/")[-1], c["verdict"]] for c in info["changes"] if not c["path"].startswith("Documents/Letter")])
                tell(step, info)
                if step == "restored": time.sleep(4.5)                    # the letter is there, the line is not
        except Exception as e:
            traceback.print_exc(); note["failed"] = str(e)[:200]
            try: s.restore(s.DAD, self.good_id); r.wait_for_desktop(s.DAD); s.run(s.DAD, d.PRESS, json.dumps([["/line", {"line": v["line"]}]])); back = True
            except Exception: traceback.print_exc(); back = False
            tell("broken", {"put_back": back})
        note["seconds"] = round(time.time() - t0, 1)
        if note.get("items"): self.remember(t0, note, changes, tell)
        print("round", json.dumps(note), flush=True)
        with open(os.path.join(HERE, "history.jsonl"), "a") as f: f.write(json.dumps({"at": int(t0), **note}) + "\n")
        v["phase"] = "done"; wait(ADMIRE)


    def remember(self, at, note, changes, tell):
        """After the repair: the notebook, the notes on the screen and the family's report. None of it can spoil a repair."""
        lines = self.book.learn(note["items"])
        if "failed" in note: return
        try: self.put_notes(); tell("noted", {"lines": lines})
        except Exception: traceback.print_exc()
        try:
            name, text = box.report(at, note["seconds"], changes, lines); note["box"] = box.file(name, text, self.book.text())
            tell("report", {"text": text, "filed": note["box"], "name": name})
        except Exception: traceback.print_exc()


def today(): return time.strftime("%Y-%m-%d", time.gmtime())


def history():
    """Every round so far, from a file, because a machine that sleeps for long forgets what was in memory."""
    try: lines = open(os.path.join(HERE, "history.jsonl")).read().splitlines()
    except FileNotFoundError: return []
    return [json.loads(l) for l in lines if l.endswith("}")]


def rounds_today(): return sum(time.strftime("%Y-%m-%d", time.gmtime(h["at"])) == today() for h in history())


desk = Desk()


class Page(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 30
    def log_message(self, *a): pass

    def answer(self, code, body, kind="application/json", cookie=None):
        if not isinstance(body, bytes): body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        head = {"content-type": kind, "content-length": len(body), "cache-control": "no-store", "x-content-type-options": "nosniff", "referrer-policy": "no-referrer",
                "content-security-policy": "default-src 'self'; img-src 'self' data:; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; frame-ancestors 'self'"}
        if cookie is not None: head["set-cookie"] = f"dad={cookie}; Path=/; HttpOnly; SameSite=Lax; Max-Age={1800 if cookie else 0}"
        for k, v in head.items(): self.send_header(k, str(v))
        self.end_headers(); self.wfile.write(body)

    def key(self):
        return next((c.split("=", 1)[1] for c in (self.headers.get("cookie") or "").split("; ") if c.startswith("dad=")), "")

    def dad(self, method, path, timeout=6):
        c = http.client.HTTPConnection(DAD_HOST, timeout=timeout)
        try:
            c.request(method, path); a = c.getresponse(); body = a.read()
            self.answer(a.status, body, a.getheader("content-type") or "application/octet-stream")
        except OSError: self.answer(502, {"error": "The computer does not answer."})
        finally: c.close()

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/": return self.answer(200, open(os.path.join(HERE, "desk.html"), "rb").read(), "text/html; charset=utf-8")
        if path == "/me": return self.answer(200, desk.look(self.key()))
        if path.startswith("/audio/") and path[7:] in {f"vm{i}.mp3" for i in range(1, 6)} | {"fixed.mp3"}:
            return self.answer(200, open(os.path.join(HERE, "audio", path[7:]), "rb").read(), "audio/mpeg")
        if path.startswith("/replay/"):                  # the same page with a pretend computer, for when he has had enough visitors
            f = os.path.realpath(os.path.join(HERE, "replay", unquote(path[8:]))); f = os.path.join(f, "index.html") if os.path.isdir(f) else f
            if f.startswith(os.path.realpath(os.path.join(HERE, "replay")) + os.sep) and os.path.isfile(f): return self.answer(200, open(f, "rb").read(), mimetypes.guess_type(f)[0] or "application/octet-stream")
        if path.startswith("/dad/") and desk.owns(self.key()): return self.dad("GET", path[4:])
        self.answer(404, {"error": "Nothing here."})

    def do_POST(self):
        n = int(self.headers.get("content-length") or 0)
        if n > 2000: self.close_connection = True; return self.answer(413, {"error": "Too long."})
        body = self.rfile.read(n); origin = self.headers.get("origin")
        if origin and origin.split("://")[-1] != self.headers.get("host"): return self.answer(403, {"error": "Wrong page."})
        if self.path == "/start":
            try: line = clean(str(json.loads(body)["line"]))
            except Exception: line = ""
            if not line or "____" in line: return self.answer(400, {"error": "Finish his sentence first."})
            ip = self.headers.get("fly-client-ip")       # without it everyone would look like one person, so only the daily limit counts
            who = hashlib.sha256(SALT + ip.encode()).hexdigest() if ip else None
            key, no = desk.join(line, who)
            return self.answer(200, {"ok": True}, cookie=key) if key else self.answer(429, {"error": no, **({"replay": "replay/"} if os.path.exists(os.path.join(HERE, "replay", "index.html")) else {})})
        if self.path == "/enough": desk.enough(self.key()); return self.answer(200, {"ok": True}, cookie="" if body == b"leave" else None)
        if self.path.startswith("/dad/do/"):
            if desk.owns(self.key()):
                with desk.pressing:
                    if desk.playing(self.key()):
                        self.dad("POST", self.path[4:], 20)
                        if self.path.endswith("/unplug"): time.sleep(0.6)       # the plug comes out 0.4 seconds after the answer
                        return
            return self.answer(409, {"error": "Time is up."})
        self.answer(404, {"error": "Nothing here."})


if __name__ == "__main__":
    threading.Thread(target=desk.work, daemon=True).start()
    ThreadingHTTPServer(("", int(os.environ.get("PORT", 8080))), Page).serve_forever()
