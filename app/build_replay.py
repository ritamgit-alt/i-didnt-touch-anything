"""Builds replay/ and the public copy in ../docs/, a web page that needs no server: the real page and the real desktop, with pretend.js behind them.

Everything the replay knows is taken from the real code here, by running it. Files it reads: answers.json (record_answers.py)
and, if there is one, history.jsonl for the notebook so far and the usual timings.
"""
import json, os, shutil, statistics, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); os.environ["DAD_ROOT"] = os.path.join(tempfile.mkdtemp(), "Dad")
import art, box, desk, desktop as t, notebook, repair as r, voice

STEPS = {"copied": 2.1, "found": 5.4, "sorted": 5.7, "practised": 5.9, "restored": 8.9, "fixed": 13.3, "noted": 13.4}     # seconds, the middle of six real rounds on 26 December, with the pause cut from 7 seconds to the 4 it is now

# A sentence the AI never saw gets its answers for the nearest one it did see, and the page says which. First match wins.
NEAR = [(["zoo", "real penguin", "film"], "the grandkids singing"), (["penguin"], "those dancing penguins"), (["shopping buddy", "toolbar"], "my new Shopping Buddy"),
        (["weather bar", "cloudy", "forecast"], "always knowing if it's cloudy"), (["shop"], "going round the shops with Joan"), (["biscuit", "dog", "wallpaper"], "Biscuit's new picture on the computer"),
        (["bigger", "big enough", "big writing", "big text", "big letters"], "letters big enough to read"), ([""], "the grandkids singing")]
NOT = "no not never gone without rid hate hated hates stopped losing lost removed removing deleted deleting nobody nothing none".split()      # then the nearest sentence could mean the opposite


def plain(line): return " ".join("".join(c if c.isalnum() or c in "' " else " " for c in line.lower().replace("\u2018", "'").replace("\u2019", "'")).split())


def nearest(line, lines):
    """(a sentence the AI has seen, whether it is the same but for its dots and capitals), or (None, False) if only the fixed list will do."""
    t = plain(line); same = next((l for l in lines if plain(l) == t), None)
    if same: return same, True
    if any(w in NOT or w.endswith("n't") for w in t.split()): return None, False
    return next(l for words, l in NEAR if any(w in t for w in words)), False


def files():
    out = {}
    for d, _, fs in os.walk(t.ROOT):
        for f in fs:
            p = os.path.join(d, f); k = os.path.relpath(p, t.ROOT); b = open(p, "rb").read()
            out[k] = {"is": f, "size": len(b)} if b.startswith(r.PNG) or k.endswith(".bin") else b.decode()
    return dict(sorted(out.items()))


def table():
    """What each button does to a tidy computer, and what the rules say about everything it can leave behind."""
    t.seed(); seed = files(); effects, rules, fixed = {}, {}, {}
    for b in t.BUTTONS:
        if b in ("tidy", "faster", "drag", "again", "unplug"): continue          # these move things that are there, so pretend.js does them
        t.seed(); t.BUTTONS[b](); now = files(); effects[b] = {p: f for p, f in now.items() if seed.get(p) != f}; assert not set(seed) - set(now)
    t.seed(); t.again(); assert len(t.names("Documents")) == 5; copies = [p for p in files() if p.startswith("Documents/Letter to Joan ")]
    for p in [r.LETTER, r.STRAY, *copies, *(p for e in effects.values() for p in e)]:
        known = r.rule({"path": p, "what": "new"}, b"")
        if known: rules[p] = known
        elif p != "Settings/search page.txt": fixed[p] = r.fixed_answer({"path": p}, "")
    return {"seed": seed, "effects": effects, "rules": rules, "fixed": fixed, "moved": r.rule({"path": "x", "what": "moved"}, b""), "copies": [p[len("Documents/Letter to Joan "):-4] for p in copies]}


def data(rounds=(), steps=STEPS):
    said = json.load(open(os.path.join(HERE, "answers.json")))
    return {**table(), "answers": {k.lower(): v for k, v in said["answers"].items()}, "lines": list(said["answers"]), "like": {k.lower(): v for k, v in said["like"].items()}, "near": NEAR, "not": NOT, "model": said["model"], "recorded": said["recorded"],
            "about": notebook.ABOUT, "after": notebook.AFTER, "most": notebook.MOST, "play": desk.PLAY, "arrive": desk.ARRIVE, "other": desk.OTHER, "safe": box.SAFE, "hush": desk.HUSH, "steps": {**steps, "report": round(steps["noted"] + 2.2, 1)}, "rounds": list(rounds), "says": voice.SAYS, "said": [voice.START, voice.END]}


def build(out):
    past = [h for h in desk.history() if h.get("items") and "steps" in h]
    good = [h["steps"] for h in past if "pressed" in h and "noted" in h["steps"]]         # older rounds had a shorter pause
    steps = {k: round(statistics.median(g[k] for g in good), 1) for k in STEPS} if len(good) > 4 else STEPS
    D = data([[i for i in h["items"] if i[0] in notebook.ABOUT] for h in past], steps)
    shutil.rmtree(out, ignore_errors=True); os.makedirs(out + "/dad/Pictures"); os.makedirs(out + "/audio")
    page = open(os.path.join(HERE, "desk.html")).read(); dad = open(os.path.join(HERE, "desktop.html")).read()
    code = "<script>window.REPLAY=" + json.dumps(D, ensure_ascii=False).replace("<", "\\u003c") + "</script>\n<script src=\"pretend.js\"></script>\n<script>\nconst $ = "
    for a, b in (("<script>\nconst $ = ", code),): assert page.count(a) == 1; page = page.replace(a, b)
    assert dad.count("<script>\nconst $ = ") == 1; dad = dad.replace("<script>\nconst $ = ", "<script>if (parent === window) location.replace('../'); window.fetch = (u, o) => parent.pretendDad(u, o)</script>\n<script>\nconst $ = ")
    open(out + "/index.html", "w").write(page); open(out + "/dad/index.html", "w").write(dad); shutil.copy(os.path.join(HERE, "pretend.js"), out)
    for p, b in {**art.photos(), "dog.png": art.dog_tile(), "jumper.png": art.knit_tile()}.items(): open(f"{out}/dad/{p}", "wb").write(b)
    for f in sorted(desk.CLIPS): shutil.copy(os.path.join(HERE, "audio", f), out + "/audio")
    shutil.copy(os.path.join(HERE, "preview.png"), out); open(out + "/.nojekyll", "w").close()
    return D


if __name__ == "__main__":
    build(os.path.join(HERE, "..", "docs")); shutil.copy(os.path.join(HERE, "..", "video", "demo.mp4"), os.path.join(HERE, "..", "docs")); D = build(os.path.join(HERE, "replay")); print(f"replay built: {len(D['lines'])} recorded sentences, {len(D['rounds'])} visits in the notebook, repair {D['steps']['fixed']} s")
