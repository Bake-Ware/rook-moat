#!/usr/bin/env python3
"""Rook slab remote: one generator for the fit-test piece and housing variants A and B.

    python3 gen_slab.py [fit|A|B|all]          (default all)    ->  out/*.fission

The .fission files are the deliverable: Bake edits them in the Fission GUI. Every number he is
likely to tweak is a Fission DOCUMENT PARAMETER (Modify > Change Parameters in the GUI), and the
features use it through expressions, so changing it there regenerates the model. The defaults
below seed those parameters; they are the only place to change them if you re-run this script.

Frame (the proven button pattern's): origin = D-pad hole centre, +X right seen from the front,
+Y toward the nose (IR end), +Z out of the button face. z = 0 is the FRONT surface of the face;
the remote extends to -Z. mm and degrees throughout.

Z stack, front to back (all parameters):
    0 .. -face_t                  button face (keys pass through; 1.2 = Bake's proven plate)
    -face_t .. -(face_t+stack_t)  keymat web + stock PCB (3.0 MEASURED)
    .. -split_d                   rib_h of air behind the PCB; the tray's key ribs fill it
                                  split_d = face_t + stack_t + rib_h  (top shell / bottom shell split)
    .. -(split_d+deck_t)          PCB tray deck
    then cell bay, back wall:     body_t = split_d + deck_t + 2*cell_clr + cell_t + wall
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import slablib as SL                                            # noqa: E402  pattern reader + polygon helpers
import seam                                                     # noqa: E402  v2.8 plan-view bands and bosses (C)
import arcline                                                  # noqa: E402  the outline as a smooth arc chain
from fdoc import Doc                                            # noqa: E402  RON writer with parameters

OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)

# =====================================================================================================
# PARAMETERS. Name, default, comment. All become Fission document parameters (live in the GUI).
# =====================================================================================================
PARAMS = [
    # --- button face (pattern from gen_plate.py, proven by Bake's test fit)
    ("pattern_scale", "1", "Count", "scale of every key hole (size AND position, about the D-pad centre). 1 = Bake's proven fit"),
    ("face_t", "1.2", "Length", "button face thickness where the keys pass through (proven plate: 1.2). Keep < wall"),
    ("key_proud", "2.5", "Length", "EST, CALIPER: key height above the keymat web. Keys stand key_proud - face_t above the face"),
    # --- stock guts
    ("stack_t", "3.0", "Length", "MEASURED: stock PCB + keymat web together. Lower it to preload the keys harder"),
    ("rib_h", "1.5", "Length", "air behind the stock PCB = height of the tray's key ribs / PCB seat (EST: tallest back-side part)"),
    ("deck_t", "1.6", "Length", "PCB tray deck thickness (stiffness under the keys)"),
    # --- shells
    ("wall", "1.8", "Length", "shell wall (build rules 1.6 to 2). Also the face thickness outside the key area"),
    ("edge_r", "2.5", "Length", "outer edge round-over. Keep > wall. Tested 2 to 2.5; 3 makes the bottom hollow fail"),
    ("split_d", "face_t + stack_t + rib_h", "Length", "DERIVED: depth of the top shell (front/back split plane at z = -split_d)"),
    # --- cell
    ("cell_t", "10.3", "Length", "EST, CALIPER: LiPo 103395 thickness allowance"),
    ("cell_w", "33.5", "Length", "EST, CALIPER: LiPo width allowance"),
    ("cell_l", "102", "Length", "EST, CALIPER: LiPo length allowance incl. 5 mm of tabs / PCM (97 + 5)"),
    ("cell_clr", "0.75", "Length", "clearance around the cell (brief: 0.75 to 1). No ribs touch the pouch"),
    ("body_t", "split_d + deck_t + 2*cell_clr + cell_t + wall", "Length", "DERIVED: overall thickness of the slab (front face to back face)"),
    # --- outline extras
    ("butt_w", "47", "Length", "width of the butt (palm swell) block; stock plate 44.86. Tested 45 to 47.5 (48+ breaks the round-over)"),
    ("butt_len", "54", "Length", "how far the butt reaches past the stock outline end (Y = -85.69)"),
    ("butt_start", "-62", "Length", "Y where the butt block starts (tested: -62; a shoulder at -75 breaks the round-over)"),
    ("nose_w", "32", "Length", "width of the nose block (holds the nose screws, our IR LEDs, the stock IR window)"),
    ("nose_ext", "8", "Length", "how far the nose block reaches past the stock outline nose (Y = 58.38)"),

    ("wedge_w", "26", "Length", "width of the speaker wedge (keep < nose_w - 2*edge_r)"),
]
VARIANT_PARAMS = {
    "A": [("ws_rot", "0", "Angle", "screen orientation: 0 = A landscape. (Rotates the Waveshare parts only; ports and"
                                     " window are separate features: see RESULT.md before changing)")],
    "B": [("ws_rot", "90", "Angle", "screen orientation: 90 = B portrait. (Rotates the Waveshare parts only)")],
    "C": [("ws_rot", "90", "Angle", "screen orientation: 90 = C portrait, USB-C down the butt end. (Rotates the Waveshare "
                                     "parts and the window only; flaps, port and pocket are placed for 90)"),
          ("ws_pocket_w", "20.57", "Length", "screen pocket across the 1.47B (its short side): board 20.32 + 0.25. "
                                              "CALIPER the board: Bake saw ~1 mm of slack in the old 20.92 pocket"),
          ("win_dx", "0", "Length", "screen window shift across the board (+X). 0 = centred on the active area"),
          ("win_dy", "1", "Length", "screen window shift along the board (+Y = up, toward the nose). v2.9: Bake asked for 1 mm up"),
          ("scr_clear", "2.3", "Length", "M2 clearance through the face at A/B/C/D (heads on the button face)"),
          ("stock_hole_d", "2.8", "Length", "EST, CALIPER: stock keymat/PCB hole at A/B/C (took 2.5 pins + 0.3)"),
          ("bolt_l", "7", "Length", "M2 through-bolt length at A/B/C/D (under the head). 7 = full nut; 8 comes within 0.8 of the LiPo"),
          ("washer_t", "0.4", "Length", "insulating washer between the stock PCB back and each M2 nut (0.3 to 0.5)"),
          ("ledge_gap", "0.15", "Length", "gap between the bottom shell's PCB ledges and the PCB back edge when closed (0.1 to 0.2)"),
          ("reveal_h", "0.5", "Length", "shadow line: height of the recessed reveal under the seam"),
          ("tongue_h", "1.3", "Length", "seam tongue height above the split (bottom shell)"),
          ("tongue_top_clr", "0.15", "Length", "air above the tongue in the top shell's groove"),
          ("well_left", "5.3", "Length", "butt screws: tower left between the split and the head seat (5.3 puts an M2x10 tip 1.0 under the face)"),
          ("face_skin", "0.8", "Length", "butt screws: face left over the blind pilots"),
          ("nose_pilot", "12.5", "Length", "nose screws: pilot depth below the split (12.5 takes an M2x16)"),
          ("spk_d", "24.6", "Length", "speaker diameter (Bake, Dec 22: the size of the old ring's outside)"),
          ("spk_clr", "0.25", "Length", "speaker clearance per side in its seat ring"),
          ("spk_ring", "1.6", "Length", "speaker seat ring wall"),
          ("ir_d", "5", "Length", "IR aperture in the nose end (stock board's IR LED looks out): diameter"),
          ("ir_x", "0", "Length", "EST, CALIPER: IR aperture centre X = the stock IR LED (assumed on the centreline)"),
          ("ir_z", "-6.1", "Length", "EST, CALIPER: IR aperture centre Z = the stock IR LED (middle of the old stock IR window)")],
}
NO_WEDGE = ("C",)     # v2: speaker lies flat, no wedge (and no wedge_w parameter)
# Generator-only numbers (polygon offsets can't be live in Fission: these are baked into named sketches).
PCB_INSET = 2.5       # PCB outline = stock plate outline inset by this.  -> sketch "PCB outline (EST)"
SEAT_LIP = 1.6        # width of the PCB seat ledge under the PCB edge     -> sketch "PCB seat ring"
RIM = 1.8             # body outline = stock outline grown by this (== default wall) -> sketch "body outline"
TRAY_CLR = 0.3        # tray outline = stock outline inset by this           -> sketch "tray outline"
HOLE_CLEAR = 0.0      # added PER SIDE to every key hole (0.1: a 7.36 hole becomes 7.56). 0 = Bake's proven fit.
                      # -> sketch "button hole outlines". Not live: Offset Face can't move these tangent outlines.
KEY_CLR = 0.35        # modelled keys = holes inset by this (display / clash only)
RIB_W = 1.6           # key rib width (Y)
# Rows of keys the tray ribs sit under (Y, mm). One lateral rib per row, across the PCB.
RIB_ROWS = [46.57, 36.64, 22.88, 16.64, 10.0, 0.0, -10.0, -17.74, -22.94, -27.89, -34.15, -43.3, -52.4, -61.5, -70.67]
# ---- v2 (variant C) generator numbers
USB_RECESS = 2.0      # receptacle mouth this far inside the outer butt end face (magnetic tip head ~2 ends flush)
USB_OPEN = (12.85, 7.0)   # butt end opening: takes a spec cable overmould 12.35 x 6.5 AND a ~9.5 x 4 magnetic tip
WS_X_C = -3.5         # board centre X (left of centre so mic R fits beside it)
FLAP_W = 6.0          # side flap (BOOT / RST) width along Y
FLAP_SLOT = 0.45      # gap around each flap: two side slots + 0.45 relief in the top shell over its free end
FLAP_T = 0.8          # flap thickness (thinned from the inside; outer face flush). amoled-bar tongues: 0.8
FLAP_HINGE_Z = -18.3  # hinge line (toward the back); free end at the split. v2.2: -17.5 -> -18.3 so the wedge
                      # finger (root ~-15.9) still leaves ~2.4 of free hinge (floor top -19.1, inner fillet to -18.4)
NUB_W = 2.4           # nub (pusher) width along Y; the button is 3.5 long
NUB_GAP = 0.4         # nub face to button tip at rest (board float in its pocket is +-0.3)
NUB_Z0 = -9.3         # nub runs from the split down to here (button: z -8.55 .. -7.05); v2.2: 45 deg wedge below
WEDGE_Z0 = -8.8       # v2.2: wedge finger tip face bottom (button -8.55 .. -7.05); 45 deg underside below
RST_PIN_R = 0.8       # v2.2: RST pinhole (right wall, dia 1.6) replaces the right flap
IRW_TOP = -2.4        # v2.2: Wiimote IR window top edge z when it rests on its sill (= top of the stock IR opening)
IRW_T = 1.2           # v2.2: window frame side walls
IRW_LIP = 1.0         # v2.2: front lips overlap the window edges by this (sides and bottom)
IRW_FRONT = 1.0       # v2.2: front lip thickness
# ---- v2.8 (UPDATE 13) generator numbers: these shape sketches, so change them here and regenerate
BOSS_R = 3.5          # screw boss radius (7 dia: 2.7 of plastic round the 1.6 pilot)
BOSS_WELD = 0.5       # bosses run this far into the wall they are merged with
FLARE, FLARE_N = 1.5, 5     # 45 deg root flare, in steps of 0.3 (one layer each)
REVEAL_D = 0.5        # shadow line depth
LIP_T, SEAM_CLR, TONGUE_T = 0.8, 0.15, 0.8   # across the 1.8 wall from outside: lip, clearance, tongue (0.05 step inside)
BREAK_CLR = 0.3       # end gap between the tongue and the uncut wall at each break
LEDGE_TIP_X = 15.9    # but over the cell no ledge tip comes closer to the centreline: the LiPo (33.5 x 10.3) must roll in past them
LEDGE_OVER = 1.2      # PCB ledges reach this far under the (EST) PCB edge
LEDGE_TIP = 0.8       # ledge thickness at its tip; 45 deg below that
LEDGE_TABS = [(-69.5, 5.0), (-60.0, 8.0), (-47.0, 8.0), (-34.0, 8.0), (-21.0, 8.0), (-8.0, 8.0), (5.0, 8.0),
              (18.0, 8.0), (31.0, 8.0), (41.0, 5.0)]        # (centre Y, length), both sides; the gaps pass wires
SPK_BORE = 10.7       # speaker seat ring bore radius (21 speaker + 0.2 per side)
NOSE_AIR_X, NOSE_AIR_Y = 5.0, 42.0   # 10 mm wide window in the tray from Y=42 to the nose: stock IR LED + mic air

Y_BUTT, Y_NOSE = -85.69, 58.38       # stock outline ends
BT0 = 20.9                           # body_t at the default parameters (wedge/speaker are drawn here, then follow body_t)
# speaker wedge profile (Y, drop below the back): starts at y0 flush, toe at ytoe (lowest), front at yfront.
# It stays inside the flat part of the back (narrower than the nose block minus its round-over, ends before the
# nose-end round-over) so it joins cleanly.
WEDGE = dict(y0=26.0, ytoe=42.5, yfront=63.5)

COL = dict(shell=(0.86, 0.86, 0.84), bottom=(0.30, 0.32, 0.36), tray=(0.95, 0.62, 0.20), pcb=(0.10, 0.45, 0.20),
           key=(0.25, 0.25, 0.27), cell=(0.35, 0.55, 0.85), ws=(0.10, 0.35, 0.15), lcd=(0.05, 0.05, 0.08),
           metal=(0.75, 0.75, 0.78), dac=(0.55, 0.25, 0.65), amp=(0.15, 0.55, 0.30), nrf=(0.20, 0.20, 0.60),
           spk=(0.15, 0.15, 0.15), mic=(0.55, 0.25, 0.65), led=(0.6, 0.6, 0.9), pogo=(0.85, 0.70, 0.20),
           tool=(0.9, 0.2, 0.2))


# =====================================================================================================
# helpers
# =====================================================================================================
def new_doc(title, variant="A", overrides=None):
    d = Doc(title)
    for name, e, qty, c in PARAMS + VARIANT_PARAMS[variant]:
        if name == "wedge_w" and variant in NO_WEDGE:
            continue
        if variant == "C":      # v2.8: no PCB tray; its two thicknesses stay as free height (body_t unchanged)
            e = e.replace("deck_t", "wire_gap")
            c = {"rib_h": "air behind the stock PCB down to the split plane (EST: tallest back-side part)",
                 "deck_t": "free height for wiring, nuts and screw tips (was the PCB tray deck; the tray is gone in v2.8)"}.get(name, c)
            name = "wire_gap" if name == "deck_t" else name
        d.param(name, (overrides or {}).get(name, e), c, qty)
    return d


def pattern():
    """The proven pattern at scale 1 (mm). Scale/clearance are applied by expressions, not here."""
    return SL.pattern_mm(1.0, 0.0)


# v2.3 (UPDATE 5, Bake 12:09): variant C's stock-guts outline is 1.5 smaller all round than the measured loop (the stock
# faceplate + PCB + keymat sat in the printed v2 with 1.5 of gap per side; caliper 38.49 across at the nose). Everything
# drawn from the outline (body outline, inner wall, lips, tray, PCB EST, keymat pocket) follows. housing() sets it.
# v2.3 (UPDATE 4, Bake 11:59): hole CENTRES scaled along Y only, about the middle of the key span (Power/Input Y 46.57 ..
# 0 key Y -70.67 = 117.24 -> 116.24). Sizes, shapes and X untouched; the rocker arc slots move rigidly. A generator
# number like HOLE_CLEAR (Fission's Scale is uniform only; binding every hole point would swamp the Parameters dialog).
PATTERN_Y_SCALE_C = 0.9915
PYC = (46.57 + -70.67) / 2       # -12.05
PY_SCALE = 1.0                   # set by housing(): PATTERN_Y_SCALE_C for C, 1 otherwise


def py(y):
    """A pattern-frame Y (hole centre, rib row, Bake's marks) after the variant's lengthwise pattern scale."""
    return y if PY_SCALE == 1.0 else PYC + (y - PYC) * PY_SCALE


# v2.3 (UPDATE 6, Bake 12:15): Bake's marks, pattern frame BEFORE the Y scale (py() applied when used)
PINS_RAW = [("A", 3.9, -16.4), ("B", -6.7, -16.3), ("C", -1.35, 44.5)]     # v2.3-v2.6 photo marks (history)
# UPDATE 11 (Bake 23:36, "centered on the real parts, symmetrical"): the photo marks carried a systematic X offset of
# ~-1.4; final positions on the centreline, Y already scaled (A/B averaged). Used as-is (no py()).
PINS_C = [("A", 5.30, -16.31), ("B", -5.30, -16.31), ("C", 0.00, 44.02)]
STANDOFF_RAW = (0.0, -80.2)      # stock screw boss ring (~3.8 across) in the butt end; X was -1.3 (same photo offset)
STANDOFF_R = 1.9

OUTLINE_SHIFT = 0.0     # 0 = stock loop; else the variant C shifted loop (arcline.shifted_loop)
SHIFT_Y_FULL, SHIFT_Y_ZERO = -40.0, -66.0   # full shift from Y -40 to the nose; tapers to 0 at Y -66 (in the butt block)
SHIFT_C = -1.4   # 1.4 normal = ~2.94 across at the nose 38.49 point (1.5 would be 3.15 there: 0.12 interference)


def outline_poly(grow=0.0, step=1.0):
    """Dense polygon of the housing outline (the arc chain), grown by `grow` (negative = inset)."""
    return _loop().polygon(grow, step)


def _loop():
    if OUTLINE_SHIFT == 0.0:
        return arcline.stock_loop()
    return arcline.shifted_loop(-OUTLINE_SHIFT, SHIFT_Y_FULL, SHIFT_Y_ZERO)


def loop_sketch(d, name, off, *grows):
    """A sketch holding the outline arc chain at each offset in `grows` (one closed loop each)."""
    pts, curves = [], []
    for g in grows:
        p, c = _loop().sketch_parts(g, base=len(pts))
        pts += p
        curves += c
    return d.sketch(name, "XY", off, pts, curves)


def x_at(poly, y):
    """Half-width of a closed polygon at height y (max |x| of its crossings)."""
    xs = []
    for i in range(len(poly)):
        (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % len(poly)]
        if (y0 - y) * (y1 - y) < 0 or y0 == y:
            xs.append(abs(x0 + (x1 - x0) * (y - y0) / (y1 - y0)) if y1 != y0 else abs(x0))
    return max(xs) if xs else 0.0


def f(v):
    """Short number for expressions."""
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def custom_plane(origin, normal, xdir=(1.0, 0.0, 0.0)):
    from fdoc import num
    t = lambda v: "(" + ", ".join(num(c) for c in v) + ")"          # noqa: E731
    return f"Custom(origin: {t(origin)}, normal: {t(normal)}, x_dir: {t(xdir)})"


def strip_poly(poly_outer, poly_inner, y0, y1, side):
    """Closed polygon of the band between two nested outlines, on one side (+1 right / -1 left), y0..y1."""
    def side_pts(poly):
        pts = [p for p in poly if y0 <= p[1] <= y1 and p[0] * side > 0]
        return sorted(pts, key=lambda p: p[1])
    a = [(side * x_at(poly_outer, y0), y0)] + side_pts(poly_outer) + [(side * x_at(poly_outer, y1), y1)]
    b = [(side * x_at(poly_inner, y0), y0)] + side_pts(poly_inner) + [(side * x_at(poly_inner, y1), y1)]
    ring = a + b[::-1]
    return SL.as_ccw(SL.dedupe(ring), True)


def shapes_sketch(d, name, plane, off, circles=(), rects=()):
    """One sketch holding separate circles (x, y, r: two half arcs each) and rectangles (cx, cy, w, h), so one
    extrude makes them all and only the sketch's offset and the extrude's distance follow parameters.
    Returns (sketch index, pick points). The shapes must not overlap (checked)."""
    pts, curves, picks, boxes = [], [], [], []

    def P(x, y):
        pts.append((float(x), float(y)))
        return len(pts) - 1
    for x, y, r in circles:
        c, p0, p1 = P(x, y), P(x + r, y), P(x - r, y)
        curves += [f"Arc(center: {c}, start: {p0}, end: {p1})", f"Arc(center: {c}, start: {p1}, end: {p0})"]
        picks.append((x, y))
        boxes.append((x - r, y - r, x + r, y + r))
    for cx, cy, w, h in rects:
        a, b, c_, e = P(cx - w / 2, cy - h / 2), P(cx + w / 2, cy - h / 2), P(cx + w / 2, cy + h / 2), P(cx - w / 2, cy + h / 2)
        curves += [f"Line(a: {a}, b: {b})", f"Line(a: {b}, b: {c_})", f"Line(a: {c_}, b: {e})", f"Line(a: {e}, b: {a})"]
        picks.append((cx, cy))
        boxes.append((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))
    for i in range(len(boxes)):
        for j in range(i):
            A, B = boxes[i], boxes[j]
            assert A[2] < B[0] or B[2] < A[0] or A[3] < B[1] or B[3] < A[1], f"{name}: shapes {j} and {i} overlap"
    return d.sketch(name, plane, off, pts, curves), picks


# =====================================================================================================
# the key-hole pattern as live features
# =====================================================================================================
HOLE_NAMES = {  # by position, the way the HANDOFF table lists them
    0: "power R", 1: "power L", 2: "top round", 3: "upper round", 4: "rocker-side R", 5: "rocker-side L",
    6: "D-pad", 7: "under D-pad R", 8: "under D-pad L", 9: "lower round", 10: "lower R", 11: "lower L",
    12: "stock mic",
}
SLOT_NAMES = {0: "wide slot", 1: "1/2/3 row R", 2: "1/2/3 row L", 3: "1/2/3 row C", 4: "4/5/6 row R",
              5: "4/5/6 row L", 6: "4/5/6 row C", 7: "7/8/9 row R", 8: "7/8/9 row L", 9: "7/8/9 row C",
              10: "0 key"}


HOLE_Z0, HOLE_H = -3.0, 4.0   # the hole cutter runs z -3 .. +1: through any face_t up to ~3 (air behind it)


def hole_outlines(inset=0.0, keys=False):
    """The proven pattern as sketch geometry: points, curves, region picks and the cutter's side faces.

    Circles = two half arcs, slots = 2 lines + 2 arcs, rockers = 4 arcs (HANDOFF recipe; no Circle curves,
    which cap holes in the STL). `inset` shrinks every outline (the modelled keys). keys=True skips the
    stock mic hole. Faces: (centre, normal) of each side face at z = 0 (add the cutter's mid z)."""
    T, C, S, R, O = SL.load_pattern()
    pts, curves, picks, faces = [], [], [], []

    def P(x, y):
        pts.append((x, y))
        return len(pts) - 1

    k2 = 2.0 / math.pi
    for k, (x, y, dd) in enumerate(C):
        x, y, r = x / 100.0, py(y / 100.0), dd / 200.0 - inset
        if keys and k == 12:
            continue
        c, p0, p1 = P(x, y), P(x + r, y), P(x - r, y)
        curves += [f"Arc(center: {c}, start: {p0}, end: {p1})", f"Arc(center: {c}, start: {p1}, end: {p0})"]
        picks.append((x, y))
        faces += [((x, y + k2 * r), (0.0, 1.0)), ((x, y - k2 * r), (0.0, -1.0))]
    for k, (x, y, L, W) in enumerate(S):
        x, y, L, W = x / 100.0, py(y / 100.0), L / 100.0, W / 100.0
        a, r = (L - W) / 2.0, W / 2.0 - inset
        cr, cl = P(x + a, y), P(x - a, y)
        br, tr, tl, bl = P(x + a, y - r), P(x + a, y + r), P(x - a, y + r), P(x - a, y - r)
        curves += [f"Line(a: {bl}, b: {br})", f"Arc(center: {cr}, start: {br}, end: {tr})",
                   f"Line(a: {tr}, b: {tl})", f"Arc(center: {cl}, start: {tl}, end: {bl})"]
        picks.append((x, y))
        faces += [((x, y + r), (0.0, 1.0)), ((x, y - r), (0.0, -1.0)),
                  ((x + a + k2 * r, y), (1.0, 0.0)), ((x - a - k2 * r, y), (-1.0, 0.0))]
    ax, ay, rc, a0, a1, W = R
    w = W / 2.0 - inset
    for side in (1, -1):
        cx, cy = ax * side, py(ay)
        t0, t1 = (a0, a1) if side == 1 else (180.0 - a1, 180.0 - a0)
        u = lambda t: (math.cos(math.radians(t)), math.sin(math.radians(t)))          # noqa: E731
        at = lambda rr, t: (cx + rr * u(t)[0], cy + rr * u(t)[1])                     # noqa: E731
        c = P(cx, cy)
        o0, o1, i0, i1 = P(*at(rc + w, t0)), P(*at(rc + w, t1)), P(*at(rc - w, t0)), P(*at(rc - w, t1))
        e0, e1 = P(*at(rc, t0)), P(*at(rc, t1))
        curves += [f"Arc(center: {c}, start: {o0}, end: {o1})", f"Arc(center: {e1}, start: {o1}, end: {i1})",
                   f"Arc(center: {c}, start: {i0}, end: {i1})", f"Arc(center: {e0}, start: {i0}, end: {o0})"]
        tm = (t0 + t1) / 2.0
        half = math.radians(t1 - t0) / 2.0
        sinc = math.sin(half) / half
        picks.append(at(rc, tm))
        um = u(tm)
        tan = lambda t: (-math.sin(math.radians(t)), math.cos(math.radians(t)))        # noqa: E731
        p1, p0 = at(rc, t1), at(rc, t0)
        faces += [(at((rc + w) * sinc, tm), um), (at((rc - w) * sinc, tm), (-um[0], -um[1])),
                  ((p1[0] + k2 * w * tan(t1)[0], p1[1] + k2 * w * tan(t1)[1]), tan(t1)),
                  ((p0[0] - k2 * w * tan(t0)[0], p0[1] - k2 * w * tan(t0)[1]), (-tan(t0)[0], -tan(t0)[1]))]
    return pts, curves, picks, faces


def button_holes(d, target):
    """Cut the proven key-hole pattern through the face of `target`:
    sketch -> cutter body -> Scale (pattern_scale) -> Combine Cut. Clearance: HOLE_CLEAR (generator)."""
    pts, curves, picks, _ = hole_outlines(inset=-HOLE_CLEAR)
    clr = f" + {f(HOLE_CLEAR)} clearance" if HOLE_CLEAR else ""
    sk = d.sketch(f"button hole outlines (Bake's proven pattern{clr})", "XY", HOLE_Z0, pts, curves)
    cut = d.extrude_regions("button hole cutter", sk, picks, HOLE_H, color=COL["tool"], body="button hole cutter")
    zm = HOLE_Z0 + HOLE_H / 2.0
    d.scale("button hole cutter: x pattern_scale (about the D-pad centre)", [cut], (0.0, 0.0, zm), "pattern_scale")
    d.combine("button face: key holes cut through", target, [cut], "Cut")
    return cut


def keys(d, target):
    """The stock keys (EST, display/clash only): the hole outlines inset by KEY_CLR, key_proud tall from the
    back of the face, joined into the stock PCB + keymat body."""
    pts, curves, picks, _ = hole_outlines(inset=KEY_CLR, keys=True)
    sk = d.sketch("key outlines (holes - 0.35, EST)", "XY", "-face_t", pts, curves)
    return d.extrude_regions("keys (key_proud above the keymat web)", sk, picks, "key_proud", op="Join",
                             target=target)


# =====================================================================================================
# shared pieces
# =====================================================================================================
PICK = (19.0, -13.0)      # a point inside the plate and in no hole (HANDOFF 5)


def sketch_at(d, name, off, *rings):
    """A sketch of closed polygons on the XY plane at z = off (a number or a parameter expression)."""
    return d.poly_sketch(name, "XY", off, list(rings))


def pick_band(outer, inner):
    return SL.pick_between(inner, outer)


def build_tray(d, name, fit=False):
    """PCB tray: deck + PCB seat ring + key ribs + spine + nose air window. Fit test: deck = body outline."""
    sk = loop_sketch(d, f"{name} outline ({'body outline' if fit else 'stock - 0.3'})", "-split_d - deck_t",
                     RIM if fit else -TRAY_CLR)
    tray = d.extrude_regions(f"{name}: deck (deck_t)", sk, [PICK], "deck_t", color=COL["tray"], body=name)
    sk = loop_sketch(d, "PCB seat ring (EST PCB edge = stock - 2.5, 1.6 wide)", "-split_d", -PCB_INSET,
                     -PCB_INSET - SEAT_LIP)
    seat_pick = pick_band(outline_poly(-PCB_INSET), outline_poly(-PCB_INSET - SEAT_LIP))
    d.extrude_regions(f"{name}: PCB seat (rib_h tall)", sk, [seat_pick], "rib_h", op="Join", target=tray)
    pcb = outline_poly(-PCB_INSET - SEAT_LIP + 0.6)                   # ribs end inside the seat ring
    ribs = [(0.0, py(y), 2 * x_at(pcb, py(y)), RIB_W) for y in RIB_ROWS if x_at(pcb, py(y)) >= 3]
    sk, picks = shapes_sketch(d, "key ribs (one per key row, under the PCB)", "XY", "-split_d", rects=ribs)
    d.extrude_regions(f"{name}: key ribs (rib_h tall)", sk, picks, "rib_h", op="Join", target=tray)
    # stiffening spine along the middle (under the D-pad and number keys)
    d.box(f"{name}: centre spine", "XY", "-split_d", 0.0, -30.0, RIB_W, 80.0, "rib_h", op="Join", target=tray)
    d.box(f"{name}: nose air window (stock IR LED + mic)", "XY", -30.0, 0.0, (NOSE_AIR_Y + Y_NOSE + 4) / 2.0,
          2 * NOSE_AIR_X, (Y_NOSE + 4) - NOSE_AIR_Y, 40.0, op="Cut", target=tray)
    return tray


# =====================================================================================================
# FIT TEST: face piece + tray, screwed with 6 x M2 through side lugs. Thin and fast.
# =====================================================================================================
FIT_LUGS = [30.0, -20.0, -65.0]


def fit_test():
    global OUTLINE_SHIFT, PY_SCALE
    OUTLINE_SHIFT, PY_SCALE = 0.0, 1.0
    d = new_doc("rook slab fit test (button face + PCB tray)")
    # ---- face piece
    sk = loop_sketch(d, "body outline (stock + 1.8) at the split", "-split_d", RIM)
    face = d.extrude_regions("fit face: outer (split_d deep)", sk, [PICK], "split_d", color=COL["shell"],
                             body="fit face")
    d.shell("fit face: hollow (wall)", "wall", [(face, (0.0, -13.0, -5.7), (0.0, 0.0, -1.0))])
    keymat_pocket(d, face, "fit face")
    button_holes(d, face)
    bo = outline_poly(RIM)
    lugs = [(s_, y, s_ * (x_at(bo, y) + 2.5)) for y in FIT_LUGS for s_ in (1, -1)]
    sk, picks = shapes_sketch(d, "fit lugs (6, beside the outline)", "XY", "-split_d",
                              rects=[(s_ * (x_at(bo, y) + 1.75), y, 6.5, 7.0) for s_, y, _ in lugs])
    d.extrude_regions("fit face: lugs", sk, picks, "split_d", op="Join", target=face)
    for s_, y, cx in lugs:
        d.cyl(f"fit face: lug {'R' if s_ > 0 else 'L'} Y{f(y)} pilot (M2 self-tap)", "XY", -9.0, cx, y, 0.8, 7.3,
              op="Cut", target=face)
    # ---- tray
    tray = build_tray(d, "fit tray", fit=True)
    sk, picks = shapes_sketch(d, "fit tray lugs", "XY", "-split_d - deck_t",
                              rects=[(s_ * (x_at(bo, y) + 1.75), y, 6.5, 7.0) for s_, y, _ in lugs])
    d.extrude_regions("fit tray: lugs (deck_t)", sk, picks, "deck_t", op="Join", target=tray)
    for s_, y, cx in lugs:
        d.cyl(f"fit tray: lug {'R' if s_ > 0 else 'L'} Y{f(y)} hole (M2 clearance)", "XY", -30.0, cx, y, 1.15, 40.0,
              op="Cut", target=tray)
    # ---- the stock guts, for looking at (not printed)
    pcb, keys_ = stock_parts(d)
    return d, dict(face=face, tray=tray, pcb=pcb, keys=keys_)


def keymat_pocket(d, body, name):
    """Thin the face from wall to face_t over the keymat: a pocket from the inside, stock outline - 0.3."""
    sk = loop_sketch(d, "keymat pocket outline (stock - 0.3)", "-wall", -TRAY_CLR)
    d.extrude_regions(f"{name}: button face (keymat pocket thins the face to face_t)", sk, [PICK], "wall - face_t", op="Cut",
                      target=body)


# =====================================================================================================
# stock guts (EST) -- modelled so placement and key protrusion can be seen and clash-checked
# =====================================================================================================
def stock_parts(d):
    sk = loop_sketch(d, "PCB outline (EST: stock - 2.5)", "-face_t - stack_t", -PCB_INSET)
    pcb = d.extrude_regions("stock PCB + keymat web (EST outline)", sk, [PICK], "stack_t",
                            color=COL["pcb"], body="stock PCB + keymat + keys (EST)")
    keys(d, pcb)
    return pcb, pcb


# =====================================================================================================
# HOUSING (variants A and B)
# =====================================================================================================
def layout(variant):
    """Where everything goes, in mm, at the default parameters. Z-levels that follow the stack are
    re-expressed with parameters where the feature is built."""
    L = {}
    bw, wall = 47.0, 1.8
    xin = bw / 2 - wall                                   # butt inner half width (21.7)
    L["xin"] = xin
    # Waveshare: LCD top just behind the (wall-thick) face in the butt
    ws = dict(L=36.37, W=20.32, lcd=(36.28, 19.39), aa=(32.35, 17.39), stack=5.05, T=7.55, usb_over=1.4,
              usb_w=8.94, usb_d=7.3, btn_t=7.04, btn_out=1.0, btn_len=3.5)
    L["ws"] = ws
    if variant == "A":
        # landscape: long side across X, USB-C at +X (right, seen from the front); jack exits -X (left)
        x_end = xin - ws["usb_over"] - 0.3                # PCB edge at the USB end
        L["ws_c"] = (x_end - ws["L"] / 2, -111.66)
        L["ws_size"] = (ws["L"], ws["W"])
        L["usb_dir"] = "+X"
        L["mic_L"] = (-14.0, -92.0)                       # upper corner, thumb side (left seen from the front)
        L["mic_R"] = (14.0, -131.0)                       # lower corner, far side
        L["butt_len"] = 54.0
        L["dac"] = dict(x=(-xin + 0.7, -xin + 0.7 + 17.5), y=(-125.0, -93.6))
        L["jack_y"] = -98.6
        L["amp"] = dict(x=(3.0, 21.0), y=(-121.0, -100.0))
        L["nrf"] = dict(x=(3.0, 20.8), y=(-121.0, -100.0))
        L["screws_back"] = [(15.0, -93.0), (-15.0, -130.0)]
        L["dock"] = (0.0, -131.0)
        L["pads"] = [(15.0, -120.0), (-15.0, -120.0)]
    elif variant == "C":
        # v2 (Dec 18): portrait, USB-C out of the butt end = the dock port (magnetic USB-C tip).
        # Butt as long as A (54). The receptacle mouth sits USB_RECESS inside the outer end face, so a magnetic
        # tip's head (about 2 long) ends flush. Board 3.5 left of centre: mic R then fits beside it in the
        # lower right corner (mics 48 apart, as A), and both side walls stay within reach of BOOT / RST.
        L["butt_len"] = 54.0
        y_eo = Y_BUTT - L["butt_len"]                     # outer end face
        y_m = y_eo + USB_RECESS                           # receptacle mouth
        y_e = y_m + ws["usb_over"]                        # PCB edge at the USB end
        L["ws_c"] = (WS_X_C, y_e + ws["L"] / 2)
        L["ws_size"] = (ws["W"], ws["L"])
        L["usb_dir"] = "-Y"
        L["usb_mouth"] = y_m
        L["btn_y"] = y_e + ws["btn_t"]                    # BOOT / RST: side-push, both 7.04 from the USB end
        L["mic_L"] = (-15.0, -87.5)                       # upper left (thumb side), as high as the stock PCB allows
        L["mic_R"] = (15.0, -124.1)                       # lower right, beside the board: 47.3 apart (v2.8: 0.9 up, corner boss)
        L["mic_seat_r"] = 7.9                             # seat ring 0.7 wide (8.6 would poke through the side wall)
        L["dac"] = dict(x=(-xin + 0.7, -xin + 0.7 + 17.5), y=(-117.8, -86.4))     # v2.8: 1.2 up (boss L1)
        L["jack_y"] = -91.4                               # jack still out of the LEFT side
        L["amp"] = dict(x=(3.0, 21.0), y=(-128.0, -107.0))      # v2.8: 3 up (corner boss R2)
        L["nrf"] = dict(x=(3.0, 20.8), y=(-128.0, -107.0))
        L["plug"] = (8.0, -86.0 + 0.75 - 3.5)
        # v2.8: bosses touch the side walls and are filled into them; R2 is new. A 4th (bottom left) has no room:
        # the BOOT flap's slot ends at Y -132.7 and the end wall starts at -137.9
        L["screws_back"] = [(18.2, -100.0), (18.2, -134.39), (-18.2, -121.6)]
        L["pads"] = [(12.0, -130.0), (-12.0, -130.0)]     # unused since v2.1 (flat back; feet removed)
        L["spk"] = (0.0, 34.5)                            # speaker flat on the back wall in the nose, grille behind
    else:
        # portrait: long side along Y, USB-C out of the butt end (-Y); WS hugs the left wall so the
        # lower mic fits beside it on the right
        L["butt_len"] = 57.0
        y_end_in = Y_BUTT - L["butt_len"] + wall          # butt inner end wall
        y_usb = y_end_in + ws["usb_over"] + 0.3           # PCB edge at the USB end
        L["ws_c"] = (-xin + 0.5 + ws["W"] / 2, y_usb + ws["L"] / 2)
        L["ws_size"] = (ws["W"], ws["L"])
        L["usb_dir"] = "-Y"
        L["mic_L"] = (-14.0, -92.0)
        L["mic_R"] = (13.5, -127.0)
        L["dac"] = dict(x=(-xin + 0.7, -xin + 0.7 + 17.5), y=(-131.0, -99.6))
        L["jack_y"] = -104.6
        L["amp"] = dict(x=(2.0, 20.0), y=(-121.0, -100.0))
        L["nrf"] = dict(x=(2.0, 19.8), y=(-121.0, -100.0))
        L["screws_back"] = [(15.0, -93.0), (17.0, -137.0)]
        L["dock"] = (6.0, -134.0)
        L["pads"] = [(15.0, -110.0), (-15.0, -110.0)]
    L["screws_nose"] = [(12.0, Y_NOSE + 8.0 - wall - 2.2), (-12.0, Y_NOSE + 8.0 - wall - 2.2)]
    if variant == "C":      # v2.8: 0.8 in from both walls, so the head recess stays on the flat of the face
        L["screws_nose"] = [(11.2, 61.6), (-11.2, 61.6)]
    L["ir"] = [(-6.0, -12.0), (6.0, -12.0)]                 # our IR LEDs: (x, z) on the nose end
    return L


def outer_shape(d, sk, wedge=True):
    """The outer shape of the remote, full depth, built ONCE: outline + butt block + nose block, rounded (edge_r)
    as one solid, then split at the split plane into the top and bottom shells. The speaker wedge is joined to
    the bottom afterwards (sharp). Rounding the pieces separately makes Shell fail; rounding across the joint
    fails if the butt block's front corners nearly meet the outline (keep butt_w <= 47.5 with butt_start -62)."""
    o = d.extrude_regions("outer shape: outline (body_t deep)", sk, [PICK], "body_t", color=COL["bottom"],
                          body="bottom shell")
    d.box("outer shape: butt stack block (palm swell, butt_w x butt_len)", "XY", "-body_t", 0.0,
          f"(butt_start + {f(Y_BUTT)} - butt_len)/2", "butt_w", f"butt_start - {f(Y_BUTT)} + butt_len", "body_t",
          op="Join", target=o)
    yn0 = 45.0
    d.box("outer shape: nose block (nose_w x nose_ext)", "XY", "-body_t", 0.0, f"({f(yn0)} + {f(Y_NOSE)} + nose_ext)/2",
          "nose_w", f"{f(Y_NOSE)} + nose_ext - {f(yn0)}", "body_t", op="Join", target=o)
    d.fillet("outer shape: round all outer edges (edge_r)", "edge_r", owner=o)
    top = d.split("split into top shell / bottom shell (at z = -split_d)", o, "XY", "-split_d", color=COL["shell"],
                  body_name="top shell")
    if not wedge:
        return o, top
    # speaker wedge: profile in the YZ plane (sketch x = Y, sketch y = Z), drawn at the default body_t and moved
    # with body_t. The front face (grille) faces forward-down.
    bt = BT0
    W = WEDGE
    pts = [(W["y0"], -bt + 1.0), (W["ytoe"], -bt - 12.0), (W["yfront"], -bt + 1.0)]
    wsk = d.sketch("speaker wedge profile (YZ; drawn for wedge_h 12)", "YZ", 0.0, pts,
                   ["Line(a: 0, b: 1)", "Line(a: 1, b: 2)", "Line(a: 2, b: 0)"])
    w = d.extrude_regions("speaker wedge (wedge_w wide)", wsk, [(W["ytoe"], -bt - 4.0)], "wedge_w/2", symmetric=True,
                          color=COL["bottom"], body="speaker wedge")
    d.move("speaker wedge: follows body_t", [w], 0.0, 0.0, f"{f(BT0)} - body_t")
    d.combine("bottom shell: speaker wedge -> join", o, [w], "Join")
    return o, top


def housing(variant):
    global OUTLINE_SHIFT, PY_SCALE
    OUTLINE_SHIFT = SHIFT_C if variant in NO_WEDGE else 0.0
    PY_SCALE = PATTERN_Y_SCALE_C if variant in NO_WEDGE else 1.0
    L = layout(variant)
    d = new_doc(f"rook slab housing {variant}", variant, {"butt_len": f(L["butt_len"])})
    if variant in NO_WEDGE:
        d.drop_early = True      # part exports: see fdoc.ron
    ws = L["ws"]
    wsx, wsy = L["ws_c"]
    sx, sy = L["ws_size"]
    uz = -(1.8 + 0.2 + ws["stack"] + 2.5 / 2)            # USB receptacle centre z (between PCB underside and WS bottom)
    nose_off = f"-({f(Y_NOSE)} + nose_ext) - 1"          # XZ plane 1 mm in front of the nose end

    sk = loop_sketch(d, "body outline (stock + 1.8), at the back", "-body_t", RIM)
    bot, top = outer_shape(d, sk, wedge=variant not in NO_WEDGE)
    # ------------------------------------------------------------------ TOP SHELL
    d.shell("top shell: hollow (wall)", "wall", [(top, (0.0, -30.0, -5.7), (0.0, 0.0, -1.0))])
    keymat_pocket(d, top, "top shell")
    button_holes(d, top)
    if variant in NO_WEDGE:
        locators(d, top)
    # screen: frame + pocket the Waveshare drops into, window through the face (size follows ws_rot)
    fw = (sx + 0.6 + 2.4, sy + 0.6 + 2.4)
    C = variant in NO_WEDGE
    S = seam_plan(L) if C else None
    if C:
        wall_bosses(d, S, "top", top)
    bosses = [] if C else [(bx, by, 2.6) for bx, by in L["screws_back"] + L["screws_nose"]]
    bsk, picks = shapes_sketch(d, "screen pocket frame" if C else "top bosses (back + nose screws) + screen pocket frame", "XY", "-split_d",
                               circles=bosses, rects=[(wsx, wsy, fw[0], fw[1])])
    d.extrude_regions("top shell: screen pocket frame (up to the face)" if C else "top shell: bosses + screen pocket frame (up to the face)", bsk, picks, "split_d - wall + 0.2",
                      op="Join", target=top)
    pw = "ws_pocket_w" if variant in NO_WEDGE else sx + 0.6     # v2.3: across the board = board + 0.25 (C, ws_rot 90)
    d.box("screen pocket (Waveshare drops in, up to the face)", "XY", -12.0, wsx, wsy, pw, sy + 0.6,
          "12 - wall", op="Cut", target=top)
    # (the window is cut after the frame, or the frame would close it again)
    d.box("screen window", "XY", -4.0, f"{f(wsx)} + win_dx" if variant in NO_WEDGE else wsx,
          f"{f(wsy)} + win_dy" if variant in NO_WEDGE else wsy,
          f"{f(ws['aa'][0] + 0.6)}*abs(cos(ws_rot)) + {f(ws['aa'][1] + 0.6)}*abs(sin(ws_rot))",
          f"{f(ws['aa'][1] + 0.6)}*abs(cos(ws_rot)) + {f(ws['aa'][0] + 0.6)}*abs(sin(ws_rot))", 6.0, op="Cut",
          target=top)
    psk, picks = shapes_sketch(d, "top boss M2 pilots (back screws)", "XY", "-split_d - 0.5",
                               circles=[(bx, by, 0.8) for bx, by in L["screws_back"]])
    d.extrude_regions("top shell: M2 pilots (blind, stop under the face)", psk, picks,
                      "split_d + 0.5 - face_skin" if C else "split_d - wall + 0.3", op="Cut", target=top)
    for bx, by in L["screws_nose"]:
        nm = "R" if bx > 0 else "L"
        d.cyl(f"nose screw {nm}: M2 clearance (through)", "XY", -12.0, bx, by, 1.15, 14.0, op="Cut", target=top)
        d.cyl(f"nose screw {nm}: head recess", "XY", -1.5, bx, by, 2.05, 2.0, op="Cut", target=top)
    # mics: board seats + ports
    mics = [L["mic_L"], L["mic_R"]]
    msk, picks = shapes_sketch(d, "mic seats (INMP441, L + R)", "XY", "-wall - 3.2", circles=[(x, y, L.get("mic_seat_r", 8.6)) for x, y in mics])
    d.extrude_regions("top shell: mic seats", msk, picks, 3.4, op="Join", target=top)
    msk, picks = shapes_sketch(d, "mic board pockets (14 dia)", "XY", "-wall - 3.5", circles=[(x, y, 7.2) for x, y in mics])
    d.extrude_regions("top shell: mic board pockets", msk, picks, 3.5, op="Cut", target=top)
    for nm, (mx, my) in (("L", L["mic_L"]), ("R", L["mic_R"])):
        d.cyl(f"mic port {nm}", "XY", -6.0, mx, my, 0.6, 8.0, op="Cut", target=top)
    # stock IR LED window through the nose end (top shell part)
    if variant in NO_WEDGE:     # v2.4: round IR aperture (ir_d) in front of the stock LED, split between the shells
        d.cyl("IR aperture (top part; stock IR LED)", "XZ", nose_off, "ir_x", "ir_z", "ir_d/2", 5.0, op="Cut", target=top)
    else:
        d.box("stock IR window (top)", "XZ", nose_off, 0.0, -4.05, 18.0, 3.3, 5.0, op="Cut", target=top)
    if L["usb_dir"] == "+X":
        d.box("USB-C port (top part)", "YZ", "butt_w/2 - wall - 1", wsy, uz, 12.85, 7.0, 6.0, op="Cut", target=top)
    if "btn_y" in L:
        for s_, nm in (() if C else ((-1, "L"),)):      # v2.8: the flap's free end stops reveal_h below the split instead
            x0, x1 = flap_x(L, s_)
            xa, xb = sorted((s_ * (x0 - 0.5), s_ * (L["xin"] + 1.8 + 0.6)))
            d.box(f"side flap {nm}: relief over its free end and pusher ({f(FLAP_SLOT)}, top shell)", "XY",
                  "-split_d - 0.5", (xa + xb) / 2, L["btn_y"], xb - xa, FLAP_W + 2 * FLAP_SLOT + 0.4,
                  0.5 + FLAP_SLOT, op="Cut", target=top)

    if C:       # v2.8 seam: groove for the tongue (cut from the inside; leaves the outer lip)
        rsk = d.poly_sketch("seam groove (inner side of the wall, broken at bosses / mics / openings)", "XY",
                            "-split_d - 0.5", [q["ring"] for q in S["rebate"]])
        d.extrude_regions("top shell: seam groove (tongue_h + tongue_top_clr deep)", rsk, [q["pick"] for q in S["rebate"]],
                          "0.5 + tongue_h + tongue_top_clr", op="Cut", target=top)

    # ------------------------------------------------------------------ BOTTOM SHELL
    d.shell("bottom shell: hollow (wall)", "wall", [(bot, (0.0, -30.0, -5.7), (0.0, 0.0, 1.0))])
    # tray ledges along both sides of the cell bay
    if variant in NO_WEDGE:
        pcb_ledges(d, S, bot)
    else:
        so, si = outline_poly(0.5, 2.0), outline_poly(-1.5, 2.0)
        rings = [strip_poly(so, si, -76.0, 40.0, s_) for s_ in (1, -1)]
        lsk = sketch_at(d, "tray ledges L + R (profile)", "-split_d - deck_t - 1.5", *rings)
        d.extrude_regions("bottom shell: tray ledges (tray rests here)", lsk, [SL.pick_clear(r, []) for r in rings], 1.5,
                          op="Join", target=bot)
    # cell bay: low fences, no ribs on the pouch. Drawn on the back wall at the default body_t, then moved.
    cy0 = -86.0
    z_in = -BT0 + 1.8 - 0.3
    fen = d.box("cell bay fence R", "XY", z_in, "cell_w/2 + cell_clr + 0.6", f"{f(cy0)} + (cell_l + 2*cell_clr)/2",
                1.2, "cell_l + 2*cell_clr", 5.3, color=COL["bottom"], body="cell bay fences")
    d.add("cell bay fence L (mirror of R)", f"Mirror(bodies: [{fen}], plane: YZ, offset: 0.0, join: true)", owner=fen)
    d.box("cell bay fence (nose end)", "XY", z_in, 0.0, f"{f(cy0)} + cell_l + 2*cell_clr + 0.6",
          "cell_w + 2*cell_clr + 2.4", 1.2, 5.3, op="Join", target=fen)
    d.move("cell bay fences: follow the back wall", [fen], 0.0, 0.0, f"{f(BT0)} - body_t + wall - 1.8")
    d.combine("bottom shell: cell bay fences -> join", bot, [fen], "Join")
    # butt screw towers (screws from the back into the top bosses) and nose bosses (pilots for the front screws)
    if C:
        wall_bosses(d, S, "bottom", bot)
    else:
        tsk, picks = shapes_sketch(d, "screw towers (back screws)", "XY", "-body_t + wall - 0.3",
                                   circles=[(bx, by, 2.6) for bx, by in L["screws_back"]])
        d.extrude_regions("bottom shell: screw towers (up to the split)", tsk, picks, "body_t - wall + 0.3 - split_d",
                          op="Join", target=bot)
    for k, (bx, by) in enumerate(L["screws_back"]):
        d.cyl(f"screw tower {k + 1}: M2 clearance (through)", "XY", -40.0, bx, by, 1.15, 40.0, op="Cut",
              target=bot)
    hsk, picks = shapes_sketch(d, "screw head wells", "XY", -40.0, circles=[(bx, by, 2.1) for bx, by in L["screws_back"]])
    d.extrude_regions("bottom shell: screw head wells (well_left of tower left)" if C else "bottom shell: screw head wells (6 mm of tower left)",
                      hsk, picks, "40 - split_d - well_left" if C else "40 - split_d - 6", op="Cut",
                      target=bot)
    if C:
        pass            # v2.8: in wall_bosses()
    else:
        nsk, picks = shapes_sketch(d, "nose bosses (bottom)", "XY", "-split_d - 8",
                                   circles=[(bx, by, 2.6) for bx, by in L["screws_nose"]])
        d.extrude_regions("bottom shell: nose bosses", nsk, picks, 8.0, op="Join", target=bot)
    nsk, picks = shapes_sketch(d, "nose boss M2 pilots", "XY", "-split_d - nose_pilot" if C else "-split_d - 7",
                               circles=[(bx, by, 0.8) for bx, by in L["screws_nose"]])
    d.extrude_regions("bottom shell: nose boss M2 pilots", nsk, picks, "nose_pilot + 0.5" if C else 7.5, op="Cut", target=bot)
    # ports through the side walls / end
    if L["usb_dir"] == "+X":
        d.box("USB-C port", "YZ", "butt_w/2 - wall - 1", wsy, uz, 12.85, 7.0, 6.0, op="Cut", target=bot)
    else:
        boff = f"-({f(Y_BUTT)} - butt_len) - wall - 1"
        uw, uh = USB_OPEN if "usb_mouth" in L else (12.85, 7.0)
        nm = " = dock port (magnetic tip or cable)" if "usb_mouth" in L else ""
        d.box(f"USB-C port (butt end{nm})", "XZ", boff, wsx, uz, uw, uh, 6.0, op="Cut", target=bot)
        # v2.8 (C): 0.5 further in, else a 0.3 sliver of the screen frame stays across the opening
        d.box(f"USB-C port (butt end, top part)", "XZ", boff + " - 0.5" if C else boff, wsx, uz, uw, uh, 6.5 if C else 6.0, op="Cut", target=top)
    d.cyl("jack port (3.5 mm)", "YZ", "-butt_w/2 - 1", L["jack_y"], "-body_t + wall + 1.6 + 2.35", 3.3, 6.0,
          op="Cut", target=bot)
    # IR LEDs (ours) out of the nose end, and the bottom part of the stock IR window
    if variant not in NO_WEDGE:     # v2.2: C uses the stock board's IR LED (no LEDs of ours)
        isk, picks = shapes_sketch(d, "IR LED holes (nose end)", "XZ", nose_off, circles=[(x, z, 2.6) for x, z in L["ir"]])
        d.extrude_regions("bottom shell: IR LED holes", isk, picks, 5.0, op="Cut", target=bot)
    if variant in NO_WEDGE:
        d.cyl("IR aperture (bottom part; stock IR LED)", "XZ", nose_off, "ir_x", "ir_z", "ir_d/2", 5.0, op="Cut", target=bot)
    else:
        d.box("stock IR window (bottom)", "XZ", nose_off, 0.0, -7.7, 18.0, 4.2, 5.0, op="Cut", target=bot)
    if variant in NO_WEDGE:
        flat_speaker_and_flaps(d, L, bot)
        seam_bottom(d, S, L, bot)
        pcb, keys_ = stock_parts(d)
        stock_holes(d, pcb)
        parts = place_parts(d, L, None)
        parts.update(hardware(d, L))
        return d, dict(top=top, bottom=bot, pcb=pcb, keys=keys_, **parts), L
    # dock: contact pocket + two flat locating pads on the back of the butt
    dx, dy = L["dock"]
    d.box("dock pocket boss", "XY", "-body_t + wall - 0.3", dx, dy, 16.0, 10.0, 5.0, op="Join", target=bot)
    d.box("dock contact pocket (12 x 6 x 5, EST)", "XY", "-body_t - 1", dx, dy, 12.0, 6.0, 6.0, op="Cut", target=bot)
    fsk, picks = shapes_sketch(d, "dock locating flats (also feet)", "XY", "-body_t - 1.0",
                               rects=[(px, py, 9.0, 9.0) for px, py in L["pads"]])
    d.extrude_regions("bottom shell: dock locating flats", fsk, picks, 1.3, op="Join", target=bot)
    # speaker: seat ring inside the wedge, grille through its front face
    spk = speaker_geometry()
    ring = d.add("speaker seat ring", f"Extrude(sketch: Circle(plane: {custom_plane(spk['seat_o'], spk['in_n'])}, "
                                      f"offset: 0.0, center: (0.0, 0.0), radius: 12.3), distance: 5.0, symmetric: false, "
                                      f"operation: NewBody)", color=COL["bottom"], body="speaker seat ring")
    d.add("speaker seat ring: bore (21 dia speaker)", f"Extrude(sketch: Circle(plane: {custom_plane(spk['bore_o'], spk['in_n'])}, "
                                                     f"offset: 0.0, center: (0.0, 0.0), radius: 10.8), distance: 6.0, "
                                                     f"symmetric: false, operation: Cut)", target=ring)
    grille = []
    for k, (u, v) in enumerate([(0, 0)] + [(5.0 * math.cos(math.radians(a)), 5.0 * math.sin(math.radians(a)))
                                           for a in range(0, 360, 60)]):
        g = d.add(f"speaker grille hole {k + 1}", f"Extrude(sketch: Circle(plane: {custom_plane(spk['grille_o'], spk['in_n'], spk['u'])}, "
                                                  f"offset: 0.0, center: ({u:.4f}, {v:.4f}), radius: 1.0), distance: 4.0, "
                                                  f"symmetric: false, operation: NewBody)", color=COL["tool"],
                  body=f"grille tool {k + 1}")
        grille.append(g)
    d.move("speaker seat + grille: follow body_t", [ring] + grille, 0.0, 0.0, f"{f(BT0)} - body_t", owner=ring)
    d.feats[-1]["owner"] = bot
    d.combine("bottom shell: speaker seat ring -> join", bot, [ring], "Join")
    d.combine("bottom shell: speaker grille -> cut", bot, grille, "Cut")

    # ------------------------------------------------------------------ PCB TRAY
    tray = build_tray(d, "PCB tray")

    # ------------------------------------------------------------------ parts (not printed)
    pcb, keys_ = stock_parts(d)
    parts = place_parts(d, L, spk)
    return d, dict(top=top, bottom=bot, tray=tray, pcb=pcb, keys=keys_, **parts), L


def flap_x(L, s_):
    """Side flap on side s_ (+1 right / -1 left): (nub face |x|, flap inner face |x|)."""
    wsx = L["ws_c"][0]
    tip = s_ * wsx + L["ws"]["W"] / 2 + L["ws"]["btn_out"]          # |x| of the button tip on that side
    return tip + NUB_GAP, L["xin"] + 1.8 - FLAP_T


def flat_speaker_and_flaps(d, L, bot):
    """v2 bottom shell: speaker flat on the back wall (seat ring + grille), BOOT / RST side flaps."""
    # v2.1 (Dec 18): the back is FLAT (no feet / grille ribs) so the shell prints back-down on the plate.
    # Bake: "remove the ridges on the back of the shell so it's flat and I'll add bumpers if needed".
    # The old feet/ribs are in gen_slab_v2ridges.py.
    sx, sy = L["spk"]
    # speaker: seat ring standing on the back wall, bore 21.4, grille through the back
    # v2.8: bore = spk_d + 2 spk_clr, wall spk_ring, 45 deg root flare in 0.3 steps, notch for the two wires
    bore = "(spk_d/2 + spk_clr)"
    ring = d.cyl("speaker seat ring (on the back wall)", "XY", "-body_t + wall - 0.3", sx, sy, f"{bore} + spk_ring", 4.8,
                 color=COL["bottom"], body="speaker seat ring")
    for k in range(FLARE_N):
        d.cyl(f"speaker seat ring: root flare step {k + 1} of {FLARE_N}", "XY", "-body_t + wall - 0.3", sx, sy,
              f"{bore} + spk_ring + {f(FLARE * (FLARE_N - k) / FLARE_N)}", f(0.3 + FLARE * (k + 1) / FLARE_N), op="Join", target=ring)
    d.cyl("speaker seat ring: bore (spk_d + spk_clr per side)", "XY", "-body_t + wall - 1", sx, sy, bore, 7.0,
          op="Cut", target=ring)
    r0 = (24.6 / 2 + 0.25) + 0.8                                       # middle of the ring wall
    u, v = math.cos(math.radians(-45)), math.sin(math.radians(-45))    # toward the amp: right and butt-ward
    rect = [(sx + (r0 + p) * u - q * v, sy + (r0 + p) * v + q * u) for p, q in ((-2.5, -1.5), (2.5, -1.5), (2.5, 1.5), (-2.5, 1.5))]
    nsk = d.poly_sketch("speaker wire notch (3 wide, toward the amp)", "XY", "-body_t + wall + 1.5", [rect])
    d.extrude_regions("speaker seat ring: wire notch", nsk, [(sx + r0 * u, sy + r0 * v)], 5.0, op="Cut", target=ring)
    d.combine("bottom shell: speaker seat ring -> join", bot, [ring], "Join")
    holes = [(sx, sy, 1.0)] + [(sx + r * math.cos(math.radians(a + o)), sy + r * math.sin(math.radians(a + o)), 1.0)
                               for r, o, n in ((5.0, 0, 6), (9.6, 15, 12)) for a in range(0, 360, 360 // n)]
    gsk, picks = shapes_sketch(d, "speaker grille (19 x dia 2, through the back)", "XY", "-body_t - 1", circles=holes)
    d.extrude_regions("bottom shell: speaker grille", gsk, picks, "wall + 2", op="Cut", target=bot)
    # BOOT / RST flaps in the side walls. Free end at the split (it prints on the bed), hinge toward the back.
    yb = L["btn_y"]
    xw = L["xin"] + 1.8                                                # outer face |x| of the butt side wall
    # v2.2: RIGHT flap (RST) removed, wall closed; a plain pinhole at the button instead (prints without support)
    xn_r, _ = flap_x(L, 1)
    d.cyl("RST pinhole (right wall, dia 1.6, in line with the button)", "YZ", L["xin"] - 1.0, yb, NUB_Z0 + 1.5,
          RST_PIN_R, 4.0, op="Cut", target=bot)
    for s_, nm in ((-1, "L"),):
        xn, xf = flap_x(L, s_)
        # two side slots, through the wall, open at the split
        for k in (1, -1):
            d.box(f"side flap {nm}: slot {'+Y' if k > 0 else '-Y'} ({f(FLAP_SLOT)})", "XY", FLAP_HINGE_Z,
                  s_ * (xw - 1.2), yb + k * (FLAP_W + FLAP_SLOT) / 2, 3.0, FLAP_SLOT, -5.0 - FLAP_HINGE_Z,
                  op="Cut", target=bot)
        # thin the flap from the inside to FLAP_T; 45 deg step back to full wall at the hinge (no overhang)
        xi = L["xin"] - 0.1
        prof = [(s_ * xi, -5.0), (s_ * xf, -5.0), (s_ * xf, FLAP_HINGE_Z), (s_ * xi, FLAP_HINGE_Z)]  # v2.2 flat step
        if s_ < 0:
            prof = prof[::-1]
        rsk = d.sketch(f"side flap {nm}: thinning profile (XZ)", "XZ", -(yb + FLAP_W / 2 + 0.1), prof,
                       ["Line(a: 0, b: 1)", "Line(a: 1, b: 2)", "Line(a: 2, b: 3)", "Line(a: 3, b: 0)"])
        d.extrude_regions(f"side flap {nm}: thinned to {f(FLAP_T)}", rsk, [(s_ * (xi + xf) / 2, -9.0)], FLAP_W + 0.2,
                          op="Cut", target=bot)
        # pusher finger, v2.2 = WEDGE: tip face NUB_GAP off the button from the split down to NUB_Z0, underside
        # at 45 deg back down to the flap (root at NUB_Z0 - length), so it prints back-down with no support
        x_in, x_out = xn, xf + 0.1
        root = WEDGE_Z0 - (x_out - x_in)
        assert root > FLAP_HINGE_Z + 1.5, (root, FLAP_HINGE_Z)
        wp = [(s_ * x_out, -5.7), (s_ * x_in, -5.7), (s_ * x_in, WEDGE_Z0), (s_ * x_out, root)]
        if s_ < 0:
            wp = wp[::-1]
        wsk = d.sketch(f"side flap {nm}: wedge finger profile (XZ; root z {f(root)})", "XZ", -(yb + NUB_W / 2), wp,
                       ["Line(a: 0, b: 1)", "Line(a: 1, b: 2)", "Line(a: 2, b: 3)", "Line(a: 3, b: 0)"])
        d.extrude_regions(f"side flap {nm}: wedge finger (lands on BOOT {f(NUB_GAP)} off the button)", wsk,
                          [(s_ * (x_in + x_out) / 2, -7.0)], NUB_W, op="Join", target=bot)


def pin_xy():
    return list(PINS_C)


def bolt_xy():
    """The four M2 through-bolts: Bake's marks A/B/C and, v2.8, D in the stock screw-boss hole in the butt."""
    return pin_xy() + [("D", STANDOFF_RAW[0], py(STANDOFF_RAW[1]))]


def locators(d, top):
    """v2.8 (UPDATE 13): four plain scr_clear through-holes; heads on the button face, nuts on the stock PCB's back.
    The free-standing 3.8 butt standoff is gone: a collar there could only be 0.75 thick round the bolt."""
    for nm, x, y in bolt_xy():
        d.cyl(f"M2 through-hole {nm} ({f(x)}, {f(y)}; head on the button face)", "XY", "-face_t - 1", x, y,
              "scr_clear/2", "face_t + 2", op="Cut", target=top)


def stock_holes(d, pcb):
    for nm, x, y in pin_xy():
        d.cyl(f"stock part: hole {nm} (EST stock_hole_d)", "XY", -12.0, x, y, "stock_hole_d/2", 12.0, op="Cut", target=pcb)
    d.cyl("stock part: screw boss hole D (EST 4.2)", "XY", -12.0, STANDOFF_RAW[0], py(STANDOFF_RAW[1]), STANDOFF_R + 0.2,
          12.0, op="Cut", target=pcb)


# =====================================================================================================
# v2.8 (UPDATE 13): wall-merged bosses, PCB ledges, shadow line + tongue and groove, screws
# =====================================================================================================
def seam_plan(L):
    """Plan-view polygons from seam.py at the default parameters."""
    xin, yend = L["xin"], Y_BUTT - L["butt_len"] + 1.8
    (r1, r2, l1), (nr, nl) = L["screws_back"], L["screws_nose"]
    yb, half_flap = L["btn_y"], FLAP_W / 2 + FLAP_SLOT
    yd = L["dac"]["y"][0]
    B = lambda nm, p, walls, **k: dict(name=nm, x=p[0], y=p[1], r=BOSS_R, walls=walls, **k)      # noqa: E731
    bosses = [
        B("R1", r1, {"+x": xin}),
        B("R2", r2, {"+x": xin, "-y": yend}),
        # L1: no flare on the DAC side, and none next to the BOOT flap's slot
        B("L1", l1, {"-x": -xin}, keepout_bottom=[(-40, l1[1] + BOSS_R, 0, yd + 5), (-40, yb, 0, yb + half_flap + 0.4)]),
        B("NR", nr, {"+x": 14.2, "+y": Y_NOSE + 8.0 - 1.8}),
        B("NL", nl, {"-x": -14.2, "+y": Y_NOSE + 8.0 - 1.8}),
    ]
    g = BOSS_R + 0.4
    mic = 5.2
    wsx = L["ws_c"][0]
    breaks = [
        (13, r1[1] - g, 40, r1[1] + g),                                                 # R1
        (r2[0] - g, -160, 40, L["mic_R"][1] + mic),                                     # R2 corner, RST pinhole, mic R
        (-40, yb - half_flap - 1.0, -13, l1[1] + g),                                    # BOOT flap + L1
        (-40, L["mic_L"][1] - mic, -13, L["mic_L"][1] + mic),                           # mic L
        (wsx - USB_OPEN[0] / 2 - 1, -160, wsx + USB_OPEN[0] / 2 + 1, -130),             # USB-C
        (-3.5, 60, 3.5, 90),                                                            # IR aperture (ir_d 5 at ir_x 0)
        (nr[0] - g, nr[1] - g, 40, 90), (-40, nl[1] - g, nl[0] + g, 90),                # nose bosses
    ]
    return seam.plan(dict(
        outline=[list(p) for p in outline_poly(RIM, 0.2)], pcb=[list(p) for p in outline_poly(-PCB_INSET, 0.2)],
        butt=[-23.5, Y_BUTT - L["butt_len"], 23.5, -62.0], nose=[-16.0, 45.0, 16.0, Y_NOSE + 8.0], edge_r=2.5, wall=1.8,
        bosses=bosses, weld=BOSS_WELD, flare=FLARE, flare_steps=FLARE_N, breaks=breaks, lip_t=LIP_T, seam_clr=SEAM_CLR,
        tongue_t=TONGUE_T, break_clr=BREAK_CLR, reveal_d=REVEAL_D, tabs=LEDGE_TABS, ledge_overlap=LEDGE_OVER,
        ledge_tip_x=LEDGE_TIP_X, ledge_tip_y=[-86.0, 17.5],
        old_bosses=[dict(name="old R", x=16.5, y=-100.0, r=2.6), dict(name="old L", x=-18.0, y=-122.5, r=2.6),
                    dict(name="old nose", x=12.0, y=62.38, r=2.6)]))


def wall_bosses(d, S, shell, target):
    """7 dia screw bosses filled solid into the wall(s) over their full height, with a 45 deg flare at the root."""
    B = S["bosses"]
    base = [e["base"] for e in B.values()]
    # the L1 boss overlaps nothing else; one sketch holds all five
    z0 = "-split_d" if shell == "top" else "-body_t + wall - 0.3"
    h = "split_d - wall + 0.2" if shell == "top" else "body_t - wall + 0.3 - split_d"
    sk = d.poly_sketch(f"screw bosses, {shell} shell (7 dia, merged into the walls: {', '.join(B)})", "XY", z0, [q["ring"] for q in base])
    d.extrude_regions(f"{shell} shell: screw bosses (full height)", sk, [q["pick"] for q in base], h, op="Join", target=target)
    for k in range(FLARE_N):
        st = [e["flare"][shell][k] for e in B.values()]
        hk = FLARE * (k + 1) / FLARE_N
        z = f"-wall - {f(hk)}" if shell == "top" else "-body_t + wall - 0.3"
        sk = d.poly_sketch(f"boss root flare, {shell} shell, step {k + 1} of {FLARE_N}", "XY", z, [q["ring"] for q in st])
        d.extrude_regions(f"{shell} shell: boss root flare step {k + 1}", sk, [q["pick"] for q in st],
                          f(hk + (0.2 if shell == "top" else 0.3)), op="Join", target=target)


def pcb_ledges(d, S, bot):
    """Replaces the tray's key support: short ledges on both long walls that come up under the PCB's edge
    (ledge_gap below it), LEDGE_TIP thick at the tip and 45 deg underneath, following the wall; gaps pass wires."""
    zt = -4.35                                      # drawn for face_t 1.2 + stack_t 3 + ledge_gap 0.15, then moved
    led = []
    for k, t in enumerate(S["tabs"]):
        r = t["reach"]
        for s_, nm in ((1, "R"), (-1, "L")):
            # right-handed plane: x_dir = inward, sketch y = up, normal = x_dir x up
            inw, o = (s_ * t["inw"][0], t["inw"][1]), (s_ * t["o"][0], t["o"][1])
            tan = (s_ * t["t"][0], t["t"][1])
            nrm = (inw[1], -inw[0])                 # (inw, 0) x (0, 0, 1)
            sgn = nrm[0] * tan[0] + nrm[1] * tan[1]
            if sgn < 0:                             # start from the tab's other end so it extrudes along the normal
                o = (o[0] + tan[0] * t["L"], o[1] + tan[1] * t["L"])
            prof = [(-1.2, zt), (-1.2, zt - LEDGE_TIP - r - 1.2), (r, zt - LEDGE_TIP), (r, zt)]
            sk = d.poly_sketch(f"PCB ledge {nm}{k + 1} profile (45 deg underside)",
                               custom_plane((o[0], o[1], 0.0), (nrm[0], nrm[1], 0.0), (inw[0], inw[1], 0.0)), 0.0, [prof])
            led.append(d.extrude_regions(f"PCB ledge {nm}{k + 1}", sk, [(r / 2, zt - 0.4)], t["L"], color=COL["bottom"],
                                         body=f"PCB ledge {nm}{k + 1}"))
    d.move("PCB ledges: follow the stock PCB's back (ledge_gap)", led, 0.0, 0.0, "4.35 - face_t - stack_t - ledge_gap")
    d.combine("bottom shell: PCB ledges -> join", bot, led, "Join")


def seam_bottom(d, S, L, bot):
    """Shadow line (reveal) round the outside under the seam, and the tongue that locates the shells sideways."""
    sk = d.poly_sketch("above the split, outside the tongue (trims the ledges' roots)", "XY", "-split_d", [S["far"], S["trim_in"]])
    d.extrude_regions("bottom shell: nothing outside the tongue above the split", sk, [S["pick_far"]], 5.0, op="Cut", target=bot)
    sk = d.poly_sketch("shadow line (reveal, 0.5 deep, all round)", "XY", "-split_d - reveal_h", [S["far"], S["reveal_in"]])
    d.extrude_regions("bottom shell: shadow line (reveal_h tall)", sk, [S["pick_far"]], "reveal_h + 0.5", op="Cut", target=bot)
    xn, _ = flap_x(L, -1)
    xo = L["xin"] + 1.8 + 1.0
    d.box("BOOT flap: free end stops reveal_h below the split (the shadow line is its gap)", "XY", "-split_d - reveal_h",
          -(xo + xn - 0.3) / 2, L["btn_y"], xo - xn + 0.3, FLAP_W + 2 * FLAP_SLOT, "reveal_h + 1", op="Cut", target=bot)
    sk = d.poly_sketch("seam tongue (inner side of the wall, broken at bosses / flap / mics / openings)", "XY", "-split_d - 0.3",
                       [q["ring"] for q in S["tongue"]])
    d.extrude_regions("bottom shell: seam tongue (tongue_h tall)", sk, [q["pick"] for q in S["tongue"]], "0.3 + tongue_h",
                      op="Join", target=bot)


def hardware(d, L):
    """The screws as solids for the clash check: M2 bolt + washer + nut at A/B/C/D; self-tappers drawn at their 1.5 core."""
    P = {}
    zb = "-face_t - stack_t"
    for nm, x, y in bolt_xy():
        b = d.cyl(f"M2 bolt {nm} (bolt_l)", "XY", "-bolt_l", x, y, 1.0, "bolt_l", color=COL["metal"], body=f"M2 bolt + washer + nut {nm}")
        d.cyl(f"M2 bolt {nm}: pan head 3.8", "XY", 0.0, x, y, 1.9, 1.4, op="Join", target=b)
        d.cyl(f"bolt {nm}: insulating washer (5 dia)", "XY", f"{zb} - washer_t", x, y, 2.5, "washer_t", op="Join", target=b)
        rc = 4.0 / math.sqrt(3.0)
        sk = d.poly_sketch(f"bolt {nm}: M2 nut (4.0 AF)", "XY", f"{zb} - washer_t - 1.6",
                           [[(x + rc * math.cos(math.radians(60 * k)), y + rc * math.sin(math.radians(60 * k))) for k in range(6)]])
        d.extrude_regions(f"bolt {nm}: M2 nut (1.6)", sk, [(x, y)], 1.6, op="Join", target=b)
        P["bolt" + nm] = b
    for nm, (x, y) in zip(("R1", "R2", "L1"), L["screws_back"]):
        b = d.cyl(f"butt screw {nm} (M2x10 self-tapping, 1.5 core)", "XY", "-split_d - well_left", x, y, 0.75, 10.0,
                  color=COL["metal"], body=f"M2x10 butt screw {nm}")
        d.cyl(f"butt screw {nm}: head", "XY", "-split_d - well_left - 1.4", x, y, 1.9, 1.4, op="Join", target=b)
        P["scr" + nm] = b
    for nm, (x, y) in zip(("NR", "NL"), L["screws_nose"]):
        b = d.cyl(f"nose screw {nm} (M2x16 self-tapping, 1.5 core)", "XY", -17.5, x, y, 0.75, 16.0,
                  color=COL["metal"], body=f"M2x16 nose screw {nm}")
        d.cyl(f"nose screw {nm}: head", "XY", -1.5, x, y, 1.9, 1.4, op="Join", target=b)
        P["scr" + nm] = b
    return P


def ir_window_frame(d, nose_off, bot):      # v2.3 only; unused since v2.4 (UPDATE 8: window removed)
    """v2.2: slot frame for the Wiimote IR window in front of the nose end (bottom shell only, below the split):
    sill (chin) + side walls + front lips, all standing on the plate when printed back-down. The window drops in
    from above, rests on the sill with its top at IRW_TOP (in front of the faceplate's nose face, so the faceplate
    is not changed) and looks through the stock IR openings at the stock board's IR LED."""
    y0 = f"{f(Y_NOSE)} + nose_ext"
    cav_d = "irw_d + 2*irw_clr"
    sill = f"{f(IRW_TOP)} - irw_h"
    d.box("IR window frame (block in front of the nose, back to split)", "XY", "-body_t", 0.0,
          f"{y0} + ({cav_d} + {f(IRW_FRONT)} - 0.5)/2", f"irw_w + 2*irw_clr + {f(2 * IRW_T)}",
          f"{cav_d} + {f(IRW_FRONT)} + 0.5", "body_t - split_d", op="Join", target=bot)
    d.box("IR window slot (window drops in from above, rests on the sill)", "XY", sill, 0.0,
          f"{y0} + ({cav_d})/2", "irw_w + 2*irw_clr", cav_d, 20.0, op="Cut", target=bot)
    d.box("IR window: front opening (lips hold the window edges)", "XZ", f"-({y0} + {cav_d} + {f(IRW_FRONT)} + 0.5)", 0.0,
          f"({sill} + {f(IRW_LIP)})/2 + 5", f"irw_w + 2*irw_clr - {f(2 * IRW_LIP)}", f"10 - ({sill} + {f(IRW_LIP)})",
          f"{f(IRW_FRONT)} + 0.7", op="Cut", target=bot)
    d.box("stock IR window (bottom), re-cut through the frame", "XZ", nose_off, 0.0, -7.7, 18.0, 4.2, 5.0, op="Cut",
          target=bot)


def speaker_geometry():
    """Speaker pose at the default body_t (20.9): behind the wedge's front face, axis along its normal."""
    bt = BT0
    B = (WEDGE["ytoe"], -bt - 12.0)
    Cc = (WEDGE["yfront"], -bt + 1.0)
    # the fillet and shell eat into the corners; use the face's middle
    dy, dz = Cc[0] - B[0], Cc[1] - B[1]
    Ln = math.hypot(dy, dz)
    u = (dy / Ln, dz / Ln)
    n = (u[1], -u[0])                                        # outward: forward-down
    M = ((B[0] + Cc[0]) / 2 + u[0] * 0.5, (B[1] + Cc[1]) / 2 + u[1] * 0.5)
    wall = 1.8
    def at(t):
        return (0.0, M[0] - n[0] * t, M[1] - n[1] * t)
    return dict(n=(0.0, n[0], n[1]), in_n=(0.0, -n[0], -n[1]), u=(0.0, u[0], u[1]),
                seat_o=at(wall - 0.3), bore_o=at(wall), grille_o=at(-1.0),
                spk_o=at(wall + 0.3), face_mid=(0.0, M[0], M[1]), tilt=math.degrees(math.atan2(-n[1], n[0])))


def place_parts(d, L, spk):
    """Bought parts as plain solids (EST sizes from rev2 geom.py / ref/dimensions.md). Drawn at the default
    parameters; a few Moves make each group follow the parameters it sits on (wall, body_t, nose_ext)."""
    P = {}
    ws = L["ws"]
    wsx, wsy = L["ws_c"]
    lcd_top = -1.8 - 0.2
    # Waveshare: built landscape about its centre, turned by ws_rot, and kept 0.2 under the face (follows wall)
    pcb = d.box("Waveshare PCB + acrylic", "XY", lcd_top - ws["stack"], wsx, wsy, ws["L"], ws["W"],
                ws["stack"] - 1.45, color=COL["ws"], body="Waveshare ESP32-S3-LCD-1.47B")
    d.box("Waveshare LCD module", "XY", lcd_top - 1.45, wsx, wsy, ws["lcd"][0], ws["lcd"][1], 1.45, op="Join",
          target=pcb)
    d.box("Waveshare underside parts", "XY", lcd_top - ws["T"] + 0.5, wsx - 1.0, wsy, 24.0, 16.0,
          ws["T"] - ws["stack"] - 0.5, op="Join", target=pcb)
    d.box("USB-C receptacle", "XY", lcd_top - ws["T"], wsx + ws["L"] / 2 - ws["usb_d"] / 2 + ws["usb_over"],
          wsy, ws["usb_d"], ws["usb_w"], 2.5, op="Join", target=pcb)
    if "btn_y" in L:       # BOOT / RST, side-push, on opposite long edges, 7.04 from the USB end (drawn landscape)
        bx = wsx + ws["L"] / 2 - ws["btn_t"]
        for s_ in (1, -1):
            d.box(f"{'BOOT / RST'} button (side push, {'+' if s_ > 0 else '-'} edge, EST)", "XY", lcd_top - ws["stack"] - 1.5,
                  bx, wsy + s_ * (ws["W"] / 2 + ws["btn_out"] / 2 - 0.25), ws["btn_len"], ws["btn_out"] + 0.5, 1.6, op="Join",
                  target=pcb)
    ax = d.axis("Waveshare turn axis", (wsx, wsy, 0.0), (0.0, 0.0, 1.0))
    d.add("Waveshare: turn (ws_rot) + follow wall", f"Move(bodies: [{pcb}], translate: (0.0, 0.0, 0.0), axis: Line(feature: {ax}, "
                                                    f"origin: ({wsx}, {wsy}, 0.0), dir: (0.0, 0.0, 1.0)), "
                                                    f"degrees: {-90.0 if L['usb_dir'] == '-Y' else 0.0}, copy: false)",
          exprs={"degrees": "-ws_rot", "z": "1.8 - wall"}, owner=pcb)
    P["ws"] = pcb
    # cell (all live: it is what the cell bay is checked against)
    cy0 = -86.0 + 0.75
    P["cell"] = d.box("LiPo 103395 in the cell bay (EST, cell_t x cell_w x cell_l)", "XY", "-body_t + wall", 0.0,
                      f"{f(cy0)} + cell_l/2", "cell_w", "cell_l", "cell_t", color=COL["cell"], body="LiPo 103395")
    # boards on the back wall: cell plug, DAC + its jack, amp, nRF slot
    dz0 = -BT0 + 1.8
    px_, py_ = L.get("plug", (-8.0, cy0 - 3.5))
    plug = d.box("cell lead plug (JST-PH 2, EST)", "XY", dz0 + 2, px_, py_, 6.0, 7.0, 4.5,
                 color=COL["key"], body="cell plug")
    dac = L["dac"]
    P["dac"] = d.box("GY-PCM5102 DAC", "XY", dz0, sum(dac["x"]) / 2, sum(dac["y"]) / 2, dac["x"][1] - dac["x"][0],
                     dac["y"][1] - dac["y"][0], 1.6, color=COL["dac"], body="DAC GY-PCM5102")
    jx0 = dac["x"][0]
    d.box("DAC: 3.5 mm jack body", "XY", dz0 + 1.6, jx0 + 6.5, L["jack_y"], 13.0, 10.0, 4.7, op="Join",
          target=P["dac"])
    d.cyl("DAC: jack barrel", "YZ", jx0 - 2.5, L["jack_y"], dz0 + 1.6 + 2.35, 3.0, 2.6, op="Join", target=P["dac"])
    d.box("DAC components", "XY", dz0 + 1.6, sum(dac["x"]) / 2 + 2, sum(dac["y"]) / 2 - 5.0, 10.0, 14.0, 2.2,
          op="Join", target=P["dac"])
    amp = L["amp"]
    P["amp"] = d.box("PAM8403 amp (HW-104)", "XY", dz0, sum(amp["x"]) / 2, sum(amp["y"]) / 2, amp["x"][1] - amp["x"][0],
                     amp["y"][1] - amp["y"][0], 3.0, color=COL["amp"], body="amp PAM8403")
    nrf = L["nrf"]
    P["nrf"] = d.box("nRF52840 slot (XIAO size, EST)", "XY", dz0 + 3.5, sum(nrf["x"]) / 2, sum(nrf["y"]) / 2,
                     nrf["x"][1] - nrf["x"][0], nrf["y"][1] - nrf["y"][0], 4.0, color=COL["nrf"], body="nRF slot")
    d.move("boards on the back wall: follow body_t and wall", [plug, P["dac"], P["amp"], P["nrf"]], 0.0, 0.0,
           f"{f(BT0)} - body_t + wall - 1.8")
    # mics (under the face: follow wall)
    for nm, (mx, my) in (("L", L["mic_L"]), ("R", L["mic_R"])):
        P[f"mic{nm}"] = d.cyl(f"INMP441 mic {nm}", "XY", -1.8 - 3.0, mx, my, 7.0, 3.0, color=COL["mic"],
                              body=f"mic {nm}")
    d.move("mics: follow wall", [P["micL"], P["micR"]], 0.0, 0.0, "1.8 - wall")
    # v2.4: no IR LEDs of ours in C and no Wiimote window (removed, UPDATE 8)
    for x, z in ([] if spk is None else L["ir"]):
        nm = "R" if x > 0 else "L"
        P[f"ir{nm}"] = d.cyl(f"IR LED {nm} (5 mm, 940 nm)", "XZ", -(Y_NOSE + 8.0) + 0.2, x, z, 2.5, 8.7,
                             color=COL["led"], body=f"IR LED {nm}")
    if spk is not None:
        d.move("IR LEDs: follow nose_ext", [P["irL"], P["irR"]], 0.0, "nose_ext - 8", 0.0)
    if spk is None:        # v2: flat speaker on the back wall, magnetic USB-C tip in the receptacle
        sx, sy = L["spk"]
        P["spk"] = d.cyl("speaker (spk_d x 5.5, thickness EST), flat on the back wall", "XY", -BT0 + 1.8, sx, sy, "spk_d/2", 5.5,
                         color=COL["spk"], body="speaker")
        d.move("speaker: follows body_t and wall", [P["spk"]], 0.0, 0.0, f"{f(BT0)} - body_t + wall - 1.8")
        uz = -(1.8 + 0.2 + ws["stack"] + 2.5 / 2)
        P["tip"] = d.box("magnetic USB-C tip head (EST 9.5 x 4 x 2.0, in the mouth)", "XZ", -L["usb_mouth"], wsx, uz,
                         9.5, 4.0, USB_RECESS, color=COL["pogo"], body="magnetic USB-C tip")
        return P
    # speaker and dock contacts (follow body_t)
    so = spk["spk_o"]
    P["spk"] = d.add("speaker (Wiimote 21 x 5.5, EST)", f"Extrude(sketch: Circle(plane: {custom_plane(so, spk['in_n'])}, "
                                                        f"offset: 0.0, center: (0.0, 0.0), radius: 10.5), distance: 5.5, "
                                                        f"symmetric: false, operation: NewBody)", color=COL["spk"],
                     body="speaker")
    dx, dy = L["dock"]
    P["pogo"] = d.box("dock pogo connector (EST 12 x 6 x 5)", "XY", -BT0 - 0.2, dx, dy, 11.6, 5.6, 4.8,
                      color=COL["pogo"], body="dock pogo")
    d.move("speaker + dock contacts: follow body_t", [P["spk"], P["pogo"]], 0.0, 0.0, f"{f(BT0)} - body_t")
    return P


def write_all(which):
    os.makedirs(OUT, exist_ok=True)
    res = {}
    if which in ("fit", "all"):
        d, b = fit_test()
        d.write(os.path.join(OUT, "fit_test.fission"))
        res["fit"] = (d, b, None)
    for v in ("A", "B", "C"):
        if which in (v, "all") and not (v == "C" and which == "all"):
            d, b, L = housing(v)
            d.write(os.path.join(OUT, f"slab_{v}.fission"))
            res[v] = (d, b, L)
    return res


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    for k, (d, b, L) in write_all(what).items():
        print(k, len(d.feats), "features", {n: i for n, i in b.items()})


# =====================================================================================================
# exports (STL / 3MF / STEP) -- the .fission files above are the source; these are derived
# =====================================================================================================
def print_layout(d, layout_moves, keep):
    """Copy of `d` with only `keep` bodies, each moved onto the bed: layout_moves = {body: (axis, deg, x, y, z)}."""
    import copy
    p = copy.deepcopy(d)
    sup = p.only(keep)
    for b, (axis, deg, x, y, z) in layout_moves.items():
        p.move(f"print layout: {p.feats[b]['body']}", [b], x, y, z, axis=axis, degrees=deg)
    return p, sup


def export_fit():
    sys.path.insert(0, os.path.join(HERE, "tools"))
    import parts
    d, b = fit_test()
    d.write(os.path.join(OUT, "fit_test.fission"))
    res = {}
    for nm, stem in (("face", "fit_test_face"), ("tray", "fit_test_tray")):
        res[nm] = parts.export_part(d, b[nm], os.path.join(OUT, stem), (".stl", ".step"))
    # both parts on one plate: face piece flipped face-down, tray beside it, ribs up
    p, sup = print_layout(d, {b["face"]: ("Y", 180.0, 0.0, 0.0, 0.0), b["tray"]: ("Z", 0.0, 62.0, 0.0, "split_d + deck_t")},
                          [b["face"], b["tray"]])
    path = os.path.join(OUT, "fit_test_print.fission")
    p.write(path, suppress=sup)
    for k in (".stl", ".3mf"):
        res["plate" + k] = parts.run(["export", path, os.path.join(OUT, "fit_test" + k)])[::2]
    return res


def plug_path(d, L):
    """Test solid for the clash check (not part of the design): the USB-C overmould (12.35 x 6.5) from the
    receptacle mouth out through the port to 30 mm outside."""
    ws = L["ws"]
    wsx, wsy = L["ws_c"]
    uz = -(1.8 + 0.2 + ws["stack"] + 2.5 / 2)
    if L["usb_dir"] == "+X":
        x0 = wsx + ws["L"] / 2 + ws["usb_over"]
        return d.box("TEST: USB-C plug overmould path", "YZ", x0, wsy, uz, 12.35, 6.5, 30.0, color=COL["tool"],
                     body="TEST USB-C plug path")
    y0 = wsy - ws["L"] / 2 - ws["usb_over"]
    return d.box("TEST: USB-C plug overmould path", "XZ", -y0, wsx, uz, 12.35, 6.5, 30.0, color=COL["tool"],
                 body="TEST USB-C plug path")


PRINTED = ("top", "bottom", "tray")
PRINTED_C = ("top", "bottom")        # v2.8: no PCB tray
EXPLODE_Z = dict(top=70.0, micL=70.0, micR=70.0, pcb=48.0, ws=30.0, tray=24.0, cell=-35.0, dac=-55.0, amp=-55.0,
                 nrf=-48.0, pogo=-70.0, spk=-40.0, boltA=95.0, boltB=95.0, boltC=95.0, boltD=95.0, scrNR=95.0,
                 scrNL=95.0, scrR1=-70.0, scrR2=-70.0, scrL1=-70.0)


def section_doc(d, b, halves):
    """Lengthwise section at X = 0: bodies crossing X=0 get a 'SECTION' cut of their +X half; bodies wholly
    on +X are suppressed; wholly on -X are left. halves: body name -> fraction of volume on -X."""
    import copy
    s = copy.deepcopy(d)
    sup = set()
    for i in s.bodies():
        nm = s.feats[i]["body"]
        fr = halves.get(nm, 0.5)
        if fr < 0.001:
            sup |= {k for k, ft in enumerate(s.feats) if ft["owner"] == i or s.absorbed and s.absorbed.get(ft["owner"]) == i}
        elif fr < 0.999:
            s.box(f"SECTION: cut {nm} at X = 0", "XY", -200.0, 100.0, 0.0, 200.0, 600.0, 400.0, op="Cut", target=i)
    return s, sup


def exploded_doc(d, b):
    import copy
    e = copy.deepcopy(d)
    for k, z in EXPLODE_Z.items():
        if k in b:
            e.move(f"EXPLODE: {e.feats[b[k]]['body']} {z:+.0f} mm", [b[k]], 0.0, 0.0, z)
    return e


def export_housing(v):
    sys.path.insert(0, os.path.join(HERE, "tools"))
    import parts
    import measure
    d, b, L = housing(v)
    d.write(os.path.join(OUT, f"slab_{v}.fission"))
    res = {}
    if v == "A":
        for k in PRINTED:
            stem = os.path.join(OUT, f"slab_A_{k}")
            res[k] = parts.export_part(d, b[k], stem, (".stl", ".step"))
            os.remove(stem + ".fission")
    # section: which side of X = 0 each body is on (meter box over the -X half)
    import copy
    m = copy.deepcopy(d)
    m.box("HALF", "XY", -300.0, -150.0, 0.0, 300.0, 600.0, 600.0, body="METERHALF")
    tmp = os.path.join("/tmp", f"slab_{v}_half.fission")
    m.write(tmp)
    try:
        vol_all, _, _ = measure.volumes(os.path.join(OUT, f"slab_{v}.fission"))
    except RuntimeError:
        # v2.3: the whole-document interference meter crashes the kernel on C (bugs/interfere_meter_slab_C_v23.md);
        # measure each body on its own instead
        vol_all = {}
        for bi in d.bodies():
            one = copy.deepcopy(d)
            sup1 = one.only([bi])
            pth = f"/tmp/slab_{v}_vol_{bi}.fission"
            one.write(pth, suppress=sup1)
            try:
                vv, _, _ = measure.volumes(pth)
                vol_all.update(vv)
            except RuntimeError:
                vol_all[d.feats[bi]["body"]] = -1.0
    text = open(tmp).read()
    # volumes on -X: overlap of each body with the half box (moving the half box on a zero slider)
    clash, err = parts.clash(m, f"/tmp/slab_{v}_halfchk", [len(m.feats) - 1], workers=1, extra_text=text)
    halves = {}
    for (a, c), val in clash.items():
        other = c if a == "METERHALF" else a
        if other in vol_all and vol_all[other] > 0:
            halves[other] = val / vol_all[other]
    for nm in vol_all:
        halves.setdefault(nm, 0.0)
    s, sup = section_doc(d, b, halves)
    s.write(os.path.join(OUT, f"slab_{v}_section.fission"), suppress=sup)
    exploded_doc(d, b).write(os.path.join(OUT, f"slab_{v}_exploded.fission"))
    res["halves"] = halves
    res["volumes"] = vol_all
    return res
