#!/usr/bin/env python3
"""v2 exports for variant C (portrait 1.47B, USB-C dock port at the butt end, flat speaker, side flaps).
    python3 tools/export_C.py
Writes out/slab_C.fission (+ _section, _exploded), out/slab_C_{top,bottom}.stl in print orientation
(each where it sits on the plate), out/slab_C_plate.3mf (both on one X1C plate), out/slab_C_print.fission
(the plate as a Fission doc), out/slab_C_{top,bottom}.step (assembled position), and prints a JSON summary
incl. lumps, volumes, bounding boxes and the screw tower / pilot alignment measured on assembled-position STLs."""
import concurrent.futures as cf
import copy
import json
import os
import sys
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
import gen_slab as G   # noqa: E402
import parts           # noqa: E402
import measure         # noqa: E402

OUT = os.path.join(HERE, "out")
TMP = "/tmp/slabC_export"
os.makedirs(TMP, exist_ok=True)
PLATE_C = (128.0, 128.0)        # X1C plate centre (256 x 256)
PITCH_X = 56.0                  # part spacing across the plate


def stl_tris(path):
    data = open(path, "rb").read()
    nt = int.from_bytes(data[80:84], "little")
    a = np.frombuffer(data[84:84 + nt * 50], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    return a["v"].astype(float)


def hole_centre(tris, x, y, r, z0, z1, win=0.25):
    """Fit a circle to STL vertices lying on a vertical cylinder of radius ~r near (x, y), z in [z0, z1]."""
    v = tris.reshape(-1, 3)
    v = v[(v[:, 2] > z0) & (v[:, 2] < z1)]
    d = np.hypot(v[:, 0] - x, v[:, 1] - y)
    v = v[np.abs(d - r) < win]
    if len(v) < 6:
        return None
    A = np.c_[2 * v[:, 0], 2 * v[:, 1], np.ones(len(v))]
    c, *_ = np.linalg.lstsq(A, v[:, 0] ** 2 + v[:, 1] ** 2, rcond=None)
    R = float(np.sqrt(c[2] + c[0] ** 2 + c[1] ** 2))
    return float(c[0]), float(c[1]), R, len(v)


def main():
    d, b, L = G.housing("C")
    d.write(os.path.join(OUT, "slab_C.fission"))
    res = {}
    # ---- assembled position: STEP for CAD, STL only for the alignment measurement
    asm = {}
    pool = cf.ThreadPoolExecutor(5)
    hfut = pool.submit(G.export_housing, "C")        # section + exploded: the slow one, runs beside the rest

    def one(k):
        dd = copy.deepcopy(d)
        stem = os.path.join(OUT, f"slab_C_{k}")
        r = parts.export_part(dd, b[k], stem, (".step",))
        os.remove(stem + ".fission")
        s2 = os.path.join(TMP, f"asm_{k}")
        return k, r, parts.export_part(dd, b[k], s2, (".stl",)), s2
    for k, r, r2, s2 in pool.map(one, G.PRINTED_C):
        res[f"{k}.step"] = r[".step"]
        asm[k] = s2 + ".stl"
        res[f"asm_{k}"] = dict(exit=r2[".stl"][0], err=r2[".stl"][1][-300:], lumps=r2["lumps"], volume=round(r2["stl_volume"], 1))
    # ---- tower / pilot alignment (measured on the exported meshes)
    top, bot = stl_tris(asm["top"]), stl_tris(asm["bottom"])
    sd = 5.7
    align = []
    for (x, y) in L["screws_back"]:
        hb = hole_centre(bot, x, y, 1.15, -30.0, -sd + 0.01)          # clearance hole in the tower (above the well)
        ht = hole_centre(top, x, y, 0.8, -sd - 0.01, 0.01)           # blind pilot in the top boss
        align.append(dict(screw="back", at=(x, y), bottom_hole=hb, top_pilot=ht,
                          offset=None if not (hb and ht) else round(float(np.hypot(hb[0] - ht[0], hb[1] - ht[1])), 4)))
    for (x, y) in L["screws_nose"]:
        ht = hole_centre(top, x, y, 1.15, -sd - 0.01, 0.01)               # clearance through the top shell
        hb = hole_centre(bot, x, y, 0.8, -30.0, -sd + 0.01)           # pilot in the bottom nose boss
        align.append(dict(screw="nose", at=(x, y), bottom_pilot=hb, top_hole=ht,
                          offset=None if not (hb and ht) else round(float(np.hypot(hb[0] - ht[0], hb[1] - ht[1])), 4)))
    res["alignment"] = align
    # ---- print layout: top face down, bottom back down (v2.1), tray deck down; side by side on one plate
    yc = (G.Y_BUTT - L["butt_len"] + G.Y_NOSE + 8.0) / 2                  # middle of the length (nose_ext 8)
    p = copy.deepcopy(d)
    sup = p.only([b[k] for k in G.PRINTED_C])
    # v2.1: bottom shell prints BACK DOWN (flat back on the plate, open side up): no turn, lift by body_t
    poses = {"top": (180.0, 0.0), "bottom": (0.0, G.BT0)}
    xs = {"top": -PITCH_X / 2, "bottom": PITCH_X / 2}
    for k in G.PRINTED_C:
        deg, dz = poses[k]
        if deg:
            p.move(f"print layout: {k} turned over (about Y)", [b[k]], axis="Y", degrees=deg)
        p.move(f"print layout: {k} onto the plate", [b[k]], PLATE_C[0] + xs[k], PLATE_C[1] - yc, dz)
    ppath = os.path.join(OUT, "slab_C_print.fission")
    p.write(ppath, suppress=sup)
    f1 = pool.submit(parts.run, ["export", ppath, os.path.join(OUT, "slab_C_plate.3mf")])
    f2 = pool.submit(parts.run, ["export", ppath, os.path.join(TMP, "plate.stl")])
    code, so, se = f1.result()
    res["plate.3mf"] = (code, se.strip()[-300:])
    code, so, se = f2.result()
    lumps, vol, lo, hi = measure.stl_lumps(os.path.join(TMP, "plate.stl"))
    res["plate"] = dict(exit=code, lumps=lumps, bbox=(lo.round(2).tolist(), hi.round(2).tolist()))
    # part STLs in print pose = the assembled STL turned / moved in numpy (same mesh; no second kernel run)
    for k in G.PRINTED_C:
        deg, dz = poses[k]
        raw = bytearray(open(asm[k], "rb").read())
        a = np.frombuffer(raw, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), offset=84)
        sg = np.array([-1.0, 1.0, -1.0] if deg else [1.0, 1.0, 1.0])
        a["n"] = a["n"] * sg
        a["v"] = a["v"] * sg + np.array([PLATE_C[0] + xs[k], PLATE_C[1] - yc, dz])
        stl = os.path.join(OUT, f"slab_C_{k}.stl")
        open(stl, "wb").write(raw)
        lumps, vol, lo, hi = measure.stl_lumps(stl)
        res[f"{k}.stl"] = dict(lumps=lumps, volume=round(vol, 1), bbox=(lo.round(2).tolist(), hi.round(2).tolist()))
    # ---- section + exploded (same recipe as A / B)
    h = hfut.result()
    res["section_halves"] = {k: round(v, 3) for k, v in h["halves"].items()}
    res["volumes_brep"] = {k: round(v, 1) for k, v in h["volumes"].items()}
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
