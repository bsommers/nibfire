"""Offline rendering and independent checks for immutable Nibfire artifacts."""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass
from importlib.util import find_spec
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps, features

from . import engine
from .errors import ForgeError


def render(data: bytes, text: str, size: int) -> Image.Image:
    """Shape a single line, retaining ink overhangs, bearings and a common baseline."""
    if type(size) is not int or not 8 <= size <= 160:
        raise ForgeError("INVALID_ARGUMENT", "Expected 8 to 160 pixels")
    if not isinstance(text, str) or not 1 <= len(text) <= 128:
        raise ForgeError("INVALID_ARGUMENT", "Use 1 to 128 characters")
    with TTFont(BytesIO(data)) as binary:
        engine.shape_text(data, text, map(chr, binary.getBestCmap()))
    if not features.check("raqm"):
        raise ForgeError(
            "VALIDATION_FAILED", "Install a Pillow build with RAQM support"
        )
    face = ImageFont.truetype(BytesIO(data), size, layout_engine=ImageFont.Layout.RAQM)
    left, top, right, bottom = face.getbbox(text, anchor="ls")
    x = 4 - min(0, left)
    y = 4 + max(size, -top)
    width = x + right + 4
    height = y + max(size // 3, bottom) + 4
    if width > 16384 or width * height > 5000000:
        raise ForgeError("LIMIT_EXCEEDED", "Reduce proof length or pixel size")
    image = Image.new("L", (width, height), 255)
    ImageDraw.Draw(image).text((x, y), text, font=face, fill=0, anchor="ls")
    return image


def compare(reference: Image.Image, current: Image.Image):
    """Compare on a white canvas without resizing either proof."""
    shape = max(reference.width, current.width), max(reference.height, current.height)

    def canvas(image):
        result = Image.new("L", shape, 255)
        result.paste(image)
        return result

    delta = ImageChops.difference(canvas(reference), canvas(current))
    changed = shape[0] * shape[1] - delta.histogram()[0]
    return changed, ImageOps.invert(delta)


def bakery(data: bytes):
    if find_spec("fontbakery") is None:
        raise ForgeError(
            "NOT_FOUND", "Install the qa extra with uv sync --extra qa --locked"
        )
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "font.ttf").write_bytes(data)
        try:
            process = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-m",
                    "fontbakery",
                    "check-universal",
                    "--skip-network",
                    "--json",
                    "report.json",
                    "font.ttf",
                ],
                cwd=folder,
                timeout=120,
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            report = json.loads((folder / "report.json").read_text())
            totals = report["result"]
            if (
                process.returncode not in (0, 1)
                or not totals.get("PASS")
                or totals.get("(not finished)")
            ):
                raise ValueError("Incomplete check")
        except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as exc:
            raise ForgeError(
                "VALIDATION_FAILED", "FontBakery did not produce a complete report"
            ) from exc
        return report, process.returncode == 0 and not any(
            totals.get(key) for key in ("ERROR", "FATAL", "FAIL")
        )


@dataclass(frozen=True)
class Quality:
    build_id: str
    passed: bool
    location: str
    baseline: str | None
    samples: list
    fontbakery: dict | None


def audit(
    root,
    project,
    style,
    build_id,
    *,
    baseline=None,
    fontbakery=False,
    text="HERO STONE",
    tolerance=0,
):
    if type(tolerance) is not int or tolerance < 0:
        raise ForgeError(
            "INVALID_ARGUMENT", "Tolerance must be a nonnegative pixel count"
        )
    data, _ = engine.read_build(root, build_id, project, style)
    old = (
        engine.read_build(root, baseline, project, style)[0]
        if baseline is not None
        else None
    )
    samples = []
    passed = True
    output = engine.output_dir(root)
    with TemporaryDirectory(dir=output) as tmp:
        stage = Path(tmp)
        for size in (14, 18, 32, 72):
            current = render(data, text, size)
            current.save(stage / f"current-{size}.png")
            changed = None
            if old is not None:
                prior = render(old, text, size)
                prior.save(stage / f"baseline-{size}.png")
                changed, delta = compare(prior, current)
                delta.save(stage / f"difference-{size}.png")
                passed &= changed <= tolerance
            samples.append(
                {
                    "size": size,
                    "width": current.width,
                    "height": current.height,
                    "changed_pixels": changed,
                }
            )
        totals = None
        if fontbakery:
            report, ok = bakery(data)
            totals = report["result"]
            passed &= ok
            (stage / "fontbakery.json").write_text(json.dumps(report, indent=2))
        record = {
            "build_id": build_id,
            "baseline": baseline,
            "text": text,
            "samples": samples,
            "passed": passed,
            "tolerance": tolerance,
            "fontbakery": totals,
        }
        (stage / "report.json").write_text(json.dumps(record, indent=2) + "\n")
        key = engine.digest(
            json.dumps(engine.inventory(stage), sort_keys=True).encode()
        )
        folder = output / f"quality-{key}"
        try:
            stage.rename(folder)
        except OSError:
            if (
                folder.is_symlink()
                or not folder.is_dir()
                or engine.inventory(folder) != engine.inventory(stage)
            ):
                raise ForgeError(
                    "VALIDATION_FAILED", "Quality report directory changed"
                ) from None
    location = (folder / "report.json").relative_to(root).as_posix()
    if not passed:
        raise ForgeError(
            "VALIDATION_FAILED",
            f"Quality checks failed. See {location}",
            location=location,
            samples=samples,
            fontbakery=totals,
        )
    return Quality(build_id, passed, location, baseline, samples, totals)
