"""What happens when things go wrong. Runs on `desk` while nobody is visiting; restart the service afterwards."""
import json, threading, time, urllib.request
import dad_side as d, desk, sorter, sprites as s, repair as r
desk.PLAY, desk.ADMIRE, desk.GONE = 1, 0, 9999
desk.HERE = __import__("tempfile").mkdtemp()             # these rounds are nobody's visits: keep them out of the notebook and the daily count
def state(): return json.load(urllib.request.urlopen(f"http://{desk.DAD_HOST}/state", timeout=10))
def go(D, line, press):
    v = {"key": "k", "line": line, "phase": "waiting", "seen": time.time(), "looked": True, "day": "", "voicemail": 1, "pressed": list(press), "arrived": False, "open": [], "other": None, "events": [], "stop": threading.Event()}
    real = desk.PLAY
    def presser():
        while v["phase"] != "playing": time.sleep(.05)
        s.run(s.DAD, d.PRESS, json.dumps([[f"/do/{b}", {}] for b in press]))
    desk.PLAY = 5; t = threading.Thread(target=presser); t.start(); D.round(v); t.join(); desk.PLAY = real
    return v, state()
D = desk.Desk(); s.destroy_practice()
s.run(s.DAD, d.PRESS, json.dumps([["/do/unplug", {}]])); time.sleep(2); off = s.run(s.DAD, d.ANSWERS) is None
D.fresh(); print("starts up when unplugged:", "PASS" if off and "______" in state()["letter"] else "FAIL", flush=True)
for _ in range(2): s.run(s.DAD, d.PRESS, json.dumps([["/line", {"line": "\U0001F468\u200d\U0001F469\u200d\U0001F467 twice"}]]))
print("same line twice, joined emoji:", "PASS" if "was \U0001F468\u200d\U0001F469\u200d\U0001F467 twice." in state()["letter"] else "FAIL", flush=True)
s.save(s.DAD, f"left-{D.boot}"); s.fork_to_practice(f"left-{D.boot}"); D.tidy()
try: s.control(s.PRACTICE, "destroy", {}); gone = False
except s.SpriteError as e: gone = e.status == 404
print("leftover practice copy cleared:", "PASS" if gone else "FAIL", flush=True)
real_chat, real_sort = sorter.chat, sorter.sort
def down(*a, **k): raise OSError("AI is down")
sorter.chat = down
v, st = go(D, "my new toolbar", ["shopping", "faster", "niceman"])
so = next((e for e in v["events"] if e["step"] == "sorted"), {})
print("AI down:", "PASS" if "fixed" in [e["step"] for e in v["events"]] and so.get("model") is None and "was my new toolbar." in st["letter"] else "FAIL", [e["step"] for e in v["events"]], "model", so.get("model"), flush=True)
D.tidy(); D.put_notes()
real_file, real_put = desk.box.file, D.put_notes
def boom(*a, **k): raise RuntimeError("notes broke")
desk.box.file = D.put_notes = boom
v, st = go(D, "one more", ["shopping", "won"]); D.put_notes, desk.box.file = real_put, real_file
print("notebook and Box break, repair does not:", "PASS" if [e["step"] for e in v["events"]][-1] == "fixed" and "was one more." in st["letter"] else "FAIL", flush=True)
D.tidy(); sorter.chat = real_chat
def bad(*a, **k): raise RuntimeError("repair broke")
sorter.sort = bad
v, st = go(D, "the quiet", ["shopping", "faster", "niceman"])
names = {p["name"] for p in st["programs"]}
print("repair breaks:", "PASS" if v["events"][-1]["step"] == "broken" and "was the quiet." in st["letter"] and "Remote Helper" not in names else "FAIL", [e["step"] for e in v["events"]], sorted(names), flush=True)
print("says it was put back:", "PASS" if v["events"][-1].get("put_back") is True else "FAIL")
D.tidy(); print("tidy again:", "PASS" if "was the quiet" not in state()["letter"] else "FAIL")
