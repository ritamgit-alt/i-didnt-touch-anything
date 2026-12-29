"""Ask the real AI, once per sentence, about the five changes the rules leave open. The replay plays these back. Runs on `desk`."""
import json, os, sys, tempfile, time
os.environ["DAD_ROOT"] = tempfile.mkdtemp()
import desktop as t, sorter
LINES = ["my new Shopping Buddy", "the grandkids singing", "the quiet when they all went home", "those dancing penguins", "going round the shops with Joan", "Biscuit's new picture on the computer", "letters big enough to read", "always knowing if it's cloudy"]
LINES, PAUSE = LINES[int(sys.argv[1]):int(sys.argv[2])] if len(sys.argv) > 2 else LINES, 14      # the free allowance is counted in words a minute
OPEN = [("shopping", "Programs/Shopping Buddy.json", "new"), ("weather", "Programs/Weather Bar.json", "new"), ("penguins", "Programs/Dancing Penguins.json", "new"), ("picture", "Settings/wallpaper.txt", "changed"), ("bigger", "Settings/text size.txt", "changed")]
out = {"recorded": time.strftime("%Y-%m-%d", time.gmtime()), "answers": {}}
for l in LINES:
    t.seed(); t.finish_letter(l); [t.BUTTONS[b]() for b, *_ in OPEN]
    ch = [{"path": p, "what": w, "text": open(t.at(p)).read()[:600]} for _, p, w in OPEN]
    got, model = sorter.sort(ch, open(t.at(t.LETTER)).read(), sorter.MODELS[:1])          # one model only, so it is one voice
    if got is None: sys.exit(f"no answer: {model}")
    out["model"] = model; out["answers"][l] = {p: list(a) for (_, p, _), a in zip(OPEN, got)}; print(l, [a[0] for a in got], file=sys.stderr, flush=True); time.sleep(PAUSE if l != LINES[-1] else 0)
import memory
out["like"] = {l: memory.alike(l, memory.similar(l)) for l in LINES}      # and the practice letter most like each
print(json.dumps(out, ensure_ascii=False, indent=1))
