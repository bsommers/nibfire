"""Public workspace API for local, trusted type projects."""

from base64 import b64encode
from contextlib import suppress
from dataclasses import dataclass
from html import escape
from pathlib import Path
from tempfile import NamedTemporaryFile

from . import engine, source
from .coverage import languages, report
from .errors import ForgeError
from .families import DEFAULT, catalog
from .licensing import OFL

__all__ = ["ForgeError", "Workspace", "languages"]


@dataclass(frozen=True)
class Project:
    project: str
    revision: str
    styles: list
    coverage: list


@dataclass(frozen=True)
class Specimen:
    build_id: str
    location: str


class Workspace:
    def __init__(self, root):
        self.root = Path(root).resolve(strict=True)
        if not self.root.is_dir():
            raise ForgeError("INVALID_ARGUMENT", "Expected a workspace directory")

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        pass

    @staticmethod
    def families():
        return catalog()

    def coverage(self, project, language):
        return report(self.inspect_project(project).coverage, language)

    def init(self, project, *, extended=False, family=DEFAULT):
        source.create(self.root, project, extended=extended, family=family)
        return self.inspect_project(project)

    def anchors(self, project, glyph_id):
        revision, document, styles = source.load(self.root, project)
        if not isinstance(glyph_id, str) or not any(
            g["id"] == glyph_id for g in document["glyphs"]
        ):
            raise ForgeError("NOT_FOUND", "Unknown glyph")
        return {
            "revision": revision,
            "glyph": glyph_id,
            "anchors": engine.anchor_positions(document, styles).get(glyph_id, {}),
        }

    def inspect_project(self, project):
        revision, doc, styles = source.load(self.root, project)
        for recipe in styles.values():
            engine.make_ufo(doc, recipe)
        return Project(
            project,
            revision,
            list(styles),
            sorted(
                [" ", "\u00a0"]
                + [chr(g["unicode"]) for g in doc["glyphs"] if g["unicode"] is not None]
            ),
        )

    def build_font(self, project, style, revision=None):
        current, doc, styles = source.load(self.root, project)
        if revision is not None and current != revision:
            raise ForgeError("STALE_REVISION", "Inspect the project and retry")
        if style not in styles:
            raise ForgeError("INVALID_ARGUMENT", "Unknown style")
        return engine.compile_cut(
            self.root, project, style, current, doc, styles[style]
        )

    def validate_font(self, build_id, *, project=None, style=None):
        return engine.read_build(self.root, build_id, project, style)[1]

    def render_specimen(self, build_id, text="HERO STONE", *, project=None, style=None):
        data, report = engine.read_build(self.root, build_id, project, style)
        engine.shape_text(data, text, report.coverage)
        body = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; font-src data:">
<title>Nibfire · {escape(text[:40])}</title>
<style>@font-face{{font-family:Proof;src:url(data:font/ttf;base64,{b64encode(data).decode()})}}
body{{background:#09121e;color:#eaf6ff;margin:6vw;font:16px monospace;overflow-wrap:anywhere}}
p{{font-family:Proof;white-space:pre-wrap}}small{{color:#70ead7}}</style>
<small>NIBFIRE · {build_id}</small>"""
        for size in (14, 72):
            body += f'<hr><small>{size} px</small><p style="font-size:{size}px">{escape(text)}</p>'
        if "E" in text and engine.has_alternate(data):
            body += f"""<hr><small>72 px · ss01 · rounded E</small>
<p style="font-size:72px;font-feature-settings:'ss01' 1">{escape(text)}</p>"""
        output = engine.output_dir(self.root)
        if engine.is_ofl(data):
            body += f"<details><summary>{escape(engine.font_family(data))} · {OFL}</summary><pre style='white-space:pre-wrap'>{escape(engine.font_license(data).decode())}</pre></details>"
        target = output / f"proof-{build_id}-{engine.digest(text.encode())}.html"
        with NamedTemporaryFile(dir=output, delete=False) as f:
            f.write((body + "</html>").encode())
        try:
            Path(f.name).replace(target)
        finally:
            with suppress(FileNotFoundError):
                Path(f.name).unlink()
        return Specimen(build_id, target.relative_to(self.root).as_posix())

    def propose_change(self, project, revision, changes):
        from .edits import propose_change

        return propose_change(self.root, project, revision, changes)

    def apply_change(self, project, revision, changes):
        from .edits import apply_change

        return apply_change(self.root, project, revision, changes)

    def undo(self, project, revision):
        from .edits import undo

        return undo(self.root, project, revision)

    def redo(self, project, revision):
        from .edits import redo

        return redo(self.root, project, revision)

    def quality(
        self,
        project,
        style,
        build_id,
        *,
        baseline=None,
        fontbakery=False,
        text="HERO STONE",
        tolerance=0,
    ):
        from .quality import audit

        return audit(
            self.root,
            project,
            style,
            build_id,
            baseline=baseline,
            fontbakery=fontbakery,
            text=text,
            tolerance=tolerance,
        )
