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


def _wedge(x, y, half, reach, depth, bevel, side):
    """A flared pen lift with one long edge and two small chisel cuts."""
    reach *= side
    tip = side * half
    outline = pathops.Path()
    outline.moveTo(x - tip, y)
    outline.lineTo(x + tip + reach - bevel, y)
    outline.lineTo(x + tip + reach, y + math.copysign(bevel, depth))
    outline.lineTo(x, y + depth)
    outline.close()
    return outline


def _stroke(p, weight, bar, terms):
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
    elif len(parts) == 1 and len(parts[0]) == 1 and start[0] == current[0]:
        # Give short dots (including the diaeresis) flat diamond facets.
        x, y = start
        height = current[1] - y
        if 24 <= height <= 100:
            cut = min(height * 0.45, weight / 4 + terms["bevel"])
            dot = pathops.Path()
            dot.moveTo(x - weight / 2, y + cut)
            dot.lineTo(x, y)
            dot.lineTo(x + weight / 2, y + cut)
            dot.lineTo(x + weight / 2, current[1] - cut)
            dot.lineTo(x, current[1])
            dot.lineTo(x - weight / 2, current[1] - cut)
            dot.close()
            return dot
    expanded = path.transform(scaleY=weight / bar)
    expanded.stroke(weight, pathops.LineCap.BUTT_CAP, pathops.LineJoin.MITER_JOIN, 2.6)
    ink = pathops.simplify(expanded.transform(scaleY=bar / weight))
    # Flat ends on long, upright strokes carry the same pen lift as the
    # capitals. Leave short marks, cross strokes and enclosed joins alone.
    if start != current and terms["serif_height"] and terms["serif_width"]:
        tail = [p["start"]] + [point for segment in parts for point in segment]
        reach = min(terms["serif_width"] * 0.72, weight / 2)
        depth = min(terms["serif_height"] * 2.3, weight)
        bevel = min(terms["bevel"], depth / 3, reach / 2)
        for (x, y), (nx, ny) in ((start, tail[1]), (current, tail[-2])):
            dx, dy = nx - x, ny - y
            if abs(dy) < 220 or abs(dx) > abs(dy) or 15 < y < 460:
                continue
            side = (-1 if dx > 0 else 1) if dx else (1 if dy > 0 else -1)
            end = _wedge(x, y, weight / 2, reach, math.copysign(depth, dy), bevel, side)
            ink = pathops.op(ink, end, pathops.PathOp.UNION)
    return ink


def _cubic(p, weight, bar):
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
        # Scale the offset along Y so R and S grow by the same amount
        # vertically as a horizontal bar when the weight increases.
        ratio = max(0.25, min(1, abs(bar - 54) / abs(delta)))
        border = simple.transform(scaleY=1 / ratio)
        border.stroke(
            abs(delta), pathops.LineCap.BUTT_CAP, pathops.LineJoin.BEVEL_JOIN, 1
        )
        op = pathops.PathOp.UNION if delta > 0 else pathops.PathOp.DIFFERENCE
        simple = pathops.op(simple, border.transform(scaleY=ratio), op)
    return simple


def _ellipse(cx, cy, rx, ry, facet=0):
    if min(rx, ry) < 1:
        raise ValueError("collapsed ring")
    path = pathops.Path()
    x, y = rx * 0.55228475, ry * 0.55228475
    # Shortened tangents and angled shoulders give the inner contour
    # diagonal broad-nib stress without changing its cardinal extrema.
    shoulder = facet * ry
    x *= 1 - facet
    path.moveTo(cx + rx, cy)
    path.cubicTo(cx + rx, cy + y, cx + x, cy + ry - shoulder, cx, cy + ry)
    path.cubicTo(cx - x, cy + ry, cx - rx, cy + y, cx - rx, cy)
    path.cubicTo(cx - rx, cy - y, cx - x, cy - ry + shoulder, cx, cy - ry)
    path.cubicTo(cx + x, cy - ry, cx + rx, cy - y, cx + rx, cy)
    path.close()
    return path


# Canonical punctuation equivalents share carving jitter in both editors and builds.
_CARVE_ALIASES = {"uni037E": "semicolon", "anoteleia": "periodcentered"}


def _noise(seed, glyph_id, *indices):
    keys = (_CARVE_ALIASES.get(glyph_id, glyph_id), *indices)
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
    terms = style["terminals"]
    if kind == "stroke":
        return _stroke(p, weight, bar, terms)
    if kind == "cubic":
        return _cubic(p, weight, bar)
    for key in _FIELDS[kind]:
        _number(p[key])
    if kind == "ring":
        cx, cy, rx, ry = p["cx"], p["cy"], p["rx"], p["ry"]
        facet = min(0.24, terms["bevel"] / 60)
        return pathops.op(
            _ellipse(cx, cy, rx, ry, facet * 0.45),
            _ellipse(cx, cy, rx - weight, ry - bar, facet),
            pathops.PathOp.DIFFERENCE,
        )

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
        # Align outer bars to the cap line or baseline. The inner edges
        # flare toward the body, so a terminal cannot increase cap height.
        # The starter's outer bar centers have 27 units of clearance.
        # Anchor their outer edge as the style changes, preserving manual moves.
        cap = style["metrics"]["cap_height"]
        top, bottom = abs(y - cap) < 60, abs(y) < 60
        y += (top - bottom) * (27 - bar / 2)
        hi, lo = y + bar / 2, y - bar / 2
        flare = min(terms["serif_width"], bar, (x1 - x0) / 4)
        up = 0 if top else flare if bottom else flare / 2
        down = 0 if bottom else flare if top else flare / 2
        points = [
            (x0, lo - down),
            (x0 + flare, lo),
            (x1 - flare, lo),
            (x1, lo - down),
            (x1, hi + up),
            (x1 - flare, hi),
            (x0 + flare, hi),
            (x0, hi + up),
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
    if kind == "diagonal" and min(y0, y1) == 0 and abs(dy) >= abs(dx):
        foot = x0 if y0 == 0 else x1
        width = min(terms["serif_width"], x)
        height = min(terms["serif_height"] * 2, abs(dy) / 3)
        if width and height:
            direction = -1 if dx * dy > 0 else 1
            bevel = min(terms["bevel"], width / 2, height / 3)
            end = _wedge(foot, 0, x, width, height, bevel, direction)
            path = pathops.op(path, end, pathops.PathOp.UNION)
    return path


def bearings(record, style):
    """Reduce optical white around round and diagonal lowercase edges."""
    import unicodedata

    code = record.get("unicode")
    letter = unicodedata.normalize("NFD", chr(code))[0] if code else ""
    spacing = style["spacing"]

    def edge(amount, rounded):
        if letter and letter in rounded:
            return max(0, amount - 10)
        if letter and letter in "vwxy":
            return max(0, amount - 7)
        return amount

    return edge(spacing["left_sb"], "acdegoq"), edge(spacing["right_sb"], "bceop")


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
    lsb, rsb = bearings(record, style)
    offset = (1, 0, 0, 1, lsb - left, shift)
    ink.draw(TransformPen(RoundingPen(glyph.getPen()), offset))
    # Boolean operations can round two adjacent points onto the same grid cell.
    for contour in glyph:
        for i in reversed(range(len(contour))):
            point, previous = contour[i], contour[i - 1]
            if point.type == "line" and (point.x, point.y) == (previous.x, previous.y):
                del contour[i]
        if len(contour) < 3:
            raise ValueError("Contour collapsed during grid fitting")
    glyph.width = round(right - left + lsb + rsb + spacing["tracking"])
