#!/usr/bin/env python3
"""fdoc: write Fission `.fission` documents (RON) with real document parameters.

Every value can be a number or an expression string naming document parameters,
e.g. "face_t + keymat_gap". An expression is evaluated here (so the file holds the
right number) AND stored in the feature's `exprs` map under the field's key, so the
Fission GUI re-evaluates it when Bake edits a parameter (Modify > Change Parameters).

Field keys Fission drives (fission-model/src/params.rs, FeatureKind::values_mut):
  Extrude:  distance, profile_width, profile_height, profile_x, profile_y, profile_offset,
            profile_radius (circle)
  Revolve:  degrees + the profile keys above
  Sketch:   offset; sketch dimensions as dim:<constraint index>
  Move:     x, y, z, degrees
  Fillet:   radius        Shell: thickness       Joint: value, min, max
Expression syntax is Fission's: + - * / ^ ( ), min(a; b), max(a; b), abs, cos(deg) ...
Arguments are separated by ';' (a comma is a decimal point in Fission).
"""
import math
import re

PREC = 10


def num(v):
    """Full float precision: the GUI re-evaluates expressions on load, and any difference in the last digits
    would mark the document as modified."""
    r = float(v)
    return "0.0" if r == 0 else repr(r)


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


class Doc:
    def __init__(self, name):
        self.name = name
        self.feats = []          # dicts: name, kind, target, exprs, color, body, suppressed
        self.params = []         # (name, expression, quantity, comment)
        self.values = {}         # parameter name -> float

    # ------------------------------------------------------------ parameters
    def param(self, name, expression, comment="", quantity="Length"):
        assert re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name), name
        self.params.append((name, str(expression), quantity, comment))
        self.values[name] = self.ev(expression)
        return name

    def ev(self, x):
        """Evaluate a number or a Fission expression with the parameters defined so far."""
        if isinstance(x, (int, float)):
            return float(x)
        s = str(x).replace(";", ",").replace("^", "**")
        env = dict(self.values)
        env.update(min=min, max=max, abs=abs, sqrt=math.sqrt, pi=math.pi,
                   cos=lambda d: math.cos(math.radians(d)), sin=lambda d: math.sin(math.radians(d)),
                   tan=lambda d: math.tan(math.radians(d)),
                   atan=lambda v: math.degrees(math.atan(v)), round=round, floor=math.floor, ceil=math.ceil)
        return float(eval(s, {"__builtins__": {}}, env))

    # ------------------------------------------------------------ raw features
    def add(self, name, kind, target=None, color=None, body=None, exprs=None, suppressed=False, owner="auto"):
        """owner: index of the body-creating feature this feature belongs to (None = no body: sketches, axes).
        "auto": a NewBody extrude/revolve owns itself, anything with a target belongs to the target."""
        i = len(self.feats)
        if owner == "auto":
            if "operation: NewBody" in kind:
                owner = i
            elif target is not None:
                owner = target
            else:
                owner = None
        self.feats.append(dict(name=name, kind=kind, target=target, exprs=dict(exprs or {}),
                               color=color, body=body, suppressed=suppressed, owner=owner))
        return i

    absorbed = None

    def absorb(self, tool, into):
        """Record that body `tool` is consumed by body `into` (Combine without keep_tools)."""
        if self.absorbed is None:
            self.absorbed = {}
        self.absorbed[tool] = into

    parents = None        # split feature -> the body it was split from

    def only(self, bodies):
        """Feature indices to suppress so that only `bodies` (creating-feature indices) are built.
        A Split half needs its parent's features up to the split, and the split itself; drop_halves()
        then removes the unwanted half."""
        keep = set(bodies)
        changed = True
        while changed:
            changed = False
            for t, into in (self.absorbed or {}).items():
                if into in keep and t not in keep:
                    keep.add(t)
                    changed = True
        sup = {i for i, f in enumerate(self.feats) if f["owner"] is not None and f["owner"] not in keep}
        for S, P in (self.parents or {}).items():
            if S in keep or P in keep:
                sup -= {i for i in sup if i <= S and self.feats[i]["owner"] in (P, S)}
                for t, into in (self.absorbed or {}).items():       # tools joined into P before the split
                    if into == P and t < S:
                        sup -= {i for i in sup if self.feats[i]["owner"] == t}
        return sup

    def drop_halves(self, bodies):
        """Raw features that delete the split halves not in `bodies` (cut away: they only touch the kept one)."""
        out = []
        for S, P in (self.parents or {}).items():
            for keep_b, drop_b in ((S, P), (P, S)):
                if keep_b in bodies and drop_b not in bodies:
                    out.append(dict(name="(part export) drop the other half", target=None, exprs={}, color=None,
                                    body=None, suppressed=False, owner=None,
                                    kind=f"Combine(target: {keep_b}, tools: [{drop_b}], operation: Cut, keep_tools: false)"))
        return out

    def split(self, name, body, plane, offset, color=None, body_name=None):
        """Split `body` at a plane: it keeps the part behind; the part in front is a new body (this feature)."""
        ex = {}
        o = self._v(offset, "offset", ex)
        i = self.add(name, f"Split(body: Some({body}), plane: {plane}, offset: {o})", color=color, body=body_name,
                     exprs=ex, owner="self")
        self.feats[i]["owner"] = i
        if self.parents is None:
            self.parents = {}
        self.parents[i] = body
        return i

    def bodies(self):
        """Body-creating features that survive (not absorbed into another body)."""
        return [i for i, f in enumerate(self.feats) if f["owner"] == i and i not in (self.absorbed or {})]

    def _v(self, x, key, exprs):
        """Number for the RON field; record `key` -> expression when x is an expression string."""
        if isinstance(x, str):
            try:
                float(x)
            except ValueError:
                exprs[key] = x.strip()
        return num(self.ev(x))

    # ------------------------------------------------------------ profiles
    def rect(self, plane, off, cx, cy, w, h, ex):
        return (f"Rect(plane: {plane}, offset: {self._v(off, 'profile_offset', ex)}, "
                f"center: ({self._v(cx, 'profile_x', ex)}, {self._v(cy, 'profile_y', ex)}), "
                f"size: ({self._v(w, 'profile_width', ex)}, {self._v(h, 'profile_height', ex)}))")

    def circle(self, plane, off, cx, cy, r, ex):
        return (f"Circle(plane: {plane}, offset: {self._v(off, 'profile_offset', ex)}, "
                f"center: ({self._v(cx, 'profile_x', ex)}, {self._v(cy, 'profile_y', ex)}), "
                f"radius: {self._v(r, 'profile_radius', ex)})")

    # ------------------------------------------------------------ solids
    def box(self, name, plane, off, cx, cy, w, h, dist, op="NewBody", target=None, color=None, body=None,
            symmetric=False, suppressed=False):
        """Extrude a centred rectangle. plane XY: (cx,cy)=(X,Y), off along +Z.
        XZ: (cx,cy)=(X,Z), off along -Y, extrudes toward -Y.  YZ: (cx,cy)=(Y,Z), off along +X."""
        ex = {}
        prof = self.rect(plane, off, cx, cy, w, h, ex)
        d = self._v(dist, "distance", ex)
        return self.add(name, f"Extrude(sketch: {prof}, distance: {d}, symmetric: {str(symmetric).lower()}, "
                              f"operation: {op})", target, color, body or (name if op == "NewBody" else None), ex,
                        suppressed)

    def cyl(self, name, plane, off, cx, cy, r, dist, op="NewBody", target=None, color=None, body=None,
            symmetric=False, suppressed=False):
        ex = {}
        prof = self.circle(plane, off, cx, cy, r, ex)
        d = self._v(dist, "distance", ex)
        return self.add(name, f"Extrude(sketch: {prof}, distance: {d}, symmetric: {str(symmetric).lower()}, "
                              f"operation: {op})", target, color, body or (name if op == "NewBody" else None), ex,
                        suppressed)

    def sketch(self, name, plane, off, points, curves, constraints=(), dim_exprs=None):
        """points: [(x,y)], curves: RON strings like 'Line(a: 0, b: 1)'. Constraints: RON strings."""
        ex = {}
        o = self._v(off, "offset", ex)
        if dim_exprs:
            ex.update(dim_exprs)
        P = ", ".join(f"({num(a)}, {num(b)})" for a, b in points)
        return self.add(name, f"Sketch(plane: {plane}, offset: {o}, sketch: (points: [{P}], "
                              f"curves: [{', '.join(curves)}], constraints: [{', '.join(constraints)}]))", exprs=ex)

    def poly_sketch(self, name, plane, off, rings):
        """One sketch holding closed polygons (each a list of (x, y))."""
        pts, curves = [], []
        for ring in rings:
            s = len(pts)
            pts += list(ring)
            m = len(ring)
            curves += [f"Line(a: {s + k}, b: {s + (k + 1) % m})" for k in range(m)]
        return self.sketch(name, plane, off, pts, curves)

    def extrude_regions(self, name, sk, picks, dist, op="NewBody", target=None, color=None, body=None,
                        symmetric=False, suppressed=False):
        ex = {}
        d = self._v(dist, "distance", ex)
        P = ", ".join(f"({num(a)}, {num(b)})" for a, b in picks)
        return self.add(name, f"Extrude(sketch: Profiles(sketch: {sk}, points: [{P}]), distance: {d}, "
                              f"symmetric: {str(symmetric).lower()}, operation: {op})",
                        target, color, body or (name if op == "NewBody" else None), ex, suppressed)

    def revolve_rect(self, name, plane, off, cx, cy, w, h, axis_feat, origin, direction, degrees, op, target=None,
                     color=None, body=None):
        ex = {}
        prof = self.rect(plane, off, cx, cy, w, h, ex)
        d = self._v(degrees, "degrees", ex)
        ax = f"Line(feature: {axis_feat}, origin: ({', '.join(num(c) for c in origin)}), " \
             f"dir: ({', '.join(num(c) for c in direction)}))"
        return self.add(name, f"Revolve(sketch: {prof}, axis: {ax}, degrees: {d}, operation: {op})",
                        target, color, body, ex)

    def axis(self, name, origin, direction, suppressed=True):
        """A construction axis. Suppressed by default: features that use it carry a copy of the line
        (Axis::Line), and an active Axis is always drawn across the viewport."""
        return self.add(name, f"Axis(origin: ({', '.join(num(c) for c in origin)}), "
                              f"dir: ({', '.join(num(c) for c in direction)}))", suppressed=suppressed)

    def combine(self, name, target, tools, op="Join", keep=False):
        if not keep:
            for t in tools:
                self.absorb(t, target)
        return self.add(name, f"Combine(target: {target}, tools: [{', '.join(map(str, tools))}], "
                              f"operation: {op}, keep_tools: {str(keep).lower()})", owner=target)

    def move(self, name, bodies, x=0.0, y=0.0, z=0.0, axis="Z", degrees=0.0, copy=False, owner="auto"):
        ex = {}
        if owner == "auto":
            owner = bodies[0] if bodies else None
        t = f"({self._v(x, 'x', ex)}, {self._v(y, 'y', ex)}, {self._v(z, 'z', ex)})"
        d = self._v(degrees, "degrees", ex)
        return self.add(name, f"Move(bodies: [{', '.join(map(str, bodies))}], translate: {t}, axis: {axis}, "
                              f"degrees: {d}, copy: {str(copy).lower()})", exprs=ex, owner=owner)

    def fillet(self, name, radius, edges=(), owner=None):
        ex = {}
        r = self._v(radius, "radius", ex)
        E = ", ".join(f"(body: {b}, mid: ({', '.join(num(c) for c in m)}), dir: ({', '.join(num(c) for c in d)}))"
                      for b, m, d in edges)
        return self.add(name, f"Fillet(radius: {r}, edges: [{E}])", exprs=ex, owner=owner)

    def scale(self, name, bodies, center, factor, owner="auto"):
        ex = {}
        if owner == "auto":
            owner = bodies[0] if bodies else None
        fac = self._v(factor, "factor", ex)
        return self.add(name, f"Scale(bodies: [{', '.join(map(str, bodies))}], center: ({', '.join(num(c) for c in center)}), "
                              f"factor: {fac})", exprs=ex, owner=owner)

    def offset_face(self, name, distance, faces):
        """faces: [(body_feature, center xyz, normal xyz)] pushed out along their normals by distance."""
        ex = {}
        dd = self._v(distance, "distance", ex)
        F = ", ".join(f"(body: {b}, center: ({', '.join(num(c) for c in m)}), normal: ({', '.join(num(c) for c in d)}))"
                      for b, m, d in faces)
        return self.add(name, f"OffsetFace(faces: [{F}], distance: {dd})", exprs=ex, owner=faces[0][0])

    def shell(self, name, thickness, faces):
        """faces: [(body_feature, center xyz, normal xyz)] left open."""
        ex = {}
        t = self._v(thickness, "thickness", ex)
        F = ", ".join(f"(body: {b}, center: ({', '.join(num(c) for c in m)}), normal: ({', '.join(num(c) for c in d)}))"
                      for b, m, d in faces)
        return self.add(name, f"Shell(thickness: {t}, faces: [{F}])", exprs=ex, owner=faces[0][0] if faces else None)

    def slider(self, name, bodies, axis_feat, origin, direction, value=0.0, lo=0.0, hi=0.0):
        ax = f"Line(feature: {axis_feat}, origin: ({', '.join(num(c) for c in origin)}), " \
             f"dir: ({', '.join(num(c) for c in direction)}))"
        return self.add(name, f"Joint(bodies: [{', '.join(map(str, bodies))}], motion: Slider, axis: {ax}, "
                              f"value: {num(value)}, min: {num(lo)}, max: {num(hi)})")

    # ------------------------------------------------------------ output
    def ron(self, suppress=(), only_bodies=None, extra=()):
        """The document as RON. `suppress`: feature indices to suppress. `extra`: raw feature dicts appended.
        `only_bodies`: build just these bodies (suppress the rest, drop unwanted split halves)."""
        if only_bodies is not None:
            suppress = set(suppress) | self.only(only_bodies)
            drops = self.drop_halves(only_bodies)
            if getattr(self, "drop_early", False):
                # v2.8: a half that reaches past the split (seam tongue, PCB ledges) must lose the other half BEFORE those
                # features: put the drop in the slot of that half's first (suppressed) feature after the split
                slots = {}
                for dr in drops:
                    gone = int(dr["kind"].split("tools: [")[1].split("]")[0])
                    split = max(max(self.parents), max(self.parents.values()))
                    slots[min(i for i, f_ in enumerate(self.feats) if i > split and f_["owner"] == gone and i in suppress)] = dr
            else:
                slots = {}
                extra = list(extra) + drops
        out = ["(", f"    name: {q(self.name)},", "    features: ["]
        feats = list(self.feats) + list(extra)
        if only_bodies is not None:
            for i, dr in slots.items():
                feats[i] = dr
                suppress = suppress - {i}
        for i, f in enumerate(feats):
            sup = f["suppressed"] or i in suppress
            tgt = "None" if f["target"] is None else f"Some({f['target']})"
            parts = [f"name: {q(f['name'])}", f"suppressed: {str(sup).lower()}", f"target: {tgt}",
                     f"kind: {f['kind']}"]
            if f["exprs"]:
                parts.append("exprs: {" + ", ".join(f"{q(k)}: {q(v)}" for k, v in sorted(f["exprs"].items())) + "}")
            if f["color"] is not None:
                parts.append(f"color: Some(({', '.join(num(c) for c in f['color'])}))")
            if f["body"]:
                parts.append(f"body_name: Some({q(f['body'])})")
            out.append("        (" + ", ".join(parts) + "),")
        out.append("    ],")
        out.append(f"    marker: {len(feats)},")
        if self.params:
            out.append("    parameters: [")
            for name, e, qty, c in self.params:
                out.append(f"        (name: {q(name)}, expression: {q(e)}, quantity: {qty}, comment: {q(c)}),")
            out.append("    ],")
        out.append(")")
        return "\n".join(out) + "\n"

    def write(self, path, **kw):
        with open(path, "w") as fh:
            fh.write(self.ron(**kw))
        return path
