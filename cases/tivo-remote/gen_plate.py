# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["numpy", "mapbox-earcut"]
# ///
"""TiVo Stream 4K faceplate test-fit plate, 1.2 mm. Units below are 0.01 mm."""
import struct, os, numpy as np, mapbox_earcut as earcut
T = 1.2
C = [[810,4657,736],[-810,4657,736],[0,3664,848],[0,2288,1058],[1340,1664,763],[-1340,1664,763],[0,1,3019],[1194,-1774,764],[-1194,-1774,764],[0,-2294,1076],[1255,-2789,764],[-1255,-2789,764],[0,4857,100]]  # circles x,y,d (last = mic)
S = [[0,-3415,1692,674],[1225,-4326,979,686],[-1225,-4326,979,686],[0,-4331,979,686],[1291,-5240,979,686],[-1291,-5240,979,686],[0,-5247,979,686],[1291,-6150,979,686],[-1291,-6150,979,686],[0,-6160,979,686],[0,-7067,979,686]]  # stadium slots x,y,length,width
R = [-21.45,29.19,35.84,-4.25,14.39,7.53]  # right rocker: arc cx,cy, centreline radius, start deg, end deg, width (mm); left = mirror
O = [-2068,-1366,-2069,-1474,-2070,-1584,-2071,-1694,-2072,-1806,-2073,-1921,-2074,-2040,-2076,-2163,-2078,-2291,-2080,-2426,-2084,-2569,-2089,-2722,-2094,-2887,-2099,-3066,-2106,-3262,-2115,-3481,-2128,-3730,-2143,-4013,-2166,-4347,-2202,-4757,-2235,-5237,-2239,-5760,-2192,-6290,-2080,-6784,-1904,-7227,-1676,-7622,-1401,-7958,-1086,-8224,-741,-8415,-375,-8530,0,-8569,375,-8530,741,-8415,1086,-8224,1401,-7958,1676,-7622,1904,-7227,2080,-6784,2192,-6290,2239,-5760,2235,-5237,2202,-4757,2166,-4347,2143,-4013,2128,-3730,2115,-3481,2106,-3262,2099,-3066,2094,-2887,2089,-2722,2084,-2569,2080,-2426,2078,-2291,2076,-2163,2074,-2040,2073,-1921,2072,-1806,2071,-1694,2070,-1584,2069,-1474,2068,-1366,2068,-1258,2068,-1149,2068,-1038,2070,-926,2070,-811,2071,-693,2073,-570,2075,-442,2078,-307,2081,-164,2085,-12,2090,152,2095,331,2101,526,2110,744,2121,989,2136,1272,2159,1605,2196,2015,2233,2501,2243,3037,2200,3576,2091,4080,1914,4524,1682,4912,1404,5239,1087,5499,741,5686,376,5800,0,5838,-376,5800,-741,5686,-1087,5499,-1404,5239,-1682,4912,-1914,4524,-2091,4080,-2200,3576,-2243,3037,-2233,2501,-2196,2015,-2159,1605,-2136,1272,-2121,989,-2110,744,-2101,526,-2095,331,-2090,152,-2085,-12,-2081,-164,-2078,-307,-2075,-442,-2073,-570,-2071,-693,-2070,-811,-2070,-926,-2068,-1038,-2068,-1149,-2068,-1258]  # outline x,y pairs
def circ(x, y, d):
    t = np.linspace(0, 2 * np.pi, 160 if d > 20 else 20 if d < 2 else 72, endpoint=False)
    return np.c_[x + d / 2 * np.cos(t), y + d / 2 * np.sin(t)]
def slot(x, y, L, W, n=28):
    r = W / 2; a = L / 2 - r; t1 = np.linspace(-np.pi / 2, np.pi / 2, n); t2 = t1 + np.pi
    return np.r_[np.c_[x + a + r * np.cos(t1), y + r * np.sin(t1)], np.c_[x - a + r * np.cos(t2), y + r * np.sin(t2)]]
def rocker(sx):
    ax, ay, Rc, a0, a1, W = R; a0, a1 = np.radians(a0), np.radians(a1); ro, ri = Rc + W / 2, Rc - W / 2
    t = np.linspace(a0, a1, 24); c1 = np.linspace(a1, a1 + np.pi, 28)[1:-1]; c0 = np.linspace(a0 + np.pi, a0 + 2 * np.pi, 28)[1:-1]
    P = np.r_[np.c_[ax + ro * np.cos(t), ay + ro * np.sin(t)], np.c_[ax + Rc * np.cos(a1) + W / 2 * np.cos(c1), ay + Rc * np.sin(a1) + W / 2 * np.sin(c1)],
              np.c_[ax + ri * np.cos(t[::-1]), ay + ri * np.sin(t[::-1])], np.c_[ax + Rc * np.cos(a0) + W / 2 * np.cos(c0), ay + Rc * np.sin(a0) + W / 2 * np.sin(c0)]]
    return P * [sx, 1]
def area(P): return 0.5 * float(np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]))
def orient(P, ccw): return P if (area(P) > 0) == ccw else P[::-1]
holes = [circ(x / 100, y / 100, d / 100) for x, y, d in C] + [slot(*(v / 100 for v in s)) for s in S] + [rocker(1), rocker(-1)]
rings = [orient(np.array(O, float).reshape(-1, 2) / 100, True)] + [orient(h, False) for h in holes]
rings = [np.round(r, 3) for r in rings]
for _ in range(5):  # drop vertices the triangulator skips so caps and walls share every vertex
    V = np.vstack(rings); ends = np.cumsum([len(r) for r in rings])
    tri = earcut.triangulate_float64(V, ends.astype(np.uint32)).reshape(-1, 3)
    used = np.zeros(len(V), bool); used[tri.ravel()] = True
    if used.all(): break
    rings = [r[used[a:b]] for r, a, b in zip(rings, np.r_[0, ends[:-1]], ends)]
a = V[tri]; cr = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0])
tri[cr < 0] = tri[cr < 0][:, ::-1]
F = []
for i, j, k in tri:
    F.append(((*V[i], T), (*V[j], T), (*V[k], T))); F.append(((*V[i], 0.0), (*V[k], 0.0), (*V[j], 0.0)))
s = 0
for r in rings:
    n = len(r)
    for i in range(n):
        p, q = V[s + i], V[s + (i + 1) % n]
        F.append(((*p, 0.0), (*q, 0.0), (*q, T))); F.append(((*p, 0.0), (*q, T), (*p, T)))
    s += n
F = np.array(F, float); N = np.cross(F[:, 1] - F[:, 0], F[:, 2] - F[:, 0]); N /= np.linalg.norm(N, axis=1, keepdims=True)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tivo_faceplate_testfit.stl")
with open(out, "wb") as fh:
    fh.write(b"tivo faceplate test-fit 1.2mm".ljust(80)); fh.write(struct.pack("<I", len(F)))
    for f, n in zip(F, N): fh.write(struct.pack("<12fH", *n, *f.ravel(), 0))
vol = float(np.einsum("ij,ij->i", F[:, 0], np.cross(F[:, 1], F[:, 2])).sum() / 6)
# every edge must be shared by exactly two triangles
E = {}
for f in np.round(F, 3):
    for u, v in ((0, 1), (1, 2), (2, 0)):
        key = tuple(sorted((tuple(f[u]), tuple(f[v])))); E[key] = E.get(key, 0) + 1
print("wrote", out); print("triangles %d  volume %.1f mm3  bbox %.2f x %.2f x %.2f  watertight %s" % (len(F), vol, np.ptp(V[:, 0]), np.ptp(V[:, 1]), T, all(c == 2 for c in E.values())))
