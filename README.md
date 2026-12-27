![Font Forge — geometric F logo and project name drawn with the Display cut](docs/assets/logo.svg)

[![Tests](https://github.com/bsommers/font-forge/actions/workflows/docs.yml/badge.svg)](https://github.com/bsommers/font-forge/actions/workflows/docs.yml)
[![License](https://img.shields.io/badge/license-Apache_2.0-67f4db)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.13-65baff)](pyproject.toml)

**A local type design workbench for people and AI assistants.** Draw a letter once, adjust its weight and spacing in two style recipes, and compare the resulting fonts. Ask an assistant for a diff. Keep the decision to save it in your hands.

[Quick start](#quick-start) · [Designer guide](docs/USER-GUIDE.md) · [Python](docs/API.md) · [MCP setup](docs/MCP.md) · [All documentation](docs/INDEX.md)

![NORTH STAR in Mythic Uncial Text and Display, each followed by a smaller proof line](docs/assets/specimen.png)

The **NORTH STAR** comparison comes from two compiled TrueType files. Look at the opening in the R and the feet of the H. Display increases stem width from 68 to 118 design units and gives its serifs more room.

## Quick start

Use a trusted local POSIX workspace. The tested setup is Linux with Python 3.13 and [uv](https://docs.astral.sh/uv/). The desktop editor also needs Tk and a display.

```sh
git clone https://github.com/bsommers/font-forge.git
cd font-forge
uv sync --locked --python 3.13
source .venv/bin/activate
font-forge init mythic-uncial --extended
font-forge web
```

Open the private address printed in the terminal and choose **Build both cuts**. Try `North Star 42`. Change the Display stem width to 112, review the diff and rebuild. Stop the local server with Ctrl+C.

For a reproducible pair of self-contained HTML specimens, run `python scripts/demo.py` from the activated checkout. An uppercase E in an extended proof also shows the rounded alternate from OpenType stylistic set `ss01`.

Prefer a terminal? Run these in the same directory with the virtual environment active.

```sh
font-forge inspect mythic-uncial
font-forge build mythic-uncial --style text --json
font-forge build mythic-uncial --style display --json
font-forge tui
```

At the terminal prompt enter `proof HERO STONE`. Open the returned HTML file in your browser. Each build keeps a UFO 3 source export, static TTF and checksummed manifest in `output/<build_id>/`. Back up the editable files in `projects/`. Both directories are ignored by this checkout.

## Choose your tools

| Interface | Try it |
| --- | --- |
| [Desktop](docs/DESKTOP.md) | `font-forge gui` lets you drag a control point or set its coordinates. |
| [Web](docs/WEB.md) | `font-forge web` compares two fonts at the same size. |
| [Terminal](docs/USER-GUIDE.md#work-in-a-terminal) | `font-forge tui` offers a keyboard-only command loop. |
| [CLI](docs/EDITING.md) | Preview, apply and undo a revision-checked edit. |
| [Python](docs/API.md) | Script a batch build with `font_forge.Workspace`. |
| [MCP](docs/MCP.md) | Connect Codex, Claude Desktop or VS Code over stdio. Five tools can inspect, build, validate, proof and propose changes. |

![Local proof desk showing both HERO STONE cuts at 72 pixels and the Display stem width control](docs/assets/web.png)

## Inside the starter

![Uppercase, lowercase, numerals and selected punctuation drawn with the extended Text font](docs/assets/alphabet.png)

`--extended` draws all 95 printable ASCII characters including space, plus 22 accented lowercase letters. Try `café`, `piñata` and `déjà vu`. Omit it for the eight-letter design exercise in the guide. Both modes include a visible missing-glyph symbol. Proofing rejects unsupported text before browser fallback can conceal a gap.

| ![Source](docs/assets/icons/icon-source.svg) | ![Build](docs/assets/icons/icon-build.svg) | ![Proof](docs/assets/icons/icon-proof.svg) |
| --- | --- | --- |
| [Edit](docs/FORMAT.md) shared JSON geometry and YAML recipes. | [Compile](docs/ARCHITECTURE.md) both cuts with PathOps and fontmake. | [Package](docs/PACKAGING.md) reviewed TTF and WOFF2 files with rights metadata. |

Regenerate the gallery with `uv run python scripts/gallery.py` and Inkscape. The title, letters and sample words are paths extracted directly from this project's fonts.

## Status and scope

Early developer preview. The starter is an original drawing exercise. It still needs optical spacing, more kerning pairs and language coverage review. Numeric editing covers a subset of the source format. There is no arbitrary font importer or hosted service. Work only with trusted projects. See [security limits](docs/SECURITY.md), [current status](docs/STATE.md) and [contributing](CONTRIBUTING.md).

This project is independent of the [FontForge editor](https://fontforge.org/). Original project work uses [Apache 2.0](LICENSE). See [NOTICE](NOTICE) for upstream tooling. Record rights for each font family separately before distribution.
