#!/usr/bin/env python3
"""v2 checks for variant C: all-pairs static clash (every body, incl. the USB-C plug path and the magnetic tip),
plus test solids that must stay EMPTY: the flap side slots, the relief over each flap's free end, and the air
between each pusher nub and its button (NUB_GAP - 0.05). A positive control (NUB_GAP + 0.05) must hit.
    python3 tools/check_C.py            -> JSON on stdout"""
import json
import os
import sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
import gen_slab as G   # noqa: E402
import parts           # noqa: E402

d, b, L = G.housing("C")
G.plug_path(d, L)
yb = L["btn_y"]
xw = L["xin"] + 1.8
tests = []
# v2.2: RST (right) flap removed -> pin path test; only the left (BOOT) flap remains
xn_r, _ = G.flap_x(L, 1)
tip_r = xn_r - G.NUB_GAP
tests.append(d.cyl("TEST empty: RST pin path (wall to 0.3 off the button)", "YZ", tip_r + 0.3, yb, G.NUB_Z0 + 1.5, 0.5,
                   xw + 1.0 - tip_r - 0.3, body="TEST empty: RST pin path"))
tests.append(d.cyl("TEST hit: RST pin reaches the button", "YZ", tip_r - 0.3, yb, G.NUB_Z0 + 1.5, 0.5, 0.6,
                   body="TEST hit: RST pin reaches the button"))
for s_, nm in ((-1, "L"),):
    xn, xf = G.flap_x(L, s_)
    tip = xn - G.NUB_GAP
    for k in (1, -1):
        tests.append(d.box(f"TEST empty: flap {nm} slot {k:+d}", "XY", G.FLAP_HINGE_Z + 0.05, s_ * (xw - 0.9),
                           yb + k * (G.FLAP_W + G.FLAP_SLOT) / 2, 1.6, G.FLAP_SLOT - 0.1, -5.75 - G.FLAP_HINGE_Z - 0.05,
                           body=f"TEST empty: flap {nm} slot {k:+d}"))
    # v2.8: the shadow line is the gap over the flap and its finger (z -6.2 .. -5.7)
    tests.append(d.box(f"TEST empty: gap over flap {nm} and its finger", "XY", -6.17, s_ * (xw + xn) / 2, yb, xw - xn, G.FLAP_W,
                       0.44, body=f"TEST empty: gap over flap {nm}"))
    g = G.NUB_GAP - 0.05
    tests.append(d.box(f"TEST empty: nub {nm} to button air", "XY", -8.5, s_ * (tip + g / 2 + 0.02), yb, g - 0.04, 1.6,
                       1.4, body=f"TEST empty: nub {nm} to button air"))
    g = G.NUB_GAP + 0.05
    tests.append(d.box(f"TEST hit: nub {nm} control", "XY", -8.5, s_ * (tip + g / 2 + 0.02), yb, g - 0.04, 1.6, 1.4,
                       body=f"TEST hit: nub {nm} control"))

# v2.8 (UPDATE 13): the bolts, washers, nuts and screws are bodies of the design now; plus:
tests.append(d.box("TEST empty: 1.5 mm over the LiPo (no screw tip, nut or ledge)", "XY", -8.78, 0.0, -34.25, 33.5, 102.0, 1.48,
                   body="TEST empty: 1.5 over the LiPo"))
for s_, nm in ((1, "R"), (-1, "L")):
    tests.append(d.box(f"TEST empty: PCB ledge {nm} leaves 0.13 under the PCB", "XY", -4.33, s_ * 16.3, -21.0, 0.6, 6.0, 0.12,
                       body=f"TEST empty: ledge gap {nm}"))
    tests.append(d.box(f"TEST hit: PCB ledge {nm} is there (0.17)", "XY", -4.37, s_ * 16.3, -21.0, 0.6, 6.0, 0.16,
                       body=f"TEST hit: ledge {nm}"))

bodies = d.bodies()
os.makedirs("/tmp/slabtest", exist_ok=True)
res, err = parts.clash(d, "/tmp/slabtest/C", bodies, workers=int(os.environ.get("W", "9")))
hits, expected, controls, info = {}, {}, {}, {}
for (a, c), v in sorted(res.items()):
    if v <= 0.01:
        continue
    pair = f"{a} x {c}"
    if "TEST info" in a or "TEST info" in c:
        info[pair] = round(v, 3)
    elif "TEST hit" in a or "TEST hit" in c:
        controls[pair] = round(v, 3)
    elif ("USB-C plug path" in a or "USB-C plug path" in c) and ("magnetic" in a or "magnetic" in c):
        expected[pair] = round(v, 3)       # the tip sits inside the cable plug's path: both test the same opening
    elif a.startswith("TEST") and c.startswith("TEST"):
        expected[pair] = round(v, 3)
    else:
        hits[pair] = round(v, 3)
print(json.dumps({"bodies": len(bodies), "tests": len(tests), "hits": hits, "controls_must_hit": controls,
                  "ignored_test_vs_test": expected, "info": info, "errors": err}, indent=1))
