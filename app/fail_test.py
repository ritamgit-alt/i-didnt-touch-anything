"""What happens when things go wrong. Runs on `desk` while nobody is visiting; restart the service afterwards."""
import json, threading, time, urllib.request
import dad_side as d, desk, sorter, sprites as s, repair as r
desk.PLAY, desk.ADMIRE, desk.GONE = 1, 0, 9999
def state(): return json.load(urllib.request.urlopen(f"http://{desk.DAD_HOST}/state", timeout=10))
def go(D, line, press):
    v = {"key": "k", "line": line, "phase": "waiting", "seen": time.time(), "events": [], "stop": threading.Event()}
    real = desk.PLAY
    def presser():
        while v["phase"] != "playing": time.sleep(.05)
        s.run(s.DAD, d.PRESS, json.dumps([[f"/do/{b}", {}] for b in press]))
    desk.PLAY = 5; t = threading.Thread(target=presser); t.start(); D.round(v); t.join(); desk.PLAY = real
    return v, state()
D = desk.Desk(); D.fresh()
real_chat, real_sort = sorter.chat, sorter.sort
def down(*a, **k): raise OSError("AI is down")
sorter.chat = down
v, st = go(D, "my new toolbar", ["shopping", "faster", "niceman"])
so = next((e for e in v["events"] if e["step"] == "sorted"), {})
print("AI down:", "PASS" if v["events"][-1]["step"] == "fixed" and so.get("model") is None and "was my new toolbar." in st["letter"] else "FAIL", [e["step"] for e in v["events"]], "model", so.get("model"), flush=True)
D.tidy(); sorter.chat = real_chat
def bad(*a, **k): raise RuntimeError("repair broke")
sorter.sort = bad
v, st = go(D, "the quiet", ["shopping", "faster", "niceman"])
names = {p["name"] for p in st["programs"]}
print("repair breaks:", "PASS" if v["events"][-1]["step"] == "broken" and "was the quiet." in st["letter"] and "Remote Helper" not in names else "FAIL", [e["step"] for e in v["events"]], sorted(names), flush=True)
D.tidy(); print("tidy again:", "PASS" if "was the quiet" not in state()["letter"] else "FAIL")
