"""The queue, the limits and what happens when the platform fails. Runs anywhere, with a pretend computer."""
import contextlib, io, json, os, sys, tempfile, threading, time, urllib.error, urllib.request
import desk as m, line
from http.server import ThreadingHTTPServer
real_sleep = time.sleep
bad = 0
def ok(name, good):
    global bad; bad += not good; print("PASS" if good else "FAIL", name)

ok("joined emoji and flags stay whole", all(line.clean(x) == x for x in ("\U0001F468\u200d\U0001F469\u200d\U0001F467", "\U0001F3F4\U000E0067\U000E0062\U000E0065\U000E006E\U000E0067\U000E007F", "नमस्ते", "می\u200cخواهم")))
ok("odd lines are cleaned", [line.clean(x) for x in ("tea .", " a\n b\t", "...", "\ud83d hi", "\u202eabc", "x" * 200)] == ["tea", "a b", "", "hi", "abc", "x" * 120])

tmp = tempfile.mkdtemp(); m.HERE = tmp
with open(tmp + "/history.jsonl", "w") as f: f.write(json.dumps({"at": time.time() - 90000}) + "\n" + (json.dumps({"at": time.time()}) + "\n") * 3)
D = m.Desk(); ok("today's rounds survive a restart", D.today == 3)

D.today = 0; a, _ = D.join("a", "A"); b, _ = D.join("b", "B"); c, _ = D.join("c", "C")
ok("nobody plays before their page has answered", D.next_visitor() is None)
for k in (a, b, c): D.look(k)
D.queue[a]["seen"] -= 60; ok("a hidden tab is passed over", D.next_visitor()["key"] == b); ok("and keeps its place", a in D.queue)
D.queue[a]["seen"] -= 60; D.queue[c]["seen"] = time.time(); ok("someone who left is skipped", D.next_visitor()["key"] == c); ok("and gives the round back", D.today == 2 and a not in D.queue)
ok("three an hour each", [bool(D.join("x", "Z")[0]) for _ in range(4)] == [True, True, True, False])
D.queue.clear(); ok("no address: only the daily limit", all(D.join("x", None)[0] for _ in range(6)))
D.queue.clear(); D.today = m.PER_DAY; ok("daily limit", D.join("x", "Q")[0] is None)

import subprocess, types; answers = []; real_run = subprocess.run; m.s.time.sleep = lambda x: None
def platform(*a, **k): code, out, err = answers.pop(0); return types.SimpleNamespace(returncode=code, stdout=out, stderr=err)
fine = (0, json.dumps({"exit_status": 0, "stdout": '"ok"'}), ""); own = (1, "", 'status=400 body={"error":{"code":"internal_error"}}'); ours = (1, "", 'status=400 body={"error":{"code":"bad_request"}}')
subprocess.run = platform
with contextlib.redirect_stdout(io.StringIO()):
    answers[:] = [own, own, fine]; again = m.s.run("x", "1") == "ok" and not answers
    answers[:] = [ours, fine]
    try: m.s.run("x", "1"); final = False
    except m.s.SpriteError: final = len(answers) == 1
subprocess.run = real_run; m.s.time.sleep = real_sleep
ok("the platform's own fault is tried again, ours is not", again and final)

# A pretend computer whose platform can fail.
fail, calls = set(), []
def step(name):
    def go(*a, **k):
        calls.append(name)
        if name in fail: raise m.s.SpriteError(name)
    return go
m.s.destroy_practice, m.s.restore, m.s.run = step("destroy"), step("restore"), step("run"); m.r.wait_for_desktop = step("wait")
def good_save(i):
    step("save")(); return {"file": i}
m.r.good_save = good_save
naps = []
class T:
    def __getattr__(self, k): return getattr(time, k)
    def sleep(self, n):
        naps.append(n); real_sleep(0.002)
        if len(naps) == 6: fail.clear()
m.time = T()
err = io.StringIO()
with contextlib.redirect_stderr(err):
    D = m.Desk(); D.fresh(); old = D.good_id
    fail.add("save"); D.since_save = 39; D.tidy(); ok("a failed good save keeps the old one", D.good_id == old and D.good == {"file": old})
    fail.clear(); D.tidy(); ok("and the next one is used", D.good_id != old)
    fail.add("destroy"); naps.clear(); D.until_done(D.tidy); ok("nobody gets in until tidying works", len(naps) == 6 and D.ready and naps[:3] == [5, 20, 60])
    v = {"key": "k", "line": "tea", "phase": "waiting", "seen": time.time(), "looked": True, "day": "", "voicemail": 2, "pressed": [], "arrived": False, "open": [], "other": None, "events": [], "stop": threading.Event()}
    seen = []
    def round_(x): raise m.s.SpriteError("no start")
    D.round, D.now = round_, None; D.queue["k"] = v; D.ready_again = None
    def tidy(): seen.append(D.look("k")); raise SystemExit
    D.ready_again = tidy; D.until_done = lambda job: job() if job is tidy else None
    m.traceback.print_exc = lambda: seen.append(D.look("k"))
    t = threading.Thread(target=lambda: contextlib.suppress(SystemExit).__enter__() or D.work(), daemon=True); t.start(); t.join(3)
    w = {**v, "phase": "done"}; D2 = m.Desk(); D2.now = w; got = D2.look("k")
    ok("a failed start still answers the visitor", len(seen) == 2 and got["phase"] == "done" and got["voicemail"] == 2 and got["events"][0]["step"] == "broken")
    ok("and does not claim it was put back", v["events"] == [{"step": "broken", "put_back": False}])
m.time = time

# Over the network, with a slow button.
D = m.desk; D.now = {"key": "me", "line": "tea", "phase": "playing", "until": time.time() + 0.5, "seen": time.time(), "looked": True, "voicemail": 1, "pressed": [], "arrived": False, "open": [], "other": None, "events": [], "stop": threading.Event()}
done = []
def slow(self, method, path, timeout=6): real_sleep(0.8); done.append(time.time()); self.answer(200, {"ok": True}); return 200
m.Page.dad = slow; srv = ThreadingHTTPServer(("127.0.0.1", 0), m.Page); threading.Thread(target=srv.serve_forever, daemon=True).start()
def call(path, body=b"", cookie="dad=me"):
    try:
        with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{srv.server_port}{path}", body, {"cookie": cookie}), timeout=10) as a: return a.status, a.headers.get("set-cookie")
    except urllib.error.HTTPError as e: return e.code, None
t = threading.Thread(target=call, args=("/dad/do/drag",)); t.start(); real_sleep(0.3)
with D.pressing: ok("the repair waits for a last-second press", len(done) == 1)
t.join(); ok("late presses are refused", call("/dad/do/won")[0] == 409); ok("strangers are refused", call("/dad/do/won", cookie="dad=other")[0] == 409)
os.makedirs(tmp + "/replay/dad"); open(tmp + "/replay/index.html", "w").write("hello"); open(tmp + "/replay/dad/index.html", "w").write("dad"); open(tmp + "/secret", "w").write("no")
def page(path):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{srv.server_port}{path}", timeout=5) as a: return a.read().decode()
    except urllib.error.HTTPError as e: return e.code
ok("the replay is served, and nothing outside it", [page(x) for x in ("/replay/", "/replay/dad/", "/replay/../secret", "/replay/%2e%2e/secret", "/replay/%2Fetc/hosts", "/replay/none")] == ["hello", "dad", 404, 404, 404, 404])
D.today = m.PER_DAY
said = {}
try: urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{srv.server_port}/start", b'{"line":"x"}'), timeout=5)
except urllib.error.HTTPError as e: said = json.load(e)
ok("only real presses are counted", D.now["pressed"] == ["drag"])
P, S = ({"path": f"Programs/{n}.json", "what": "new", "by": "qwen", "verdict": x} for n, x in (("Dancing Penguins", "junk"), ("Shopping Buddy", "dad")))
ok("penguins that let themselves in are not held against him", m.notable([P, S], True) == [["Shopping Buddy.json", "dad"]] and len(m.notable([P, S], False)) == 2 and len(m.notable([{**P, "verdict": "dad"}], True)) == 1)
ok("the voicemail fits what happened", {m.voicemail([]) for _ in range(300)} == {1, 2, 3, 4} and 5 in {m.voicemail(["won"]) for _ in range(300)})
ok("the other letter is never the same one", [m.other_line(l, [{**P, "verdict": x}]) for l, x in (("tea", "junk"), ("tea", "dad"), ("Those dancing penguins", "junk"), ("the grandkids singing", "dad"))] == ["those dancing penguins", "the grandkids singing", "the grandkids singing", "those dancing penguins"])
D.now["phase"] = "playing"; ok("no second letter before the repair is done", call("/other")[0] == 409)
D.now.update(phase="done", open=[P, S]); m.r.GOOD_FILES[m.r.LETTER] = b"was ______."; heard = []
def two(ch, letter): heard.append(letter); real_sleep(0.05); return [("dad", "Likes them."), ("junk", "No.")], "qwen"
m.sorter.sort = two; ts = [threading.Thread(target=call, args=("/other",)) for _ in range(5)]; [x.start() for x in ts]; [x.join() for x in ts]
ok("the AI is asked once, however often the button is pressed", heard == ["was those dancing penguins."] and D.now["other"]["rows"][0] == {"path": P["path"], "yours": "junk", "theirs": "dad", "why": "Likes them."})
ok("strangers can't ask", call("/other", cookie="dad=x")[0] == 409)
def ends(ch, letter): D.now["line"] = ""; return [("dad", "Likes them."), ("junk", "No.")], "qwen"
D.now.update(other=None, line="tea"); m.sorter.sort = ends; call("/other"); ok("his sentence stays in the table if the turn ends meanwhile", D.now["other"]["yours"] == "tea")
def why(cookie):
    try: urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{srv.server_port}/other", b"", {"cookie": cookie}), timeout=5)
    except urllib.error.HTTPError as e: return json.load(e)["error"]
D.now.update(other=None, line="tea"); m.sorter.sort = lambda ch, letter: (None, "down"); ok("a turn that is over isn't blamed on the AI", "lie down" in why("dad=me") and "turn is over" in why("dad=x"))
D.now.update(phase="playing"); D.now["stop"].clear(); D.unplugged(D.now); early = D.now["stop"].is_set(); D.now["stop"].clear(); D.now["phase"] = "done"; D.unplugged(D.now); ok("unplugging ends the round, but not the look at the repair", early and not D.now["stop"].is_set())
V = m.voice; mp3 = b"ID3" + b"x" * 3000; calls = []
def reply(*x): return V.reply([{"path": f"Programs/{n}.json", "verdict": v} for n, v in x])[0]
ok("Dad's answer goes by what was kept", [reply(("Dancing Penguins", "junk"), ("Shopping Buddy", "dad")), reply(("Shopping Buddy", "junk"), ("Dancing Penguins", "junk")), reply(("Dancing Penguins", "dad"), ("Remote Helper", "danger")), reply()] == ["said-buddy", "said-nobuddy", "said-penguins", "fixed"])
ok("every line he can say has a saved clip", all(os.path.getsize(os.path.join(os.path.dirname(os.path.abspath(m.__file__)), "audio", c)) > 2000 for c in m.CLIPS))
def post(url, body, kind, timeout): calls.append(json.loads(body)["text"]); return mp3
V.m.gateway, V.m.post = lambda: "", post; L = V.Live([]); real_sleep(0.1); ok("a live answer is used when it's ready", L.info() == {"text": "All fixed? Oh, lovely. I told you I didn't touch anything.", "file": "live.mp3", "live": True} and calls == [L.text])
D.now["voice"] = L; ok("only his own visitor hears it", [call("/audio/live.mp3", None)[0], call("/audio/live.mp3", None, "dad=x")[0], call("/audio/said-buddy.mp3x", None)[0]] == [200, 404, 404])
V.m.post = lambda *a: b"<html>sorry" * 400; L = V.Live([]); real_sleep(0.1); ok("a page of apology isn't played", L.info()["file"] == "fixed.mp3" and not L.info()["live"])
def slow_post(*a): real_sleep(2); return mp3
V.m.post = slow_post; L = V.Live([]); ok("a slow voice isn't waited for", L.info()["file"] == "fixed.mp3")
M = m.memory; hits = lambda *x: [{"kind": k, "about": a, "line": l, "score": s} for k, a, l, s in x]; buddy, bar = {"path": "Programs/Shopping Buddy.json"}, {"path": "Programs/Weather Bar.json"}
near = hits(("likes", "shopping", "my new Shopping Buddy", 0.9), ("hates", "shopping", "no more toolbar", 0.8), ("likes", "shopping", "all his deals", 0.7))
ok("the nearest letters are asked together", M.liked(near) == "shopping" and M.liked(near[1:2]) is None and M.liked([]) is None)
ok("the one shown agrees, and isn't his own sentence", M.alike("My new Shopping Buddy!", near) == "all his deals" and M.alike("tea", near[1:]) in ("no more toolbar", "all his deals"))
M.similar = lambda line: near; R = M.Recall("My new shopping buddy"); real_sleep(0.1); got, name = R.sort([buddy, bar])
ok("with no AI, similar letters save what he likes", [v for v, _ in got] == ["dad", "junk"] and name == M.NAME and R.like == "all his deals")
def lost(line): raise OSError("no Pinecone")
M.similar = lost; R = M.Recall("tea"); real_sleep(0.1); ok("with no memory either, the fixed list decides", R.sort([buddy])[0] is None and R.like is None)
ok("a full day offers the replay", said.get("replay") == "replay/" and "enough visitors" in said["error"])
ok("only leaving clears the cookie", call("/enough")[1] is None and "Max-Age=0" in call("/enough", b"leave")[1])
print("all passed" if not bad else f"{bad} FAILED"); sys.exit(bool(bad))
