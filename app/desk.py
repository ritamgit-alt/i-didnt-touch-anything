"""The front desk: the public page, the queue, and the agent that puts Dad's computer right.

Runs on `desk`. One visitor at a time gets Dad's computer, because a restore would wipe everybody's work.
A visitor's line is shown only to them. It is never logged, but it stays in the save taken before each repair,
because a front desk has no permission to delete saves. Delete those by hand when the contest is over.
"""
import collections, hashlib, http.client, json, os, random, secrets, threading, time, traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import dad_side as d, repair as r, sorter, sprites as s

HERE = os.path.dirname(os.path.abspath(__file__))
DAD_HOST = "http--dads-computer--default.sprite.internal"
PLAY, ADMIRE, GONE = 30, 60, 20                          # seconds to ruin it, to enjoy the repair, and before we call someone gone
PER_HOUR, PER_DAY, MAX_QUEUE = 3, int(os.environ.get("ROUNDS_A_DAY", 40)), 12
SALT = secrets.token_bytes(16)                           # visitors are only counted, never recorded


class Desk:
    def __init__(self):
        self.lock = threading.RLock()
        self.queue, self.now = collections.OrderedDict(), None
        self.starts, self.day, self.today = collections.defaultdict(list), None, 0
        self.ready, self.good, self.good_id, self.since_save, self.n = False, None, None, 0, 0
        self.boot = int(time.time())

    # --- visitors ---
    def join(self, line, who):
        with self.lock:
            t, day = time.time(), time.strftime("%Y-%m-%d", time.gmtime())
            if day != self.day: self.day, self.today = day, 0; self.starts.clear()
            self.starts[who] = [x for x in self.starts[who] if t - x < 3600]
            if len(self.starts[who]) >= PER_HOUR: return None, "You have been Dad three times this hour. Let him have a sit down."
            if self.today >= PER_DAY: return None, "He has had enough visitors for one day. Come back tomorrow."
            if len(self.queue) >= MAX_QUEUE: return None, "There is a long queue to be Dad. Try again in a few minutes."
            self.starts[who].append(t); self.today += 1; key = secrets.token_urlsafe(18)
            self.queue[key] = {"key": key, "line": line, "phase": "waiting", "seen": t, "events": [], "stop": threading.Event()}
            return key, None

    def look(self, key):
        with self.lock:
            v = self.now if self.now and self.now["key"] == key else self.queue.get(key)
            if not v: return {"phase": "over"}
            v["seen"] = time.time(); out = {k: v[k] for k in ("phase", "events")}
            if v["phase"] == "waiting": out["ahead"] = 0 if v is self.now else list(self.queue).index(key) + bool(self.now); out["ready"] = self.ready
            if v["phase"] == "playing": out["left"] = max(0, round(v["until"] - time.time()))
            if v["phase"] in ("repairing", "done"): out["voicemail"] = v["voicemail"]
            return out

    def playing(self, key): return bool(self.now and self.now["key"] == key and self.now["phase"] == "playing" and time.time() < self.now["until"])
    def owns(self, key): return bool(self.now and self.now["key"] == key)
    def enough(self, key):
        if self.owns(key) and self.now["phase"] in ("playing", "done"): self.now["stop"].set()

    # --- the computer ---
    def fresh(self):
        """Tidy computer and a new good save. Only the last 100 saves are kept, so this repeats well before that."""
        s.run(s.DAD, d.SEED); r.wait_for_desktop(s.DAD)
        self.n += 1; self.good_id = f"good-{self.boot}-{self.n}"; self.good = r.good_save(self.good_id); self.since_save = 0

    def tidy(self):
        try: s.destroy_practice()
        except s.SpriteError as e: print("tidy practice:", str(e)[:160], flush=True)
        s.restore(s.DAD, self.good_id); r.wait_for_desktop(s.DAD); self.since_save += 1
        if self.since_save >= 40: self.fresh()

    def work(self):
        while True:
            try:
                try: s.destroy_practice()
                except s.SpriteError: pass
                self.fresh(); self.ready = True; print("ready", self.good_id, flush=True); break
            except Exception: traceback.print_exc(); time.sleep(10)
        while True:
            with self.lock:
                for k in [k for k, v in self.queue.items() if time.time() - v["seen"] > GONE]: del self.queue[k]
                self.now = self.queue.popitem(last=False)[1] if self.queue else None
            if not self.now: time.sleep(0.3); continue
            try: self.round(self.now)
            except Exception: traceback.print_exc(); self.now["events"].append({"step": "broken"}); self.now["phase"] = "done"; time.sleep(8)
            with self.lock: self.now["line"] = ""; self.now["phase"] = "over"
            for wait in (0, 5, 20, 60):
                time.sleep(wait)
                try: self.tidy(); break
                except Exception: traceback.print_exc()
            with self.lock: self.now = None

    def round(self, v):
        def wait(seconds):
            end = time.time() + seconds
            while time.time() < end and not v["stop"].is_set() and time.time() - v["seen"] < GONE: time.sleep(0.1)
            v["stop"].clear()
        s.run(s.DAD, d.PRESS, json.dumps([["/line", {"line": v["line"]}]]))
        with self.lock: v["until"] = time.time() + PLAY; v["phase"] = "playing"
        wait(PLAY)
        with self.lock: v["voicemail"] = random.randint(1, 5); v["phase"] = "repairing"
        t0 = time.time(); self.n += 1; note = {"round": self.n}
        def tell(step, info): v["events"].append({"step": step, **info})
        try:
            for step, info in r.repair(self.good, self.good_id, f"r-{self.boot}-{self.n}", sorter.sort):
                if step == "sorted": note.update(model=info["model"], items=[[c["path"].split("/")[-1], c["verdict"]] for c in info["changes"] if not c["path"].startswith("Documents/Letter")])
                tell(step, info)
                if step == "restored": time.sleep(4.5)                    # the letter is there, the line is not
        except Exception as e:
            traceback.print_exc(); note["failed"] = str(e)[:200]
            s.restore(s.DAD, self.good_id); r.wait_for_desktop(s.DAD); s.run(s.DAD, d.PRESS, json.dumps([["/line", {"line": v["line"]}]]))
            tell("broken", {})
        note["seconds"] = round(time.time() - t0, 1); print("round", json.dumps(note), flush=True)
        with open(os.path.join(HERE, "history.jsonl"), "a") as f: f.write(json.dumps({"at": int(t0), **note}) + "\n")
        v["phase"] = "done"; wait(ADMIRE)


desk = Desk()


class Page(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 30
    def log_message(self, *a): pass

    def answer(self, code, body, kind="application/json", cookie=None):
        if not isinstance(body, bytes): body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        head = {"content-type": kind, "content-length": len(body), "cache-control": "no-store", "x-content-type-options": "nosniff", "referrer-policy": "no-referrer",
                "content-security-policy": "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; frame-ancestors 'self'"}
        if cookie: head["set-cookie"] = f"dad={cookie}; Path=/; HttpOnly; SameSite=Lax; Max-Age=1800"
        for k, v in head.items(): self.send_header(k, str(v))
        self.end_headers(); self.wfile.write(body)

    def key(self):
        return next((c.split("=", 1)[1] for c in (self.headers.get("cookie") or "").split("; ") if c.startswith("dad=")), "")

    def dad(self, method, path):
        c = http.client.HTTPConnection(DAD_HOST, timeout=6)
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
        if path.startswith("/dad/") and desk.owns(self.key()): return self.dad("GET", path[4:])
        self.answer(404, {"error": "Nothing here."})

    def do_POST(self):
        n = int(self.headers.get("content-length") or 0)
        if n > 2000: self.close_connection = True; return self.answer(413, {"error": "Too long."})
        body = self.rfile.read(n); origin = self.headers.get("origin")
        if origin and origin.split("://")[-1] != self.headers.get("host"): return self.answer(403, {"error": "Wrong page."})
        if self.path == "/start":
            try: line = " ".join("".join(c if c.isprintable() else " " for c in str(json.loads(body)["line"])).split())[:120].rstrip(".")
            except Exception: line = ""
            if not line or "____" in line: return self.answer(400, {"error": "Finish his sentence first."})
            who = hashlib.sha256(SALT + (self.headers.get("fly-client-ip") or self.client_address[0]).encode()).hexdigest()
            key, no = desk.join(line, who)
            return self.answer(200, {"ok": True}, cookie=key) if key else self.answer(429, {"error": no})
        if self.path == "/enough": desk.enough(self.key()); return self.answer(200, {"ok": True})
        if self.path.startswith("/dad/do/"):
            return self.dad("POST", self.path[4:]) if desk.playing(self.key()) else self.answer(409, {"error": "Time is up."})
        self.answer(404, {"error": "Nothing here."})


if __name__ == "__main__":
    threading.Thread(target=desk.work, daemon=True).start()
    ThreadingHTTPServer(("", int(os.environ.get("PORT", 8080))), Page).serve_forever()
