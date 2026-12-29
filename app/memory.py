"""The letters I practised on, kept in Pinecone and searched by meaning, through the Sprite's connector.

Before a repair I look up the three practice letters most like today's. The page shows the nearest one. If every AI is
busy, they also decide what's his, which is better than the fixed list because that one can't read a letter at all.
Today's letter is only used to search. It is never added, so nothing a visitor wrote is kept in Pinecone.

python3 memory.py learn      puts practice.json into Pinecone
python3 memory.py test       tries it on check_letters.json, which it has never seen
"""
import collections, json, os, subprocess, sys, threading, time, urllib.error, urllib.request
import repair

INDEX, SPACE, NEAREST, NAME = "practice-letters", "letters", 3, "similar letters"
HERE = os.path.dirname(os.path.abspath(__file__)); base = None
START = "The best thing about this Christmas was "
FILE = {"shopping": "Shopping Buddy.json", "weather": "Weather Bar.json", "penguins": "Dancing Penguins.json", "picture": "wallpaper.txt", "bigger": "text size.txt"}


def call(path, body=None, kind="application/json", timeout=6):
    global base
    if not base:
        out = subprocess.run(["sprite-env", "connectors", "list"], capture_output=True, text=True, check=True, timeout=10).stdout
        base = next(c["gateway_base_url"].rstrip("/") for c in json.loads(out)["connections"] if c.get("provider") == "pinecone")
    q = urllib.request.Request(base + path, body if body is None or isinstance(body, bytes) else json.dumps(body).encode(), {"content-type": kind, "user-agent": "dads-computer/1.0", "x-pinecone-api-version": "2025-10"})
    with urllib.request.urlopen(q, timeout=timeout) as a: return json.loads(a.read() or b"{}")


def similar(line):
    """The practice letters nearest in meaning, nearest first."""
    got = call(f"/indexes/{INDEX}/records/namespaces/{SPACE}/search", {"query": {"inputs": {"text": START + line}, "top_k": 8}, "fields": ["line", "kind", "about"]})
    return [{**h["fields"], "score": h["_score"]} for h in got["result"]["hits"]]


def liked(near):
    """The button he is glad about, if the nearest letters agree on one."""
    vote = collections.Counter()
    for n in near[:NEAREST]: vote[(n["kind"], n["about"])] += n["score"]
    kind, about = max(vote, key=vote.get) if vote else ("", "")
    return about if kind == "likes" else None


def plain(line): return "".join(c for c in line.lower() if c.isalnum())


def alike(line, near):
    """The nearest practice letter to show: never the same sentence, and one that says the same thing about what's his."""
    about = liked(near)
    return next((n["line"] for n in near if plain(n["line"]) != plain(line) and (n["kind"] == "likes" and n["about"] == about if about else n["kind"] != "likes")), None)


class Recall:
    """Looks the letter up while the visitor plays, so nothing waits for it."""
    def __init__(self, line):
        self.near, self.like = [], None; threading.Thread(target=self.look, args=(line,), daemon=True).start()

    def look(self, line):
        try: near = similar(line); self.like = alike(line, near); self.near = near
        except Exception as e: print("  memory:", type(e).__name__, getattr(e, "code", ""), flush=True)

    def sort(self, changes):
        """What to do when no AI answers. (None, reason) if the memory didn't answer either."""
        if not self.near: return None, "no memory"
        his = FILE.get(liked(self.near)); plain = repair.fixed_sort(changes, "")[0]
        return [("dad", "He sounds glad of it, going by letters like this one.") if c["path"].split("/")[-1] == his else a for c, a in zip(changes, plain)], NAME


def learn():
    if INDEX not in [i["name"] for i in call("/indexes")["indexes"]]:
        call("/indexes/create-for-model", {"name": INDEX, "cloud": "aws", "region": "us-east-1", "embed": {"model": "llama-text-embed-v2", "field_map": {"text": "text"}}}, timeout=30)
    while not call(f"/indexes/{INDEX}")["status"]["ready"]: time.sleep(1)
    rows = [{"_id": f"letter-{i:02}", "text": START + c["line"], **c} for i, c in enumerate(json.load(open(os.path.join(HERE, "practice.json"))), 1)]
    call(f"/indexes/{INDEX}/records/namespaces/{SPACE}/upsert", "\n".join(json.dumps(r, ensure_ascii=False) for r in rows).encode(), "application/x-ndjson", 30)
    for _ in range(30):
        if any(n["line"] == rows[-1]["line"] for n in similar(rows[-1]["line"])): break
        time.sleep(1)
    print(len(rows), "practice letters in Pinecone")


def test():
    cases = json.load(open(os.path.join(HERE, "check_letters.json"))); right = kept = wrong = 0; slow = 0
    for c in cases:
        t = time.time(); near = similar(c["line"]); slow = max(slow, time.time() - t); got, want = liked(near), c["about"] if c["kind"] == "likes" else None
        right += got == want; kept += want is not None and got == want; wrong += want is None and got is not None
        if got != want: print(f"  missed: {c['kind']} {c['about']} | {c['line']} | nearest: {near[0]['line']}")
    n = sum(c["kind"] == "likes" for c in cases)
    if "show" in sys.argv: [print(f"  {c['line'][:50]} | {alike(c['line'], similar(c['line']))}") for c in cases]
    print(f"{len(cases)} new letters. Memory: {right} right, kept what he likes {kept} of {n}, kept by mistake {wrong}. Fixed list: {len(cases) - n} right, 0 of {n}, 0. Slowest look-up {slow:.2f}s")


if __name__ == "__main__": {"learn": learn, "test": test}[sys.argv[1]]()
