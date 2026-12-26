"""What the front desk may do to Dad's computer and its practice copy.

Runs on the `desk` Sprite. Goes through the Sprite's own socket and service grants,
so no Fly.io token is stored on any machine.
"""
import base64, http.client, json, socket, subprocess, time, zlib

DAD, PRACTICE, SOCKET = "dads-computer", "practice", "/.sprite/api.sock"


class SpriteError(Exception):
    status = None


OWN_FAULT = "internal_error"      # the platform sometimes says 400 when the fault is its own, so that is worth another try


class _Conn(http.client.HTTPConnection):
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(60)
        self.sock.connect(SOCKET)


def control(name, action, body, tries=4):
    """Ask the platform for one action. Retries when it is busy or timed out.

    After a timeout the action may have happened anyway, so "already exists" then counts as done.
    """
    timed_out = False
    for n in range(tries):
        c = _Conn("sprite")
        c.request("POST", f"/v1/sprites/{name}/control/{action}", json.dumps(body),
                  {"content-type": "application/json"})
        r = c.getresponse()
        text = r.read().decode()
        c.close()
        if r.status < 300:
            return text
        if timed_out and r.status in (400, 403, 409, 422) and any(w in text for w in ("exist", "taken", "in use")): return text
        timed_out |= r.status in (502, 504) or OWN_FAULT in text
        if (r.status in (409, 429, 502, 503, 504) or OWN_FAULT in text) and n < tries - 1:
            print(f"  retry {action} {name}: {r.status} {text[:160]}", flush=True)
            time.sleep(1.5 * (n + 1))
            continue
        e = SpriteError(f"{action} {name}: {r.status} {text[:300]}"); e.status = r.status
        raise e


def save(name, save_id):
    control(name, "checkpoint", {"checkpoint_id": save_id})


def restore(name, save_id):
    control(name, "restore", {"checkpoint_id": save_id})


def fork_to_practice(save_id):
    control(DAD, "fork", {"checkpoint_id": save_id, "new_sprite_name": PRACTICE})


def destroy_practice():
    """Afterwards there is no practice copy. Anything but "there wasn't one" is an error: a leftover would spoil the next repair."""
    # The grant covers every machine labelled `dad`, Dad's own included, so the name is fixed here.
    try: control(PRACTICE, "destroy", {})
    except SpriteError as e:
        if e.status != 404: raise


PIECE = 8000  # the platform refuses any single argument over 8,192 bytes
UNPACK = "import base64,json,sys,zlib;s,a=json.loads(zlib.decompress(base64.b64decode(''.join(sys.argv[1:]))));sys.argv=['-']+a;exec(s)"


def run(name, script, *args, tries=3):
    """Run Python source on another machine and return what it printed as JSON."""
    packed = base64.b64encode(zlib.compress(json.dumps([script, args]).encode())).decode()
    argv = ["python3", "-c", UNPACK, *(packed[i:i + PIECE] for i in range(0, len(packed), PIECE))]
    for n in range(tries):
        p = subprocess.run(["sprite-env", "sprite", "exec", name, "--no-stream", "--user", "sprite", "--", *argv],
                           capture_output=True, text=True, timeout=60)
        if p.returncode == 0:
            out = json.loads(p.stdout)
            if out.get("exit_status") != 0: raise SpriteError(f"exec {name}: {out.get('stderr', '')[-400:]}")
            if out.get("truncated"): raise SpriteError(f"exec {name}: the answer was cut short")
            return json.loads(out["stdout"])
        err = p.stderr[-300:]
        if n == tries - 1 or ("status=40" in err and OWN_FAULT not in p.stderr): raise SpriteError(f"exec {name}: {err}")
        print(f"  retry exec {name}: {err.strip()}", flush=True)
        time.sleep(1.5 * (n + 1))
