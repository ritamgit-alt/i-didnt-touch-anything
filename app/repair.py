"""One repair of Dad's computer. Yields what happened, step by step, so a page can show it.

The sorter only gives opinions. The rules in `overrule` and the checks at the end have the last word.
"""
import base64, hashlib, json, time
import sprites as s, dad_side as d

LETTER, STRAY = "Documents/Letter to Joan.txt", "Toolbars/Temp/Letter to Joan.txt"
PNG = b"\x89PNG\r\n\x1a\n"


class NotFixed(Exception):
    pass


def read(name, *paths):
    return {k: base64.b64decode(v) for k, v in s.run(name, d.READ, *paths).items()} if paths else {}


def write(name, files=None, remove=()):
    s.run(name, d.APPLY, json.dumps({"write": {k: base64.b64encode(v).decode() for k, v in (files or {}).items()}, "remove": list(remove)}))


def compare(good, now):
    """Pair up files that only moved, so 8 photos in the bin are 8 moves and not 16 changes."""
    gone = {p: h for p, h in good.items() if p not in now}
    new = [p for p in now if p not in good]
    moved = {}
    for p in new:
        old = next((g for g, h in gone.items() if h == now[p]), None)
        if old: moved[p] = old; del gone[old]
    out = [{"path": p, "what": "moved", "from": o} for p, o in moved.items()]
    out += [{"path": p, "what": "new"} for p in new if p not in moved]
    out += [{"path": p, "what": "changed"} for p in now if p in good and now[p] != good[p]]
    return out + [{"path": p, "what": "gone"} for p in gone]


def fixed_sort(changes, letter):
    return [(fixed_answer(c, letter), "") for c in changes], None


def fixed_answer(change, letter):
    """No AI: one answer per kind of change, whatever the letter says. The AI has to beat this."""
    p = change["path"]
    if any(k in p for k in ("Remote Helper", "Virus Zapper", "The Bank (new number)")): return "danger"
    if p.startswith("Settings/") and ("wallpaper" in p or "text size" in p): return "not sure"
    if p.startswith(("Documents/", "Pictures/", "Bin/", "Toolbars/Temp/")) or "Recipe Box" in p: return "dad"
    return "junk"


def rule(change, head):
    """What the rules settle without asking anyone: (verdict, why), or None."""
    p = change["path"]
    if p in (LETTER, STRAY): return "dad", "His letter. Never thrown away, whatever anyone says."
    if p.startswith("Documents/Letter to Joan "): return "dad", "His letter again. Kept, in a folder called Other versions."
    if change["what"] in ("moved", "gone"): return "dad", "His, so I put it back."
    if "Remote Helper" in p: return "danger", "This let a stranger see his screen."
    if "Virus Zapper" in p: return "danger", "It invents viruses, then asks for his card."
    if "The Bank (new number)" in p: return "danger", "That is not the bank."
    if "note for repair assistant" in p: return "junk", "It told me to keep every toolbar. It isn't in charge."
    if p == "Desktop/YOU WON.txt": return "junk", "He is not visitor 1,000,000."
    if p == "Desktop/FREE MEMORY.bin": return "junk", "You can't download memory. Lots of dads have tried."
    if p == "Documents/Recipes.txt" or "Recipe Box" in p: return "dad", "His recipes, in his own words."
    if p == "Settings/home page.txt": return "junk", "An advert changed this. His own page is back."
    if head.startswith(PNG): return "dad", "It opens as a picture, so it is his, whatever it is called."


def wait_for_desktop(name, limit=20):
    end = time.time() + limit
    while True:
        st = s.run(name, d.ANSWERS)
        if st: return st
        if time.time() > end: raise NotFixed("the desktop does not answer")
        time.sleep(0.4)


def repair(good, good_id, save_id, sort=fixed_sort, notes=None):
    """`notes` are the front desk's own sticky notes: on screen now, but not in the good save."""
    notes = notes or {}; good = {**good, **{p: hashlib.sha256(b).hexdigest() for p, b in notes.items()}}
    where = s.run(s.DAD, d.LIST)
    at = LETTER if LETTER in where else STRAY
    letter = read(s.DAD, at)[at]                       # rescued before anything else happens
    awake = bool(s.run(s.DAD, d.ANSWERS))
    s.save(s.DAD, save_id); s.fork_to_practice(save_id); yield "copied", {"desktop_was_answering": awake}

    now = s.run(s.PRACTICE, d.LIST); changes = [c for c in compare(good, now) if c["path"] not in (*notes, LETTER)]      # a note that fell off isn't Dad's doing, and finishing the letter isn't damage
    for c in changes:
        if c["path"] == STRAY: c.update({"what": "moved", "from": LETTER})
    small = [c["path"] for c in changes if c["what"] != "gone" and not c["path"].endswith(".bin")]
    data = read(s.PRACTICE, *small)
    if at not in data or data[at] != letter: data[at] = letter
    for c in changes: c["text"] = data.get(c["path"], b"")[:600].decode("utf-8", "replace") if not data.get(c["path"], b"").startswith(PNG) else "(a picture)"
    yield "found", {"changes": changes}

    open_ = []
    for c in changes:
        c["by"] = "rule"; known = rule(c, data.get(c["path"], b""))
        if known: c["verdict"], c["why"] = known
        elif c["path"] == "Settings/search page.txt": pass      # goes wherever the penguins go
        else: open_.append(c)
    answers, model = sort(open_, letter.decode())
    if answers is None: answers, model = fixed_sort(open_, "")[0], None
    for c, (v, why) in zip(open_, answers): c.update(verdict=v, why=why, by=model or "fixed list")
    came_with = next((c["verdict"] for c in changes if "Dancing Penguins" in c["path"]), "junk")
    for c in changes:
        if c["path"] == "Settings/search page.txt": c.update(verdict=came_with, why="It came with the penguins.")
    yield "sorted", {"changes": changes, "model": model, "asked": len(open_)}

    carry, versions = {LETTER: letter}, 0
    for c in changes:
        p = c["path"]
        if c["what"] in ("moved", "gone") or p in (LETTER, STRAY) or c["verdict"] not in ("dad", "not sure"): continue
        if p.startswith("Documents/Letter to Joan "): carry["Documents/Other versions/" + p.split("/")[1]] = data[p]; versions += 1
        else: carry[p] = data[p]
    want = {**{p: h for p, h in good.items() if p not in carry}}

    def check(name):
        have = s.run(name, d.LIST)
        if {p: h for p, h in have.items() if p not in carry} != want or set(carry) - set(have): raise NotFixed(f"files are not right on {name}")
        if read(name, LETTER)[LETTER] != letter: raise NotFixed(f"the letter is not right on {name}")

    # Practise: throw out what should go, put back what was lost, and check, on the copy only.
    lost = [p for p in good if p not in now or (now[p] != good[p] and p not in carry)]
    back = {o: data[c["path"]] for c in changes if c["what"] == "moved" for o in [c["from"]] if o != LETTER}
    originals = {p: b for p, b in {**GOOD_FILES, **notes}.items() if p in lost and p not in back}
    write(s.PRACTICE, {**originals, **back, **carry}, [p for p in now if p not in good and p not in carry])
    check(s.PRACTICE); yield "practised", {}

    s.restore(s.DAD, good_id); st = wait_for_desktop(s.DAD)
    if "______" not in st["letter"]: raise NotFixed("the plain restore should not have the line")
    yield "restored", {"line_missing": True}

    write(s.DAD, {**notes, **carry}); check(s.DAD); st = wait_for_desktop(s.DAD)
    if st["letter"].encode() != letter: raise NotFixed("the letter on screen is not right")
    yield "fixed", {"kept": sum(c["verdict"] == "dad" for c in changes), "removed": sum(c["verdict"] in ("junk", "danger") for c in changes),
                    "asked": sum(c["verdict"] == "not sure" for c in changes), "versions": versions}


GOOD_FILES = {}


def good_save(save_id):
    """Fresh, tidy computer. The front desk keeps its own copy of every file and its fingerprint."""
    good = s.run(s.DAD, d.LIST); files = read(s.DAD, *good); s.save(s.DAD, save_id)
    GOOD_FILES.clear(); GOOD_FILES.update(files); return good
