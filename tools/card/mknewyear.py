#!/usr/bin/env python3
"""The New Year card for the pen plotter: A Happy New Year 2027.

    python3 tools/card/mknewyear.py gcodes/newyear_card.gcode [preview.png]

Needs numpy, opencv-python-headless and scikit-image (pip install them in
a venv), like mkxmas.py; the rest is plotlib.py and tracelib.py.

  - the title between two ornamental rules: "A Happy New Year" in Snell
    Roundhand Bold and "2027" in Didot Bold (macOS fonts), filled: outline
    and hatching; the 0 of 2027 a ring of fluffy wool
  - the picture from the ink illustration newyear_source.jpeg: the sheep
    (2027 is the year of the sheep, 未) in the middle of the card left of
    the QR code; the plum blossom, auspicious clouds, pines and bamboo, the
    stream and the waves cut out of it and laid out again around the sheep
    and above the QR code; each traced like the Christmas card's picture
  - a small Stack-chan (the lines of gcodes/Stackchan.gcode, turned
    upright) riding on the sheep's back above its tail
  - the QR code of https://x.com/pokibon (qr_x.svg) at the bottom right, as
    on the Christmas card, and @pokibon

The sheep hides what is behind it (lines under its silhouette are cut,
clip()); Stack-chan hides the wool under it.
"""
import math, os, re, sys
import numpy as np, cv2
from skimage.morphology import skeletonize
from plotlib import *
from ttfont import TTFont
from tracelib import trace, join, plen, smooth

OUT = sys.argv[1]
PREVIEW = sys.argv[2] if len(sys.argv) > 2 else None
PEN = 0.12             # mm, the width the preview draws (as gcode_preview.py)

FONT = '/System/Library/Fonts/Supplemental/SnellRoundhand.ttc'
FONT_FACE = 1          # Snell Roundhand Bold
TITLE_HATCH = 0.3      # mm between the hatching lines inside the letters
SHEEP_H = 29.6         # mm, the sheep's height on the card
SHEEP_Y = 20.6         # mm, its top (layout)
SHEEP_CX = 31.0        # mm, its centre: the middle of the card left of the QR code
SC_W = 6.4             # mm, Stack-chan's width on the sheep's back
SC_PX = 1712           # where it sits: this column of the source (pixels)
SC_BACK_FROM = 720     # source row: the back is below it, the head and ears above
SC_SINK = 0.8          # mm it sinks into the wool
PIC_DARK = 170         # only ink darker than this is drawn
PIC_MIN_LEN = 0.3      # mm: shorter polylines are left out
NUM_FONT = '/System/Library/Fonts/Supplemental/Didot.ttc'
NUM_FACE = 2           # Didot Bold

# ------------------------------------------------------------- shapes
def ellipse(cx, cy, rx, ry, n=96, a0=0.0):
    return [(cx + rx * math.cos(a0 + 2 * math.pi * i / n),
             cy + ry * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n + 1)]

def quad(p0, p1, p2, n=16):
    return [((1-t)**2*p0[0] + 2*(1-t)*t*p1[0] + t*t*p2[0],
             (1-t)**2*p0[1] + 2*(1-t)*t*p1[1] + t*t*p2[1]) for t in (i / n for i in range(n + 1))]

def fluffy(cx, cy, rx, ry, n, bulge=0.55, a0=0.0, jitter=()):
    """A cloud of wool: n anchors on the ellipse, each pair joined by a
    curve bulging out (bulge: its height over the chord)."""
    anchors = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        f = jitter[i % len(jitter)] if jitter else 1.0
        anchors.append((cx + rx * f * math.cos(a), cy + ry * f * math.sin(a)))
    pts = [anchors[0]]
    for i in range(n):
        a, b = anchors[i], anchors[(i + 1) % n]
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        nx, ny = mx - cx, my - cy                 # outward from the centre
        d = math.hypot(nx, ny) or 1
        h = bulge * math.dist(a, b)
        pts += quad(a, (mx + nx / d * h * 2, my + ny / d * h * 2), b, 12)[1:]
    return pts

def spiral(cx, cy, r0, r1, turns, a0=0.0, sign=1, n=120):
    return [(cx + (r0 + (r1 - r0) * i / n) * math.cos(a0 + sign * 2 * math.pi * turns * i / n),
             cy + (r0 + (r1 - r0) * i / n) * math.sin(a0 + sign * 2 * math.pi * turns * i / n))
            for i in range(n + 1)]

# ------------------------------------------------------------- the title
# Two lines between two ornamental rules: "A Happy New Year" in a script,
# "2027" in Didot Bold with its 0 a ring of fluffy wool (the sheep's year)
font = TTFont(FONT, FONT_FACE)
num_font = TTFont(NUM_FONT, NUM_FACE)
CX = W / 2
L1 = 'A Happy New Year'
t1fs = 7.4
t1w = tt_width(font, L1, t1fs)
t1b = 8.6                      # baseline: caps reach 0.735 em above it
tt_text(font, L1, CX - t1w / 2 + 0.113 * t1fs / 2, t1b, t1fs, TITLE_HATCH)

part('2027')
nfs = 5.4
nadv = 0.556 * nfs
ntrack = 0.55
nw = 4 * nadv + 3 * ntrack
nb = 15.6                       # baseline; figures 0.728 em high
x = CX - nw / 2
for ch in '2027':
    if ch == '0':               # a ring of wool
        char()
        cx, cy = x + nadv / 2, nb - 0.36 * nfs
        add(fluffy(cx, cy, 0.24 * nfs, 0.33 * nfs, 10, 0.36, a0=math.pi / 2))
        add(fluffy(cx, cy, 0.115 * nfs, 0.2 * nfs, 7, -0.22, a0=math.pi / 2))
        add(spiral(cx - 0.17 * nfs, cy + 0.05 * nfs, 0.05, 0.3, 1.2, a0=0, sign=1, n=30))
        add(spiral(cx + 0.18 * nfs, cy - 0.12 * nfs, 0.05, 0.28, 1.2, a0=math.pi, sign=-1, n=30))
    else:
        tt_text(num_font, ch, x, nb, nfs, TITLE_HATCH * 0.8, line=False)
    x += nadv + ntrack

def rule(y, toward):
    """An ornamental rule across the card: a diamond in the middle, a
    waving line out to either side ending in a curl that turns toward the
    title (toward: +1 down, -1 up), a small curl branching off it."""
    part('rule %.1f' % y)
    d = 0.9
    add([(CX - d * 1.4, y), (CX, y - d), (CX + d * 1.4, y), (CX, y + d), (CX - d * 1.4, y)])
    add(ellipse(CX, y, 0.22, 0.22, 12))
    for s in (-1, 1):
        x0, x1 = CX + s * (d * 1.4 + 0.9), CX + s * 30.5
        add(ellipse(CX + s * (d * 1.4 + 0.45), y, 0.16, 0.16, 10))
        pts = []
        N = 80
        for i in range(N + 1):
            t = i / N
            amp = 0.55 * math.sin(math.pi * t) * toward
            pts.append((x0 + (x1 - x0) * t, y + amp * math.sin(2 * math.pi * t)))
        # the curl at the end: round toward the title
        ex, ey = pts[-1]
        r = 1.5
        ccx, ccy = ex, ey + toward * r
        a_start = math.atan2(ey - ccy, ex - ccx)
        sgn = s * toward              # the way round that carries the line on
        curl = [(ccx + (r * (1 - 0.72 * k / 60)) * math.cos(a_start + sgn * 2 * math.pi * 1.25 * k / 60),
                 ccy + (r * (1 - 0.72 * k / 60)) * math.sin(a_start + sgn * 2 * math.pi * 1.25 * k / 60))
                for k in range(61)]
        add(pts + curl[1:])
        # a small curl branching off, two thirds out, away from the title
        bi = int(N * 0.62)
        bx, by = pts[bi]
        r2 = 0.8
        c2x, c2y = bx + s * 1.6, by - toward * (r2 + 0.5)
        tail = quad((bx, by), (bx + s * 1.0, by - toward * 0.1), (c2x, c2y + toward * r2), 10)
        a2 = math.atan2(toward * r2, 0)
        sp = [(c2x + (r2 * (1 - 0.7 * k / 40)) * math.cos(a2 - s * toward * 2 * math.pi * 1.1 * k / 40),
               c2y + (r2 * (1 - 0.7 * k / 40)) * math.sin(a2 - s * toward * 2 * math.pi * 1.1 * k / 40))
              for k in range(41)]
        add(tail + sp[1:])
        # dots running out past the curl
        for k, rr in enumerate((0.2, 0.15, 0.1)):
            add(ellipse(CX + s * (32.9 + 0.75 * k), y + toward * 0.2, rr, rr, 10))
rule(1.25, 1)
rule(18.1, -1)

# ------------------------------------------------------------- hiding
def inside(p, poly):
    x, y = p; c = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            c = not c
    return c

def clip(pl, occ, step=0.05, unless=()):
    """The runs of pl outside all the polygons occ (a point inside one of
    unless is not hidden)."""
    if not occ: return [pl]
    pts = [pl[0]]
    for a, b in zip(pl, pl[1:]):
        n = max(1, int(math.dist(a, b) / step))
        pts += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1)]
    runs = []; cur = []
    for p in pts:
        if any(inside(p, o) for o in occ) and not any(inside(p, u) for u in unless):
            if len(cur) > 1: runs.append(cur)
            cur = []
        else:
            cur.append(p)
    if len(cur) > 1: runs.append(cur)
    return [rdp(r, 0.01) for r in runs]

FRONT = []            # the shapes drawn so far, in front of what comes next
def draw(pl):
    for r in clip(pl, FRONT):
        add(r)
def hide(poly):
    FRONT.append(poly)

def hull(pts):
    """Convex hull (monotone chain)."""
    pts = sorted(set(pts))
    def cross(o, a, b): return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]

def arc(cx, cy, rx, ry, a0, a1, n=24):
    """Degrees, y down (90 is below the centre)."""
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

# ------------------------------------------------------------- the picture
# From the ink illustration newyear_source.jpeg (a sheep among plum
# blossom, auspicious clouds, pines, bamboo, a stream and waves): each
# element is cut out (its ink, grouped) and laid out again on the card,
# the sheep in the middle left of the QR code, the others around it.
# Each is traced as on the Christmas card: ink thinned to its centre line,
# cut at the junctions, joined again where one line carries on another;
# duplicates left out.
src = cv2.imread(os.path.join(HERE, 'newyear_source.jpeg'), cv2.IMREAD_GRAYSCALE)
inkm = (src < 160).astype(np.uint8)
nlab, elab, est, _ = cv2.connectedComponentsWithStats(cv2.dilate(inkm, np.ones((31, 31), np.uint8)))
def elements(x0, y0, x1, y1):
    """The ink elements whose boxes are centred in the source rectangle."""
    return [k for k in range(1, nlab)
            if x0 <= est[k, 0] + est[k, 2] / 2 <= x1 and y0 <= est[k, 1] + est[k, 3] / 2 <= y1
            and est[k, 4] > 2000]

def trace_ink(ids):
    """The elements ids: their crop box and centre-line polylines (source
    pixels)."""
    mk = np.isin(elab, ids)
    ys, xs = np.nonzero(mk & (inkm > 0))
    X0, X1 = max(0, int(xs.min()) - 4), min(src.shape[1], int(xs.max()) + 5)
    Y0, Y1 = max(0, int(ys.min()) - 4), min(src.shape[0], int(ys.max()) + 5)
    g = np.where(mk, src, 255)[Y0:Y1, X0:X1]
    UP = 2
    crop = cv2.resize(g, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
    ink = cv2.adaptiveThreshold(crop, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV,
                                21, 12) > 0
    ink &= crop < PIC_DARK
    n_, lb, stt, _ = cv2.connectedComponentsWithStats(ink.astype(np.uint8), connectivity=8)
    ink &= (stt[:, cv2.CC_STAT_AREA] > 30)[lb]
    sk = skeletonize(ink)
    lines = join(trace(sk), reach=6, look=12)
    occ = np.zeros(sk.shape, np.uint8); kept = []
    for l in sorted(lines, key=plen, reverse=True):
        if plen(l) < 8: continue
        free = sum(occ[int(y), int(x)] == 0 for x, y in l) / len(l)
        if free >= 0.6:
            kept.append([(X0 + x / UP, Y0 + y / UP) for x, y in l])
            cv2.polylines(occ, [np.array(l, np.int32)], False, 1, 5)
    return (X0, Y0, X1, Y1), kept

def place(box, at, height):
    """px -> layout mm: the box's top left at `at`, `height` mm high."""
    X0, Y0, X1, Y1 = box
    k = height / (Y1 - Y0)
    return k, (lambda p: (at[0] + (p[0] - X0) * k, at[1] + (p[1] - Y0) * k))

def strokes(kept, f, k, occ=(), unless=()):
    n_ = 0
    for pl in kept:
        pts = rdp(smooth([f(p) for p in pl], 3, k / 2), 0.04)
        if plen(pts) < PIC_MIN_LEN: continue
        for r in clip(pts, list(occ), unless=unless):
            add(r); n_ += 1
    return n_

# --- the sheep: its outline and what is inside it
sheep_ids = [k for k in elements(462, 187, 1841, 1631)
             if est[k, 0] >= 462 and est[k, 0] + est[k, 2] <= 1842 and est[k, 3] > 60]
sbox, skept = trace_ink(sheep_ids)
SX0, SY0, SX1, SY1 = sbox
k_sh, f_sh = place(sbox, (SHEEP_CX - (SX1 - SX0) * SHEEP_H / (SY1 - SY0) / 2, SHEEP_Y), SHEEP_H)
# its silhouette: the outline filled
sm = cv2.morphologyEx((np.isin(elab, sheep_ids) & (inkm > 0)).astype(np.uint8),
                      cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
ff = sm.copy(); h_, w_ = sm.shape
cv2.floodFill(ff, np.zeros((h_ + 2, w_ + 2), np.uint8), (0, 0), 1)
sm |= (ff == 0).astype(np.uint8)
cs, _ = cv2.findContours(sm, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
SHEEP_SIL = [f_sh(p) for p in cv2.approxPolyDP(max(cs, key=cv2.contourArea), 3, True)[:, 0, :]]

# --- Stack-chan riding on its back: the lines of gcodes/Stackchan.gcode
# (mm, y up), turned upright, SC_W mm wide, sitting SC_SINK mm into the wool
def gcode_polylines(f):
    x = y = 0.; pen = False; out = []; cur = None
    for l in open(f):
        l = l.split(';')[0].strip()
        if not l: continue
        c = l.split()[0].upper()
        if c in ('M3', 'M03'): pen = True; cur = None
        elif c == 'M5': pen = False; cur = None
        elif c in ('G0', 'G00', 'G1', 'G01'):
            mx = re.search(r'X(-?[\d.]+)', l); my = re.search(r'Y(-?[\d.]+)', l)
            nx = float(mx.group(1)) if mx else x; ny = float(my.group(1)) if my else y
            if pen and c in ('G1', 'G01'):
                if cur is None: cur = [(x, y)]; out.append(cur)
                cur.append((nx, ny))
            else:
                cur = None
            x, y = nx, ny
    return out
def sc_keep(p):
    """Inside Stack-chan in Stackchan.gcode: not the grass either side,
    the girl's hand above its top right edge, nor the specks at its feet."""
    x, y = p
    if not (16.9 <= x <= 36.4 and 3.8 <= y <= 22.6): return False
    if x > 29.0 and y > 22.4 - (x - 28.5) * 3.65 / 6.9 + 0.4: return False   # the hand
    if x < 19.5 and y < 5.1: return False                                     # ground
    if x < 18.5 and y > 19.5: return False                                    # a speck
    return True
sc = []
for pl in gcode_polylines(os.path.join(HERE, '..', '..', 'gcodes', 'Stackchan.gcode')):
    run = []
    for p in pl:                # cut each line where it leaves Stack-chan
        if sc_keep(p): run.append(p)
        else:
            if len(run) > 1: sc.append(run)
            run = []
    if len(run) > 1: sc.append(run)
sc = [pl for pl in sc if sum(math.dist(a, b) for a, b in zip(pl, pl[1:])) > 0.4]
tilt = math.atan2(22.3 - 18.4, 35.4 - 19.6)          # its top edge leans by this
def upright(p):
    c, s_ = math.cos(tilt), math.sin(tilt)
    return (p[0] * c - p[1] * s_, p[0] * s_ + p[1] * c)
sc = [[upright(p) for p in pl] for pl in sc]
ux0 = min(x for pl in sc for x, y in pl); ux1 = max(x for pl in sc for x, y in pl)
uy0 = min(y for pl in sc for x, y in pl)
k = SC_W / (ux1 - ux0)
col = np.nonzero(sm[SC_BACK_FROM:, SC_PX])[0]
back = f_sh((SC_PX, SC_BACK_FROM + int(col.min())))     # the top of the back
def sc_mm(p): return (back[0] + (p[0] - (ux0 + ux1) / 2) * k, back[1] + SC_SINK - (p[1] - uy0) * k)
sc = [[sc_mm(p) for p in pl] for pl in sc]
# its outline (what it hides): its lines drawn, closed and filled
Zr = 40.0                                           # px per mm
bx0 = min(p[0] for pl in sc for p in pl) - 1; by0 = min(p[1] for pl in sc for p in pl) - 1
bw = int((max(p[0] for pl in sc for p in pl) - bx0 + 2) * Zr)
bh = int((max(p[1] for pl in sc for p in pl) - by0 + 2) * Zr)
rm = np.zeros((bh, bw), np.uint8)
for pl in sc:
    cv2.polylines(rm, [np.array([((x - bx0) * Zr, (y - by0) * Zr) for x, y in pl], np.int32)],
                  False, 1, 3)
rm = cv2.morphologyEx(rm, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
ff = rm.copy()
cv2.floodFill(ff, np.zeros((bh + 2, bw + 2), np.uint8), (0, 0), 1)
rm |= (ff == 0).astype(np.uint8)
rcs, _ = cv2.findContours(rm, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
SC_HULL = [(bx0 + x / Zr, by0 + y / Zr) for x, y in
           cv2.approxPolyDP(max(rcs, key=cv2.contourArea), 1.5, True)[:, 0, :]]
# the head and ears are in front of it: the silhouette above the back
hm = sm.copy(); hm[SC_BACK_FROM:, :] = 0
hcs, _ = cv2.findContours(hm, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
HEAD = [[f_sh(p) for p in cv2.approxPolyDP(c, 2, True)[:, 0, :]]
        for c in hcs if cv2.contourArea(c) > 200]
sc = [r for pl in sc for r in clip(pl, HEAD, 0.03)]

part('sheep')
n_sheep = strokes(skept, f_sh, k_sh, [SC_HULL], HEAD)
part('Stack-chan')
for pl in sc:
    add(pl)
print('sheep: %d strokes, X %.1f..%.1f Y %.1f..%.1f; Stack-chan X %.1f..%.1f Y %.1f..%.1f'
      % (n_sheep, min(p[0] for p in SHEEP_SIL), max(p[0] for p in SHEEP_SIL),
         min(p[1] for p in SHEEP_SIL), max(p[1] for p in SHEEP_SIL),
         min(p[0] for p in SC_HULL), max(p[0] for p in SC_HULL),
         min(p[1] for p in SC_HULL), max(p[1] for p in SC_HULL)))

# --- the other elements, laid out around the sheep and above the QR code:
# (name, source rectangle their boxes are centred in, layout mm of the top
# left, height mm)
DECOR = (
    ('plum, left',     (0, 60, 640, 780),        (0.4, 20.4), 12.6),
    ('cloud, left',    (60, 860, 640, 1110),     (0.8, 34.2), 4.1),
    ('pine, bamboo',   (0, 1150, 580, 1700),     (0.4, 39.8), 10.4),
    ('flower 1',       (80, 750, 220, 890),      (11.6, 34.6), 1.5),
    ('sparkle 2',      (400, 1140, 580, 1310),   (12.8, 30.4), 1.9),
    ('cloud, right',   (1500, 100, 2050, 350),   (48.4, 20.8), 4.4),
    ('plum, right',    (1620, 310, 2304, 760),   (64.4, 20.8), 7.9),
    ('pine, bamboo r', (1920, 720, 2304, 1120),  (51.6, 27.0), 7.6),
    ('flower 2',       (1880, 785, 1960, 870),   (59.4, 35.6), 1.5),
    ('flower 3',       (1850, 1030, 2010, 1190), (47.6, 35.4), 1.5),
    ('stream',         (1740, 1140, 2304, 1400), (48.6, 38.4), 4.2),
    ('waves',          (1600, 1330, 2304, 1728), (49.0, 43.6), 6.6),
)
hide(SHEEP_SIL); hide(SC_HULL)
for name, rect, at, hh in DECOR:
    ids = [k for k in elements(*rect) if k not in sheep_ids]
    if not ids:
        print('no ink in', name); continue
    box, kept = trace_ink(ids)
    kk, f = place(box, at, hh)
    part(name)
    n_ = strokes(kept, f, kk, FRONT)
    print('%-15s %3d strokes, X %.1f..%.1f Y %.1f..%.1f' % (name, n_, at[0], at[0] + (box[2] - box[0]) * kk,
                                                          at[1], at[1] + hh))

# ------------------------------------------------------------- the QR code
# as on the Christmas card: bottom right, the dark modules as big as on the
# business card (29 modules in 16 mm, less the quiet zone)
QV = 16.0 * 29 / 37
n, _ = qr_modules('qr_x.svg')
mod = QV / (n - 8)
lfs = 2.9
qx = W - 1.2 - (n - 4) * mod
qy = H - 1.0 - 0.66 * lfs - 0.7 - (n - 4) * mod
qr('qr_x.svg', qx, qy, n * mod)
lab = '@pokibon'
latin(lab, qx + (n * mod - latin_width(lab, lfs)) / 2, qy + (n - 4) * mod + 0.7 + 0.66 * lfs, lfs)
print('QR at X %.1f..%.1f, Y %.1f..%.1f (layout)' % (qx + 2 * mod, qx + (n - 2) * mod,
                                                    qy + 2 * mod, qy + (n - 2) * mod))

write_gcode(OUT, ['; New Year card: A Happy New Year 2027, a sheep (the year of the',
                  '; sheep) with Stack-chan on its back, plum blossom, clouds, pines,',
                  '; bamboo, a stream and waves, traced from an ink illustration;',
                  '; QR code of https://x.com/pokibon',
                  '; {bounds}, gaps <=0.2mm joined'],
            compact=True)

if PREVIEW:                     # the strokes PEN wide, 25 px/mm
    Z = 25
    img = np.full((int(56 * Z), int(80 * Z)), 255, np.uint8)
    x = y = 0.; pen = False
    for l in open(OUT):
        l = l.split(';')[0].strip()
        if not l: continue
        c = re.match(r'[A-Z]+[0-9]*', l).group(0)
        if c in ('M3', 'M03'): pen = True
        elif c == 'M5': pen = False
        elif c in ('G1', 'G00'):
            mx = re.search(r'X(-?[\d.]+)', l); my = re.search(r'Y(-?[\d.]+)', l)
            nx = float(mx.group(1)) if mx else x; ny = float(my.group(1)) if my else y
            if pen and c == 'G1':
                cv2.line(img, (int(x * Z), int((56 - y) * Z)), (int(nx * Z), int((56 - ny) * Z)),
                         0, max(1, int(PEN * Z)), cv2.LINE_AA)
            x, y = nx, ny
    cv2.imwrite(PREVIEW, img)
