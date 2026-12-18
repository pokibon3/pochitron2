#!/usr/bin/env python3
"""秘密結社オープンフォースの名刺 -> pen plotter G-code, in the layout of the
秋葉原ロボット部 card (mkcard.py).

    python3 tools/card/mkopenforce.py gcodes/openforce_card.gcode
    python3 tools/card/gcode_preview.py gcodes/openforce_card.gcode card.svg

  - logo: after the group's logo on connpass (openforce_logo.png): a globe
    with OPENFORCE across it.  The globe (orthographic) has Japan at the
    front: coastlines from land-50m.json (world-atlas, Natural Earth data,
    public domain) and a graticule over the sea; OPENFORCE is Arial Black (macOS), sheared to
    italic and stretched, filled: outline and hatching TEXT_HATCH apart.
    Behind the letters the globe is cut by a white band, as in the logo
  - title 秘密結社 / オープンフォース, bold (drawn 7 times), catch line in
    three lines, all KanjiVG (kvg/, CC BY-SA 3.0)
  - QR codes: connpass (qr_openforce_connpass.svg) and Discord
    (qr_openforce_discord.svg), made with mkqr.c; their URLs across the
    bottom

Only the Python standard library is used (ttfont.py reads the font).
"""
import math, sys, os
from plotlib import *
from ttfont import TTFont

OUT = sys.argv[1]
FONT = '/System/Library/Fonts/Supplemental/Arial Black.ttf'
SHEAR = 0.22        # italic: x moves this much per mm up
STRETCH = 1.3       # letters this much taller than the font
TEXT_HATCH = 0.3    # mm between the hatching lines inside the letters
CLEAR = 0.6         # mm: the white band behind the letters reaches this
                    # far round them

# Left column: the logo.  OPENFORCE is the column wide, the globe 1/1.42 of it
LW = 37.0
RX = LW + 1.5; RW = W - RX

# URL lines across the whole width at the bottom, the size of the
# 秋葉原ロボット部 card's
U1, U2 = 'https://openforce.connpass.com/', 'https://discord.gg/9UTNdtSrdX'
ufs = (W - 0.3) / max(latin_width('https://qiita.com/organizations/akb-robot', 1),
                      latin_width('https://discord.com/invite/bqVJS2S', 1))
ub2 = H - 0.25 * ufs
ub1 = ub2 - 1.45 * ufs
latin(U1, 0, ub1, ufs)
latin(U2, 0, ub2, ufs)
URL_TOP = ub1 - 0.75 * ufs

# ---------------------------------------------------------------- logo
font = TTFont(FONT)
TEXT = 'OPENFORCE'
cap = 0.716                                   # Arial Black cap height (em)
fs = LW / (tt_width(font, TEXT, 1) + SHEAR * STRETCH * cap)
R = 14.0                                      # globe radius (mm)
CX = LW / 2                                   # the globe centred on the text
CY = URL_TOP / 2 - 0.5                        # in the room above the URLs
base = CY + 0.38 * R                          # text as in the logo: from the
x0 = 0.0                                      # centre down to 0.4 R

def glyph_contours(ch, x):
    return [[(x + (px + SHEAR * STRETCH * py) * fs, base - STRETCH * py * fs)
             for px, py in c] for c in font.contours(ch, seg=0.1 / fs)]

letters = []           # each letter's contours, for drawing and clipping
x = x0
for ch in TEXT:
    letters.append(glyph_contours(ch, x))
    x += font.advance(ch) * fs
edges = [(a, b) for cs in letters for c in cs for a, b in zip(c, c[1:] + c[:1])]

TX0 = min(a[0] for a, b in edges) - CLEAR; TX1 = max(a[0] for a, b in edges) + CLEAR
TY0 = min(a[1] for a, b in edges) - CLEAR; TY1 = max(a[1] for a, b in edges) + CLEAR
def clear(p):
    """True if p is outside the white band behind the letters (a rectangle
    CLEAR round them, as in the logo)."""
    return not (TX0 <= p[0] <= TX1 and TY0 <= p[1] <= TY1)

def resample(pl, step=0.08):
    """Points every step mm where a segment comes near the letters."""
    out = [pl[0]]
    for a, b in zip(pl, pl[1:]):
        near = (max(a[0], b[0]) >= TX0 and min(a[0], b[0]) <= TX1 and
                max(a[1], b[1]) >= TY0 and min(a[1], b[1]) <= TY1)
        n = max(1, int(math.dist(a, b) / step)) if near else 1
        out += [(a[0] + (b[0]-a[0]) * k / n, a[1] + (b[1]-a[1]) * k / n) for k in range(1, n + 1)]
    return out

def length(pl): return sum(math.dist(a, b) for a, b in zip(pl, pl[1:]))
def add_clipped(pl):
    """Add pl without its points in the white band behind the letters."""
    run = []
    for p in resample(pl):
        if clear(p):
            run.append(p)
        else:
            if len(run) > 1: add(run)
            run = []
    if len(run) > 1: add(run)

# The globe, as seen from above LAT0, LON0: Japan at the front, above the
# letters (Asia at the top, Australia below, as in the logo).  Coastlines
# from land-50m.json (world-atlas, Natural Earth: public domain), the
# outline, and a graticule every 30 deg over the sea only (meridians from
# LON0 + 15)
part('globe')
LAT0, LON0 = 8.0, 138.0
sT, cT = math.sin(math.radians(LAT0)), math.cos(math.radians(LAT0))
def xyz(lon, lat):
    la, lo = math.radians(lat), math.radians(lon - LON0)
    return (math.cos(la) * math.sin(lo),
            cT * math.sin(la) - sT * math.cos(la) * math.cos(lo),
            sT * math.sin(la) + cT * math.cos(la) * math.cos(lo))   # z > 0: front
def screen(v): return (CX + R * v[0], CY - R * v[1])

ZMIN = 0.25            # lines stop where the globe turns this far from the
                       # viewer (near the rim they would crowd the outline)
def front_runs(lonlat):
    """Split a lon/lat line into its runs on the front of the globe (z >=
    ZMIN), ended where they cross z = ZMIN."""
    runs = []; run = []; prev = None
    for q in lonlat:
        v = xyz(*q)
        if prev is not None and (prev[2] >= ZMIN) != (v[2] >= ZMIN):
            t = (prev[2] - ZMIN) / (prev[2] - v[2])
            hp = screen([prev[i] + t * (v[i] - prev[i]) for i in range(3)])
            if v[2] >= ZMIN: run = [hp]
            else: run.append(hp); runs.append(run); run = []
        if v[2] >= ZMIN: run.append(screen(v))
        prev = v
    if run: runs.append(run)
    return [r for r in runs if len(r) > 1]

# land-50m.json: TopoJSON, delta-encoded quantized arcs
import json
topo = json.load(open(os.path.join(HERE, 'land-50m.json')))
(kx, ky), (tx, ty) = topo['transform']['scale'], topo['transform']['translate']
arcs = []
for arc in topo['arcs']:
    x = y = 0; pts = []
    for dx, dy in arc:
        x += dx; y += dy; pts.append((x * kx + tx, y * ky + ty))
    arcs.append(pts)
def ring(ix):
    pts = []
    for i in ix:
        a = arcs[i] if i >= 0 else arcs[~i][::-1]
        pts += a if not pts else a[1:]
    return pts
rings = []
for g in topo['objects']['land']['geometries']:
    polys = g['arcs'] if g['type'] == 'MultiPolygon' else [g['arcs']]
    for poly in polys:
        rings += [ring(r) for r in poly]

MIN_COAST = 0.8        # mm: smaller islands are left out
coast = []
ARCTIC = 66            # coasts north of this (and south of -ARCTIC) crowd the
                       # rim of the globe: left out
def south_runs(rg):
    runs = []; run = []
    for q in rg:
        if abs(q[1]) <= ARCTIC: run.append(q)
        else:
            if len(run) > 1: runs.append(run)
            run = []
    if len(run) > 1: runs.append(run)
    return runs
for rg in rings:
    for run in (r2 for r1 in south_runs(rg) for r2 in front_runs(r1)):
        if length(run) >= MIN_COAST:
            coast.append(run)

# land test for the graticule (lon/lat rings, Antarctica as lat < -62)
land = [(min(p[0] for p in rg), max(p[0] for p in rg),
         min(p[1] for p in rg), max(p[1] for p in rg), rg) for rg in rings]
def on_land(lon, lat):
    if lat < -62: return True
    inside = False
    for x0_, x1_, y0_, y1_, rg in land:
        if not (x0_ <= lon <= x1_ and y0_ <= lat <= y1_): continue
        for a, b in zip(rg, rg[1:] + rg[:1]):
            if (a[1] <= lat) != (b[1] <= lat):
                if a[0] + (lat - a[1]) / (b[1] - a[1]) * (b[0] - a[0]) > lon:
                    inside = not inside
    return inside

def graticule(lonlat):
    """A graticule line over the sea: its sea runs, then the front half."""
    run = []
    for q in lonlat:
        if on_land(*q):
            if len(run) > 1:
                for r in front_runs(run): add_clipped(r)
            run = []
        else:
            run.append(q)
    if len(run) > 1:
        for r in front_runs(run): add_clipped(r)

add_clipped([(CX + R * math.cos(t * math.pi / 180), CY + R * math.sin(t * math.pi / 180))
             for t in range(0, 361)])
for run in coast:
    add_clipped(run)
for k in range(-2, 2):             # meridians 30 deg apart, 15 deg either side of Japan
    graticule([(LON0 + 15 + 30 * k, lat / 2) for lat in range(-120, 121)])   # to +-60
for lat in (-60, -30, 0, 30, 60):
    graticule([(lon / 2, lat) for lon in range(-360, 361)])

# OPENFORCE: outline and hatching (nonzero winding), letter by letter
part('OPENFORCE')
for cs in letters:
    char()
    for c in cs:
        add(c + c[:1])
    ee = [(a, b) for c in cs for a, b in zip(c, c[1:] + c[:1]) if a[1] != b[1]]
    y0 = min(min(a[1], b[1]) for a, b in ee); y1 = max(max(a[1], b[1]) for a, b in ee)
    yy = y0 + TEXT_HATCH / 2
    while yy < y1:
        xs = []
        for a, b in ee:
            if (a[1] <= yy) != (b[1] <= yy):
                t = (yy - a[1]) / (b[1] - a[1])
                xs.append((a[0] + t * (b[0] - a[0]), 1 if b[1] > a[1] else -1))
        xs.sort(); w = 0
        for i, (xx, d) in enumerate(xs[:-1]):
            w += d
            if w != 0 and xs[i + 1][0] - xx > 0.3:
                add([(xx + 0.15, yy), (xs[i + 1][0] - 0.15, yy)])
        yy += TEXT_HATCH

# ---------------------------------------------------------- right column
tfs = (RW - 0.4) / 8
r = 0.2
bold = [(0, 0)] + [(r*math.cos(t*math.pi/3), r*math.sin(t*math.pi/3)) for t in range(6)]
mixed('秘密結社', RX, 0, tfs, tfs, bold)
mixed('オープンフォース', RX, tfs * 1.15, tfs, tfs, bold)
ACT_TOP = tfs * 2.15 + 1.4

# QR codes (16 mm with a 4-module quiet zone) and their labels
QS = 16.0; GAP = RW - 2 * QS - 4
QZ = QS * 4 / 37
lfs = 3.0
lb = URL_TOP - 1.0
qy = lb - 0.66 * lfs - 0.9 - (QS - QZ)
qx = (RX + 2, RX + 2 + QS + GAP)
qr('qr_openforce_connpass.svg', qx[0], qy, QS)
qr('qr_openforce_discord.svg', qx[1], qy, QS)
for label, x0 in zip(('connpass', 'Discord'), qx):
    latin(label, x0 + (QS - latin_width(label, lfs)) / 2, lb, lfs)

# Catch line, three lines between the title and the QR codes
LINES = ('オープン技術で社会を変える', '勉強会、OSHW開発、科学教育', '災害支援など世界を舞台に活動')
PITCH = 1.25
room = qy + QZ - 1.2 - ACT_TOP
mfs = min(RW / max(mixed_width(t, 1) for t in LINES), room / (1 + PITCH * (len(LINES) - 1)))
y = ACT_TOP
for t in LINES:
    mixed(t, RX, y, mfs, mfs); y += mfs * PITCH

print('globe r %.2f mm at (%.2f, %.2f), OPENFORCE %.2f mm high'
      % (R, CX, CY, STRETCH * cap * fs))
print('catch room %.2f mm, used %.2f mm' % (room, mfs * (1 + PITCH * (len(LINES) - 1))))
print('font sizes: title %.2f mm, catch %.2f, labels %.2f, URL %.2f' % (tfs, mfs, lfs, ufs))

write_gcode(OUT, ['; 秘密結社オープンフォース 名刺: globe and OPENFORCE (Arial Black, filled), QR codes filled',
                  '; text: Hershey Sans 1-stroke, Japanese from KanjiVG (CC BY-SA 3.0)',
                  '; {bounds}, gaps <=0.2mm joined',
                  '; order: part by part (logo, each line of text, each QR), nearest part next;',
                  ';   a line left to right, 2-opt inside a character'])
