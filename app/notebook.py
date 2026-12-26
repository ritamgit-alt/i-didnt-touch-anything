"""What the front desk remembers about Dad between visits, and the sticky notes it leaves on his screen.

Worked out from history.jsonl, which lives on the front desk, so restoring Dad's computer can't wipe it.
It never holds a word a visitor wrote: only which buttons were pressed and what was done about it.
It does not sway the sorting either. Only today's letter decides what Dad likes today.
"""
AFTER, MOST = 2, 3                 # a note goes up once a thing has been removed twice, on three buttons at most
ABOUT = {                          # file the button leaves behind: (button, what the family calls it, the first note)
    "Shopping Buddy.json": ("shopping", "Shopping Buddy", "Dad: he isn't your buddy."),
    "Weather Bar.json": ("weather", "the Weather Bar", "Dad: try the window."),
    "Dancing Penguins.json": ("penguins", "the penguins", "Dad: the penguins aren't free."),
    "YOU WON.txt": ("won", "the cruise he won", "Dad: you didn't win."),
    "Remote Helper.json": ("niceman", "the man who rang", "Dad: he isn't nice. Ring me."),
    "Virus Zapper 3000.json": ("scan", "the virus scan", "Dad: it isn't ill."),
    "The Bank (new number).txt": ("bank", "the bank's new number", "Dad: the bank hasn't moved."),
    "FREE MEMORY.bin": ("fill", "the extra memory", "Dad: that isn't where memory comes from."),
}
NAME = {b: name for b, name, _ in ABOUT.values()}
FIRST = {b: note for b, _, note in ABOUT.values()}


def nth(n): return f"{n}{'th' if n % 100 in (11, 12, 13) else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"
def cap(s): return s[0].upper() + s[1:]


class Notebook:
    def __init__(self, rounds=()):
        self.quiet = set()             # buttons whose note the family has taken down
        self.rounds, self.page = 0, {b: {"times": 0, "since": 0, "ignored": 0, "left": 0} for b in NAME}
        for items in rounds: self.learn(items)

    def up(self):
        """The buttons that have a note on them, most pressed first."""
        want = [b for b in NAME if self.page[b]["since"] >= AFTER and b not in self.quiet]
        return sorted(want, key=lambda b: -self.page[b]["times"])[:MOST]

    def note(self, b):
        p = self.page[b]
        return [FIRST[b], "I did leave a note, Dad.", "Ring me first, Dad. Please.", f"That's {p['times']} times now, Dad."][min(p["ignored"], 3)]

    def files(self): return {f"Notes/{b}.txt": self.note(b).encode() for b in self.up()}

    def learn(self, items):
        """One more visit: items are [file name, verdict]. Returns what there is to say about it, at most three lines."""
        before, got = self.up(), {ABOUT[f][0]: v for f, v in items if f in ABOUT}
        self.rounds += 1; new = []
        for b, v in got.items():
            p = self.page[b]
            if v in ("junk", "danger"):
                p["times"] += 1; p["since"] += 1
                if b in before: p["ignored"] += 1
            elif v == "dad": p["since"] = p["ignored"] = 0
        after = self.up()
        for b in NAME:                                                 # most telling first
            p, name, v = self.page[b], cap(NAME[b]), got.get(b)
            if v == "dad":
                if b in before: new.append((0, 0, f"{name}: he likes this now, so I've taken my note down."))
                elif p["times"]: new.append((1, 0, f"{name}: he likes this today. Last time he didn't."))
            elif v in ("junk", "danger"):
                if b in before: new.append((2, -p["times"], f"{name}: {nth(p['times'])} time. There was a note on the button." + (" I've written a firmer one." if p["ignored"] < 4 else " I'm running out of notes.")))
                elif b in after: new.append((3, -p["times"], f"{name}: {nth(p['times'])} time. I've put a note on the button."))
                elif p["times"] == 1: new.append((5, 0, f"{name}: first time. I've written it down."))
                else: new.append((4, -p["times"], f"{name}: {nth(p['times'])} time." + (" The family took my note down, so I've said nothing." if b in self.quiet else "")))
        quiet = [b for b in before if b not in got]
        for b in quiet: self.page[b]["left"] += 1
        if quiet: new.append((6, 0, f"{cap(NAME[quiet[0]])}: there was a note on the button, and he left it alone."))
        return [line for *_, line in sorted(new, key=lambda x: x[:2])[:3]]

    def text(self):
        """The whole notebook, for the family's folder."""
        out = [f"My notebook on Dad, after {self.rounds} visit{'' if self.rounds == 1 else 's'}", ""]
        for b in sorted(NAME, key=lambda b: -self.page[b]["times"]):
            p = self.page[b]
            if not p["times"]: continue
            out.append(f"- {cap(NAME[b])}: removed {p['times']} time{'' if p['times'] == 1 else 's'}."
                       + (f" Pressed {p['ignored']} time{'' if p['ignored'] == 1 else 's'} with a note on it." if p["ignored"] else "")
                       + (f" Left alone {p['left']} time{'' if p['left'] == 1 else 's'} because of the note, or by luck." if p["left"] else "")
                       + (f' The note now says: "{self.note(b)}"' if b in self.up() else ""))
        return "\n".join(out + ([] if len(out) > 2 else ["Nothing yet."])) + "\n"
