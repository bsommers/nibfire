"""Local, revision-checked numeric edits. One source file per transaction."""

import json
import math
import os
import re
import secrets
from dataclasses import dataclass

import yaml

from . import source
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


def _target(path, glyphs, styles):
    _check(
        isinstance(path, str) and path.startswith("/") and len(path) <= 160,
        "Invalid edit path",
    )
    parts = path[1:].split("/")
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
    target = None
    for item in changes:
        _check(
            isinstance(item, dict) and item.keys() == {"path", "value"},
            "Expected path and value",
        )
        path, value = item["path"], item["value"]
        key, row, field = _target(path, glyphs, styles)
        _check(target in (None, key), "Only one file can change per review")
        target = key
        _check(path not in paths, "Duplicate path")
        paths.add(path)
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

    updated = _validate(glyphs, styles)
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
    return Proposal(project, revision, diff, affected), updated, filename, payload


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


def _commit(fd, project, revision, updated, filename, payload):
    # Write the before-image first. Only a matching revision can access it.
    backup = source._read_bytes(fd, filename)
    journal = f"{revision}\n{filename}\n".encode() + backup
    _replace(fd, ".undo-" + updated, journal)
    _current(fd, revision)
    _replace(fd, filename, payload)
    return Edit(project, updated, revision)


def apply_change(root, project, revision, changes):
    """Apply exactly the reviewed path/value pairs to a matching snapshot."""
    with source._project(root, project, write=True) as fd:
        _, updated, filename, payload = _prepare(fd, project, revision, changes)
        return _commit(fd, project, revision, updated, filename, payload)


def undo(root, project, revision):
    with source._project(root, project, write=True) as fd:
        glyphs, styles = _current(fd, revision)
        try:
            entry = source._read_bytes(
                fd, ".undo-" + revision, limit=source._MAX_BYTES + 128
            )
        except FileNotFoundError as exc:
            raise ForgeError("NOT_FOUND", "No undo entry for this revision") from exc
        parts = entry.split(b"\n", 2)
        if len(parts) != 3 or parts[1] not in (
            b"glyphs.json",
            b"text.yaml",
            b"display.yaml",
        ):
            raise ForgeError("INVALID_SOURCE", "Corrupt undo entry")
        expected, name, payload = parts
        if len(payload) > source._MAX_BYTES:
            raise ForgeError("LIMIT_EXCEEDED", "Undo payload too large")
        filename = name.decode()
        restored = source._parse(filename, payload)
        if filename == "glyphs.json":
            glyphs = restored
        else:
            styles[filename[:-5]] = restored
        updated = _validate(glyphs, styles)
        if updated.encode() != expected:
            raise ForgeError(
                "INVALID_SOURCE", "Undo content does not match its revision"
            )
        return _commit(fd, project, revision, updated, filename, payload)
