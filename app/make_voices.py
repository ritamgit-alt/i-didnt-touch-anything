"""Make Dad's voicemails with Deepgram, through the Sprite's connector. Run once on `desk`.

Each clip is transcribed back, so a mangled one is noticed.
"""
import concurrent.futures as cf, json, os, subprocess, sys, urllib.request

LINES = {
    "vm1": "Hello, it's Dad. The computer's gone funny. I didn't touch anything.",
    "vm2": "It's only me. It was like this when I sat down.",
    "vm3": "Dad here. It's doing the thing again. I haven't touched it. Well, I touched it, but not like that.",
    "vm4": "It's your father. There are penguins. I don't know how penguins got in.",
    "vm5": "Quick question. If a computer says I've won something, have I?",
    "fixed": "All fixed? Oh, lovely. I told you I didn't touch anything.",
}


def gateway():
    out = subprocess.run(["sprite-env", "connectors", "find", "deepgram"], capture_output=True, text=True, check=True, timeout=10).stdout
    return json.loads(out)["connector"]["gateway_base_url"]


def post(url, body, kind, timeout=40):
    r = urllib.request.Request(url, data=body, headers={"content-type": kind})
    with urllib.request.urlopen(r, timeout=timeout) as f:
        return f.read()


def make(base, voice, key, folder):
    path = os.path.join(folder, f"{key}.mp3" if voice == VOICE else f"{key}-{voice}.mp3")
    audio = post(f"{base}/v1/speak?model=aura-2-{voice}-en&encoding=mp3", json.dumps({"text": LINES[key]}).encode(), "application/json")
    open(path, "wb").write(audio)
    heard = json.loads(post(f"{base}/v1/listen?model=nova-3&smart_format=true", audio, "audio/mpeg"))
    return f"{os.path.basename(path):22} {heard['metadata']['duration']:4.1f}s  {heard['results']['channels'][0]['alternatives'][0]['transcript']}"


VOICE = "draco"
if __name__ == "__main__":
    if len(sys.argv) > 1: VOICE = sys.argv[1]
    os.makedirs("audio", exist_ok=True)
    base = gateway()
    jobs = [(VOICE, k) for k in LINES] + [(v, "vm1") for v in sys.argv[2:]]
    with cf.ThreadPoolExecutor(3) as ex:
        for f in [ex.submit(make, base, v, k, "audio") for v, k in jobs]:
            try: print(f.result(), flush=True)
            except Exception as e: print("FAIL", e, getattr(e, "read", lambda: b"")()[:200], flush=True)
