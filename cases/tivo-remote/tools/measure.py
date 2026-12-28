#!/usr/bin/env python3
"""Exact B-rep volume of every body in a .fission design, and lump count from its STL.

    python3 tools/measure.py design.fission [--stl]

Volume: HANDOFF 4.1 trick. A big box body "METER" on a zero-travel slider is appended and
`fission-app interfere` reports its overlap with every other body = that body's volume.
--stl also exports each body's mesh (via the CLI) and counts connected shells (lumps).
"""
import json
import os
import re
import subprocess
import sys
import tempfile

F = os.environ.get("FISSION", os.path.expanduser("~/fission/target/release/fission-app"))   # the Fission program


def with_meter(text, half=400.0):
    m = re.search(r"\n    \],\n    marker: (\d+),", text)
    n = int(m.group(1))
    feats = (
        f'        (name: "METER", suppressed: false, target: None, kind: Extrude(sketch: Rect(plane: XY, offset: {-half}, '
        f'center: (0.0, 0.0), size: ({2 * half}, {2 * half})), distance: {2 * half}, symmetric: false, operation: NewBody), '
        f'body_name: Some("METER")),\n'
        f'        (name: "METER axis", suppressed: false, target: None, kind: Axis(origin: (0.0, 0.0, 0.0), dir: (1.0, 0.0, 0.0))),\n'
        f'        (name: "METERJ", suppressed: false, target: None, kind: Joint(bodies: [{n}], motion: Slider, '
        f'axis: Line(feature: {n + 1}, origin: (0.0, 0.0, 0.0), dir: (1.0, 0.0, 0.0)), value: 0.0, min: 0.0, max: 0.0)),'
    )
    return text[:m.start()] + "\n" + feats + f"\n    ],\n    marker: {n + 3}," + text[m.end():]


def volumes(path):
    text = open(path).read()
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "m.fission")
        open(p, "w").write(with_meter(text))
        r = subprocess.run(["timeout", "600", F, "interfere", p, "--joint", "METERJ", "--from", "0", "--to", "0",
                            "--steps", "1", "--tolerance", "0", "--json"], capture_output=True, text=True)
    line = [l for l in r.stdout.splitlines() if l.startswith("{")]
    if not line:
        raise RuntimeError(f"interfere failed (exit {r.returncode}): {r.stderr[-2000:]}")
    data = json.loads(line[-1])
    out = {}
    for s in data.get("samples", [])[:1]:          # --steps 1 gives two identical samples
        for pr in s.get("pairs", []):
            other = pr["fixed"] if pr["moving"] == "METER" else pr["moving"]
            out[other] = out.get(other, 0.0) + pr["overlap"]
    return out, r.returncode, r.stderr


def stl_lumps(stl):
    """Connected components of an STL by shared vertices (binary or ascii)."""
    import numpy as np
    data = open(stl, "rb").read()
    if data[:5] == b"solid" and b"facet" in data[:400]:
        v = [tuple(map(float, l.split()[1:4])) for l in data.decode().splitlines() if l.strip().startswith("vertex")]
        tris = np.array(v).reshape(-1, 3, 3)
    else:
        nt = int.from_bytes(data[80:84], "little")
        a = np.frombuffer(data[84:84 + nt * 50], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
        tris = a["v"].astype(float)
    key = np.round(tris.reshape(-1, 3), 4)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(-1, 3)
    parent = list(range(inv.max() + 1))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b, c in inv:
        ra, rb, rc = find(a), find(b), find(c)
        parent[rb] = ra
        parent[find(rc)] = ra
    roots = {find(x) for x in inv.ravel()}
    # signed volume
    v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
    vol = float(np.einsum("ij,ij->i", v0, np.cross(v1, v2)).sum() / 6.0)
    lo, hi = tris.reshape(-1, 3).min(0), tris.reshape(-1, 3).max(0)
    return len(roots), vol, lo, hi


if __name__ == "__main__":
    vols, code, err = volumes(sys.argv[1])
    for k, v in sorted(vols.items()):
        print(f"{k:40s} {v:12.2f} mm3")
    if code not in (0, 3):
        print("interfere exit", code, err[-800:])
