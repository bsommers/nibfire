"""Bounded design reviews. Candidate builds never replace project sources."""

import json
import re
from dataclasses import dataclass
from io import BytesIO

import uharfbuzz as hb
from PIL import ImageOps

from . import edits, engine, source
from .errors import ForgeError


@dataclass
class Review:
    data: dict
    images: tuple[bytes, ...] = ()


def _check(condition, message):
    if not condition:
        raise ForgeError("INVALID_ARGUMENT", message)


def _identifier(name):
    _check(re.fullmatch(r"[a-zA-Z0-9_.-]{1,64}", name), "Expected a glyph ID")


def _bounded(value, limit):
    # Count encoded chunks rather than joining arbitrarily large nested inputs.
    total = 0
    try:
        for part in json.JSONEncoder(allow_nan=False).iterencode(value):
            total += len(part)
            if total > limit:
                raise ForgeError("LIMIT_EXCEEDED", f"Review data exceeds {limit} bytes")
    except (ValueError, RecursionError) as exc:
        raise ForgeError("INVALID_ARGUMENT", "Invalid review data") from exc


def inspect_source(workspace, project, glyph_id, revision):
    _identifier(glyph_id)
    current, document, styles = source.load(workspace.root, project)
    if current != revision:
        raise ForgeError("STALE_REVISION", "Inspect the current project first")
    glyph = next((r for r in document["glyphs"] if r["id"] == glyph_id), None)
    if glyph is None:
        raise ForgeError("NOT_FOUND", "No drawing for that glyph ID")
    code = glyph["unicode"]
    pairs = {
        pair: amount
        for pair, amount in document.get("kerning", {}).items()
        if code is not None and chr(code) in pair
    }

    data = {
        "project": project,
        "revision": revision,
        "anchors": engine.anchor_positions(document, styles).get(glyph_id, {}),
        "upm": document["upm"],
        "glyph": glyph,
        "styles": styles,
        "kerning": pairs,
    }
    _bounded(data, 64 * 1024)
    return Review(data)


def propose_change(workspace, project, revision, changes):
    _bounded(changes, 32 * 1024)
    proposal = workspace.propose_change(project, revision, changes)
    _bounded(proposal.diff, 64 * 1024)
    return proposal


def propose_glyph(workspace, project, revision, target_id, primitives):
    _identifier(target_id)
    _check(1 <= len(primitives) <= 64, "Supply 1 to 64 drawing primitives")
    return propose_change(
        workspace,
        project,
        revision,
        [{"path": f"/drawing/{target_id}", "value": primitives}],
    )


def _sample(text, size):
    _check(
        1 <= len(text) <= 24 and text.strip(), "Use 1 to 24 characters with visible ink"
    )
    _check(14 <= size <= 96, "Use 14 to 96 pixels")


def _measure(data, text, size):
    """Use positioned ink bounds. A negative gap alone cannot prove a collision."""
    font = hb.Font(hb.Face(data))
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(font, buffer)
    pen = 0
    previous = None
    gaps = []
    for item, pos in zip(buffer.glyph_infos, buffer.glyph_positions, strict=True):
        box = font.get_glyph_extents(item.codepoint)
        char = text[item.cluster]
        if box and box.width and char != " ":
            left = pen + pos.x_offset + box.x_bearing
            if previous:
                letter, right = previous
                gaps.append((left - right, letter + char))
            previous = char, left + box.width
        else:
            previous = None
        pen += pos.x_advance
    if not 0 < pen * size / font.face.upem <= 4096:
        raise ForgeError("LIMIT_EXCEEDED", "Reduce proof size or sample length")
    return pen, gaps


def _proof(root, build_id, text, size):
    from .quality import render

    data, report = engine.read_build(root, build_id)
    engine.shape_text(data, text, report.coverage)
    advance, gaps = _measure(data, text, size)
    image = render(data, text, size)
    ink = ImageOps.invert(image.convert("L"))
    box = ink.getbbox()
    engine.require(box is not None, "No visible ink in proof")
    area = sum(level * count for level, count in enumerate(ink.histogram())) / 255
    metrics = {
        "advance_units": advance,
        "ink_width_px": box[2] - box[0],
        "ink_height_px": box[3] - box[1],
        "ink_area_px2": round(area, 2),
        "min_gap_units": min(gaps)[0] if gaps else None,
        "max_gap_units": max(gaps)[0] if gaps else None,
    }
    notes = []
    if gaps:
        narrow, wide = min(gaps), max(gaps)
        if narrow[0] == wide[0]:
            notes.append(
                f"Inspect {narrow[1]!r} at {size}px. The measured gaps are all "
                f"{narrow[0]} units. Compare straight and round neighbors before "
                "adjusting sidebearings globally."
            )
        else:
            notes.append(
                f"Inspect {narrow[1]!r} at {size}px. Its ink boxes have the smallest "
                f"horizontal gap ({narrow[0]} units). Compare it with {wide[1]!r} "
                f"({wide[0]} units) before adjusting pair spacing."
            )
        if narrow[0] <= 0:
            notes.append(
                "Check the touching or overlapping bounds at 96px. If strokes touch, increase pair spacing."
            )
        elif narrow[0] * size < 1000:
            notes.append(
                f"The {narrow[1]!r} gap is under one pixel here. Try a wider pair and compare at the same size."
            )
    else:
        notes.append(
            "Proof repeated letters without spaces to measure neighboring ink gaps."
        )
    if any(char in text for char in "AORaopqd"):
        notes.append(
            "Check enclosed counters at 14px. If they fill in, try a narrower stem on this cut."
        )
    output = BytesIO()
    image.save(output, format="PNG")
    png = output.getvalue()
    if len(png) > 512 * 1024:
        raise ForgeError("LIMIT_EXCEEDED", "Reduce preview size")
    return {"build_id": build_id, "metrics": metrics, "critique": notes}, png


def preview_png(workspace, build_id, text, size):
    _sample(text, size)
    result, png = _proof(workspace.root, build_id, text, size)
    return Review({**result, "text": text, "size": size}, (png,))


def critique_design(workspace, build_id, text, size):
    proof = preview_png(workspace, build_id, text, size)
    return Review(proof.data)


def compare_candidates(workspace, project, revision, style, candidates, text, size):
    """Validate all three independent patches before spending any compiler time."""
    _sample(text, size)
    _check(len(candidates) == 3, "Supply exactly three independent change lists")
    _bounded(candidates, 64 * 1024)
    prepared = {}
    for changes in candidates:
        proposal = propose_change(workspace, project, revision, changes)
        _check(
            style in proposal.affected_styles,
            "Change does not affect the requested cut",
        )
        updated, document, styles = edits.preview(
            workspace.root, project, revision, changes
        )
        _check(updated not in prepared, "Candidates must represent distinct revisions")
        prepared[updated] = (document, styles[style], proposal.diff)

    results, images = [], []
    for index, (updated, (document, recipe, diff)) in enumerate(prepared.items(), 1):
        build = engine.compile_cut(
            workspace.root, project, style, updated, document, recipe
        )
        proof, png = _proof(workspace.root, build.build_id, text, size)
        results.append(dict(index=index, preview_revision=updated, diff=diff, **proof))
        images.append(png)
    return Review(
        {
            "project": project,
            "revision": revision,
            "style": style,
            "text": text,
            "size": size,
            "candidates": results,
        },
        tuple(images),
    )
