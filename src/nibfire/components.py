"""Materialize translated glyph references for the ordinary drawing pipeline."""

from .errors import ForgeError


def _require(condition, message):
    if not condition:
        raise ForgeError("INVALID_SOURCE", message)


def _translate(part, dx, dy, key):
    """Shift coordinates only. Radii and other dimensions stay unchanged."""
    translated = dict(part, id=key)
    for field, offset in (
        ("x", dx),
        ("x0", dx),
        ("x1", dx),
        ("cx", dx),
        ("y", dy),
        ("y0", dy),
        ("y1", dy),
        ("cy", dy),
    ):
        if field in part:
            value = part[field]
            _require(type(value) in (int, float), "Invalid component coordinate")
            translated[field] = value + offset
    if part.get("type") in ("stroke", "cubic"):

        def move(point):
            _require(
                isinstance(point, list)
                and len(point) == 2
                and all(type(n) in (int, float) for n in point),
                "Invalid component point",
            )
            return [point[0] + dx, point[1] + dy]

        translated["start"] = move(part.get("start"))
        segments = part.get("segments")
        _require(
            isinstance(segments, list)
            and len(segments) <= 128
            and all(isinstance(seg, list) and len(seg) in (1, 3) for seg in segments),
            "Invalid component segments",
        )
        translated["segments"] = [[move(pt) for pt in seg] for seg in segments]
    return translated


def resolve(document):
    """Expand components into a fresh drawing without mutating editable sources."""
    records = {record["id"]: record for record in document["glyphs"]}
    if not any("components" in record for record in records.values()):
        return document
    expanded = []
    budget = 65536

    def visit(name, stack, dx, dy):
        _require(name in records, f"Unknown component glyph {name}")
        _require(name not in stack, f"Circular component reference to {name}")
        _require(len(stack) <= 16, "Component nesting exceeds 16")
        record = records[name]
        for part in record["primitives"]:
            yield part, dx, dy
        references = record.get("components", [])
        _require(
            isinstance(references, list) and len(references) <= 32,
            f"Expected at most 32 components for {name}",
        )
        for ref in references:
            _require(
                isinstance(ref, dict)
                and ref.keys() == {"glyph", "dx", "dy"}
                and isinstance(ref["glyph"], str)
                and all(
                    type(ref[k]) is int and abs(ref[k]) <= 2000 for k in ("dx", "dy")
                ),
                f"Invalid component for {name}",
            )
            yield from visit(
                ref["glyph"], (*stack, name), dx + ref["dx"], dy + ref["dy"]
            )

    for name, record in records.items():
        native = record["primitives"]
        ids = {part["id"] for part in native}
        suffix = 0
        parts = []
        for i, (part, dx, dy) in enumerate(visit(name, (), 0, 0)):
            _require(i < 256, f"Too many expanded primitives for {name}")
            if i >= len(native):
                segments = part.get("segments", [])
                _require(isinstance(segments, list), "Invalid component segments")
                budget -= 1 + len(segments)
                _require(budget >= 0, "Too many expanded component segments")
                while f"component-{suffix}" in ids:
                    suffix += 1
                key = f"component-{suffix}"
                suffix += 1
                part = _translate(part, dx, dy, key)
            parts.append(part)
        _require(parts, f"Missing drawing for {name}")
        expanded.append({"id": name, "unicode": record["unicode"], "primitives": parts})
    return dict(document, glyphs=expanded)
