"""Build immutable, content-addressed pilot fonts and check the compiled bytes."""

import hashlib
import json
import os
import platform
import re
import subprocess
import sys
from dataclasses import dataclass
from importlib.metadata import version
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unicodedata import combining

import ufoLib2
import uharfbuzz as hb
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables.ttProgram import Program

from .errors import ForgeError
from .families import DEFAULT
from .licensing import (
    LICENSE_URL,
    OFL,
    copyright_notice,
    license_for_notice,
    license_text,
)
from .marks import attach


@dataclass(frozen=True)
class Build:
    project: str
    style: str
    revision: str
    build_id: str
    manifest: str


@dataclass(frozen=True)
class Validation:
    build_id: str
    passed: bool
    diagnostics: list
    coverage: list


def digest(data):
    return hashlib.sha256(data).hexdigest()


def make_ufo(document, style):
    from .drawing import draw

    # Keep the parent glyph's overrides independent of component geometry.
    overrides = {g["id"]: g["anchors"] for g in document["glyphs"] if "anchors" in g}
    if any("components" in record for record in document["glyphs"]):
        from .source import resolve

        document = resolve(document)
    font = ufoLib2.Font()
    info = font.info
    info.unitsPerEm = document["upm"]
    info.familyName = style["family"]
    info.styleName = style["style"]
    if document.get("license") == OFL:
        info.copyright = copyright_notice(document.get("family_id", DEFAULT))
        info.openTypeNameLicense = "This Font Software is licensed under the SIL Open Font License, Version 1.1."
        info.openTypeNameLicenseURL = LICENSE_URL
        info.versionMajor = 0
        info.versionMinor = 400
    metrics = style["metrics"]
    info.ascender = info.openTypeHheaAscender = metrics["ascender"]
    info.descender = info.openTypeHheaDescender = metrics["descender"]
    info.capHeight = metrics["cap_height"]
    info.xHeight = metrics["x_height"]
    info.openTypeHheaLineGap = info.openTypeOS2TypoLineGap = metrics["line_gap"]
    info.openTypeHeadCreated = "2000/01/01 00:00:00"
    missing = font.newGlyph(".notdef")
    missing.width = 540
    pen = missing.getPen()
    for points in (
        [(60, 0), (480, 0), (480, 700), (60, 700)],
        [(110, 50), (110, 650), (430, 650), (430, 50)],
    ):
        pen.moveTo(points[0])
        for xy in points[1:]:
            pen.lineTo(xy)
        pen.closePath()
    space = font.newGlyph("space")
    space.unicode = 32
    space.width = 280
    nbsp = font.newGlyph("uni00A0")
    nbsp.unicode = 160
    nbsp.width = space.width
    for record in document["glyphs"]:
        glyph = font.newGlyph(record["id"])
        glyph.unicode = record["unicode"]
        try:
            draw(glyph, record, style)
        except (ValueError, ArithmeticError, TypeError, KeyError) as exc:
            raise ForgeError("INVALID_SOURCE", f"{glyph.name}: {exc}") from exc
    operators = [
        font[name] for name in ("plus", "equal", "less", "greater") if name in font
    ]
    for glyph in operators:
        width = max(item.width for item in operators)
        glyph.move((round((width - glyph.width) / 2), 0))
        glyph.width = width
    names = {chr(g.unicode): g.name for g in font if g.unicode is not None}
    for pair, value in sorted(document.get("kerning", {}).items()):
        font.kerning[names[pair[0]], names[pair[1]]] = value
    if "E.ss01" in font:
        font.features.text = 'feature ss01 { featureNames { name "Rounded E"; }; sub E by E.ss01; } ss01;'
    attach(font)
    for name, positions in overrides.items():
        anchors = {a.name: a for a in font[name].anchors}
        for side, (x, y) in positions.items():
            if side not in anchors:
                raise ForgeError("INVALID_SOURCE", f"Unavailable anchor {name}/{side}")
            anchors[side].x, anchors[side].y = x, y
    font.glyphOrder = [g.name for g in font]
    return font


def anchor_positions(document, styles):
    """Group actual UFO positions by glyph and anchor at this revision."""
    result = {}
    for style, recipe in styles.items():
        font = make_ufo(document, recipe)
        for glyph in font:
            for anchor in glyph.anchors:
                result.setdefault(glyph.name, {}).setdefault(anchor.name, {})[style] = [
                    anchor.x,
                    anchor.y,
                ]
    for record in document["glyphs"]:
        for name, point in record.get("anchors", {}).items():
            result[record["id"]][name]["override"] = point.copy()
    return result


def require(condition, message):
    if not condition:
        raise ForgeError("VALIDATION_FAILED", message)


def check_binary(data, family, codepoints):
    with TTFont(BytesIO(data), checkChecksums=2) as font:
        cmap = font.getBestCmap()
        require(font["head"].unitsPerEm == 1000, "Unexpected UPM")
        require(font["name"].getDebugName(1) == family, "Family name mismatch")
        require(font.getGlyphName(0) == ".notdef", "Missing glyph zero")
        require(set(cmap) == set(codepoints), "Coverage mismatch")
        mark_names = {name for code, name in cmap.items() if combining(chr(code))}
        if mark_names:
            require("GPOS" in font, "Missing mark positioning table")
            features = font["GPOS"].table.FeatureList
            tags = (
                {item.FeatureTag for item in features.FeatureRecord}
                if features
                else set()
            )
            require({"mark", "mkmk"} <= tags, "Missing mark attachment features")
        for name in [".notdef", *cmap.values()]:
            shape = font["glyf"][name]
            advance = font["hmtx"][name][0]
            if name in {cmap.get(32), cmap.get(160)}:
                require(advance == 280 and not shape.numberOfContours, "Invalid space")
                continue
            require(
                (advance == 0 if name in mark_names else advance > 0)
                and shape.numberOfContours > 0
                and shape.yMax > shape.yMin
                and shape.xMax > shape.xMin,
                f"Empty glyph {name}",
            )
            if name in ("O", "R", "A"):
                require(shape.numberOfContours >= 2, f"Missing counter in {name}")
        return sorted(map(chr, cmap))


def has_alternate(data):
    font = hb.Font(hb.Face(data))

    def glyph(enabled):
        buffer = hb.Buffer()
        buffer.add_str("E")
        buffer.guess_segment_properties()
        hb.shape(font, buffer, {"ss01": enabled})
        return buffer.glyph_infos[0].codepoint

    return glyph(False) != glyph(True)


def shape_text(data, text, coverage):
    if not isinstance(text, str) or not 1 <= len(text) <= 1024:
        raise ForgeError("INVALID_ARGUMENT", "Use 1 to 1024 characters")
    missing = sorted(set(text) - set(coverage))
    if missing:
        raise ForgeError(
            "MISSING_GLYPHS", "Proof requires unavailable characters", missing=missing
        )
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hb.Font(hb.Face(data)), buf)
    require(
        all(g.codepoint for g in buf.glyph_infos), "Shaping produced missing glyphs"
    )


def output_dir(root):
    out = root / "output"
    if out.is_symlink():
        raise ForgeError("ACCESS_DENIED", "Linked output directory")
    out.mkdir(exist_ok=True)
    return out


def inventory(directory):
    entries = []
    for path in sorted(directory.rglob("*")):
        require(not path.is_symlink(), "Linked build artifact")
        if path.is_dir() or path == directory / "manifest.json":
            continue
        require(path.is_file() and path.stat().st_size <= 4_194_304, "Invalid artifact")
        data = path.read_bytes()
        entries.append(
            {
                "path": path.relative_to(directory).as_posix(),
                "size": len(data),
                "sha256": digest(data),
            }
        )
    return entries


def font_family(data):
    with TTFont(BytesIO(data)) as binary:
        return binary["name"].getDebugName(1)


def font_license(data):
    """Return bundled OFL bytes only for recognized attribution and license records."""
    with TTFont(BytesIO(data)) as binary:
        names = binary["name"]
        if names.getDebugName(14) == LICENSE_URL and "SIL Open Font License" in (
            names.getDebugName(13) or ""
        ):
            return license_for_notice(names.getDebugName(0))
    return None


def is_ofl(data):
    return font_license(data) is not None


def read_build(root, build_id, project=None, style=None):
    if not isinstance(build_id, str) or not re.fullmatch("[0-9a-f]{64}", build_id):
        raise ForgeError("NOT_FOUND", "Unknown build ID")
    folder = output_dir(root) / build_id
    path = folder / "manifest.json"
    require(not folder.is_symlink() and not path.is_symlink(), "Linked build")
    if not path.is_file():
        raise ForgeError("NOT_FOUND", "Build does not exist")
    require(path.stat().st_size < 65536, "Oversized manifest")
    raw = path.read_bytes()
    require(digest(raw) == build_id, "Manifest changed")
    manifest = json.loads(raw)
    if (project is not None and project != manifest["project"]) or (
        style is not None and style != manifest["style"]
    ):
        raise ForgeError(
            "INVALID_ARGUMENT", "Build belongs to another project or style"
        )
    require(inventory(folder) == manifest["artifacts"], "Artifact changed")
    data = (folder / "font.ttf").read_bytes()
    if manifest.get("license") == OFL:
        expected = license_text(manifest.get("family_id", DEFAULT))
        require((folder / "OFL.txt").read_bytes() == expected, "License text mismatch")
        require(font_license(data) == expected, "Missing OFL attribution")
    coverage = check_binary(data, manifest["family"], manifest["codepoints"])
    return data, Validation(build_id, True, [], coverage)


def compile_cut(root, project, style, revision, document, recipe):
    font = make_ufo(document, recipe)
    out = output_dir(root)
    with TemporaryDirectory(dir=out) as temp:
        stage = Path(temp)
        if document.get("license") == OFL:
            (stage / "OFL.txt").write_bytes(
                license_text(document.get("family_id", DEFAULT))
            )
        font.save(stage / "font.ufo")
        ufoLib2.Font.open(stage / "font.ufo", lazy=False)
        args = [
            "-u",
            "font.ufo",
            "-o",
            "ttf",
            "--output-path",
            "font.ttf",
            "--keep-overlaps",
            "--no-autohint",
        ]
        env = {
            "SOURCE_DATE_EPOCH": "946684800",
            "PATH": os.defpath,
            "TZ": "UTC",
            "HOME": temp,
        }
        try:
            subprocess.run(
                [sys.executable, "-I", "-m", "fontmake", *args],
                cwd=stage,
                env=env,
                check=True,
                timeout=60,
                capture_output=True,
            )
        except subprocess.TimeoutExpired as exc:
            raise ForgeError("LIMIT_EXCEEDED", "Compiler exceeded 60 seconds") from exc
        except subprocess.CalledProcessError as exc:
            raise ForgeError(
                "COMPILER_FAILED", "fontmake failed", exit=exc.returncode
            ) from exc
        # Use smart dropout control at small sizes for the unhinted outlines.
        with TTFont(stage / "font.ttf", recalcTimestamp=False) as ttf:
            prep = newTable("prep")
            prep.program = Program()
            prep.program.fromAssembly(
                ["PUSHW[ ] 511", "SCANCTRL[ ]", "PUSHB[ ] 4", "SCANTYPE[ ]"]
            )
            ttf["prep"] = prep
            ttf["maxp"].maxStackElements = max(1, ttf["maxp"].maxStackElements)
            ttf.save(stage / "font.ttf")
        codepoints = sorted(
            [32, 160]
            + [r["unicode"] for r in document["glyphs"] if r["unicode"] is not None]
        )
        check_binary((stage / "font.ttf").read_bytes(), recipe["family"], codepoints)
        tools = {
            p: version(p)
            for p in (
                "nibfire",
                "fontmake",
                "fonttools",
                "skia-pathops",
                "ufoLib2",
                "ufo2ft",
            )
        }
        manifest = {
            "schema": 1,
            "project": project,
            "style": style,
            "revision": revision,
            "family": recipe["family"],
            "license": document.get("license"),
            "codepoints": codepoints,
            "tools": tools,
            "options": args,
            "epoch": env["SOURCE_DATE_EPOCH"],
            "platform": sys.platform,
            "machine": platform.machine(),
            "python": platform.python_version(),
            "warnings": [],
            "artifacts": inventory(stage),
        }
        if "family_id" in document:
            manifest["family_id"] = document["family_id"]
        raw = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
        (stage / "manifest.json").write_bytes(raw)
        build_id = digest(raw)
        target = out / build_id
        try:
            stage.rename(target)
        except OSError:
            if not target.exists():
                raise
            read_build(root, build_id, project, style)
        return Build(
            project, style, revision, build_id, f"output/{build_id}/manifest.json"
        )
