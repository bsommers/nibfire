"""Local, revision-checked edits. One source file per transaction."""

import hashlib
import json
import math
import os
import re
import secrets
from dataclasses import dataclass

import yaml

from . import marks, source
from .characters import repertoire
from .engine import make_ufo
from .errors import ForgeError


@dataclass(frozen=True)
class Proposal:
    project: str
    revision: str
    diff: list
    affected_styles: list


@dataclass(frozen=True)
class Edit:
    project: str
    revision: str
    undo_reference: str


def _check(condition, reason):
    if not condition:
        raise ForgeError("INVALID_ARGUMENT", reason)


def _current(fd, revision):
    current, glyphs, styles = source._snapshot(fd)
    if current != revision:
        raise ForgeError("STALE_REVISION", "Inspect and review the current revision")
    return glyphs, styles


def _coordinate(part, field, indices):
    _check(part.get("type") in ("cubic", "stroke"), "Expected a curve or stroke")
    _check(
        (field == "start" and len(indices) == 1)
        or (field == "segments" and len(indices) == 3),
        "Expected a start or segment coordinate",
    )
    row = part.get(field)
    for index in indices[:-1]:
        _check(
            isinstance(row, list)
            and re.fullmatch(r"0|[1-9][0-9]{0,2}", index)
            and int(index) < len(row),
            "Invalid segment or point index",
        )
        row = row[int(index)]
    _check(
        isinstance(row, list) and len(row) == 2 and indices[-1] in ("0", "1"),
        "Expected coordinate 0 or 1",
    )
    return "glyphs", row, int(indices[-1])


def _whole_drawing(glyphs, name, field):
    record = next((r for r in glyphs["glyphs"] if r["id"] == name), None)
    if record is None:
        codes = repertoire()
        _check(name in codes, "Use a glyph ID in the supported repertoire")
        record = {"id": name, "unicode": codes[name], "primitives": []}
        glyphs["glyphs"].append(record)
    record.setdefault(field, [])
    return "glyphs", record, field


def _target(path, glyphs, styles):
    _check(
        isinstance(path, str) and path.startswith("/") and len(path) <= 160,
        "Invalid edit path",
    )
    parts = path[1:].split("/")
    if len(parts) == 2 and parts[0] in ("drawing", "components"):
        field = "primitives" if parts[0] == "drawing" else "components"
        return _whole_drawing(glyphs, parts[1], field)
    if len(parts) == 3 and parts[0] == "anchors":
        _, name, side = parts
        record = next((g for g in glyphs["glyphs"] if g["id"] == name), None)
        _check(
            record is not None and side in marks.anchor_names(record),
            "Unknown glyph or anchor",
        )
        return "glyphs", record, side
    if len(parts) == 2 and parts[0] == "kerning":
        return "glyphs", glyphs.get("kerning"), parts[1]
    if len(parts) == 3 and parts[0] in styles:
        cut, group, field = parts
        return cut, styles[cut].get(group), field
    if len(parts) >= 4 and parts[0] == "glyphs":
        _, name, primitive, field, *indices = parts
        for glyph in glyphs["glyphs"]:
            if glyph["id"] == name:
                for part in glyph["primitives"]:
                    if part["id"] == primitive:
                        if indices:
                            return _coordinate(part, field, indices)
                        return "glyphs", part, field
    raise ForgeError("INVALID_ARGUMENT", "Unknown edit path")


def _validate(glyphs, styles):
    updated = source._revision(glyphs, styles)
    for style in styles.values():
        make_ufo(glyphs, style)
    return updated


def _prepare(fd, project, revision, changes):
    glyphs, styles = _current(fd, revision)
    _check(
        isinstance(changes, list) and 1 <= len(changes) <= 64,
        "Expected 1 to 64 changes",
    )
    paths, diff = set(), []
    drawings, scalar_edits = set(), set()
    target = None
    for item in changes:
        _check(
            isinstance(item, dict) and item.keys() == {"path", "value"},
            "Expected path and value",
        )
        path, value = item["path"], item["value"]
        _check(isinstance(path, str), "Expected a path")
        if path.startswith("/drawing/"):
            drawings.add(path.split("/")[2])
        elif path.startswith("/glyphs/"):
            scalar_edits.add(path.split("/")[2])
        _check(
            drawings.isdisjoint(scalar_edits),
            "Cannot replace and patch the same drawing",
        )
        key, row, field = _target(path, glyphs, styles)
        _check(target in (None, key), "Only one file can change per review")
        target = key
        _check(path not in paths, "Duplicate path")
        paths.add(path)
        if path.startswith("/anchors/"):
            _check(
                value is None or marks.valid_position(value),
                "Expected [x, y] integers within -4096..4096 or null",
            )
            positions = row.setdefault("anchors", {})
            old = positions.get(field)
            _check(old != value, "Change must differ from current value")
            if value is None:
                del positions[field]
                if not positions:
                    del row["anchors"]
            else:
                positions[field] = value.copy()
            diff.append({"path": path, "old": old, "value": positions.get(field)})
            continue
        if path.startswith(("/drawing/", "/components/")):
            _check(isinstance(value, list), "Expected an array")
            # Normalize to ordinary JSON values and detach mutable caller data.
            try:
                raw = json.dumps(value, allow_nan=False).encode()
            except (TypeError, ValueError, RecursionError) as exc:
                raise ForgeError(
                    "INVALID_ARGUMENT", "Expected JSON drawing data"
                ) from exc
            _check(len(raw) <= source._MAX_BYTES, "Drawing exceeds 1 MiB")
            value = source._parse("glyphs.json", raw)
        else:
            _check(
                (isinstance(row, list) or (isinstance(row, dict) and field in row))
                and type(row[field]) in (int, float),
                "Expected an existing numeric field",
            )
            _check(
                type(value) in (int, float)
                and abs(value) <= 2**32
                and math.isfinite(value),
                "Expected a finite number",
            )
        _check(row[field] != value, "Change must differ from current value")
        diff.append({"path": path, "old": row[field], "value": value})
        row[field] = value

    if target == "glyphs":
        filename = "glyphs.json"
        text = json.dumps(glyphs, indent=2) + "\n"
        affected = list(styles)
    else:
        filename = target + ".yaml"
        text = yaml.safe_dump(styles[target], sort_keys=False)
        affected = [target]
    payload = text.encode()
    if len(payload) > source._MAX_BYTES:
        raise ForgeError("LIMIT_EXCEEDED", "Result would exceed 1 MiB")
    updated = _validate(glyphs, styles)
    return (
        Proposal(project, revision, diff, affected),
        (updated, glyphs, styles),
        filename,
        payload,
    )


def preview(root, project, revision, changes):
    """Return a validated proposed snapshot without writing source or history."""
    with source._project(root, project) as fd:
        return _prepare(fd, project, revision, changes)[1]


def propose_change(root, project, revision, changes):
    with source._project(root, project) as fd:
        return _prepare(fd, project, revision, changes)[0]


def _replace(fd, name, data):
    temporary = ".forge-" + secrets.token_hex(16)
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW
    stream = os.fdopen(os.open(temporary, flags, 0o600, dir_fd=fd), "wb")
    try:
        with stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, name, src_dir_fd=fd, dst_dir_fd=fd)
    except BaseException:
        os.unlink(temporary, dir_fd=fd)
        raise
    os.fsync(fd)


def _valid_link(key):
    return isinstance(key, str) and (key == "" or re.fullmatch(r"[0-9a-f]{64}", key))


def _push(fd, node):
    digest = hashlib.sha256(node).hexdigest()
    _replace(fd, ".undo-node-" + digest, node)
    return digest


def _heads(fd, revision):
    """Choose the stack heads corresponding to the atomic source replacement."""
    try:
        raw = source._read_bytes(fd, ".undo-history", limit=2048)
    except FileNotFoundError:
        # v0.2 kept a single before-image keyed by the current revision.
        try:
            legacy = source._read_bytes(
                fd, ".undo-" + revision, limit=source._MAX_BYTES + 128
            )
        except FileNotFoundError:
            return {"undo": "", "redo": ""}
        fields = legacy.split(b"\n", 2)
        source._require(len(fields) == 3, "Invalid legacy undo entry")
        node = b"\n".join([fields[0], fields[1], b"", fields[2]])
        return {"undo": _push(fd, node), "redo": ""}
    index = source._parse("history.json", raw)
    source._require(isinstance(index, dict), "Invalid history index")
    heads = index.get(revision, {"undo": "", "redo": ""})
    source._require(
        isinstance(heads, dict)
        and heads.keys() == {"undo", "redo"}
        and all(_valid_link(key) for key in heads.values()),
        "Invalid history heads",
    )
    return heads


def _commit(
    fd, project, revision, updated, filename, payload, heads, *, pop=None, tail=""
):
    # Persistent linked stacks keep edit cost independent of the history length.
    push = "redo" if pop == "undo" else "undo"
    backup = source._read_bytes(fd, filename)
    node = f"{revision}\n{filename}\n{heads[push]}\n".encode() + backup
    next_heads = {push: _push(fd, node), pop or "redo": tail}

    # Either version can be present after an interruption. Sync both sets
    # of pointers first, then let the source rename select the active stack.
    journal = json.dumps({revision: heads, updated: next_heads}).encode()
    _replace(fd, ".undo-history", journal)
    _current(fd, revision)
    _replace(fd, filename, payload)
    return Edit(project, updated, revision)


def apply_change(root, project, revision, changes):
    """Apply exactly the reviewed changes and drop the current redo branch."""
    with source._project(root, project, write=True) as fd:
        _, (updated, _, _), filename, payload = _prepare(fd, project, revision, changes)
        return _commit(
            fd, project, revision, updated, filename, payload, _heads(fd, revision)
        )


def _move(root, project, revision, direction):
    with source._project(root, project, write=True) as fd:
        glyphs, styles = _current(fd, revision)
        heads = _heads(fd, revision)
        key = heads[direction]
        if not key:
            raise ForgeError("NOT_FOUND", f"No {direction} entry for this revision")
        node = source._read_bytes(
            fd, ".undo-node-" + key, limit=source._MAX_BYTES + 160
        )
        source._require(
            hashlib.sha256(node).hexdigest() == key, "History entry was modified"
        )
        parts = node.split(b"\n", 3)
        source._require(
            len(parts) == 4
            and parts[1] in (b"glyphs.json", b"text.yaml", b"display.yaml"),
            "Invalid history entry",
        )
        expected, name, link, payload = parts
        tail = link.decode("ascii", errors="replace")
        source._require(_valid_link(tail), "Invalid history link")
        if len(payload) > source._MAX_BYTES:
            raise ForgeError("LIMIT_EXCEEDED", "History payload too large")
        filename = name.decode()
        restored = source._parse(filename, payload)
        if filename == "glyphs.json":
            glyphs = restored
        else:
            styles[filename[:-5]] = restored
        updated = _validate(glyphs, styles)
        source._require(
            updated != revision and updated.encode() == expected,
            "History content does not match its revision",
        )
        return _commit(
            fd,
            project,
            revision,
            updated,
            filename,
            payload,
            heads,
            pop=direction,
            tail=tail,
        )


def undo(root, project, revision):
    return _move(root, project, revision, "undo")


def redo(root, project, revision):
    return _move(root, project, revision, "redo")
