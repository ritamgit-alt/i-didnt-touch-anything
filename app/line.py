"""The one rule for a visitor's line, used by the front desk and by Dad's computer."""
import unicodedata

TURN = set("\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")      # characters that flip the direction of the text around them


def clean(line):
    """One plain line of at most 120 characters. Joined emoji and flags stay whole."""
    bad = lambda c: c in TURN or unicodedata.category(c) in ("Cc", "Cs", "Zl", "Zp")
    return " ".join("".join(" " if bad(c) else c for c in line).split())[:120].rstrip(". ")
