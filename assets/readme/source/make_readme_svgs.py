#!/usr/bin/env python3
"""ZerxOS README gorselleri: hero.svg, screens.svg, architecture.svg (yalniz stdlib)."""
import os, re

OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BG, GLASS, ON, OFF = "#0E1320", "#2347B8", "#EAF1FF", "#3456C4"
BEZEL, FRAME, FG, MUTED, AMBER = "#0A0D16", "#1B2233", "#F2F4F8", "#8B93A7", "#FFB000"
BOX, STROKE = "#141B2C", "#2B3550"
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, monospace"

def rows(s): return [int(x, 2) for x in s.split(",")]
GL = {
 "@C": rows("10000,11000,11100,11110,11110,11100,11000,10000"),
 "@S": rows("00100,01010,10001,00000,00000,10001,01010,00100"),
 "@N": rows("00010,00011,00010,00010,00010,01110,11110,01100"),
}
F = {  # 5x7, '#' = yanik
 " ": ".....|.....|.....|.....|.....|.....|.....",
 "A": ".###.|#...#|#...#|#####|#...#|#...#|#...#",
 "C": ".###.|#...#|#....|#....|#....|#...#|.###.",
 "D": "####.|#...#|#...#|#...#|#...#|#...#|####.",
 "I": "#####|..#..|..#..|..#..|..#..|..#..|#####",
 "L": "#....|#....|#....|#....|#....|#....|#####",
 "M": "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#",
 "O": ".###.|#...#|#...#|#...#|#...#|#...#|.###.",
 "P": "####.|#...#|#...#|####.|#....|#....|#....",
 "R": "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
 "S": ".####|#....|#....|.###.|....#|....#|####.",
 "T": "#####|..#..|..#..|..#..|..#..|..#..|..#..",
 "U": "#...#|#...#|#...#|#...#|#...#|#...#|.###.",
 "Z": "#####|....#|...#.|..#..|.#...|#....|#####",
 "B": "####.|#...#|#...#|####.|#...#|#...#|####.",
 "E": "#####|#....|#....|####.|#....|#....|#####",
 "G": ".###.|#...#|#....|#.###|#...#|#...#|.####",
 "N": "#...#|#...#|##..#|#.#.#|#..##|#...#|#...#",
 "Y": "#...#|#...#|.#.#.|..#..|..#..|..#..|..#..",
 "f": "..##.|.#..#|.#...|###..|.#...|.#...|.#...",
 "h": "#....|#....|#.##.|##..#|#...#|#...#|#...#",
 "w": ".....|.....|#...#|#...#|#.#.#|#.#.#|.#.#.",
 "a": ".....|.....|.###.|....#|.####|#...#|.####",
 "b": "#....|#....|#.##.|##..#|#...#|#...#|####.",
 "c": ".....|.....|.###.|#....|#....|#...#|.###.",
 "d": "....#|....#|.##.#|#..##|#...#|#...#|.####",
 "e": ".....|.....|.###.|#...#|#####|#....|.###.",
 "g": ".....|.####|#...#|#...#|.####|....#|.###.",
 "i": "..#..|.....|.##..|..#..|..#..|..#..|.###.",
 "k": "#....|#....|#..#.|#.#..|##...|#.#..|#..#.",
 "l": ".##..|..#..|..#..|..#..|..#..|..#..|.###.",
 "m": ".....|.....|##.#.|#.#.#|#.#.#|#.#.#|#.#.#",
 "n": ".....|.....|#.##.|##..#|#...#|#...#|#...#",
 "o": ".....|.....|.###.|#...#|#...#|#...#|.###.",
 "p": ".....|.....|####.|#...#|####.|#....|#....",
 "r": ".....|.....|#.##.|##..#|#....|#....|#....",
 "s": ".....|.....|.####|#....|.###.|....#|####.",
 "t": ".#...|.#...|###..|.#...|.#...|.#..#|..##.",
 "u": ".....|.....|#...#|#...#|#...#|#..##|.##.#",
 "v": ".....|.....|#...#|#...#|#...#|.#.#.|..#..",
 "x": ".....|.....|#...#|.#.#.|..#..|.#.#.|#...#",
 "y": ".....|.....|#...#|#...#|.####|....#|.###.",
 "z": ".....|.....|#####|...#.|..#..|.#...|#####",
 "0": ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.",
 "1": "..#..|.##..|..#..|..#..|..#..|..#..|.###.",
 "2": ".###.|#...#|....#|...#.|..#..|.#...|#####",
 "3": "####.|....#|....#|.###.|....#|....#|####.",
 "4": "...#.|..##.|.#.#.|#..#.|#####|...#.|...#.",
 "5": "#####|#....|####.|....#|....#|#...#|.###.",
 "6": "..##.|.#...|#....|####.|#...#|#...#|.###.",
 "7": "#####|....#|...#.|..#..|.#...|.#...|.#...",
 "8": ".###.|#...#|#...#|.###.|#...#|#...#|.###.",
 "9": ".###.|#...#|#...#|.####|....#|...#.|.##..",
 ":": ".....|..#..|..#..|.....|..#..|..#..|.....",
 "%": "##...|##..#|...#.|..#..|.#...|#..##|...##",
 ".": ".....|.....|.....|.....|.....|.##..|.##..",
 "/": "....#|....#|...#.|..#..|.#...|#....|#....",
}
for k, v in F.items():
    GL.setdefault(k, [int(r.replace("#", "1").replace(".", "0"), 2) for r in v.split("|")] + [0])

def n(v): return ("%.2f" % v).rstrip("0").rstrip(".")

def cells(line):
    t = re.findall(r"\{[A-Z]+\}|.", line)
    t = ['@' + x[1:-1] if len(x) > 1 else x for x in t]
    assert len(t) <= 16, line
    return t + [" "] * (16 - len(t))

def lit_path(bitmaps, p):
    """bitmaps: [(col_cell, row_cell, glyph)] -> tek path."""
    s, d = p * 0.88, []
    for c, r, g in bitmaps:
        for y, bits in enumerate(GL[g] if isinstance(g, str) else g):
            for x in range(5):
                if bits >> (4 - x) & 1:
                    d.append("M%s %sh%sv%sh-%sz" % (n(c * 6 * p + x * p), n(r * 9 * p + y * p), n(s), n(s), n(s)))
    return "".join(d)

def pattern(p):
    s = p * 0.88
    d = "".join("M%s %sh%sv%sh-%sz" % (n(x * p), n(y * p), n(s), n(s), n(s)) for y in range(8) for x in range(5))
    return '<pattern id="off%s" width="%s" height="%s" patternUnits="userSpaceOnUse"><path d="%s" fill="%s"/></pattern>' % (
        n(p).replace(".", "_"), n(6 * p), n(9 * p), d, OFF)

def lcd(x, y, p, l1, l2):
    """-> (svg, W, H). Govde + cam + piksel metni."""
    m, bz = 4 * p, 5 * p
    gw, gh = 95 * p + 2 * m, 17 * p + 2 * m
    W, H = gw + 2 * bz, gh + 2 * bz
    bm = []
    for r, line in enumerate((l1, l2)):
        for c, g in enumerate(cells(line)):
            bm.append((c, r, g))
    pid = n(p).replace(".", "_")
    o = '<g transform="translate(%s %s)">' % (n(x), n(y))
    o += '<rect width="%s" height="%s" rx="%s" fill="%s" stroke="%s" stroke-width="%s"/>' % (n(W), n(H), n(2.5 * p), BEZEL, FRAME, n(max(1.5, p * 0.5)))
    o += '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"/>' % (n(bz), n(bz), n(gw), n(gh), n(p), GLASS)
    o += '<g transform="translate(%s %s)"><rect width="%s" height="%s" fill="url(#off%s)"/><path d="%s" fill="%s"/></g></g>' % (
        n(bz + m), n(bz + m), n(95 * p), n(17 * p), pid, lit_path(bm, p), ON)
    return o, W, H

def text(x, y, s, size, fill=FG, fam=SANS, weight=None, anchor=None, ls=None):
    a = ' font-family="%s" font-size="%s" fill="%s"' % (fam, size, fill)
    if weight: a += ' font-weight="%s"' % weight
    if anchor: a += ' text-anchor="%s"' % anchor
    if ls: a += ' letter-spacing="%s"' % ls
    return '<text x="%s" y="%s"%s>%s</text>' % (n(x), n(y), a, s)

def svg(w, h, title, desc, body, defs=""):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" role="img">'
            '<title>%s</title><desc>%s</desc><defs>%s</defs><rect width="%d" height="%d" rx="24" fill="%s"/>%s</svg>\n') % (
        w, h, w, h, title, desc, defs, w, h, BG, body)

def write(name, s):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f: f.write(s)

# ---------------- hero ----------------
def hero():
    p = 4.2
    l, W, H = lcd(0, 0, p, "ZerxOS      7/7", "{C}Laptop        {S}")
    x = 1136 - W
    y = 88
    l, W, H = lcd(x, y, p, "ZerxOS      7/7", "{C}Laptop        {S}")
    b = text(64, 86, "ARDUINO UNO · 16×2 LCD · LINUX BRIDGE", 20, MUTED, MONO, ls=2)
    b += text(64, 182, "ZerxOS", 92, FG, SANS, 700)
    b += text(64, 238, "A joystick-driven menu OS for an Arduino", 26)
    b += text(64, 272, "starter kit that also runs your laptop.", 26)
    b += text(64, 328, "C++ firmware  ·  Python bridge (stdlib)  ·  v0.9", 19, MUTED, MONO)
    b += l
    cx = x + W / 2
    b += text(cx, y + H + 34, "joystick: up / down · click = select", 18, MUTED, MONO, anchor="middle")
    b += text(cx, y + H + 58, "left = back", 18, MUTED, MONO, anchor="middle")
    write("hero.svg", svg(1200, 380, "ZerxOS", "ZerxOS, a joystick-driven menu OS for an Arduino UNO with a 16x2 LCD and a Linux bridge, shown on a pixel-accurate LCD.", b, pattern(p)))

# ---------------- screens ----------------
def screens():
    p = 3
    S = [
        ("     ZerxOS", "      v0.9", "Boot splash", "1.8 s on power-up"),
        ("ZerxOS      1/7", "{C}Lights        {S}", "Main menu", "7 sections"),
        ("{N} Music   online", "{C}Next song     {S}", "Spotify control", "now playing scrolls here"),
        ("Claude working", "5h: 76% left", "Claude Code status", "LED + remaining usage"),
        ("Batt 96% full", "CPU 40C  17:31", "Laptop status", "battery · CPU · clock"),
        ("EMERGENCY STOP", "Click: main menu", "Emergency stop", "3 s hold · latched"),
    ]
    b = text(48, 60, "real ZerxOS screens · English UI, Turkish in Settings", 18, MUTED, MONO)
    colw, gut = 344, 36
    for i, (a, c, cap, sub) in enumerate(S):
        col, row = i % 3, i // 3
        cx0 = 48 + col * (colw + gut)
        top = 96 + row * 270
        _, W, H = lcd(0, 0, p, a, c)
        l, W, H = lcd(cx0 + (colw - W) / 2, top, p, a, c)
        b += l
        mx = cx0 + colw / 2
        b += text(mx, top + H + 38, cap, 22, FG, SANS, 600, "middle")
        b += text(mx, top + H + 66, sub, 18, MUTED, MONO, anchor="middle")
    write("screens.svg", svg(1200, 620, "ZerxOS screens", "Six real ZerxOS screens drawn as 16x2 LCD pixels: boot splash, main menu, Spotify control, Claude Code status, laptop status and emergency stop.", b, pattern(p)))

# ---------------- architecture ----------------
def box(x, y, w, h):
    return '<rect x="%s" y="%s" width="%s" height="%s" rx="16" fill="%s" stroke="%s" stroke-width="2"/>' % (x, y, w, h, BOX, STROKE)

def arch():
    H = 548
    cy = 274
    b = ""
    # joystick
    b += box(48, cy - 32, 120, 64) + text(108, cy + 7, "Joystick", 20, FG, anchor="middle")
    b += '<path d="M168 %d H190" stroke="%s" stroke-width="3"/><path d="M188 %d l-9 -7 v14 z" fill="%s" transform="translate(10 0)"/>' % (cy, MUTED, cy, MUTED)
    # arduino
    ax, ay, aw, ah = 200, 144, 320, 260
    b += box(ax, ay, aw, ah)
    b += text(ax + 20, ay + 44, "Arduino UNO", 26, FG, SANS, 700)
    b += text(ax + 20, ay + 78, "ZerxOS firmware", 20)
    b += text(ax + 20, ay + 104, "menu · apps · e-stop", 18, MUTED, MONO)
    b += text(ax + 20, ay + 140, "drives", 18, MUTED, MONO)
    def chips(items, yy):
        o, xx = "", ax + 20
        for s in items:
            w = len(s) * 11.5 + 20
            o += '<rect x="%s" y="%s" width="%s" height="36" rx="10" fill="%s" stroke="%s" stroke-width="2"/>' % (n(xx), yy, n(w), "#1B2540", STROKE)
            o += text(xx + w / 2, yy + 25, s, 20, FG, anchor="middle")
            xx += w + 8
        return o
    b += chips(["16×2 LCD", "RGB LED"], ay + 154) + chips(["Servo", "Motor", "Sensors"], ay + 198)
    # connector
    x0, x1 = 536, 744
    mx = (x0 + x1) / 2
    b += '<path d="M%d %d H%d" stroke="%s" stroke-width="4"/>' % (x0 + 12, cy, x1 - 12, AMBER)
    b += '<path d="M%d %d l16 -11 v22 z M%d %d l-16 -11 v22 z" fill="%s"/>' % (x0 - 4, cy, x1 + 4, cy, AMBER)
    b += text(mx, cy - 64, "EVT:MEDIA:NEXT →", 18, FG, MONO, anchor="middle")
    b += text(mx, cy - 28, "USB serial · 115200", 20, FG, SANS, 600, "middle")
    b += text(mx, cy + 40, "← CMD:STATUS:WORKING", 18, FG, MONO, anchor="middle")
    # laptop
    lx, ly, lw = 760, 48, 392
    rowsd = [("Spotify · volume · mic", ["MPRIS, wpctl"]),
             ("Shortcuts", ["Firefox, terminal, lock,", "screenshot, brightness"]),
             ("Claude Code", ["hooks → status LED,", "statusLine → usage"]),
             ("Notifications", ["local desktop only,", "nothing leaves the machine"])]
    lh = H - 96
    b += box(lx, ly, lw, lh)
    b += text(lx + 22, ly + 44, "Linux laptop", 26, FG, SANS, 700)
    b += text(lx + 22, ly + 74, "bridge.py (systemd user service)", 20, MUTED)
    yy = ly + 96
    for name, pur in rowsd:
        b += '<path d="M%d %d H%d" stroke="%s" stroke-width="2"/>' % (lx + 22, yy, lx + lw - 22, STROKE)
        b += text(lx + 22, yy + 30, name, 20, FG, SANS, 600)
        for k, s in enumerate(pur):
            b += text(lx + 22, yy + 56 + k * 22, s, 18, MUTED)
        yy += 48 + 22 * len(pur)
    write("architecture.svg", svg(1200, H, "How ZerxOS works", "An Arduino UNO running the ZerxOS firmware talks over USB serial at 115200 baud to a Python bridge on a Linux laptop, which controls Spotify, volume, shortcuts, Claude Code status and local notifications.", b))

hero(); screens(); arch()
