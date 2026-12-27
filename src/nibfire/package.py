"""Prepare a local review archive. No upload or publication capability."""

import json
import os
from dataclasses import asdict, dataclass
from importlib.metadata import version
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZipFile, ZipInfo

from fontTools.ttLib import woff2

from . import engine, source
from .errors import ForgeError
from .families import DEFAULT
from .licensing import OFL, license_for_notice, license_text


@dataclass(frozen=True)
class Package:
    project: str
    revision: str
    location: str
    sha256: str
    builds: dict[str, str]


def _rights(root, path, revision):
    path = Path(path)
    if path.is_absolute():
        try:
            path = path.relative_to(root)
        except ValueError as exc:
            raise ForgeError(
                "ACCESS_DENIED", "Keep rights inside the workspace"
            ) from exc
    if not path.name or ".." in path.parts:
        raise ForgeError("ACCESS_DENIED", "Expected a workspace rights file")
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY
    try:
        fd = os.open(root, flags)
        try:
            for component in path.parts[:-1]:
                child = os.open(component, flags, dir_fd=fd)
                os.close(fd)
                fd = child
            raw = source._read_bytes(fd, path.name)
        finally:
            os.close(fd)
    except FileNotFoundError as exc:
        raise ForgeError("NOT_FOUND", "Missing rights record") from exc
    except OSError as exc:
        raise ForgeError("ACCESS_DENIED", "Cannot open rights record safely") from exc

    data = source._parse("rights.json", raw)
    fields = {"creator", "source", "permission", "license", "revision", "notices"}
    if not isinstance(data, dict) or data.keys() != fields:
        raise ForgeError(
            "INVALID_SOURCE", "Expected rights fields", fields=sorted(fields)
        )
    for key, value in data.items():
        if (
            not isinstance(value, str)
            or not value.strip()
            or value.strip().startswith("REPLACE_WITH_")
        ):
            raise ForgeError(
                "INVALID_SOURCE", f"Provide a completed rights field for {key}"
            )
    if data["revision"] != revision:
        raise ForgeError("STALE_REVISION", "Review rights for this revision")
    return data


def _json(data):
    return (json.dumps(data, indent=2, sort_keys=True) + "\n").encode()


def _webfont(ttf, metadata, coverage):
    encoded = BytesIO()
    woff2.compress(BytesIO(ttf), encoded)
    decoded = BytesIO()
    encoded.seek(0)
    woff2.decompress(encoded, decoded)
    engine.require(
        engine.check_binary(
            decoded.getvalue(), metadata["family"], metadata["codepoints"]
        )
        == coverage,
        "WOFF2 coverage changed during conversion",
    )
    if metadata.get("license") == OFL:
        engine.require(
            engine.font_license(decoded.getvalue())
            == license_text(metadata.get("family_id", DEFAULT)),
            "WOFF2 lost its license metadata",
        )
    return encoded.getvalue()


def _archive(files):
    sums = "".join(f"{engine.digest(files[name])}  {name}\n" for name in sorted(files))
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        for name, data in sorted({**files, "SHA256SUMS": sums.encode()}.items()):
            member = ZipInfo(name, date_time=(2000, 1, 1, 0, 0, 0))
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            archive.writestr(member, data)
    return buffer.getvalue()


def prepare(workspace, project, revision, rights):
    """Build, recheck and bundle both cuts from one explicit revision."""
    root = workspace.root
    record = _rights(root, rights, revision)
    current, drawing, _ = source.load(root, project)
    if current != revision:
        raise ForgeError("STALE_REVISION", "Review the current source revision")
    files = {"rights.json": _json(record)}
    if drawing.get("license") == OFL:
        if record["license"] != OFL:
            raise ForgeError("INVALID_SOURCE", "This starter requires OFL-1.1")
        files["OFL.txt"] = license_text(drawing.get("family_id", DEFAULT))
        attributed = license_for_notice(record["notices"].strip())
        if attributed is not None and attributed != files["OFL.txt"]:
            raise ForgeError("INVALID_SOURCE", "Notice belongs to another starter")
    builds = {}
    for style in ("text", "display"):
        build = workspace.build_font(project, style, revision=revision)
        builds[style] = build.build_id
        data, validation = engine.read_build(root, build.build_id, project, style)
        manifest = (root / build.manifest).read_bytes()
        engine.require(engine.digest(manifest) == build.build_id, "Manifest changed")
        metadata = json.loads(manifest)
        proof = workspace.render_specimen(
            build.build_id, "HERO STONE", project=project, style=style
        )
        files[f"{style}/font.ttf"] = data
        files[f"{style}/font.woff2"] = _webfont(data, metadata, validation.coverage)
        files[f"{style}/manifest.json"] = manifest
        files[f"{style}/validation.json"] = _json(asdict(validation))
        files[f"{style}/proof.html"] = (root / proof.location).read_bytes()
    files["package.json"] = _json(
        {
            "schema": 1,
            "project": project,
            "revision": revision,
            "builds": builds,
            "brotli": version("brotli"),
        }
    )
    payload = _archive(files)
    digest = engine.digest(payload)
    output = engine.output_dir(root)
    target = output / f"{project}-{digest}.zip"
    with NamedTemporaryFile(dir=output, delete_on_close=False) as file:
        file.write(payload)
        file.close()
        Path(file.name).replace(target)
    return Package(
        project, revision, target.relative_to(root).as_posix(), digest, builds
    )
