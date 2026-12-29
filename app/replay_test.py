"""Does the replay end up exactly where the real code does? Same random damage through both, compared file by file. Needs node.

The real repair runs here on two folders instead of two machines. Only the machines are pretend: every rule is the real one.
"""
import base64, contextlib, io, json, os, random, shutil, subprocess, sys, tempfile, time
import build_replay as B, desk, desktop as t, notebook, repair as r, dad_side as d, voice, box
N, SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 200, int(sys.argv[2]) if len(sys.argv) > 2 else 1
top = tempfile.mkdtemp(); homes = {n: f"{top}/{n}" for n in (r.s.DAD, r.s.PRACTICE)}; saves = f"{top}/saves"; on = [True]
os.makedirs(homes[r.s.DAD])
def use(home): t.ROOT = home + "/Dad"
def run(name, script, *args):
    use(homes[name])
    if script == d.ANSWERS: return t.state() if on[0] else None
    old, sys.argv, out = sys.argv, ["-", *args], io.StringIO(); os.environ["HOME"] = homes[name]
    try:
        with contextlib.redirect_stdout(out): exec(script, {})
    finally: sys.argv = old
    return json.loads(out.getvalue())
def copy(a, b): shutil.rmtree(b, ignore_errors=True); shutil.copytree(a, b)
def restore(n, i): copy(f"{saves}/{i}", homes[n]); on[0] = True
r.s.run, r.s.save, r.s.restore, r.s.fork_to_practice = run, lambda n, i: copy(homes[n], f"{saves}/{i}"), restore, lambda i: copy(f"{saves}/{i}", homes[r.s.PRACTICE])
os.sync = lambda: None; big = t.fill
def fill(): t.put("Desktop/FREE MEMORY.bin", b"\0big")                     # 200 MB each time would be slow and prove nothing more
t.BUTTONS["fill"] = fill

rnd = random.Random(SEED); D = B.data(); keep = rnd.random
lines = D["lines"] + ["l'été à Zürich 🎄", "$& $1 `x` <b>", "  tea .  ", "My Weather Bar. I love it so much", "The grandkids singing!", "Those DANCING penguins!!", "no more penguins", "the penguins that didn't come", "a toolbar of my own", "bigger writing", "seeing real penguins at the zoo", "\u2018always knowing if it\u2019s cloudy", "\u2026?!"]; cases, real = [], []
use(homes[r.s.DAD]); t.seed(); good = r.good_save("good"); book = notebook.Notebook()
for i in range(N):
    press = rnd.sample(list(t.BUTTONS), rnd.choice([0, 1, 2, 4, 6, 9, 16]) if i else 16); line = rnd.choice(lines); r.s.restore(r.s.DAD, "good"); use(homes[r.s.DAD])
    if i % 50 == 0: book = notebook.Notebook()
    if rnd.random() < 0.3: book.quiet ^= {rnd.choice(list(notebook.NAME))}      # the family bins a note, or fetches it back
    quiet = sorted(book.quiet); notes = book.files(); r.write(r.s.DAD, notes); use(homes[r.s.DAD]); assert t.finish_letter(line)
    for b in press:
        if b == "unplug": on[0] = False
        else: t.BUTTONS[b]()
    if i % 7 == 3: shutil.rmtree(t.at("Notes"), ignore_errors=True)            # the notes fell off: the repair must cope
    if "penguins" not in press: t.penguins()
    before = t.state(); hit, exact = B.nearest(t.clean(line), D["lines"]); said = D["answers"][hit.lower()] if hit else None
    def sort(ch, letter): return ([], None) if not ch else ([tuple(said[c["path"]]) for c in ch], D["model"]) if said else (None, "")
    ev = [[k, v] for k, v in r.repair(good, "good", "r", sort, notes)]
    ch = next(v for k, v in ev if k == "sorted")["changes"]; own = "penguins" not in press; items = desk.notable(ch, own)
    said_ = book.learn(items); use(homes[r.s.DAD])
    cases.append({"line": line, "press": press, "fresh": i % 50 == 0, "fell": i % 7 == 3, "quiet": quiet, "at": 1798000000 + i * 40000}); real.append({"before": before, "after": t.state(), "events": ev, "lines": said_, "notes": {k: v.decode() for k, v in book.files().items()}, "other": desk.other_line(t.clean(line), [c for c in ch if c["by"] != "rule"]) if exact else "", "near": hit if hit and not exact else None, "said": list(voice.reply(ch)), "report": list(box.report(1798000000 + i * 40000, 7, ch, said_)), "book": book.text(), "files": box.notes(book)})
js = f"""require({json.dumps(os.path.join(B.HERE, 'pretend.js'))}); const {{D, cases}} = JSON.parse(require('fs').readFileSync(0)), P = globalThis.Pretend; let book, out = []
for (const c of cases) {{ if (c.fresh) book = new P.Notebook(D, []); book.quiet = new Set(c.quiet); const pc = new P.Computer(D), notes = book.files(); Object.assign(pc.files, notes); const line = P.clean(c.line); pc.line(line); for (const b of c.press) pc.press(b); const own = !c.press.includes('penguins'); if (own) pc.letIn(); if (c.fell) for (const p in notes) delete pc.files[p]
 const before = pc.state(), r = P.repair(D, pc, line, notes), lines = book.learn(P.notable(r.changes, own)), o = P.other(D, line, r.changes); pc.files = r.fixed
 out.push({{before, after: pc.state(), events: r.events, lines, notes: book.files(), other: o.recorded ? '' : o.line, near: r.events.find(e => e[0] === 'sorted')[1].near ?? null, said: (x => [x.file.slice(0, -4), x.text])(P.said(D, r.changes)), report: (x => [x.name, x.text])(P.report(D, c.at, 7, r.changes, lines)), book: book.text(), files: book.notes()}}) }}
console.log(JSON.stringify(out))"""
got = json.loads(subprocess.run(["node", "-e", js], input=json.dumps({"D": D, "cases": cases}), capture_output=True, text=True, check=True).stdout)
def tidy(x):
    """Folders have no order, and the big file and the pictures are only stood in for."""
    x = json.loads(json.dumps(x))
    for st in (x["before"], x["after"]):
        for f in st["Documents"]: f["size"] = 0 if f["name"] == "Other versions" else f["size"]
        for f in st["Desktop"]: f["size"] = 0 if f["name"].endswith(".bin") else f["size"]
    for _, e in x["events"]:
        e.pop("near", None)
        for c in e.get("changes", []): c.pop("text", None)
        if "changes" in e: e["changes"].sort(key=lambda c: c["path"])
        if _ == "found": e["changes"] = [{k: c[k] for k in ("path", "what", "from") if k in c} for c in e["changes"]]
    return x
bad = 0
for c, a, b in zip(cases, map(tidy, real), map(tidy, got)):
    wrong = [k for k in a if a[k] != b[k]]; bad += bool(wrong)
    if wrong and bad < 4: k = wrong[0]; print("DIFFERENT", c, wrong, "\n real  ", json.dumps(a[k], ensure_ascii=False)[:1500], "\n replay", json.dumps(b[k], ensure_ascii=False)[:1500])
shutil.rmtree(top); used = {b for c in cases for b in c["press"]}
print(f"{N - bad} of {N} visits end the same in the replay as in the real code; {len(used)} of {len(t.BUTTONS)} buttons used, {sum(c['line'] in D['lines'] for c in cases)} with a recorded answer"); sys.exit(bool(bad))
