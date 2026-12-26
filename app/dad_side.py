"""Small programs the front desk sends to Dad's computer or the practice copy."""

LIST = r'''
import hashlib, json, os
root = os.path.expanduser("~/Dad"); out = {}
for d, _, fs in os.walk(root):
    for f in fs:
        p = os.path.join(d, f); h = hashlib.sha256()
        with open(p, "rb") as fh:
            for b in iter(lambda: fh.read(1 << 20), b""): h.update(b)
        out[os.path.relpath(p, root)] = h.hexdigest()
print(json.dumps(out))
'''

READ = r'''
import base64, json, os, sys
root = os.path.expanduser("~/Dad")
print(json.dumps({p: base64.b64encode(open(os.path.join(root, p), "rb").read()).decode() for p in sys.argv[1:]}))
'''

# argv[1]: {"write": {path: base64}, "remove": [path]}
APPLY = r'''
import base64, json, os, sys
root = os.path.realpath(os.path.expanduser("~/Dad")); plan = json.loads(sys.argv[1])
def safe(p):
    q = os.path.realpath(os.path.join(root, p))
    assert q.startswith(root + os.sep), p
    return q
for p in plan.get("remove", []):
    if os.path.exists(safe(p)): os.remove(safe(p))      # a retry may find it already gone
for p, b in plan.get("write", {}).items():
    q = safe(p); os.makedirs(os.path.dirname(q), exist_ok=True)
    with open(q, "wb") as f: f.write(base64.b64decode(b))
os.sync(); print(json.dumps("ok"))
'''

SEED = r'''
import json, subprocess, sys
subprocess.run([sys.executable, "/home/sprite/app/desktop.py", "seed"], check=True)
subprocess.run(["/.sprite/bin/sprite-env", "services", "start", "http"], capture_output=True, timeout=20)   # it may have been unplugged
import os; os.sync(); print(json.dumps("ok"))
'''

# What the penguins do when nobody presses their button. Works on an unplugged computer too: they are only files.
LET_IN = r'''
import json, sys
sys.path.insert(0, "/home/sprite/app"); import desktop
desktop.penguins(); print(json.dumps("ok"))
'''

# The desktop's own view of itself, or null if it doesn't answer.
ANSWERS = r'''
import json, urllib.request
try: print(urllib.request.urlopen("http://127.0.0.1:8080/state", timeout=3).read().decode())
except Exception: print("null")
'''

# argv: a path on the desktop and a JSON body. Used by tests; the public page goes over the network.
PRESS = r'''
import json, sys, urllib.request
for path, body in json.loads(sys.argv[1]):
    r = urllib.request.Request("http://127.0.0.1:8080" + path, data=json.dumps(body).encode(), method="POST")
    assert json.load(urllib.request.urlopen(r, timeout=20))["ok"], path
print(json.dumps("ok"))
'''
