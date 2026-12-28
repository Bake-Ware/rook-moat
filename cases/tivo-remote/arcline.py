#!/usr/bin/env python3
"""The stock plate outline as a closed, tangent-continuous chain of circular arcs (biarcs).

Why: the measured 120-point outline has small wobbles; OCCT's Shell (hollow) fails on prisms built
from it, and offset polygons pick up kinks. An arc chain is smooth (G1), offsets EXACTLY (same centres,
radius +/- d), and stays an ordinary editable Fission sketch (Arc curves).

Only the housing OUTLINE uses this. The key holes are always the proven pattern, exactly.
"""
import math

import numpy as np

import slablib as SL


def _smooth(poly, harmonics=14, n=1024):
    P = np.array(list(poly) + [poly[0]])
    seg = np.hypot(*np.diff(P, axis=0).T)
    s = np.concatenate([[0], np.cumsum(seg)])
    t = np.linspace(0, s[-1], n, endpoint=False)
    z = np.interp(t, s, P[:, 0]) + 1j * np.interp(t, s, P[:, 1])
    Z = np.fft.fft(z)
    k = np.fft.fftfreq(n, 1 / n)
    Z[np.abs(k) > harmonics] = 0
    zs = np.fft.ifft(Z)
    dz = np.fft.ifft(Z * 2j * np.pi * k / n)          # derivative for tangents
    return zs, dz


def _biarc(p0, t0, p1, t1):
    """Two arcs from p0 (tangent t0) to p1 (tangent t1). Returns [(centre, radius_signed, a, b)] where the
    signed radius is + for a left (CCW) turn, - for a right turn; None centre = straight line."""
    v = p1 - p0
    t = t0 + t1
    dd = 2 * (1 - t0 @ t1)
    vt = v @ t
    if abs(dd) < 1e-12:
        d = (v @ v) / (4 * (v @ t1))
    else:
        d = (-vt + math.sqrt(vt * vt + dd * (v @ v))) / dd
    j = (p0 + d * t0 + p1 - d * t1) / 2
    return [_arc(p0, t0, j), _arc(j, None, p1, end_tan=t1)]


def _arc(p0, t0, p1, end_tan=None):
    if t0 is None:                                  # second arc: defined by its end tangent
        n1 = np.array([-end_tan[1], end_tan[0]])
        w = p0 - p1
        den = 2 * (n1 @ w)
        if abs(den) < 1e-12:
            return (None, 0.0, p0, p1)
        r = (w @ w) / den
        return (p1 + n1 * r, r, p0, p1)
    n0 = np.array([-t0[1], t0[0]])                  # left normal
    w = p1 - p0
    den = 2 * (n0 @ w)
    if abs(den) < 1e-12:
        return (None, 0.0, p0, p1)
    r = (w @ w) / den
    return (p0 + n0 * r, r, p0, p1)


class ArcLoop:
    """A closed CCW chain of arcs approximating the stock outline."""

    def __init__(self, poly, knots=28, harmonics=14):
        zs, dz = _smooth(SL.as_ccw(poly, True), harmonics)
        idx = np.linspace(0, len(zs), knots, endpoint=False).astype(int)
        pts = [np.array([zs[i].real, zs[i].imag]) for i in idx]
        tans = []
        for i in idx:
            v = np.array([dz[i].real, dz[i].imag])
            tans.append(v / np.linalg.norm(v))
        self.arcs = []
        for k in range(knots):
            self.arcs += _biarc(pts[k], tans[k], pts[(k + 1) % knots], tans[(k + 1) % knots])

    def offset(self, d):
        """Arcs of the loop grown outward by d (negative = inward). CCW loop: outward = right of travel."""
        out = []
        for c, r, a, b in self.arcs:
            if c is None:
                tdir = (b - a) / np.linalg.norm(b - a)
                nrm = np.array([tdir[1], -tdir[0]])
                out.append((None, 0.0, a + nrm * d, b + nrm * d))
                continue
            # left turn (r>0): centre on the left = inside; growing outward increases the radius
            rr = r + d if r > 0 else r + d          # signed: |r| grows for convex, shrinks for concave
            ua, ub = (a - c) / abs(r), (b - c) / abs(r)
            out.append((c, rr, c + ua * abs(rr) * (1 if (r > 0) == (rr > 0) else -1),
                        c + ub * abs(rr) * (1 if (r > 0) == (rr > 0) else -1)))
        return out

    def polygon(self, d=0.0, step=1.0):
        """Dense polygon of the offset loop (for picks, widths, checks)."""
        pts = []
        for c, r, a, b in self.offset(d):
            if c is None:
                pts.append(tuple(a))
                continue
            a0 = math.atan2(a[1] - c[1], a[0] - c[0])
            a1 = math.atan2(b[1] - c[1], b[0] - c[0])
            sweep = a1 - a0
            if r > 0:
                sweep %= 2 * math.pi
            else:
                sweep = -((-sweep) % (2 * math.pi))
            n = max(2, int(abs(sweep) * abs(r) / step) + 1)
            for i in range(n):
                t = a0 + sweep * i / n
                pts.append((c[0] + abs(r) * math.cos(t), c[1] + abs(r) * math.sin(t)))
        return pts

    def sketch_parts(self, d=0.0, base=0):
        """(points, curves) for a Fission sketch: Arcs CCW from start to end about centre."""
        pts, curves = [], []
        arcs = self.offset(d)
        n = len(arcs)
        first = base
        # shared joint points: arc k ends where arc k+1 starts
        joint = []
        for k in range(n):
            joint.append(len(pts) + base)
            pts.append(tuple(map(float, arcs[k][2])))
        for k, (c, r, a, b) in enumerate(arcs):
            s, e = joint[k], joint[(k + 1) % n]
            if c is None:
                curves.append(f"Line(a: {s}, b: {e})")
                continue
            ci = len(pts) + base
            pts.append(tuple(map(float, c)))
            if r > 0:
                curves.append(f"Arc(center: {ci}, start: {s}, end: {e})")
            else:
                curves.append(f"Arc(center: {ci}, start: {e}, end: {s})")
        return pts, curves


_LOOP = None


def stock_loop():
    global _LOOP
    if _LOOP is None:
        _LOOP = ArcLoop(SL.pattern_mm(1.0, 0.0)["outline"])
    return _LOOP


if __name__ == "__main__":
    L = stock_loop()
    o = SL.pattern_mm()["outline"]
    poly = L.polygon(0.0, 0.2)

    def dist_to_poly(p, P):
        best = 1e9
        for i in range(len(P)):
            a, b = np.array(P[i]), np.array(P[(i + 1) % len(P)])
            ab = b - a
            t = max(0, min(1, (np.array(p) - a) @ ab / (ab @ ab)))
            best = min(best, np.linalg.norm(a + t * ab - p))
        return best
    dev = [dist_to_poly(p, poly) for p in o]
    print(len(L.arcs), "arcs; max deviation from the measured outline", round(max(dev), 3), "mm; mean", round(float(np.mean(dev)), 3))
    print("area stock", round(SL.ring_area(o), 1), "arc loop", round(SL.ring_area(poly), 1))
    print("min |r|", round(min(abs(r) for c, r, a, b in L.arcs if c is not None), 2))


# v2.3 (UPDATE 5): variant C loop = the stock loop moved IN by `shift` along its normal, tapering smoothly to 0
# toward the butt block (full shift for Y >= y_full, none for Y <= y_zero), so the butt keeps the proven geometry
# the 47-wide butt block (1.47B pocket, flaps, mics, DAC) was rounded/shelled with.
_CLOOPS = {}


def shifted_loop(shift, y_full, y_zero):
    key = (shift, y_full, y_zero)
    if key not in _CLOOPS:
        P = np.array(stock_loop().polygon(0.0, 0.5))
        n = len(P)
        T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
        T /= np.linalg.norm(T, axis=1)[:, None]
        N = np.c_[T[:, 1], -T[:, 0]]                       # CCW loop: right of travel = outward
        t = np.clip((P[:, 1] - y_zero) / (y_full - y_zero), 0.0, 1.0)
        s = shift * (0.5 - 0.5 * np.cos(np.pi * t))        # smooth 0 -> shift
        Q = P - N * s[:, None]
        _CLOOPS[key] = ArcLoop([tuple(q) for q in Q])
    return _CLOOPS[key]
