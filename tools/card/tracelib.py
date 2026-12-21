"""Tracing an ink drawing into pen strokes, from mkxmas.py: the skeleton of
the ink cut into polylines at the junctions (trace), polylines joined where
one carries on another (join), their length (plen), smoothing (smooth).
"""
import math
import numpy as np

def trace(sk):
    """Skeleton pixels -> polylines (x, y), cut at the junctions."""
    pts = set(zip(*np.nonzero(sk)))
    N8 = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
    nbs = {p: [(p[0] + a, p[1] + b) for a, b in N8 if (p[0] + a, p[1] + b) in pts]
           for p in pts}
    used = set(); lines = []
    def walk(a, b):
        line = [a, b]; used.add((a, b)); used.add((b, a))
        prev, cur = a, b
        while len(nbs[cur]) == 2:
            nxt = [q for q in nbs[cur] if q != prev and (cur, q) not in used]
            if not nxt: break
            prev, cur = cur, nxt[0]
            used.add((prev, cur)); used.add((cur, prev)); line.append(cur)
        return line
    for first in (True, False):          # from ends and junctions, then loops
        for p in pts:
            if first and len(nbs[p]) == 2: continue
            for q in nbs[p]:
                if (p, q) not in used:
                    lines.append(walk(p, q))
    return [[(c, r) for r, c in l] for l in lines]

def plen(l): return sum(math.dist(a, b) for a, b in zip(l, l[1:]))

def join(lines, reach=4.0, look=8, max_turn=40):
    """Join polylines end to end where one carries on the other (ends
    within reach px, turning less than max_turn degrees): the pieces a
    skeleton is cut into where shading crosses a line."""
    def end_dir(l, at_end):
        pts = l[::-1] if at_end else l
        a, b = pts[0], pts[min(look, len(pts) - 1)]
        return math.atan2(a[1] - b[1], a[0] - b[0])   # pointing out of the end
    lines = [list(l) for l in lines]
    alive = [True] * len(lines)
    grid = {}
    def cell(p): return (int(p[0] // reach), int(p[1] // reach))
    for i, l in enumerate(lines):
        for e in (0, 1):
            grid.setdefault(cell(l[-1] if e else l[0]), []).append((i, e))
    cands = []
    for i, l in enumerate(lines):
        if len(l) < 3: continue
        for e in (0, 1):
            p = l[-1] if e else l[0]
            cx, cy = cell(p)
            for gx in (cx - 1, cx, cx + 1):
                for gy in (cy - 1, cy, cy + 1):
                    for j, f in grid.get((gx, gy), ()):
                        if j <= i or len(lines[j]) < 3: continue
                        q = lines[j][-1] if f else lines[j][0]
                        if math.dist(p, q) > reach: continue
                        a = end_dir(l, e); b = end_dir(lines[j], f)
                        turn = abs((a - b + math.pi) % (2 * math.pi) - math.pi)
                        turn = 180 - math.degrees(turn)
                        if turn < max_turn:
                            cands.append((turn, i, e, j, f))
    cands.sort()
    # union of chains: each end joins at most once
    owner = list(range(len(lines)))          # which chain a line now is in
    def find(i):
        while owner[i] != i:
            owner[i] = owner[owner[i]]; i = owner[i]
        return i
    used = set()
    link = {}
    for turn, i, e, j, f in cands:
        if (i, e) in used or (j, f) in used: continue
        if find(i) == find(j): continue      # no loops
        used.add((i, e)); used.add((j, f))
        link[(i, e)] = (j, f); link[(j, f)] = (i, e)
        owner[find(i)] = find(j)
    out = []; seen = set()
    for i in range(len(lines)):
        if i in seen: continue
        # walk to one end of the chain
        cur, e = i, 0
        while (cur, e) in link:
            j, f = link[(cur, e)]
            cur, e = j, 1 - f
            if cur == i: break
        # cur's end e is free: walk the other way collecting
        chain = []; nxt = (cur, 1 - e) if False else None
        c, entry = cur, e
        while True:
            seen.add(c)
            l = lines[c] if entry == 0 else lines[c][::-1]
            chain += l if not chain else l[1:]
            ex = 1 - entry
            if (c, ex) not in link: break
            c, entry = link[(c, ex)]
        out.append(chain)
    return out

def smooth(pl, k=3, S2=0.0):
    """Average each point with k on either side (the ends stay): takes out
    the pixel steps, so the lines are rounder and need fewer points."""
    if k == 0 or len(pl) < 3: return pl
    closed = math.dist(pl[0], pl[-1]) < 1.5 * S2 if S2 else False
    n = len(pl); out = []
    for i in range(n):
        if closed:
            idx = [(i + j) % (n - 1) for j in range(-k, k + 1)]
        else:
            if i == 0 or i == n - 1: out.append(pl[i]); continue
            r = min(k, i, n - 1 - i); idx = range(i - r, i + r + 1)
        xs = [pl[j][0] for j in idx]; ys = [pl[j][1] for j in idx]
        out.append((sum(xs) / len(xs), sum(ys) / len(ys)))
    if closed: out[-1] = out[0]
    return out

