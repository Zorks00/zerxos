#!/usr/bin/env python3
"""Generate ZerxOS hardware wiring diagram -> assets/readme/wiring.svg (stdlib only).

Three zero-crossing visual panels:
  1. Arduino UNO R3 Pinout (true physical header order, portrait with USB/DC at top)
  2. Direct Plug-in Modules (LCD, Joystick, SG90 Servo, HC-SR04, Sound Sensor)
  3. Upright Breadboard Layout (Motor+BC337, NTC+10K, LDR+10K, RGB LED+330R x3, Buzzer)
All pins and breadboard coordinates match firmware/zerxos/config.h and docs/connection-guide.html.
"""
import os

OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Theme palette (matches hero.svg, screens.svg, architecture.svg)
BG = "#0E1320"
CARD = "#131A2B"
CARD_INNER = "#0F1524"
STROKE = "#283350"
FG = "#F2F4F8"
SUB = "#C4CEE0"
MUTED = "#8590A8"
DIM = "#525C75"

# Accent / wire colours
RED = "#E5484D"       # +5V
RED_BG = "#3D1822"
GND_COL = "#94A3B8"   # GND wire stroke on dark bg
GND_BG = "#1E293B"
BLU = "#38BDF8"
GRN = "#34D399"
PNK = "#F472B6"
ORG = "#FB923C"
PUR = "#A78BFA"
YEL = "#FACC15"
CYN = "#2DD4BF"

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"


def n(v):
    return ("%.1f" % v).rstrip("0").rstrip(".")


def esc(s):
    return (s.replace("&", "&amp;")
             .replace("<", "&lt;")
             .replace(">", "&gt;")
             .replace('"', "&quot;"))


def txt(x, y, s, size=15, fill=FG, anchor="start", weight="400", mono=False, extra=""):
    ff = MONO if mono else SANS
    w = f' font-weight="{weight}"' if weight and weight != "400" else ""
    return (f'<text x="{n(x)}" y="{n(y)}" font-family="{ff}" font-size="{n(size)}" '
            f'fill="{fill}" text-anchor="{anchor}"{w}{extra}>{s}</text>')


def rect(x, y, w, h, rx=8, fill=CARD, stroke=None, sw=1.5, dash=None, opacity=None):
    st = f' stroke="{stroke}" stroke-width="{n(sw)}"' if stroke else ""
    da = f' stroke-dasharray="{dash}"' if dash else ""
    op = f' opacity="{n(opacity)}"' if opacity is not None else ""
    return (f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" '
            f'rx="{n(rx)}" fill="{fill}"{st}{da}{op}/>')


def badge(x, y, label, col, bg="#182238", w=None, h=21, size=12, mono=True, align="center"):
    if w is None:
        w = max(40, len(label) * (7.8 if mono else 7.2) + 16)
    bx = x - w / 2 if align == "center" else (x - w if align == "right" else x)
    o = rect(bx, y - h / 2, w, h, rx=6, fill=bg, stroke=col, sw=1.4)
    o += txt(bx + w / 2, y + size * 0.36, esc(label), size=size, fill=FG, anchor="middle", weight="700", mono=mono)
    return o, w


def split_pill(x, y, left_lab, right_lab, col, h=24):
    """Two-segment pill: [left_lab | right_lab] with crisp divider, no special arrow glyphs needed."""
    w1 = max(30, len(left_lab) * 7.2 + 12)
    w2 = max(32, len(right_lab) * 7.5 + 13)
    wt = w1 + w2
    r_bg = RED_BG if col == RED else (GND_BG if col == GND_COL else "#1A2742")
    o = f'<g transform="translate({n(x)} {n(y - h / 2)})">'
    # Base pill + right highlight + divider + outer border
    o += rect(0, 0, wt, h, rx=6, fill="#111827")
    o += f'<path d="M{n(w1)} 0 H{n(wt - 6)} A6 6 0 0 1 {n(wt)} 6 V{n(h - 6)} A6 6 0 0 1 {n(wt - 6)} {n(h)} H{n(w1)} Z" fill="{r_bg}"/>'
    o += f'<line x1="{n(w1)}" y1="1" x2="{n(w1)}" y2="{n(h - 1)}" stroke="{col}" stroke-width="1.2" opacity="0.8"/>'
    o += rect(0, 0, wt, h, rx=6, fill="none", stroke=col, sw=1.3)
    o += txt(w1 / 2, h / 2 + 4.2, esc(left_lab), size=11.5, fill=SUB, anchor="middle", weight="600", mono=True)
    o += txt(w1 + w2 / 2, h / 2 + 4.2, esc(right_lab), size=11.5, fill=FG, anchor="middle", weight="700", mono=True)
    o += "</g>"
    return o, wt


def status_pill(x, y, tested=True, label=None):
    if tested:
        lab = label or "TESTED"
        w = len(lab) * 7.2 + 16
        return (rect(x, y - 10, w, 20, rx=10, fill="#112F2B", stroke="#246B59", sw=1.2)
                + txt(x + w / 2, y + 4, esc(lab), size=11, fill="#6EE7B7", anchor="middle", weight="700", mono=True))
    lab = label or "UNTESTED"
    w = len(lab) * 7.2 + 16
    return (rect(x, y - 10, w, 20, rx=10, fill="#2E2312", stroke="#855B16", sw=1.2, dash="3 2")
            + txt(x + w / 2, y + 4, esc(lab), size=11, fill="#FCD34D", anchor="middle", weight="700", mono=True))


def wire_path(pts, col, sw=3.0, dots=True):
    d = "M" + " L".join(f"{n(x)} {n(y)}" for x, y in pts)
    o = ""
    if col == GND_COL:
        o += f'<path d="{d}" fill="none" stroke="#0B0F1A" stroke-width="{n(sw + 2.4)}" stroke-linecap="round" stroke-linejoin="round"/>'
    o += f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{n(sw)}" stroke-linecap="round" stroke-linejoin="round"/>'
    if dots:
        for x, y in (pts[0], pts[-1]):
            o += f'<circle cx="{n(x)}" cy="{n(y)}" r="3.6" fill="{col}" stroke="#0B0F1A" stroke-width="1.2"/>'
    return o


def note_tag(x, y, label, anchor="start"):
    """Small readable label with dark pill backdrop so breadboard holes never clash behind text."""
    w = len(label) * 6.8 + 10
    bx = x if anchor == "start" else (x - w / 2 if anchor == "middle" else x - w)
    return (rect(bx, y - 11, w, 15, rx=4, fill="#131B2E", stroke="#263452", sw=0.9)
            + txt(bx + w / 2, y + 0.5, esc(label), size=10.5, fill=SUB, anchor="middle", weight="600", mono=True))


def resistor_h(x1, x2, y, bands):
    """Horizontal axial resistor from (x1, y) to (x2, y) with 4 colour bands."""
    xm = (x1 + x2) / 2
    bw, bh = 36, 13
    o = f'<line x1="{n(x1)}" y1="{n(y)}" x2="{n(x2)}" y2="{n(y)}" stroke="#CBD5E1" stroke-width="2.6"/>'
    o += f'<circle cx="{n(x1)}" cy="{n(y)}" r="3.3" fill="#CBD5E1" stroke="#0F172A" stroke-width="1.2"/>'
    o += f'<circle cx="{n(x2)}" cy="{n(y)}" r="3.3" fill="#CBD5E1" stroke="#0F172A" stroke-width="1.2"/>'
    o += rect(xm - bw / 2, y - bh / 2, bw, bh, rx=4, fill="#D6B483", stroke="#785A32", sw=1.2)
    bx0 = xm - 11
    for i, bc in enumerate(bands):
        bx = bx0 + i * 7 + (2 if i == 3 else 0)
        o += rect(bx, y - bh / 2 + 1, 3.6, bh - 2, rx=0.6, fill=bc)
    return o


def resistor_v(x, y1, y2, bands):
    """Vertical axial resistor from (x, y1) to (x, y2) with 4 colour bands."""
    ym = (y1 + y2) / 2
    bw, bh = 13, 33
    o = f'<line x1="{n(x)}" y1="{n(y1)}" x2="{n(x)}" y2="{n(y2)}" stroke="#CBD5E1" stroke-width="2.6"/>'
    o += f'<circle cx="{n(x)}" cy="{n(y1)}" r="3.3" fill="#CBD5E1" stroke="#0F172A" stroke-width="1.2"/>'
    o += f'<circle cx="{n(x)}" cy="{n(y2)}" r="3.3" fill="#CBD5E1" stroke="#0F172A" stroke-width="1.2"/>'
    o += rect(x - bw / 2, ym - bh / 2, bw, bh, rx=4, fill="#D6B483", stroke="#785A32", sw=1.2)
    by0 = ym - 10
    for i, bc in enumerate(bands):
        by = by0 + i * 6.3 + (2 if i == 3 else 0)
        o += rect(x - bw / 2 + 1, by, bw - 2, 3.2, rx=0.6, fill=bc)
    return o


# Resistor colour codes
RC_BRN, RC_BLK, RC_RED, RC_ORG, RC_GLD = "#7C3F12", "#18181B", "#DC2626", "#EA580C", "#CA8A04"
BANDS_330 = [RC_ORG, RC_ORG, RC_BRN, RC_GLD]  # 330 ohm
BANDS_1K = [RC_BRN, RC_BLK, RC_RED, RC_GLD]   # 1K ohm
BANDS_10K = [RC_BRN, RC_BLK, RC_ORG, RC_GLD]  # 10K ohm

out = []
add = out.append

W, H = 1200, 1332

# Outer canvas
add(rect(0, 0, W, H, rx=24, fill=BG))

# ==============================================================================
# HEADER & LEGEND
# ==============================================================================
add(txt(28, 42, "ZerxOS Hardware Wiring &amp; Breadboard Map", size=25, fill=FG, weight="700"))
add(txt(28, 65, "Unplug USB while wiring · UNO 5V &amp; GND feed the breadboard rails · Pin badges replace crossing wires",
        size=14, fill=MUTED))

# Top-right compact legend (cleanly fits 392x52)
lx, lw = 784, 392
add(rect(lx, 20, lw, 52, rx=10, fill=CARD, stroke=STROKE, sw=1.4))
add(wire_path([(lx + 16, 35), (lx + 42, 35)], RED, sw=3.2))
add(txt(lx + 50, 39, "+5V", size=12.5, fill=FG, weight="700"))
add(wire_path([(lx + 92, 35), (lx + 118, 35)], GND_COL, sw=3.2))
add(txt(lx + 126, 39, "GND (−)", size=12.5, fill=FG, weight="700"))
add(status_pill(lx + 196, 35, True, "TESTED"))
add(status_pill(lx + 278, 35, False, "UNTESTED"))
add(txt(lx + 16, 59, "Split pills show  [Part Pin | UNO Pin / Rail]  with wire colour.", size=11.8, fill=MUTED))


# ==============================================================================
# PANEL 1: ARDUINO UNO R3 PINOUT (x=24..1176, y=86..634)
# ==============================================================================
P1_X, P1_Y, P1_W, P1_H = 24, 86, 1152, 548
add(rect(P1_X, P1_Y, P1_W, P1_H, rx=14, fill=CARD, stroke=STROKE, sw=1.5))
add(txt(P1_X + 22, P1_Y + 30, "1 · Arduino UNO R3 Pinout", size=19, fill=FG, weight="700"))
add(txt(P1_X + 22, P1_Y + 50, "True physical header order when held upright (DC barrel jack top-left, USB-B socket top-right)",
        size=13.2, fill=MUTED))

# Portrait UNO R3 board in center
UNO_X, UNO_Y, UNO_W, UNO_H = 468, 162, 264, 452
add(rect(UNO_X, UNO_Y, UNO_W, UNO_H, rx=12, fill="#0B5563", stroke="#1B8A9E", sw=2.2))
add(rect(UNO_X + 6, UNO_Y + 6, UNO_W - 12, UNO_H - 12, rx=8, fill="none", stroke="#136E80", sw=1))

# Barrel jack (top-left of UNO) & USB-B connector (top-right of UNO)
add(rect(UNO_X + 28, UNO_Y - 14, 56, 42, rx=5, fill="#181E29", stroke="#475569", sw=1.6))
add(rect(UNO_X + 36, UNO_Y - 6, 40, 16, rx=3, fill="#0F141D"))
add(txt(UNO_X + 56, UNO_Y + 42, "DC JACK", size=10, fill="#8CD1DF", anchor="middle", mono=True))

add(rect(UNO_X + 156, UNO_Y - 18, 66, 50, rx=5, fill="#CBD5E1", stroke="#64748B", sw=1.8))
add(rect(UNO_X + 164, UNO_Y - 10, 50, 32, rx=3, fill="#94A3B8", stroke="#475569", sw=1))
add(txt(UNO_X + 189, UNO_Y + 46, "USB-B (PC)", size=10, fill="#8CD1DF", anchor="middle", weight="700", mono=True))

# Reset button (top-right corner)
add(rect(UNO_X + 234, UNO_Y + 14, 17, 17, rx=3, fill="#CBD5E1", stroke="#475569", sw=1))
add(f'<circle cx="{UNO_X + 242.5}" cy="{UNO_Y + 22.5}" r="4.8" fill="#DC2626"/>')

# Mounting holes (placed clear of header labels)
for mx, my in ((UNO_X + 18, UNO_Y + 52), (UNO_X + UNO_W - 18, UNO_Y + 48),
               (UNO_X + 18, UNO_Y + UNO_H - 16), (UNO_X + UNO_W - 18, UNO_Y + UNO_H - 16)):
    add(f'<circle cx="{mx}" cy="{my}" r="5" fill="{CARD}" stroke="#8CD1DF" stroke-width="1.4"/>')

# UNO Silkscreen & ATmega328P DIP-28 chip
add(txt(UNO_X + UNO_W / 2, UNO_Y + 98, "ARDUINO", size=14.5, fill="#E0F7FA", anchor="middle", weight="700",
        extra=' letter-spacing="2"'))
add(txt(UNO_X + UNO_W / 2, UNO_Y + 124, "UNO R3", size=23, fill="#FFFFFF", anchor="middle", weight="800"))
add(txt(UNO_X + UNO_W / 2, UNO_Y + 143, "CH340 · ATmega328P", size=11, fill="#9BD7E3", anchor="middle", mono=True))

# 16MHz crystal
add(rect(UNO_X + 106, UNO_Y + 166, 52, 20, rx=10, fill="#CBD5E1", stroke="#64748B", sw=1.3))
add(txt(UNO_X + 132, UNO_Y + 180, "16MHz", size=10, fill="#1E293B", anchor="middle", weight="700", mono=True))

# ATmega328P DIP IC vertically in lower-center of UNO
ic_x, ic_y, ic_w, ic_h = UNO_X + 102, UNO_Y + 212, 60, 168
for py_i in range(14):
    ly = ic_y + 10 + py_i * 11.4
    add(rect(ic_x - 6, ly - 2.5, 6, 5, rx=1, fill="#CBD5E1"))
    add(rect(ic_x + ic_w, ly - 2.5, 6, 5, rx=1, fill="#CBD5E1"))
add(rect(ic_x, ic_y, ic_w, ic_h, rx=4, fill="#181E29", stroke="#475569", sw=1.5))
add(f'<path d="M{ic_x + 22} {ic_y} A8 8 0 0 0 {ic_x + 38} {ic_y}" fill="#0F141D" stroke="#475569" stroke-width="1.2"/>')
add(txt(ic_x + ic_w / 2, ic_y + 78, "ATMEGA", size=10.5, fill="#94A3B8", anchor="middle", weight="700", mono=True))
add(txt(ic_x + ic_w / 2, ic_y + 93, "328P", size=11, fill="#CBD5E1", anchor="middle", weight="700", mono=True))

# Status LEDs on UNO
for lx_i, lcol, ltxt in ((UNO_X + 96, "#4ADE80", "ON"), (UNO_X + 124, "#FACC15", "L"),
                         (UNO_X + 148, "#FB923C", "TX"), (UNO_X + 172, "#FB923C", "RX")):
    add(rect(lx_i - 4, UNO_Y + 406, 8, 5, rx=1.5, fill=lcol))
    add(txt(lx_i, UNO_Y + 423, ltxt, size=9.5, fill="#9BD7E3", anchor="middle", mono=True))

# ---------------- LEFT HEADER: POWER (8 pins) + ANALOG (6 pins) ----------------
LH_X = UNO_X + 10
PWR_Y0 = UNO_Y + 80
PITCH_L = 23.0
add(rect(LH_X - 5, PWR_Y0 - 11, 16, 8 * PITCH_L + 2, rx=2.5, fill="#111622", stroke="#334155", sw=1))
ANA_Y0 = PWR_Y0 + 8 * PITCH_L + 24
add(rect(LH_X - 5, ANA_Y0 - 11, 16, 6 * PITCH_L + 2, rx=2.5, fill="#111622", stroke="#334155", sw=1))

left_pins = [
    (PWR_Y0 + 0 * PITCH_L, "NC", None),
    (PWR_Y0 + 1 * PITCH_L, "IOREF", None),
    (PWR_Y0 + 2 * PITCH_L, "RST", None),
    (PWR_Y0 + 3 * PITCH_L, "3.3V", None),
    (PWR_Y0 + 4 * PITCH_L, "5V", ("5V", RED, "+5V Power Rail", "breadboard red (+) rail", True)),
    (PWR_Y0 + 5 * PITCH_L, "GND", ("GND", GND_COL, "GND (−) Power Rail", "breadboard blue (−) rail", True)),
    (PWR_Y0 + 6 * PITCH_L, "GND", None),
    (PWR_Y0 + 7 * PITCH_L, "VIN", None),
    (ANA_Y0 + 0 * PITCH_L, "A0", ("A0", PNK, "NTC Temp Sensor", "hole a23 · 10K divider (untested)", False)),
    (ANA_Y0 + 1 * PITCH_L, "A1", ("A1", BLU, "LDR Light Sensor", "hole a33 · 10K divider (untested)", False)),
    (ANA_Y0 + 2 * PITCH_L, "A2", ("A2", CYN, "Joystick VRy", "up / down menu navigation", True)),
    (ANA_Y0 + 3 * PITCH_L, "A3", ("A3", YEL, "Joystick VRx", "push left = Back", True)),
    (ANA_Y0 + 4 * PITCH_L, "A4", ("A4", PUR, "LCD I2C SDA", "16×2 display data (0x27)", True)),
    (ANA_Y0 + 5 * PITCH_L, "A5", ("A5", ORG, "LCD I2C SCL", "16×2 display clock (0x27)", True)),
]

for py, plab, info in left_pins:
    used = info is not None
    hole_col = info[1] if used else "#263042"
    add(rect(LH_X - 1, py - 4, 8, 8, rx=1.5, fill=hole_col))
    add(txt(LH_X + 16, py + 4.2, esc(plab), size=11.8, fill="#FFFFFF" if used else "#7BAAB5",
            anchor="start", weight="700" if used else "400", mono=True))
    if used:
        btxt, col, title, detail, tested = info
        x_end = UNO_X - 18
        add(wire_path([(LH_X - 1, py), (x_end, py)], col, sw=2.6, dots=True))
        b_svg, bw = badge(x_end - 6, py, btxt, col, bg=RED_BG if col == RED else (GND_BG if col == GND_COL else "#182238"),
                          h=20, size=11.8, align="right")
        add(b_svg)
        tx = x_end - 6 - bw - 10
        t_fill = FG if tested else "#D5DCEB"
        add(txt(tx, py + 4.5, f'<tspan font-weight="700" fill="{t_fill}">{esc(title)}</tspan>'
                              f'  <tspan fill="{MUTED}" font-size="12.2">{esc(detail)}</tspan>',
                size=13.5, fill=t_fill, anchor="end"))

# ---------------- RIGHT HEADER: DIGITAL HIGH (10 pins) + LOW (8 pins) ----------------
RH_X = UNO_X + UNO_W - 15
DIG_H_Y0 = UNO_Y + 68
PITCH_R = 20.0
add(rect(RH_X - 5, DIG_H_Y0 - 10, 16, 10 * PITCH_R, rx=2.5, fill="#111622", stroke="#334155", sw=1))
DIG_L_Y0 = DIG_H_Y0 + 10 * PITCH_R + 16
add(rect(RH_X - 5, DIG_L_Y0 - 10, 16, 8 * PITCH_R, rx=2.5, fill="#111622", stroke="#334155", sw=1))

right_pins = [
    (DIG_H_Y0 + 0 * PITCH_R, "SCL", None),
    (DIG_H_Y0 + 1 * PITCH_R, "SDA", None),
    (DIG_H_Y0 + 2 * PITCH_R, "AREF", None),
    (DIG_H_Y0 + 3 * PITCH_R, "GND", None),
    (DIG_H_Y0 + 4 * PITCH_R, "13", ("D13", GRN, "HC-SR04 Echo", "ultrasonic echo (untested)", False)),
    (DIG_H_Y0 + 5 * PITCH_R, "12", ("D12", YEL, "HC-SR04 Trig", "ultrasonic trigger (untested)", False)),
    (DIG_H_Y0 + 6 * PITCH_R, "~11", ("~D11", BLU, "RGB LED Blue", "hole h47 · via 330Ω", True)),
    (DIG_H_Y0 + 7 * PITCH_R, "~10", ("~D10", ORG, "Active Buzzer (+)", "hole a50 · − to GND rail", True)),
    (DIG_H_Y0 + 8 * PITCH_R, "~9", ("~D9", PUR, "SG90 Servo", "orange PWM signal wire", True)),
    (DIG_H_Y0 + 9 * PITCH_R, "8", ("D8", GRN, "Joystick SW", "click=Select · hold 3s=E-Stop", True)),
    (DIG_L_Y0 + 0 * PITCH_R, "7", None),
    (DIG_L_Y0 + 1 * PITCH_R, "~6", ("~D6", YEL, "DC Motor Base", "hole h11 · 1K + BC337 (untested)", False)),
    (DIG_L_Y0 + 2 * PITCH_R, "~5", ("~D5", GRN, "RGB LED Green", "hole h46 · via 330Ω", True)),
    (DIG_L_Y0 + 3 * PITCH_R, "4", ("D4", CYN, "Sound Sensor DO", "digital sound out (untested)", False)),
    (DIG_L_Y0 + 4 * PITCH_R, "~3", ("~D3", PNK, "RGB LED Red", "hole h44 · via 330Ω", True)),
    (DIG_L_Y0 + 5 * PITCH_R, "2", ("D2", MUTED, "IR Receiver OUT", "reserved / optional", False)),
    (DIG_L_Y0 + 6 * PITCH_R, "1 TX", ("USB", DIM, "Laptop Serial TX", "reserved for bridge.py", True)),
    (DIG_L_Y0 + 7 * PITCH_R, "0 RX", ("USB", DIM, "Laptop Serial RX", "115200 baud (leave open)", True)),
]

for py, plab, info in right_pins:
    used = info is not None and info[0] != "USB"
    is_usb = info is not None and info[0] == "USB"
    hole_col = info[1] if used else ("#64748B" if is_usb else "#263042")
    add(rect(RH_X - 1, py - 3.8, 8, 7.6, rx=1.5, fill=hole_col))
    add(txt(RH_X - 9, py + 4, esc(plab), size=11.2, fill="#FFFFFF" if used else "#7BAAB5",
            anchor="end", weight="700" if used else "400", mono=True))
    if info is not None:
        btxt, col, title, detail, tested = info
        x_end = UNO_X + UNO_W + 18
        add(wire_path([(RH_X + 7, py), (x_end, py)], col, sw=2.4 if not is_usb else 1.6, dots=not is_usb))
        b_svg, bw = badge(x_end + 6, py, btxt, col, h=18.5, size=11.2, align="left")
        add(b_svg)
        tx = x_end + 6 + bw + 10
        t_fill = MUTED if is_usb else (FG if tested else "#D5DCEB")
        add(txt(tx, py + 4.2, f'<tspan font-weight="700" fill="{t_fill}">{esc(title)}</tspan>'
                              f'  <tspan fill="{MUTED}" font-size="12">{esc(detail)}</tspan>',
                size=13.2, fill=t_fill, anchor="start"))


# ==============================================================================
# PANEL 2 (BOTTOM-LEFT): DIRECT PLUG-IN MODULES (x=24..552, y=650..1310)
# ==============================================================================
P2_X, P2_Y, P2_W, P2_H = 24, 650, 528, 660
add(rect(P2_X, P2_Y, P2_W, P2_H, rx=14, fill=CARD, stroke=STROKE, sw=1.5))
add(txt(P2_X + 22, P2_Y + 30, "2 · Direct Plug-in Modules", size=19, fill=FG, weight="700"))
add(txt(P2_X + 22, P2_Y + 50, "Female-to-male jumpers straight to UNO headers &amp; breadboard + / − rails",
        size=13.2, fill=MUTED))


def draw_icon_lcd(cx, cy):
    o = rect(cx - 46, cy - 28, 92, 56, rx=5, fill="#15803D", stroke="#22C55E", sw=1.3)
    o += rect(cx - 40, cy - 20, 80, 40, rx=3, fill="#0A0D16", stroke="#334155", sw=1)
    o += rect(cx - 35, cy - 15, 70, 30, rx=2, fill="#1D4ED8")
    o += txt(cx - 29, cy - 2, "ZerxOS   1/7", size=9.2, fill="#EAF1FF", weight="700", mono=True)
    o += txt(cx - 29, cy + 10, ">Lights", size=9.2, fill="#EAF1FF", weight="700", mono=True)
    return o


def draw_icon_joy(cx, cy):
    o = rect(cx - 34, cy - 30, 68, 60, rx=6, fill="#1E3A8A", stroke="#3B82F6", sw=1.3)
    o += f'<circle cx="{cx}" cy="{cy - 3}" r="20" fill="#1E293B" stroke="#64748B" stroke-width="1.5"/>'
    o += f'<circle cx="{cx}" cy="{cy - 3}" r="12" fill="#334155" stroke="#94A3B8" stroke-width="1.2"/>'
    for i in range(5):
        px = cx - 16 + i * 8
        o += rect(px - 1.5, cy + 24, 3, 9, rx=1, fill="#FACC15")
    return o


def draw_icon_servo(cx, cy):
    o = rect(cx - 32, cy - 18, 54, 36, rx=4, fill="#1D4ED8", stroke="#60A5FA", sw=1.3)
    o += rect(cx - 40, cy - 6, 8, 12, rx=2, fill="#1D4ED8", stroke="#60A5FA", sw=1)
    o += rect(cx + 22, cy - 6, 8, 12, rx=2, fill="#1D4ED8", stroke="#60A5FA", sw=1)
    o += rect(cx - 10, cy - 26, 36, 10, rx=5, fill="#F8FAFC", stroke="#94A3B8", sw=1.2)
    o += f'<circle cx="{cx + 8}" cy="{cy - 21}" r="4" fill="#CBD5E1" stroke="#475569" stroke-width="1"/>'
    for wy, wc in ((cy + 22, "#78350F"), (cy + 26, RED), (cy + 30, ORG)):
        o += f'<line x1="{cx - 32}" y1="{wy - 12}" x2="{cx - 46}" y2="{wy - 12}" stroke="{wc}" stroke-width="3"/>'
    return o


def draw_icon_hcsr04(cx, cy):
    o = rect(cx - 44, cy - 24, 88, 48, rx=5, fill="#1E40AF", stroke="#60A5FA", sw=1.3)
    for ox in (cx - 21, cx + 21):
        o += f'<circle cx="{ox}" cy="{cy - 1}" r="16" fill="#CBD5E1" stroke="#64748B" stroke-width="1.5"/>'
        o += f'<circle cx="{ox}" cy="{cy - 1}" r="10" fill="#475569"/>'
    for i in range(4):
        px = cx - 12 + i * 8
        o += rect(px - 1.5, cy + 22, 3, 8, rx=1, fill="#FACC15")
    return o


def draw_icon_sound(cx, cy):
    o = rect(cx - 40, cy - 22, 80, 44, rx=5, fill="#7F1D1D", stroke="#F87171", sw=1.3)
    o += f'<circle cx="{cx - 20}" cy="{cy}" r="13" fill="#CBD5E1" stroke="#64748B" stroke-width="1.5"/>'
    o += f'<circle cx="{cx - 20}" cy="{cy}" r="8" fill="#1E293B"/>'
    o += rect(cx + 2, cy - 11, 18, 18, rx=2, fill="#1D4ED8", stroke="#93C5FD", sw=1)
    o += f'<circle cx="{cx + 11}" cy="{cy - 2}" r="4.5" fill="#FDE047"/>'
    for i in range(3):
        px = cx + 28
        py = cy - 10 + i * 10
        o += rect(px, py - 1.5, 9, 3, rx=1, fill="#FACC15")
    return o


modules = [
    ("16×2 I2C LCD (0x27)", "Blue trimpot on back sets contrast", True, draw_icon_lcd,
     [("GND", "− Rail", GND_COL), ("VCC", "+5V", RED), ("SDA", "A4", PUR), ("SCL", "A5", ORG)]),
    ("XY Analog Joystick", "Hold knob up, 5 pins facing you", True, draw_icon_joy,
     [("GND", "−", GND_COL), ("+5V", "+5V", RED), ("VRx", "A3", YEL), ("VRy", "A2", CYN), ("SW", "D8", GRN)]),
    ("SG90 Micro Servo", "3-wire female plug + jumper pins", True, draw_icon_servo,
     [("Brown", "− Rail", GND_COL), ("Red", "+5V", RED), ("Orange", "~D9", PUR)]),
    ("HC-SR04 Distance Sensor", "Point twin cylinders at open space", False, draw_icon_hcsr04,
     [("VCC", "+5V", RED), ("Trig", "D12", YEL), ("Echo", "D13", GRN), ("GND", "− Rail", GND_COL)]),
    ("Sound Sensor + IR Note", "Leave AO open · IR OUT → D2 (opt)", False, draw_icon_sound,
     [("VCC", "+5V", RED), ("GND", "− Rail", GND_COL), ("DO", "D4", CYN)]),
]

M_Y0 = P2_Y + 68
M_STEP = 115
for idx, (mtitle, msub, mtested, icon_fn, mpins) in enumerate(modules):
    my = M_Y0 + idx * M_STEP
    add(rect(P2_X + 16, my, P2_W - 32, 104, rx=10, fill=CARD_INNER,
             stroke=STROKE if mtested else "#473B24", sw=1.3, dash=None if mtested else "5 4"))
    add(icon_fn(P2_X + 74, my + 52))
    tx0 = P2_X + 134
    add(txt(tx0, my + 26, esc(mtitle), size=15.5, fill=FG, weight="700"))
    add(status_pill(P2_X + P2_W - 108 if mtested else P2_X + P2_W - 122, my + 21, mtested))
    add(txt(tx0, my + 45, esc(msub), size=12.5, fill=MUTED))

    px = tx0
    py = my + 78
    for pname, dest, pcol in mpins:
        sp_svg, pw = split_pill(px, py, pname, dest, pcol, h=24)
        add(sp_svg)
        px += pw + 6


# ==============================================================================
# PANEL 3 (BOTTOM-RIGHT): UPRIGHT BREADBOARD LAYOUT (x=568..1176, y=650..1310)
# ==============================================================================
P3_X, P3_Y, P3_W, P3_H = 568, 650, 608, 660
add(rect(P3_X, P3_Y, P3_W, P3_H, rx=14, fill=CARD, stroke=STROKE, sw=1.5))
add(txt(P3_X + 22, P3_Y + 30, "3 · Upright Breadboard Layout", size=19, fill=FG, weight="700"))
add(txt(P3_X + 22, P3_Y + 50, "Rows a–e and f–j are connected in 5s across the centre groove · Active rows shown",
        size=13.2, fill=MUTED))

# Breadboard geometry inside Panel 3
BB_L, BB_R = P3_X + 128, P3_X + 480   # width = 352px (extra margin for clean row numbers)
BB_T, BB_B = P3_Y + 74, P3_Y + 616    # height = 542px
add(rect(BB_L, BB_T, BB_R - BB_L, BB_B - BB_T, rx=10, fill="#192338", stroke="#38496E", sw=2))
# Centre groove
GROOVE_X = (BB_L + BB_R) / 2
add(rect(GROOVE_X - 7, BB_T + 28, 14, BB_B - BB_T - 38, rx=3, fill="#101726", stroke="#25324D", sw=1))

# Power rails: left (-, +) and right (+, -)
LR_M, LR_P = BB_L + 15, BB_L + 32
RR_P, RR_M = BB_R - 32, BB_R - 15
RAIL_TOP, RAIL_BOT = BB_T + 34, BB_B - 14

for rx_c, rcol, sym in ((LR_M, "#38BDF8", "−"), (LR_P, RED, "+"),
                        (RR_P, RED, "+"), (RR_M, "#38BDF8", "−")):
    add(f'<line x1="{rx_c}" y1="{RAIL_TOP}" x2="{rx_c}" y2="{RAIL_BOT}" stroke="{rcol}" stroke-width="1.8" opacity="0.55"/>')
    add(txt(rx_c, BB_T + 22, sym, size=15, fill=rcol, anchor="middle", weight="800", mono=True))
    for hy in range(int(RAIL_TOP) + 8, int(RAIL_BOT) - 4, 18):
        add(f'<circle cx="{rx_c}" cy="{hy}" r="2.1" fill="#0B101B" stroke="#334155" stroke-width="0.8"/>')

# UNO 5V & GND feed into top-left rails
b5v, _ = badge(P3_X + 64, BB_T + 38, "UNO 5V", RED, bg=RED_BG, h=20, size=11.2)
bgnd, _ = badge(P3_X + 64, BB_T + 62, "UNO GND", GND_COL, bg=GND_BG, h=20, size=11.2)
add(b5v + bgnd)
add(wire_path([(P3_X + 102, BB_T + 38), (LR_P, BB_T + 38)], RED, sw=2.8))
add(wire_path([(P3_X + 105, BB_T + 62), (LR_M, BB_T + 62)], GND_COL, sw=2.8))

# Bottom jumper wires joining left and right rails
add(wire_path([(LR_P, RAIL_BOT - 6), (LR_P, BB_B + 13), (RR_P, BB_B + 13), (RR_P, RAIL_BOT - 6)], RED, sw=2.8))
add(wire_path([(LR_M, RAIL_BOT - 2), (LR_M, BB_B + 22), (RR_M, BB_B + 22), (RR_M, RAIL_BOT - 2)], GND_COL, sw=2.8))
add(txt(GROOVE_X, BB_B + 37, "bridge left &amp; right power rails (+ to +, − to −)", size=12, fill=MUTED, anchor="middle"))

# Columns a..e and f..j coordinates (leaving room at BB_R - 52 for unobstructed row numbers!)
COLS = {
    "a": BB_L + 56,
    "b": BB_L + 76,
    "c": BB_L + 96,
    "d": BB_L + 116,
    "e": BB_L + 136,
    "f": GROOVE_X + 20,
    "g": GROOVE_X + 40,
    "h": GROOVE_X + 60,
    "i": GROOVE_X + 80,
    "j": GROOVE_X + 100,
}
ROW_NUM_X = COLS["j"] + 21  # clean silkscreen column for row numbers (never crossed by resistors!)

for cl, cx in COLS.items():
    add(txt(cx, BB_T + 22, cl, size=12.5, fill=SUB, anchor="middle", weight="700", mono=True))

# Row Y positions for the 5 active bands (well-spaced, clear of bottom edge)
ROW_Y = {
    # Band 1: Motor + BC337 (rows 10, 11, 12)
    10: BB_T + 96,
    11: BB_T + 118,
    12: BB_T + 140,
    # Band 2: NTC + 10K (rows 20, 23, 27)
    20: BB_T + 194,
    23: BB_T + 216,
    27: BB_T + 238,
    # Band 3: LDR + 10K (rows 30, 33, 37)
    30: BB_T + 292,
    33: BB_T + 314,
    37: BB_T + 336,
    # Band 4: RGB LED + 330R x3 (rows 44, 45, 46, 47)
    44: BB_T + 390,
    45: BB_T + 412,
    46: BB_T + 434,
    47: BB_T + 456,
    # Band 5: Active Buzzer (rows 50, 53)
    50: BB_T + 498,
    53: BB_T + 520,
}

# Band separator headers inside breadboard
band_titles = [
    (ROW_Y[10] - 18, "Motor · BC337 + 1KΩ (untested)", False),
    (ROW_Y[20] - 18, "NTC Temp · +10KΩ (untested)", False),
    (ROW_Y[30] - 18, "LDR Light · +10KΩ (untested)", False),
    (ROW_Y[44] - 18, "RGB LED · Common Anode + 3×330Ω", True),
    (ROW_Y[50] - 16, "Active Buzzer", True),
]
for by, btitle, btested in band_titles:
    add(txt(COLS["a"] - 4, by, esc(btitle), size=11.8,
            fill="#93C5FD" if btested else "#FCD34D", weight="700"))

# Draw breadboard holes for active rows
for rnum, ry in ROW_Y.items():
    add(rect(COLS["a"] - 6, ry - 5.5, COLS["e"] - COLS["a"] + 12, 11, rx=3, fill="#131B2E"))
    add(rect(COLS["f"] - 6, ry - 5.5, COLS["j"] - COLS["f"] + 12, 11, rx=3, fill="#131B2E"))
    for cl, cx in COLS.items():
        add(f'<circle cx="{cx}" cy="{ry}" r="2.7" fill="#0B101B" stroke="#3B4B6E" stroke-width="0.9"/>')

# --- 1) MOTOR + BC337 (rows 10, 11, 12) ---
mot_cx, mot_cy = P3_X + 62, ROW_Y[11]
add(rect(mot_cx - 22, mot_cy - 15, 44, 30, rx=14, fill="#FACC15", stroke="#CA8A04", sw=1.5))
add(f'<circle cx="{mot_cx}" cy="{mot_cy}" r="10.5" fill="#1E293B" stroke="#94A3B8" stroke-width="1.2"/>')
add(txt(mot_cx, mot_cy + 4, "M", size=11.5, fill="#FACC15", anchor="middle", weight="800", mono=True))
add(txt(mot_cx, mot_cy + 28, "DC Motor", size=11.5, fill=SUB, anchor="middle", weight="600"))
# Motor wires: lead 2 -> + rail, lead 1 -> a10
add(wire_path([(mot_cx + 8, mot_cy - 15), (mot_cx + 8, ROW_Y[10] - 10), (LR_P, ROW_Y[10] - 10)], RED, sw=2.6))
add(wire_path([(mot_cx + 22, ROW_Y[10]), (COLS["a"], ROW_Y[10])], "#E2E8F0", sw=2.6))
# Emitter a12 -> - rail
add(wire_path([(COLS["a"], ROW_Y[12]), (LR_M, ROW_Y[12])], GND_COL, sw=2.6))
# BC337 TO-92 on c10, c11, c12 (flat face left)
add(f'<path d="M{COLS["c"] - 7} {ROW_Y[10] - 7} L{COLS["c"] - 7} {ROW_Y[12] + 7} '
    f'A12 22 0 0 0 {COLS["c"] + 9} {ROW_Y[11]} A12 22 0 0 0 {COLS["c"] - 7} {ROW_Y[10] - 7} Z" '
    f'fill="#0F172A" stroke="#94A3B8" stroke-width="1.5"/>')
for r_i, leg_l in ((10, "C"), (11, "B"), (12, "E")):
    add(f'<circle cx="{COLS["c"]}" cy="{ROW_Y[r_i]}" r="3.2" fill="#E2E8F0"/>')
    add(txt(COLS["d"], ROW_Y[r_i] + 3.8, leg_l, size=10.5, fill=FG, anchor="middle", weight="700", mono=True))
# 1K resistor e11 <-> f11
add(resistor_h(COLS["e"], COLS["f"], ROW_Y[11], BANDS_1K))
add(note_tag(COLS["g"] - 4, ROW_Y[10] + 3, "1KΩ", anchor="start"))
# h11 -> ~D6 badge on right
bx_right = P3_X + P3_W - 48
b_d6, bw6 = badge(bx_right, ROW_Y[11], "~D6", YEL, h=20, size=11.5)
add(wire_path([(COLS["h"], ROW_Y[11]), (bx_right - bw6 / 2, ROW_Y[11])], YEL, sw=2.8))
add(b_d6)

# --- 2) NTC + 10K (rows 20, 23, 27) ---
add(wire_path([(COLS["a"], ROW_Y[20]), (LR_P, ROW_Y[20])], RED, sw=2.6))
add(wire_path([(COLS["a"], ROW_Y[27]), (LR_M, ROW_Y[27])], GND_COL, sw=2.6))
b_a0, bwa0 = badge(P3_X + 62, ROW_Y[23], "A0", PNK, h=20, size=11.5)
add(wire_path([(P3_X + 62 + bwa0 / 2, ROW_Y[23]), (COLS["a"], ROW_Y[23])], PNK, sw=2.8))
add(b_a0)
add(f'<line x1="{COLS["c"]}" y1="{ROW_Y[20]}" x2="{COLS["c"]}" y2="{ROW_Y[23]}" stroke="#CBD5E1" stroke-width="2.4"/>')
add(f'<circle cx="{COLS["c"]}" cy="{(ROW_Y[20] + ROW_Y[23]) / 2}" r="8.5" fill="#1E293B" stroke="#F472B6" stroke-width="1.5"/>')
add(txt(COLS["c"], (ROW_Y[20] + ROW_Y[23]) / 2 + 3.5, "T", size=9.5, fill="#FBCFE8", anchor="middle", weight="700", mono=True))
add(resistor_v(COLS["d"], ROW_Y[23], ROW_Y[27], BANDS_10K))
add(note_tag(COLS["f"] - 2, ROW_Y[23] + 14, "10KΩ d23-27", anchor="start"))

# --- 3) LDR + 10K (rows 30, 33, 37) ---
add(wire_path([(COLS["a"], ROW_Y[30]), (LR_P, ROW_Y[30])], RED, sw=2.6))
add(wire_path([(COLS["a"], ROW_Y[37]), (LR_M, ROW_Y[37])], GND_COL, sw=2.6))
b_a1, bwa1 = badge(P3_X + 62, ROW_Y[33], "A1", BLU, h=20, size=11.5)
add(wire_path([(P3_X + 62 + bwa1 / 2, ROW_Y[33]), (COLS["a"], ROW_Y[33])], BLU, sw=2.8))
add(b_a1)
ldr_cy = (ROW_Y[30] + ROW_Y[33]) / 2
add(f'<line x1="{COLS["c"]}" y1="{ROW_Y[30]}" x2="{COLS["c"]}" y2="{ROW_Y[33]}" stroke="#CBD5E1" stroke-width="2.4"/>')
add(f'<circle cx="{COLS["c"]}" cy="{ldr_cy}" r="9" fill="#FEF3C7" stroke="#EA580C" stroke-width="1.8"/>')
add(f'<path d="M{COLS["c"] - 5} {ldr_cy - 3} H{COLS["c"] + 5} M{COLS["c"] - 5} {ldr_cy} H{COLS["c"] + 5} '
    f'M{COLS["c"] - 5} {ldr_cy + 3} H{COLS["c"] + 5}" stroke="#DC2626" stroke-width="1.3"/>')
add(resistor_v(COLS["d"], ROW_Y[33], ROW_Y[37], BANDS_10K))
add(note_tag(COLS["f"] - 2, ROW_Y[33] + 14, "10KΩ d33-37", anchor="start"))

# --- 4) RGB LED + 3x 330R (rows 44, 45, 46, 47) ---
add(wire_path([(COLS["a"], ROW_Y[45]), (LR_P, ROW_Y[45])], RED, sw=2.8))
add(note_tag(P3_X + 62, ROW_Y[45] + 3, "c45 = + leg", anchor="middle"))
add(rect(COLS["c"] - 10, ROW_Y[44] - 9, 20, ROW_Y[47] - ROW_Y[44] + 18, rx=9,
         fill="#E0F2FE", stroke="#93C5FD", sw=1.5, opacity=0.28))
for r_i, lcol, llab in ((44, "#EF4444", "R"), (45, "#FFFFFF", "+"), (46, "#22C55E", "G"), (47, "#3B82F6", "B")):
    add(f'<circle cx="{COLS["c"]}" cy="{ROW_Y[r_i]}" r="4.2" fill="{lcol}" stroke="#0F172A" stroke-width="1.2"/>')
    add(txt(COLS["d"], ROW_Y[r_i] + 3.8, llab, size=10.5, fill=FG, anchor="middle", weight="700", mono=True))
for r_i in (44, 46, 47):
    add(resistor_h(COLS["e"], COLS["f"], ROW_Y[r_i], BANDS_330))
add(note_tag(COLS["f"] - 2, ROW_Y[45] + 3, "3×330Ω", anchor="start"))
for r_i, ptxt, pcol in ((44, "~D3", PNK), (46, "~D5", GRN), (47, "~D11", BLU)):
    b_svg, bw = badge(bx_right, ROW_Y[r_i], ptxt, pcol, h=20, size=11.5)
    add(wire_path([(COLS["h"], ROW_Y[r_i]), (bx_right - bw / 2, ROW_Y[r_i])], pcol, sw=2.8))
    add(b_svg)

# --- 5) ACTIVE BUZZER (rows 50, 53) ---
b_d10, bwd10 = badge(P3_X + 62, ROW_Y[50], "~D10", ORG, h=20, size=11.5)
add(wire_path([(P3_X + 62 + bwd10 / 2, ROW_Y[50]), (COLS["a"], ROW_Y[50])], ORG, sw=2.8))
add(b_d10)
add(wire_path([(COLS["a"], ROW_Y[53]), (LR_M, ROW_Y[53])], GND_COL, sw=2.6))
buz_cy = (ROW_Y[50] + ROW_Y[53]) / 2
add(f'<circle cx="{COLS["c"]}" cy="{buz_cy}" r="15" fill="#0F172A" stroke="#94A3B8" stroke-width="1.6"/>')
add(f'<circle cx="{COLS["c"]}" cy="{buz_cy}" r="4.8" fill="#334155" stroke="#64748B" stroke-width="1"/>')
add(txt(COLS["c"], ROW_Y[50] - 1, "+", size=11, fill="#FB923C", anchor="middle", weight="800", mono=True))
add(note_tag(COLS["f"] - 2, buz_cy + 3, "c50(+) c53(−)", anchor="start"))

# Row numbers drawn on top with dark chip backdrop so jumper wires pass cleanly underneath
for rnum, ry in ROW_Y.items():
    add(rect(ROW_NUM_X - 10, ry - 7, 20, 14, rx=3.5, fill="#111827", stroke="#293856", sw=0.9))
    add(txt(ROW_NUM_X, ry + 3.8, str(rnum), size=10.2, fill=SUB, anchor="middle", weight="700", mono=True))

svg = (
    f'<?xml version="1.0" encoding="UTF-8"?>\n'
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img">\n'
    f'  <title>ZerxOS Hardware Wiring and Breadboard Map</title>\n'
    f'  <desc>Three-panel wiring guide: (1) Arduino UNO R3 pinout in true physical header order, '
    f'(2) direct plug-in modules (LCD, joystick, servo, HC-SR04, sound sensor), and '
    f'(3) upright breadboard hole map for DC motor with BC337, NTC, LDR, RGB LED and active buzzer.</desc>\n'
    f'  {"".join(out)}\n'
    f'</svg>\n'
)

out_path = os.path.join(OUT, "wiring.svg")
with open(out_path, "w", encoding="utf-8") as f:
    f.write(svg)
print("wrote", out_path, f"{W}x{H}", f"({len(svg)} bytes)")
