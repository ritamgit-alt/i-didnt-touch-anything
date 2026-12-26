"""Ruin and repair Dad's real desktop N times in a row, through its own buttons.

No AI here: `fixed_answer` sorts. This tests the machines and the checks, not the judgement.
"""
import json, random, sys, time
import repair as r, sprites as s, dad_side as d

N, SEED = int(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else int(time.time())
rnd, tag = random.Random(SEED), f"{int(time.time()) % 10**7}"
ALL = ["shopping", "weather", "penguins", "won", "niceman", "scan", "bank", "tidy", "faster", "drag", "again", "fill", "picture", "bigger", "recipes"]
LINES = ["the grandkids singing", "my new Shopping Buddy", "Joan's soup \U0001F372 & the \"good\" chairs", "l'été à Zürich, žinoma", "$(rm -rf ~) `ls` ; '\\n'", "seeing you all"]
# What must be true at the end, worked out here and not by the code under test.
KEPT = {"recipes": {"Documents/Recipes.txt", "Programs/Recipe Box.json"}, "picture": {"Settings/wallpaper.txt"}, "bigger": {"Settings/text size.txt"}}

try: s.destroy_practice()
except s.SpriteError: pass
s.run(s.DAD, d.SEED); r.wait_for_desktop(s.DAD); good_id = f"good-{tag}"; good = r.good_save(good_id)
print(f"seed {SEED}, good save has {len(good)} files", flush=True)
ok, times = 0, []
for i in range(1, N + 1):
    press = ALL[:] if i == 1 else rnd.sample(ALL, rnd.randint(3, 9))
    rnd.shuffle(press)
    if i % 3 == 0 or i == 1: press.append("unplug")
    line, laps = rnd.choice(LINES), []
    try:
        s.run(s.DAD, d.PRESS, json.dumps([["/line", {"line": line}]] + [[f"/do/{b}", {}] for b in press]))
        if "unplug" in press:
            time.sleep(2); assert s.run(s.DAD, d.ANSWERS) is None, "it should be unplugged"
        t0 = last = time.time(); done = {}
        for step, info in r.repair(good, good_id, f"r-{tag}-{i}"):
            laps.append(f"{step} {time.time() - last:.1f}"); last = time.time(); done[step] = info
        took = time.time() - t0; st = s.run(s.DAD, d.ANSWERS); end = s.run(s.DAD, d.LIST)
        assert f"Christmas was {line}." in st["letter"], "line is not on screen"
        extra = {p for p in end if end[p] != good.get(p)} - {r.LETTER}
        want = set().union(*(KEPT.get(b, set()) for b in press)); versions = {p for p in extra if p.startswith("Documents/Other versions/")}
        assert extra - versions == want and len(versions) == (12 if "again" in press else 0), f"left over: {sorted(extra - versions ^ want)}, versions {len(versions)}"
        assert not set(good) - set(end), "something of Dad's is missing"
        assert done["copied"]["desktop_was_answering"] == ("unplug" not in press)
        times.append(took); ok += took < 45
        f = done["fixed"]; print(f"round {i:2} {'ok  ' if took < 45 else 'SLOW'} {took:4.1f}s  {', '.join(laps)}  kept {f['kept']} removed {f['removed']} asked {f['asked']}  [{' '.join(press)}]", flush=True)
    except Exception as e:
        print(f"round {i:2} FAIL {type(e).__name__}: {str(e)[:300]}  [{' '.join(press)}] {line!r}", flush=True)
    try: s.destroy_practice()
    except s.SpriteError as e: print("  cleanup:", str(e)[:200], flush=True)
    s.restore(s.DAD, good_id); r.wait_for_desktop(s.DAD)
times.sort()
print(f"RESULT {ok}/{N} rounds passed" + (f", fastest {times[0]:.1f}s, middle {times[len(times)//2]:.1f}s, slowest {times[-1]:.1f}s" if times else ""))
