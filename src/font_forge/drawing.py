"""Editable control letters and their deterministic outline expansion."""

import hashlib
import math
import re

import pathops
from fontTools.pens.roundingPen import RoundingPen
from fontTools.pens.transformPen import TransformPen


def _stem(name, x):
    return {"id": name, "type": "stem", "x": x, "y0": 0, "y1": 700}


def _bar(name, x0, x1, y):
    return {"id": name, "type": "bar", "x0": x0, "x1": x1, "y": y}


def _diagonal(name, x0, y0, x1, y1):
    return {"id": name, "type": "diagonal", "x0": x0, "y0": y0, "x1": x1, "y1": y1}


def _curve(name, start, *segments, hole=False):
    return {
        "id": name,
        "type": "cubic",
        "start": start,
        "segments": list(segments),
        "hole": hole,
    }


def starter():
    """Return fresh JSON-compatible source. Cubic contours use Text weights."""
    letters = {
        "H": [_stem("left", 110), _stem("right", 510), _bar("bridge", 110, 510, 336)],
        "O": [
            {"id": "bowl", "type": "ring", "cx": 320, "cy": 350, "rx": 293, "ry": 362}
        ],
        "E": [
            _stem("spine", 100),
            _bar("crown", 100, 485, 673),
            _bar("tongue", 100, 414, 353),
            _bar("foot", 100, 500, 27),
        ],
        "N": [
            _stem("left", 100),
            _stem("right", 530),
            _diagonal("bridge", 100, 680, 530, 20),
        ],
        "A": [
            _diagonal("left", 62, 0, 323, 700),
            _diagonal("right", 323, 700, 584, 0),
            _bar("bridge", 148, 498, 233),
        ],
        "R": [
            _stem("spine", 100),
            _curve(
                "bowl",
                [100, 700],
                [[261, 700], [534, 741], [534, 511]],
                [[534, 340], [380, 301], [100, 301]],
                [[100, 434], [100, 567], [100, 700]],
            ),
            _curve(
                "counter",
                [134, 646],
                [[294, 646], [459, 665], [459, 504]],
                [[459, 378], [337, 355], [134, 355]],
                [[134, 452], [134, 549], [134, 646]],
                hole=True,
            ),
            _diagonal("leg", 321, 331, 553, 0),
        ],
        "T": [_stem("spine", 302), _bar("crown", 26, 578, 673)],
        "S": [
            _curve(
                "ribbon",
                [464, 638],
                [[368, 740], [61, 755], [61, 525]],
                [[61, 304], [428, 364], [428, 173]],
                [[428, 22], [183, -4], [66, 152]],
                [[56, 134], [43, 111], [31, 91]],
                [[146, -47], [499, -67], [499, 185]],
                [[499, 424], [132, 363], [132, 535]],
                [[132, 663], [324, 710], [432, 576]],
                [[443, 597], [453, 617], [464, 638]],
            ),
        ],
    }
    glyphs = [
        {"id": name, "unicode": ord(name), "primitives": parts}
        for name, parts in letters.items()
    ]
    return {"schema": 1, "upm": 1000, "glyphs": glyphs}


_FIELDS = {
    "stem": {"x", "y0", "y1"},
    "bar": {"x0", "x1", "y"},
    "diagonal": {"x0", "y0", "x1", "y1"},
    "ring": {"cx", "cy", "rx", "ry"},
    "stroke": {"start", "segments"},
    "cubic": {"start", "segments", "hole"},
}


def _number(value):
    if type(value) not in (int, float) or not -4096 <= value <= 4096:
        raise ValueError("expected a finite coordinate in [-4096, 4096]")
    return value


def _point(pair):
    if not isinstance(pair, list) or len(pair) != 2:
        raise ValueError("expected [x, y]")
    return tuple(map(_number, pair))


def _stroke(p, weight, bar):
    """Stroke in a scaled design space to give curved letters consistent contrast."""
    parts = p["segments"]
    if not isinstance(parts, list) or not 1 <= len(parts) <= 128:
        raise ValueError("expected 1 to 128 segments")
    path = pathops.Path()
    start = current = _point(p["start"])
    path.moveTo(*start)
    for segment in parts:
        if not isinstance(segment, list) or len(segment) not in (1, 3):
            raise ValueError("expected a line or cubic segment")
        points = [_point(point) for point in segment]
        if all(point == current for point in points):
            raise ValueError("empty segment")
        if len(points) == 1:
            path.lineTo(*points[0])
        else:
            path.cubicTo(*points[0], *points[1], *points[2])
        current = points[-1]
    if current == start:
        path.close()
    expanded = path.transform(scaleY=weight / bar)
    expanded.stroke(weight, pathops.LineCap.BUTT_CAP, pathops.LineJoin.MITER_JOIN, 2.6)
    return pathops.simplify(expanded.transform(scaleY=bar / weight))


def _cubic(p, weight):
    segments = p["segments"]
    if (
        type(p["hole"]) is not bool
        or not isinstance(segments, list)
        or not 1 <= len(segments) <= 128
    ):
        raise ValueError("expected a hole flag and 1 to 128 segments")
    path = pathops.Path()
    start = previous = _point(p["start"])
    path.moveTo(*start)
    for triple in segments:
        if not isinstance(triple, list) or len(triple) != 3:
            raise ValueError("expected two controls and an endpoint")
        first, second, end = map(_point, triple)
        if previous == first == second == end:
            raise ValueError("degenerate cubic")
        path.cubicTo(*first, *second, *end)
        previous = end
    if previous != start:
        raise ValueError("open cubic")
    path.close()
    simple = pathops.simplify(path)
    if len(simple) != 1 or not math.isclose(simple.area, path.area, abs_tol=0.1):
        raise ValueError("invalid cubic contour")
    # A symmetric offset preserves the center of the original stroke.
    delta = (weight - 68) * (-1 if p["hole"] else 1)
    if delta:
        border = pathops.Path(simple)
        border.stroke(
            abs(delta), pathops.LineCap.BUTT_CAP, pathops.LineJoin.BEVEL_JOIN, 1
        )
        op = pathops.PathOp.UNION if delta > 0 else pathops.PathOp.DIFFERENCE
        simple = pathops.op(simple, border, op)
    return simple


def _ellipse(cx, cy, rx, ry):
    if min(rx, ry) < 1:
        raise ValueError("collapsed ring")
    path = pathops.Path()
    x, y = rx * 0.55228475, ry * 0.55228475
    path.moveTo(cx + rx, cy)
    path.cubicTo(cx + rx, cy + y, cx + x, cy + ry, cx, cy + ry)
    path.cubicTo(cx - x, cy + ry, cx - rx, cy + y, cx - rx, cy)
    path.cubicTo(cx - rx, cy - y, cx - x, cy - ry, cx, cy - ry)
    path.cubicTo(cx + x, cy - ry, cx + rx, cy - y, cx + rx, cy)
    path.close()
    return path


def _noise(seed, *keys):
    data = repr((seed, keys)).encode("utf-8")
    return int.from_bytes(hashlib.sha256(data).digest()[:2], "big") / 32767.5 - 1


def _expand(p, style, name):
    kind = p.get("type")
    if not isinstance(kind, str) or kind not in _FIELDS:
        raise ValueError("unknown primitive type")
    if set(p) != _FIELDS[kind] | {"id", "type"}:
        raise ValueError(f"invalid fields for {kind}")
    weight = style["stroke"]["stem_width"]
    bar = style["stroke"]["bar_width"]
    if kind == "stroke":
        return _stroke(p, weight, bar)
    if kind == "cubic":
        return _cubic(p, weight)
    for key in _FIELDS[kind]:
        _number(p[key])
    if kind == "ring":
        cx, cy, rx, ry = p["cx"], p["cy"], p["rx"], p["ry"]
        return pathops.op(
            _ellipse(cx, cy, rx, ry),
            _ellipse(cx, cy, rx - weight, ry - bar),
            pathops.PathOp.DIFFERENCE,
        )

    terms = style["terminals"]
    if kind == "stem":
        x, lo, hi = p["x"], p["y0"], p["y1"]
        if hi <= lo:
            raise ValueError("invalid stem height")
        left_edge, r = x - weight / 2, x + weight / 2
        w = terms["serif_width"]
        h = min(terms["serif_height"], (hi - lo) / 3)
        b = min(terms["bevel"], h / 2, w / 2)
        points = [
            (left_edge - w + b, lo),
            (r + w - b, lo),
            (r + w, lo + b),
            (r, lo + h),
            (r, hi - h),
            (r + w, hi - b),
            (r + w - b, hi),
            (left_edge - w + b, hi),
            (left_edge - w, hi - b),
            (left_edge, hi - h),
            (left_edge, lo + h),
            (left_edge - w, lo + b),
        ]
    elif kind == "bar":
        x0, x1, y = p["x0"], p["x1"], p["y"]
        if x0 >= x1:
            raise ValueError("invalid bar width")
        points = [
            (x0, y - bar / 2),
            (x1, y - bar / 2),
            (x1, y + bar / 2),
            (x0, y + bar / 2),
        ]
    else:
        x0, x1, y0, y1 = p["x0"], p["x1"], p["y0"], p["y1"]
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy)
        if length < 1:
            raise ValueError("degenerate diagonal")
        # Cut steep strokes parallel to the baseline.
        if abs(dy) >= abs(dx):
            x, y = weight * length / (2 * abs(dy)), 0
        else:
            x, y = -weight * dy / (2 * length), weight * dx / (2 * length)
        points = [
            (x0 - x, y0 - y),
            (x0 + x, y0 + y),
            (x1 + x, y1 + y),
            (x1 - x, y1 - y),
        ]
    path = pathops.Path()
    carve = style["carve"]
    for i, point in enumerate(dict.fromkeys(points)):
        coords = [
            v + carve["edge_roughness"] * _noise(carve["seed"], name, p["id"], i, j)
            for j, v in enumerate(point)
        ]
        (path.lineTo if i else path.moveTo)(*coords)
    path.close()
    return path


def draw(glyph, record, style):
    """Resolve overlapping strokes and cut holes before assigning side bearings."""
    parts = record["primitives"]
    if not isinstance(parts, list) or not 1 <= len(parts) <= 256:
        raise ValueError("expected 1 to 256 primitives")
    ink, holes, seen = pathops.Path(), [], set()
    for index, p in enumerate(parts):
        try:
            if not isinstance(p, dict) or not isinstance(p.get("id"), str):
                raise TypeError("expected a primitive with an ID")
            if not re.fullmatch(r"[a-zA-Z0-9_.-]{1,64}", p["id"]) or p["id"] in seen:
                raise ValueError("invalid or duplicate primitive ID")
            seen.add(p["id"])
            shape = _expand(p, style, record["id"])
            if shape.area < 1:
                raise ValueError("empty primitive")
            if p.get("hole"):
                holes.append(shape)
            else:
                ink = pathops.op(ink, shape, pathops.PathOp.UNION)
        except (TypeError, ValueError, pathops.PathOpsError) as exc:
            raise ValueError(f"{record['id']} primitive {index}: {exc}") from exc
    for hole in holes:
        previous = len(ink)
        ink = pathops.op(ink, hole, pathops.PathOp.DIFFERENCE)
        if len(ink) != previous + 1:
            raise ValueError("hole must fit inside ink")
    if ink.area < 1:
        raise ValueError("empty glyph")
    spacing, carve = style["spacing"], style["carve"]
    left, _, right, _ = ink.bounds
    shift = carve["baseline_jitter"] * _noise(carve["seed"], record["id"])
    offset = (1, 0, 0, 1, spacing["left_sb"] - left, shift)
    ink.draw(TransformPen(RoundingPen(glyph.getPen()), offset))
    glyph.width = round(
        right - left + spacing["left_sb"] + spacing["right_sb"] + spacing["tracking"]
    )
