"""What Dad says when he hears it's fixed, spoken as the visitor waits, by Deepgram through the Sprite's connector.

It depends on what the letter saved: keep his Shopping Buddy and he thanks you for it. The sentences are all mine, so no
visitor's words are ever sent to be spoken. If Deepgram is slow or away, a saved clip of the same words plays instead.
"""
import json, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
import make_voices as m

START, END = "All fixed? Oh, lovely.", "I told you I didn't touch anything."
SAYS = [                                                   # (file, whether it stayed, clip, what he says about it). First match wins
    ("Shopping Buddy.json", True, "said-buddy", "And you kept my Shopping Buddy. He's very good, he finds the deals."),
    ("Weather Bar.json", True, "said-weather", "And I've still got my Weather Bar. It says cloudy."),
    ("Dancing Penguins.json", True, "said-penguins", "And the penguins can stay? Oh, good."),
    ("Remote Helper.json", False, "said-man", "That nice man hasn't rung back, though."),
    ("YOU WON.txt", False, "said-cruise", "So I'm not going on a cruise, then."),
    ("Shopping Buddy.json", False, "said-nobuddy", "Where's that Shopping Buddy gone? He only wanted to help."),
    ("Dancing Penguins.json", False, "said-nopenguins", "It's gone very quiet without the penguins."),
]
STAYS = {"dad", "not sure"}


def reply(changes):
    """(clip, sentence) for what was kept and what went."""
    got = {c["path"].split("/")[-1]: c["verdict"] in STAYS for c in changes}
    clip, more = next(((clip, more) for f, stayed, clip, more in SAYS if got.get(f) == stayed), ("fixed", ""))
    return clip, " ".join(x for x in (START, more, END) if x)


def speak(text, base=None):
    """The words as an mp3, made now."""
    got = m.post(f"{base or m.gateway()}/v1/speak?model=aura-2-{m.VOICE}-en&encoding=mp3", json.dumps({"text": text}).encode(), "application/json", 8)
    if len(got) < 2000 or not (got[:3] == b"ID3" or got[0] == 0xFF): raise ValueError("that isn't an mp3")
    return got


class Live:
    """Started as soon as the letter has been read, so it's ready when Dad is. Nothing waits for it."""
    def __init__(self, changes):
        self.clip, self.text = reply(changes); self.audio = None
        threading.Thread(target=self.make, daemon=True).start()

    def make(self):
        try: self.audio = speak(self.text)
        except Exception as e: print("  voice:", type(e).__name__, getattr(e, "code", ""), flush=True)

    def info(self): return {"text": self.text, "file": "live.mp3" if self.audio else self.clip + ".mp3", "live": bool(self.audio)}


if __name__ == "__main__":                                 # the saved clips, each transcribed back so a mangled one is noticed
    os.makedirs("audio", exist_ok=True); base = m.gateway()
    def make(row):
        text = " ".join((START, row[3], END)); audio = speak(text, base); open(f"audio/{row[2]}.mp3", "wb").write(audio)
        heard = json.loads(m.post(f"{base}/v1/listen?model=nova-3&smart_format=true", audio, "audio/mpeg"))
        return f"{row[2]:18} {heard['metadata']['duration']:4.1f}s {len(audio):6} {heard['results']['channels'][0]['alternatives'][0]['transcript']}"
    with ThreadPoolExecutor(3) as ex:
        for line in ex.map(make, SAYS): print(line, flush=True)
