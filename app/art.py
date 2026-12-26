"""Draws Dad's photos and wallpapers as small pixel pictures. No image files, nothing downloaded."""
import random, struct, zlib


def png(px):
    h, w = len(px), len(px[0])
    raw = b"".join(b"\0" + bytes(c for p in row for c in p) for row in px)
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


C = {k: tuple(int(v[i:i + 2], 16) for i in (0, 2, 4)) for k, v in dict(
    sky="8fc7e8", snow="f4f7fb", green="0b5d2e", red="c8102e", yellow="ffd23f", brown="7a4a21", tan="d9a066", dark="2b2b33",
    pink="f2b8a0", grey="9aa3ad", night="1b2350", wall="e8d9b5", blue="2f5fb3", white="ffffff", orange="f08a24", sand="ecd9a0").items()}


class Pic:
    def __init__(s, bg, floor=None, at=36, w=64, h=48):
        s.w, s.h = w, h
        s.px = [[C[floor] if floor and y >= at else C[bg] for _ in range(w)] for y in range(h)]
    def dot(s, x, y, c):
        if 0 <= x < s.w and 0 <= y < s.h: s.px[y][x] = C[c]
    def box(s, x, y, w, h, c):
        for j in range(y, y + h):
            for i in range(x, x + w): s.dot(i, j, c)
        return s
    def disc(s, x, y, r, c):
        for j in range(y - r, y + r + 1):
            for i in range(x - r, x + r + 1):
                if (i - x) ** 2 + (j - y) ** 2 <= r * r + r * .6: s.dot(i, j, c)
        return s
    def tri(s, x, y, h, c):
        for j in range(h): s.box(x - j // 2 - j % 2, y + j, j + 1 + j % 2, 1, c)
        return s
    def person(s, x, y, top, hair):
        s.box(x - 4, y + 5, 9, 12, top).disc(x, y, 4, "pink").box(x - 4, y - 5, 9, 3, hair)
        s.dot(x - 2, y, "dark"); s.dot(x + 2, y, "dark"); s.box(x - 1, y + 2, 3, 1, "red"); return s
    def dog(s, x, y):
        s.box(x, y, 14, 7, "tan").box(x + 11, y - 5, 8, 7, "tan").box(x + 11, y - 6, 2, 5, "brown").box(x + 17, y - 1, 3, 2, "dark")
        for i in (1, 4, 9, 12): s.box(x + i, y + 7, 2, 4, "tan")
        s.box(x - 3, y - 2, 3, 2, "tan"); s.dot(x + 15, y - 3, "dark"); s.box(x + 11, y + 1, 8, 1, "red"); return s


def photos():
    r = random.Random(7)
    a = {}
    a["Biscuit in the snow"] = Pic("sky", "snow", 30).dog(22, 28)
    a["Biscuit again"] = Pic("green", "grey", 34).dog(36, 31)
    a["The tree"] = Pic("wall", "brown", 40).tri(32, 6, 14, "green").tri(32, 14, 18, "green").box(30, 32, 5, 9, "brown").disc(32, 5, 2, "yellow")
    for x, y, c in ((29, 16, "red"), (35, 21, "yellow"), (27, 26, "blue"), (36, 29, "red"), (31, 24, "white")): a["The tree"].disc(x, y, 1, c)
    a["Joan with a hat"] = Pic("wall", "blue", 40).person(32, 24, "red", "grey").tri(32, 8, 12, "orange")
    a["The grandkids"] = Pic("sky", "green", 36).person(16, 22, "yellow", "brown").person(32, 26, "red", "dark").person(48, 22, "blue", "orange")
    a["My thumb"] = Pic("grey", "green", 38).disc(50, 30, 22, "pink").box(38, 12, 10, 8, "white")
    a["The seaside"] = Pic("sky", "blue", 24).box(0, 36, 64, 12, "sand").disc(52, 9, 5, "yellow").tri(20, 14, 12, "white").box(14, 26, 13, 3, "red")
    a["Pudding on fire"] = Pic("night", "brown", 38).disc(32, 30, 9, "dark").box(20, 37, 25, 2, "white").tri(28, 14, 9, "blue").tri(35, 12, 10, "orange").disc(32, 21, 2, "green")
    for _ in range(26): a["Biscuit in the snow"].dot(r.randrange(64), r.randrange(48), "white")
    return {f"Pictures/{k}.png": png(v.px) for k, v in a.items()}


def dog_tile():
    return png(Pic("orange", w=30, h=26).dog(7, 11).px)


def knit_tile():
    """One repeat of a Christmas jumper."""
    rows = ["gggggggggggggggg", "wgwgwgwgwgwgwgwg", "gggggggggggggggg", "rrrrrrrrrrrrrrrr", "rrrwrrrrrrrwrrrr", "rwrwrwrrrwrwrwrr", "rrwwwrrrrrwwwrrr",
            "wwwwwwwrwwwwwwwr", "rrwwwrrrrrwwwrrr", "rwrwrwrrrwrwrwrr", "rrrwrrrrrrrwrrrr", "rrrrrrrrrrrrrrrr", "gggggggggggggggg", "gwgwgwgwgwgwgwgw", "gggggggggggggggg", "gggggggggggggggg"]
    return png([[C[{"g": "green", "w": "snow", "r": "red"}[c]] for c in row] for row in rows])
