#!/usr/bin/env python3
"""v2.8 (UPDATE 13) plan-view polygons for variant C: seam (reveal, tongue, rebate), wall-merged screw bosses with their
root flares, and the PCB ledges' poses. Needs shapely, which the system python lacks, so gen_slab.py calls plan(cfg):
a cache (seam_C.json, keyed on the whole input) or, on a miss, this file through `uv run --with shapely`.
Checked against the exported v2.7 mesh: planform within 0.005 mm of the real shell (outline + butt block + nose block,
all vertical edges rounded edge_r, convex and concave)."""
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "seam_C.json")


def plan(cfg):
    src = open(os.path.abspath(__file__), "rb").read()
    text = json.dumps(cfg, sort_keys=True)
    key = hashlib.sha256(src + text.encode()).hexdigest()
    if os.path.exists(CACHE):
        c = json.load(open(CACHE))
        if c.get("key") == key:
            return c["plan"]
    r = subprocess.run(["uv", "run", "-q", "--no-project", "--with", "shapely", "--with", "numpy", "python3",
                        os.path.abspath(__file__)], input=text, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("seam.py: " + r.stderr[-2000:])
    p = json.loads(r.stdout)
    tmp = CACHE + f".{os.getpid()}"
    json.dump(dict(key=key, plan=p), open(tmp, "w"))
    os.replace(tmp, CACHE)
    return p


def build(c):
    from shapely.geometry import Point, Polygon, box
    from shapely.ops import unary_union
    import math
    Q = 24
    er = c["edge_r"]
    P = unary_union([Polygon(c["outline"]), box(*c["butt"]), box(*c["nose"])])
    P = P.buffer(-er, quad_segs=Q).buffer(2 * er, quad_segs=Q).buffer(-er, quad_segs=Q)
    ins = lambda t: P.buffer(-t, quad_segs=Q)                                                # noqa: E731
    wall = c["wall"]
    cav = ins(wall)

    def ring(p):
        p = p.simplify(0.004)
        return [[round(x, 4), round(y, 4)] for x, y in p.exterior.coords[:-1]]

    def polys(g, amin=0.3):
        gs = [q for q in getattr(g, "geoms", [g]) if q.area > amin]
        assert all(not q.interiors for q in gs), "band not broken: ring with a hole"
        return [dict(ring=ring(q), pick=list(q.representative_point().coords[0]), area=q.area) for q in gs]

    # ---- bosses: circle + webs to the wall(s) it is merged with, pushed `weld` into them
    def boss(b, g=0.0):
        x, y, r = b["x"], b["y"], b["r"] + g
        s = [Point(x, y).buffer(r, quad_segs=12)]
        xs = [(k, v) for k, v in b["walls"].items() if k[1] == "x"]
        ys = [(k, v) for k, v in b["walls"].items() if k[1] == "y"]
        w = c["weld"]
        X = {k: v + (w if k[0] == "+" else -w) for k, v in xs + ys}
        for k, _ in xs:
            s.append(box(min(x, X[k]), y - r, max(x, X[k]), y + r))
        for k, _ in ys:
            s.append(box(x - r, min(y, X[k]), x + r, max(y, X[k])))
        if xs and ys:
            a, d_ = X[xs[0][0]], X[ys[0][0]]
            s.append(box(min(x, a), min(y, d_), max(x, a), max(y, d_)))
        return unary_union(s)

    out = dict(bosses={}, info={})
    n = c["flare_steps"]
    for b in c["bosses"]:
        base = boss(b)
        e = dict(base=polys(base)[0], flare={})
        for sh in ("top", "bottom"):
            keep = [box(*k) for k in b.get("keepout_" + sh, [])]
            st = []
            for k in range(n):
                g = boss(b, c["flare"] * (n - k) / n)
                for q in keep:
                    g = g.difference(q)
                g = unary_union([g.intersection(ins(wall - c["weld"])), base])      # never out through the wall
                g = max(getattr(g, "geoms", [g]), key=lambda t: t.area)
                st.append(polys(g)[0])
            e["flare"][sh] = st
        out["bosses"][b["name"]] = e
        inner = cav.intersection(base)
        out["info"][b["name"]] = dict(area=inner.area, wall_len=cav.exterior.intersection(base).length,
                                      root={s: max((Polygon(q["ring"]).intersection(cav).area for q in e["flare"][s][:1])) for s in ("top", "bottom")},
                                      root_wall_len={s: cav.exterior.intersection(Polygon(e["flare"][s][0]["ring"])).length for s in ("top", "bottom")})
    for b in c["old_bosses"]:
        p = Point(b["x"], b["y"]).buffer(b["r"], quad_segs=32)
        out["info"][b["name"]] = dict(area=p.intersection(cav).area, wall_len=cav.exterior.intersection(p).length)

    # ---- seam bands (insets from the OUTSIDE face)
    E = unary_union([box(*k) for k in c["breaks"]])
    lip, clr, tt, step = c["lip_t"], c["seam_clr"], c["tongue_t"], c["break_clr"]
    t0, t1 = lip + clr, lip + clr + tt
    assert t1 <= wall - 0.03, (t1, wall)
    out["tongue"] = polys(ins(t0).difference(ins(t1)).difference(E.buffer(step, join_style=2)), 1.5)
    out["rebate"] = polys(ins(lip).difference(ins(wall + 0.08)).difference(E), 1.5)
    out["reveal_in"] = ring(ins(c["reveal_d"]))
    out["trim_in"] = ring(ins(t0))
    out["far"] = ring(box(-40, -160, 40, 90))
    out["pick_far"] = [35.0, 0.0]
    out["tongue_len"] = sum(q["area"] for q in out["tongue"]) / tt
    out["perimeter"] = P.length

    # ---- PCB ledges: one straight prism per tab, along the chord of the inner wall at the tab's two ends
    pcb = Polygon(c["pcb"])

    def half(poly, y):
        s = poly.intersection(box(0, y - 1e-4, 100, y + 1e-4)).bounds
        return s[2]
    tabs = []
    for yc, ln in c["tabs"]:
        a, b = (half(cav, yc - ln / 2), yc - ln / 2), (half(cav, yc + ln / 2), yc + ln / 2)
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        inw = (-t[1], t[0])                                      # inward normal on the right side
        reach = 0.0                                              # chord -> 'overlap' under the PCB edge, at both ends
        for q in (a, b, ((a[0] + b[0]) / 2, yc)):
            yq = q[1]
            reach = max(reach, half(cav, yq) - half(pcb, yq) + c["ledge_overlap"])
        if yc + ln / 2 > c["ledge_tip_y"][0] and yc - ln / 2 < c["ledge_tip_y"][1]:      # over the cell: keep the way in open
            for q in (a, b):
                reach = min(reach, (q[0] - c["ledge_tip_x"]) / -inw[0])
        tabs.append(dict(o=a, t=t, inw=inw, L=L, reach=reach,
                         overlap=[round(reach - (half(cav, q) - half(pcb, q)), 2) for q in (a[1], yc, b[1])]))
    out["tabs"] = tabs
    return out


if __name__ == "__main__":
    print(json.dumps(build(json.load(sys.stdin))))
