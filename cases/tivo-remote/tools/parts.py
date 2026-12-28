#!/usr/bin/env python3
"""Per-part export and checks for gen_slab documents.

export_part(doc, body_idx, stem, kinds): writes <stem>.fission with every other body suppressed, then
exports it to each extension in `kinds` via the Fission CLI. Returns exit code, stderr, lumps, volume.

clash(doc, path_stem, bodies, ignore): static interference of every pair, by sweeping a zero-travel
slider on each body in turn (HANDOFF 4.1). Returns {(a, b): overlap mm3}.
"""
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure  # noqa: E402

F = os.environ.get("FISSION", os.path.expanduser("~/fission/target/release/fission-app"))   # the Fission program


def run(args, timeout=600):
    r = subprocess.run(["timeout", str(timeout), F] + args, capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def export_part(doc, body, stem, kinds=(".stl",)):
    path = stem + ".fission"
    doc.write(path, only_bodies=[body])
    out = {}
    for k in kinds:
        code, so, se = run(["export", path, stem + k])
        out[k] = (code, se.strip())
    lumps = vol = None
    if ".stl" in kinds and os.path.exists(stem + ".stl"):
        lumps, vol, lo, hi = measure.stl_lumps(stem + ".stl")
        out["bbox"] = (lo.round(2).tolist(), hi.round(2).tolist())
    out["lumps"], out["stl_volume"] = lumps, vol
    return out


def _joint_doc(text, movers):
    m = re.search(r"\n    \],\n    marker: (\d+),", text)
    n = int(m.group(1))
    feats = (f'        (name: "CHK axis", suppressed: false, target: None, kind: Axis(origin: (0.0, 0.0, 0.0), dir: (1.0, 0.0, 0.0))),\n'
             f'        (name: "CHK", suppressed: false, target: None, kind: Joint(bodies: [{", ".join(map(str, movers))}], '
             f'motion: Slider, axis: Line(feature: {n}, origin: (0.0, 0.0, 0.0), dir: (1.0, 0.0, 0.0)), value: 0.0, min: 0.0, max: 0.0)),')
    return text[:m.start()] + "\n" + feats + f"\n    ],\n    marker: {n + 2}," + text[m.end():]


def clash(doc, stem, bodies, workers=4, extra_text=None):
    """bodies: list of creating-feature indices to test, each moved in turn against everything."""
    text = extra_text or doc.ron()
    res, errors = {}, []

    def one(b):
        p = f"{stem}_chk{b}.fission"
        open(p, "w").write(_joint_doc(text, [b]))
        code, so, se = run(["interfere", p, "--joint", "CHK", "--from", "0", "--to", "0", "--steps", "1",
                            "--tolerance", "0", "--json"], 900)
        os.remove(p)
        line = [l for l in so.splitlines() if l.startswith("{")]
        if not line:
            return b, None, f"exit {code}: {se.strip()[-400:]}"
        data = json.loads(line[-1])
        pairs = {}
        for s in data.get("samples", [])[:1]:
            for pr in s.get("pairs", []):
                pairs[(pr["moving"], pr["fixed"])] = pr["overlap"]
        return b, pairs, None

    with cf.ThreadPoolExecutor(workers) as ex:
        for b, pairs, err in ex.map(one, bodies):
            if err:
                errors.append((doc.feats[b]["body"], err))
                continue
            for (a, c), v in pairs.items():
                key = tuple(sorted((a, c)))
                res[key] = max(res.get(key, 0.0), v)
    return res, errors
