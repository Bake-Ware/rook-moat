#!/usr/bin/env python3
"""Rook slab: shared geometry helpers for gen_slab.py.

Frame (from the proven button pattern, gen_plate.py):
    origin = centre of the D-pad hole
    +Y toward the Power/IR end  = the NOSE
    +X = right, seen from the front
    +Z = out of the button face
    Y runs -85.69 (BUTT, below the 0 key) to +58.38 (nose).
Units: mm. The pattern arrays are read at 0.01 mm and converted here.

Nothing here draws: it turns the measured button data into the point/curve lists that
wandlib.Doc writes into a Fission sketch. HANDOFF.md section 4.4 lists the traps this avoids:
  - a Circle curve inside a Profiles region gives a correct B-rep but a WRONG STL (hole capped),
    so every hole here is drawn as Line / Arc curves only;
  - one Extrude may not pick the plate region together with hole regions inside it;
  - sketch coordinates are written to 10 decimals.
"""
import ast
import math
import os

PREC = 10
PATTERN_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gen_plate.py")

# ------------------------------------------------------------------ the measured pattern
def load_pattern():
    """Read T, C, S, R and O out of the generator script WITHOUT running it (it rewrites the proven STL)."""
    src = open(PATTERN_SRC).read()
    want = ("T", "C", "S", "R", "O")
    g = {}
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in want:
            g[node.targets[0].id] = ast.literal_eval(node.value)
    return g["T"], g["C"], g["S"], g["R"], g["O"]


def ring_area(pts):
    a = 0.0
    for i in range(len(pts)):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % len(pts)]
        a += x0 * y1 - x1 * y0
    return a / 2.0


def as_ccw(pts, ccw=True):
    return list(pts) if (ring_area(pts) > 0) == ccw else list(pts)[::-1]


def dedupe(pts, eps=1e-7):
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > eps:
            out.append(p)
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= eps:
        out.pop()
    return out


# ------------------------------------------------------------------ hole rings (mm, CCW positive area)
def circle_ring(cx, cy, r, steps=72):
    return [(cx + r * math.cos(2 * math.pi * k / steps), cy + r * math.sin(2 * math.pi * k / steps))
            for k in range(steps)]


def slot_ring(cx, cy, half_len, half_wid, cap_steps=10):
    """Stadium slot, long axis along X. Built as explicit arcs joined by straight sides, then closed."""
    r = half_wid
    a = half_len - r
    if a < 0:
        a = 0.0
    pts = []
    for k in range(cap_steps + 1):                       # right cap: -90 -> +90 through 0
        t = -math.pi / 2 + math.pi * k / cap_steps
        pts.append((cx + a + r * math.cos(t), cy + r * math.sin(t)))
    for k in range(cap_steps + 1):                       # left cap: +90 -> +270 through 180
        t = math.pi / 2 + math.pi * k / cap_steps
        pts.append((cx - a + r * math.cos(t), cy + r * math.sin(t)))
    return dedupe(pts)


def arc_pts(cx, cy, r, t0, t1, k):
    return [(cx + r * math.cos(t0 + (t1 - t0) * i / k), cy + r * math.sin(t0 + (t1 - t0) * i / k))
            for i in range(k + 1)]


def rocker_ring(rk, steps=24, caps=28):
    """Arc slot, the same point sequence gen_plate.py builds: outer arc a0->a1, the cap about the
    a1 centreline point sweeping a1+pi/2 -> a1+3pi/2, inner arc back a1->a0, then the cap about the
    a0 point sweeping a0+pi/2 -> a0+3pi/2. rk is (cx, cy, centreline radius, a0 rad, a1 rad, half-width) mm.
    Passing sx=-1 mirrors the ring in X, as the source does with `P * [sx, 1]`."""
    cx, cy, rc, a0, a1, wdt = rk["cx"], rk["cy"], rk["rc"], rk["a0"], rk["a1"], rk["wdt"]
    sx = rk.get("sx", 1)
    hw = wdt / 2.0 + rk.get("clr", 0.0)
    ro, ri = rc + hw, rc - hw
    pts = []
    pts += arc_pts(cx, cy, ro, a0, a1, steps)                                   # outer, a0 -> a1
    e1 = (cx + rc * math.cos(a1), cy + rc * math.sin(a1))
    pts += arc_pts(e1[0], e1[1], hw, a1, a1 + math.pi, caps)[1:-1]              # cap at a1
    pts += arc_pts(cx, cy, ri, a0, a1, steps)[::-1]                             # inner, a1 -> a0
    e0 = (cx + rc * math.cos(a0), cy + rc * math.sin(a0))
    pts += arc_pts(e0[0], e0[1], hw, a0 + math.pi, a0 + 2 * math.pi, caps)[1:-1]  # cap at a0
    return [(sx * x, y) for x, y in dedupe(pts)]


def pattern_mm(scale=1.0, clearance=0.0):
    """Holes and outline in mm. `clearance` is added PER SIDE to every hole (0.2 on a 7.36 hole gives 7.76 dia).
    The outline is not offset, so the rim stays where Bake's test fit put it. scale is about the D-pad centre."""
    T, C, S, R, O = load_pattern()
    k = scale
    # C, S and O are in 0.01 mm. R is [x, y, centreline radius in 0.01 mm, start deg, end deg, width in 0.01 mm],
    # and its x,y describe the RIGHT rocker mirrored about X; the source flips it by multiplying by sx.
    circles = [(x * k / 100.0, y * k / 100.0, (d * k) / 200.0 + clearance) for x, y, d in C]
    slots = [(x * k / 100.0, y * k / 100.0, (l * k) / 200.0 + clearance, (w * k) / 200.0 + clearance)
             for x, y, l, w in S]
    # R is in mm and degrees (the source uses ax, ay, Rc and W directly, without /100), its x,y
    # describing the right rocker; sx=-1 mirrors it in X.
    ax, ay, rc, a0, a1, wdt = R
    rockers = []
    for sx in (1, -1):
        rockers.append(dict(cx=ax * k, cy=ay * k, rc=rc * k,
                            a0=math.radians(a0), a1=math.radians(a1),
                            wdt=wdt * k, clr=clearance, sx=sx))
    outline = [(p[0] * k / 100.0, p[1] * k / 100.0) for p in zip(O[0::2], O[1::2])]
    return dict(T=T, circles=circles, slots=slots, rockers=rockers, outline=outline)


def hole_rings(P):
    """Every hole as a closed CCW-outer ring, in the order the pattern lists them."""
    rings = []
    for cx, cy, r in P["circles"]:
        rings.append(circle_ring(cx, cy, r))
    for cx, cy, hl, hw in P["slots"]:
        rings.append(slot_ring(cx, cy, hl, hw))
    for rk in P["rockers"]:
        rings.append(rocker_ring(rk))
    return rings


# ------------------------------------------------------------------ one Fission sketch holding the whole pattern
def _n(v):
    r = round(float(v), PREC)
    return 0.0 if r == 0 else r


def pattern_sketch(doc, scale=1.0, clearance=0.0, name="button pattern", plane="XY"):
    """One sketch with the outline and every hole; each ring is its own closed Line run.
    Returns (sketch_index, rings, outline) -- rings in hole order, outline first."""
    P = pattern_mm(scale, clearance)
    rings = [as_ccw(P["outline"], True)] + [as_ccw(r, False) for r in hole_rings(P)]
    pts, curves = [], []
    for ring in rings:
        start = len(pts)
        pts.extend((round(x, PREC), round(y, PREC)) for x, y in ring)
        m = len(ring)
        curves += [f"Line(a: {start + k}, b: {start + (k + 1) % m})" for k in range(m)]
    Pstr = ", ".join(f"({_n(a)}, {_n(b)})" for a, b in pts)
    sk = doc.f(f"{name} sketch",
               f"Sketch(plane: {plane}, offset: 0.0, sketch: (points: [{Pstr}], "
               f"curves: [{', '.join(curves)}], constraints: []))")
    return sk, rings, P


def pick_in(ring, inset=0.6):
    """A point inside `ring` and away from its boundary: the centroid pulled toward the interior.
    Used as a Profiles pick point for hole cuts."""
    cx = sum(p[0] for p in ring) / len(ring)
    cy = sum(p[1] for p in ring) / len(ring)
    return (cx, cy)


def pick_plate(outline, rings, fallback=(19.0, -13.0)):
    """A point inside the outline and in no hole. Try the pattern's own (19, -13) first, then scan."""
    def inside(pt, poly):
        x, y = pt
        c = False
        n = len(poly)
        for i in range(n):
            x0, y0 = poly[i]
            x1, y1 = poly[(i + 1) % n]
            if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
                c = not c
        return c
    if inside(fallback, outline) and not any(inside(fallback, r) for r in rings):
        return fallback
    xs = [p[0] for p in outline]
    ys = [p[1] for p in outline]
    for iy in range(40):
        for ix in range(40):
            pt = (min(xs) + (max(xs) - min(xs)) * (ix + 0.5) / 40, min(ys) + (max(ys) - min(ys)) * (iy + 0.5) / 40)
            if inside(pt, outline) and not any(inside(pt, r) for r in rings):
                return pt
    raise RuntimeError("no point found inside the plate and outside every hole")


def pick_clear(ring, avoid, fallback=None):
    """A point inside `ring` and inside none of the `avoid` rings. The centroid of a big ring often
    lands inside a hole (the D-pad here), which makes the region finder cut the wrong thing."""
    if fallback is not None and _inside(fallback, ring) and not any(_inside(fallback, a) for a in avoid):
        return fallback
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    for iy in range(60):
        for ix in range(60):
            pt = (min(xs) + (max(xs) - min(xs)) * (ix + 0.5) / 60,
                  min(ys) + (max(ys) - min(ys)) * (iy + 0.5) / 60)
            if _inside(pt, ring) and not any(_inside(pt, a) for a in avoid):
                return pt
    raise RuntimeError("no point found inside the ring and outside every avoided ring")


def _inside(pt, poly):
    x, y = pt
    c = False
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def pick_between(inner, outer):
    """A point strictly inside `outer` and strictly outside `inner` -- the wall between two nested
    polygons. Scans outward from the inner polygon's edge midpoints and keeps the first clear hit."""
    for i in range(len(inner)):
        a, b = inner[i], inner[(i + 1) % len(inner)]
        for t in (0.5, 0.25, 0.75):
            base = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            # walk outward along the inner edge's outward normal
            ex, ey = b[0] - a[0], b[1] - a[1]
            L = math.hypot(ex, ey)
            if L < 1e-12:
                continue
            nx, ny = ey / L, -ex / L              # one of the two normals; try both
            for sgn in (1, -1):
                for step in (0.25, 0.5, 0.75, 1.0, 1.5, 2.0):
                    q = (base[0] + sgn * nx * step, base[1] + sgn * ny * step)
                    if _inside(q, outer) and not _inside(q, inner):
                        return q
    raise RuntimeError("no point found in the wall between the two polygons")


def offset_poly(poly, d):
    """Offset a closed polygon outward by d, per edge, mitred at the corners. Good enough for rim
    walls and PCB seats; not a true fillet offset."""
    n = len(poly)
    out = []
    for i in range(n):
        p0 = poly[(i - 1) % n]
        p1 = poly[i]
        p2 = poly[(i + 1) % n]
        # inward normals of the two edges meeting at p1
        e0 = (p1[0] - p0[0], p1[1] - p0[1])
        e1 = (p2[0] - p1[0], p2[1] - p1[1])
        n0 = (e0[1], -e0[0])
        n1 = (e1[1], -e1[0])
        l0, l1 = math.hypot(*n0), math.hypot(*n1)
        if l0 < 1e-12 or l1 < 1e-12:
            out.append(p1)
            continue
        n0 = (n0[0] / l0, n0[1] / l0)
        n1 = (n1[0] / l1, n1[1] / l1)
        # mitre: average the two offsets, scaled so each edge moves by d
        mx, my = (n0[0] + n1[0]) / 2.0, (n0[1] + n1[1]) / 2.0
        s = mx * n0[0] + my * n0[1]
        if s < 1e-6:
            out.append((p1[0] + d * n0[0], p1[1] + d * n0[1]))
            continue
        out.append((p1[0] + d * mx / s, p1[1] + d * my / s))
    return out