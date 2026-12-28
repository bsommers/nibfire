"""Read the editable v1 project format without following workspace links."""

import fcntl
import hashlib
import json
import os
import re
import stat
from contextlib import contextmanager
from pathlib import Path

import yaml

from . import marks
from .characters import extend, repertoire
from .components import resolve
from .errors import ForgeError
from .families import DEFAULT, FAMILIES, mythic_recipe
from .licensing import OFL, license_text, starter_rights

_MAX_BYTES = 1 << 20
_RESERVED = re.compile(r"con|prn|aux|nul|(?:com|lpt)[1-9]")
_STYLES = ("text", "display")


def _require(condition, message):
    if not condition:
        raise ForgeError("INVALID_SOURCE", message)


def _unique(pairs):
    result = {}
    for key, value in pairs:
        _require(
            isinstance(key, str) and key not in result, "Expected unique string keys"
        )
        result[key] = value
    return result


class _RecipeLoader(yaml.SafeLoader):
    """Constrain node types before constructing any Python values."""

    nodes = 0
    depth = 0

    def compose_node(self, parent, index):
        self.nodes += 1
        self.depth += 1
        if self.nodes > 128 or self.depth > 16:
            raise ForgeError("LIMIT_EXCEEDED", "Too many recipe entries")
        event = self.peek_event()
        _require(
            isinstance(event, (yaml.ScalarEvent, yaml.MappingStartEvent))
            and not event.anchor
            and not event.tag,
            "Only plain mappings and scalars are allowed",
        )
        node = super().compose_node(parent, index)
        self.depth -= 1
        return node

    def construct_mapping(self, node, deep=False):
        return _unique(self.construct_pairs(node, deep=deep))


def _validate_style(data):
    template = mythic_recipe("text")
    _require(
        isinstance(data, dict) and data.keys() == template.keys(),
        "Invalid style fields",
    )
    _require(
        type(data["schema"]) is int and data["schema"] == 1, "Expected style schema 1"
    )
    for field in ("family", "style"):
        name = data[field]
        _require(
            isinstance(name, str)
            and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9 -]{0,47}", name),
            f"Invalid {field}",
        )
    for group, defaults in template.items():
        if not isinstance(defaults, dict):
            continue
        fields = data[group]
        _require(
            isinstance(fields, dict) and fields.keys() == defaults.keys(),
            f"Invalid {group} fields",
        )
        for field, value in fields.items():
            low = -2000 if field == "descender" else 0
            high = {"seed": 2**32 - 1, "baseline_jitter": 50, "edge_roughness": 10}.get(
                field, 2000
            )
            types = (
                (int, float)
                if field in ("baseline_jitter", "edge_roughness")
                else (int,)
            )
            _require(
                type(value) in types and low <= value <= high,
                f"Invalid {group}.{field}",
            )
    m = data["metrics"]
    _require(
        m["descender"] < 0 < m["x_height"] <= m["cap_height"] <= m["ascender"],
        "Invalid vertical metrics",
    )
    _require(min(data["stroke"].values()) > 0, "Stroke widths must be positive")


def _validate_glyphs(data):
    _require(
        isinstance(data, dict)
        and data.keys() - {"kerning", "license", "family_id"}
        == {"schema", "upm", "glyphs"},
        "Invalid drawing fields",
    )
    _require(
        type(data["schema"]) is int and data["schema"] == 1, "Expected drawing schema 1"
    )
    _require(type(data["upm"]) is int and data["upm"] == 1000, "Expected 1000 UPM")
    _require(data.get("license", OFL) == OFL, "Unsupported font license")
    family = data.get("family_id", DEFAULT)
    _require(isinstance(family, str) and family in FAMILIES, "Unknown starter family")
    _require(family == DEFAULT or data.get("license") == OFL, "Missing starter license")
    records = data["glyphs"]
    remaining = repertoire()
    remaining["E.ss01"] = None
    required = set("HOENARTS")
    _require(
        isinstance(records, list) and len(required) <= len(records) <= len(remaining),
        "Expected pilot glyphs and optional extended repertoire",
    )
    for record in records:
        _require(
            isinstance(record, dict)
            and record.keys() - {"components", "anchors"}
            == {"id", "unicode", "primitives"},
            "Invalid glyph fields",
        )
        name, code, parts = record["id"], record["unicode"], record["primitives"]
        _require(
            isinstance(name, str) and name in remaining,
            "Invalid or duplicate pilot glyph ID",
        )
        _require(
            (code is None or type(code) is int) and code == remaining[name],
            f"Expected Unicode scalar for {name}",
        )
        if "anchors" in record:
            overrides = record["anchors"]
            _require(
                isinstance(overrides, dict)
                and bool(overrides)
                and overrides.keys() <= marks.anchor_names(record)
                and all(marks.valid_position(pos) for pos in overrides.values()),
                f"Invalid anchor overrides for {name}",
            )
        del remaining[name]
        _require(
            isinstance(parts, list)
            and len(parts) <= 256
            and (parts or record.get("components")),
            f"Invalid primitive count for {name}",
        )
        ids = set()
        for part in parts:
            key = part.get("id") if isinstance(part, dict) else None
            _require(
                isinstance(key, str)
                and re.fullmatch(r"[a-zA-Z0-9_.-]{1,64}", key)
                and key not in ids,
                f"Invalid or duplicate primitive ID for {name}",
            )
            ids.add(key)
    _require(required.isdisjoint(remaining), "Missing pilot glyph")
    resolve(data)
    covered = {chr(r["unicode"]) for r in records if r["unicode"] is not None}
    if any("anchors" in record for record in records):
        _require(
            not covered.isdisjoint(marks.CHARACTERS), "Anchors require combining marks"
        )
    pairs = data.get("kerning", {})
    _require(
        isinstance(pairs, dict) and len(pairs) <= 1024, "Expected a kerning mapping"
    )
    for pair, adjustment in pairs.items():
        _require(
            len(pair) == 2
            and set(pair) <= covered
            and type(adjustment) is int
            and -150 <= adjustment <= 150,
            "Invalid kerning pair or adjustment",
        )


@contextmanager
def _directory(parent, name):
    fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
    try:
        yield fd
    finally:
        os.close(fd)


@contextmanager
def _project(root, project, *, new=False, write=False):
    if (
        not isinstance(project, str)
        or not re.fullmatch(r"[a-z][a-z0-9-]{0,62}", project)
        or _RESERVED.fullmatch(project)
    ):
        raise ForgeError("INVALID_ARGUMENT", "Invalid project ID")
    try:
        with _directory(None, root) as workspace:
            if new:
                try:
                    os.mkdir("projects", dir_fd=workspace)
                except FileExistsError:
                    pass
            with _directory(workspace, "projects") as projects:
                if new:
                    if any(
                        entry.casefold() == project for entry in os.listdir(projects)
                    ):
                        raise ForgeError("ALREADY_EXISTS", "Project already exists")
                    os.mkdir(project, mode=0o700, dir_fd=projects)
                with _directory(projects, project) as fd:
                    fcntl.flock(fd, fcntl.LOCK_EX if new or write else fcntl.LOCK_SH)
                    yield fd
    except FileExistsError as exc:
        raise ForgeError("ALREADY_EXISTS", "Project already exists") from exc
    except FileNotFoundError as exc:
        raise ForgeError(
            "NOT_FOUND", "Workspace, project or source file missing"
        ) from exc
    except OSError as exc:
        raise ForgeError("ACCESS_DENIED", "Cannot safely access project files") from exc


def _read_bytes(fd, name, *, limit=_MAX_BYTES):
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(name, flags, dir_fd=fd), "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ForgeError(
                "ACCESS_DENIED", "Expected a single-link regular source file"
            )
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ForgeError("LIMIT_EXCEEDED", f"{name} exceeds 1 MiB")
    return raw


def _check_depth(text):
    depth = 0
    for token in re.finditer(r'"(?:[^"\\]|\\.)*"|[{}\[\]]', text):
        if token[0][0] in "{[":
            depth += 1
            if depth > 16:
                raise ForgeError("LIMIT_EXCEEDED", "JSON nesting limit exceeded")
        elif token[0][0] in "}]":
            depth -= 1


def _parse(name, raw):
    try:
        text = raw.decode("utf-8")
        if name.endswith(".yaml"):
            return yaml.load(text, Loader=_RecipeLoader)
        _check_depth(text)
        return json.loads(text, object_pairs_hook=_unique)
    except (ValueError, RecursionError, OverflowError, yaml.YAMLError) as exc:
        raise ForgeError("INVALID_SOURCE", f"Cannot parse {name}") from exc


def _snapshot(fd):
    try:
        os.stat("features.fea", dir_fd=fd, follow_symlinks=False)
    except FileNotFoundError:
        pass
    else:
        raise ForgeError("INVALID_SOURCE", "Feature sources are unsupported in v1")

    def read(name):
        return _parse(name, _read_bytes(fd, name))

    glyphs = read("glyphs.json")
    styles = {key: read(key + ".yaml") for key in _STYLES}
    return _revision(glyphs, styles), glyphs, styles


def _revision(glyphs, styles):
    _validate_glyphs(glyphs)
    for style in styles.values():
        _validate_style(style)
    names = {
        s["family"].replace(" ", "").casefold()
        + "-"
        + s["style"].replace(" ", "").casefold()
        for s in styles.values()
    }
    _require(len(names) == 2, "The two cuts need distinct names")
    try:
        canonical = json.dumps(
            [glyphs, styles], sort_keys=True, allow_nan=False, separators=(",", ":")
        )
    except (ValueError, RecursionError) as exc:
        raise ForgeError(
            "INVALID_SOURCE", "Invalid numeric value or excessive nesting"
        ) from exc
    return hashlib.sha256(canonical.encode()).hexdigest()


def create(root: Path, project: str, *, extended=False, family=DEFAULT):
    """Create an original starter project. Never reuse an existing directory."""
    if (
        not isinstance(family, str)
        or family not in FAMILIES
        or type(extended) is not bool
    ):
        raise ForgeError(
            "INVALID_ARGUMENT", "Choose a known family and boolean extended flag"
        )
    definition = FAMILIES[family]
    document = definition.drawings(extended)
    if extended:
        extend(document, family)
    document["license"] = OFL
    if family != DEFAULT:
        document["family_id"] = family
    styles = {key: definition.recipe(key) for key in _STYLES}
    revision = _revision(document, styles)
    with _project(root, project, new=True) as fd:
        files = {"glyphs.json": json.dumps(document, indent=2) + "\n"}
        for key, recipe in styles.items():
            files[key + ".yaml"] = yaml.safe_dump(recipe, sort_keys=False)
        files["OFL.txt"] = license_text(family).decode()
        files["rights.json"] = (
            json.dumps(starter_rights(revision, family), indent=2) + "\n"
        )
        for name, text in files.items():
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
            with os.fdopen(os.open(name, flags, 0o600, dir_fd=fd), "wb") as stream:
                stream.write(text.encode())
        return _snapshot(fd)


def load(root: Path, project: str):
    """Read one validated revision and its drawing and style dictionaries."""
    with _project(root, project) as fd:
        return _snapshot(fd)
