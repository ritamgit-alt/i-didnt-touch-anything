"""The safety record: every repair is logged in WorkOS Audit Logs, away from both machines.

Mr Plug can rewrite a man's whole computer, so somebody else should hold the list of what he did. He sends one event
per repair, with one target for each thing that had changed: what he did with it, and whether a rule, the AI or the
similar letters decided. WorkOS has no call to edit an event, though the key could delete the whole family. The key stays in the Sprite's connector.

Nothing a visitor wrote is sent, and nor is anything the AI said, because it may quote the letter.
If WorkOS is not connected or does not answer, the repair stands and the page doesn't claim it was logged.

python3 trail.py setup    makes the family and says what an event looks like. Once.
python3 trail.py read     asks WorkOS for today's record and prints it.
"""
import csv, io, json, re, subprocess, sys, time, urllib.error, urllib.request

ACTION, FAMILY, WHO = "computer.repaired", "dads-family", {"type": "agent", "id": "mr-plug", "name": "Mr Plug"}
DID = {"dad": "kept", "junk": "removed", "danger": "removed, not safe", "not sure": "left alone"}
TEXT = {"type": "string"}
SHAPE = {"targets": [{"type": "computer"}, {"type": "change", "metadata": {"type": "object", "properties": {"did": TEXT, "decided_by": TEXT}}}],
         "metadata": {"type": "object", "properties": {"seconds": TEXT, "changes": TEXT, "saved_state": TEXT, "result": TEXT}}}
base, family = None, None


def gateway():
    global base
    if not base:
        out = subprocess.run(["sprite-env", "connectors", "list"], capture_output=True, text=True, check=True, timeout=10).stdout
        base = next((c["gateway_base_url"].rstrip("/") for c in json.loads(out)["connections"] if c.get("upstream_host") == "api.workos.com"), None)
    return base


def call(path, body=None, once=None):
    q = urllib.request.Request(gateway() + path, None if body is None else json.dumps(body).encode(), {"content-type": "application/json", "user-agent": "dads-computer/1.0", **({"idempotency-key": once} if once else {})})
    with urllib.request.urlopen(q, timeout=6) as a: return json.loads(a.read() or b"{}")


def family_id():
    global family
    if not family: family = call(f"/organizations/external_id/{FAMILY}")["id"]
    return family


def stamp(at): return time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(at))


def event(at, seconds, changes, saved, worked=True):
    """One repair. `changes` as the repair sorted them, `saved` the saved day he went back to."""
    def by(c): return c["by"] if c["by"] in ("rule", "similar letters", "fixed list") else "AI"
    def thing(c): p = c["path"]; return {"type": "change", "id": re.sub(r"[^A-Za-z0-9/._-]+", "-", p), "name": p.split("/")[-1], "metadata": {"did": DID[c["verdict"]], "decided_by": by(c)}}
    return {"action": ACTION, "occurred_at": stamp(at), "actor": WHO, "targets": [{"type": "computer", "id": "dads-computer", "name": "Dad's computer"}, *map(thing, changes)],
            "context": {"location": "desk"}, "metadata": {"seconds": str(seconds), "changes": str(len(changes)), "saved_state": saved, "result": "repaired" if worked else "failed, so I put the saved day back"}}


def log(name, at, seconds, changes, saved, worked=True):
    """True once WorkOS has taken the event. `name` is the round's own, so sending it twice can't log it twice."""
    try:
        if not gateway(): return False
        return call("/audit_logs/events", {"organization_id": family_id(), "event": event(at, seconds, changes, saved, worked)}, name).get("success") is True
    except Exception as e: print("  trail:", type(e).__name__, getattr(e, "code", ""), flush=True); return False


def setup():
    try: family_id()
    except urllib.error.HTTPError as e:
        if e.code != 404: raise
        call("/organizations", {"name": "Dad's family", "external_id": FAMILY})
    print("family", family_id()); print("event", call(f"/audit_logs/actions/{ACTION}/schemas", SHAPE).get("version"))


def read():
    """The record as WorkOS has it: a list of rows."""
    now = time.time(); x = call("/audit_logs/exports", {"organization_id": family_id(), "range_start": stamp(now - 86400), "range_end": stamp(now + 60)})
    for _ in range(20):
        if x["state"] != "pending": break
        time.sleep(1.5); x = call(f"/audit_logs/exports/{x['id']}")
    if x["state"] != "ready": raise RuntimeError(f"export {x['state']}")
    with urllib.request.urlopen(x["url"], timeout=15) as a: return list(csv.DictReader(io.StringIO(a.read().decode())))


if __name__ == "__main__":
    if not gateway(): sys.exit("WorkOS is not connected to this Sprite.")
    if sys.argv[1:] == ["setup"]: setup()
    else: [print(json.dumps(row)) for row in read()]
