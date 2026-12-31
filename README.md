![Nibfire — pen nib logo and project name drawn with the Display cut](docs/assets/logo.svg)

[![Tests](https://github.com/bsommers/nibfire/actions/workflows/docs.yml/badge.svg)](https://github.com/bsommers/nibfire/actions/workflows/docs.yml)
[![License](https://img.shields.io/badge/license-Apache_2.0-67f4db)](LICENSE)
[![Font license](https://img.shields.io/badge/Starter_fonts-OFL_1.1-ff8248)](src/nibfire/OFL.txt)
[![Python](https://img.shields.io/badge/Python-3.13-65baff)](pyproject.toml)

**A local type design workbench for people and AI assistants.** Draw a letter once, adjust its weight and spacing in two style recipes, and compare the resulting fonts. Ask an assistant for a diff. Keep the decision to save it in your hands.

[Quick start](#quick-start) · [Designer guide](docs/USER-GUIDE.md) · [Python](docs/API.md) · [MCP setup](docs/MCP.md) · [All documentation](docs/INDEX.md)

## Two reference families · v0.4 release candidate

[Readiness report](docs/RELEASE-0.4.md) · [Greek print proof](docs/assets/greek-proof.pdf) · [Edit anchors](docs/SCRIPTS.md#adjust-an-attachment) · [Polytonic research](docs/POLYTONIC.md)

**Rillmark** pairs circular bowls with low crossbars. **Mythic Uncial** keeps its flared terminals and carved Display cut. [Compare the families](docs/FAMILIES.md) or [audit Latin and Greek letter profiles](docs/COVERAGE.md).

![Orbit 42 Café Mañana rendered in both families and cuts](docs/assets/families.png)

```sh
nibfire families
nibfire init signs --family rillmark --extended
nibfire coverage signs --language es
```

### Latin and Greek

Both families now include **232 mapped characters**. The extended starter covers all seven core letter profiles. Compare the tonos in Καλημέρα and the combined dots and accent in Μαΐου. The last two letters on each green line use automatic mark positioning.

![Greek and Latin words in all four cuts, including combining marks](docs/assets/scripts.png)

[Explore Greek and diacritics](docs/SCRIPTS.md) · [Check the inventories](docs/COVERAGE.md)

### Mythic Uncial

![NORTH STAR in Mythic Uncial Text and Display, each followed by a smaller proof line](docs/assets/specimen.png)

The **NORTH STAR** comparison comes from two compiled TrueType files. Look at the opening in the R and the feet of the H. Display increases stem width from 68 to 118 design units and gives its serifs more room.

![Kerning proof for AVATAR, To, Wa and Yo in Text and Display](docs/assets/spacing.png)

Mythic Uncial has 120 kerning pairs. Compare the space below the T with the space between the diagonals in AV. HarfBuzz positions the letters in these specimens using the same OpenType tables you get in the fonts.

[What’s new in v0.3.0](docs/RELEASE-0.3.md) · [Run a visual regression check](docs/QUALITY.md)

## Relaygrid Mono · Terminal family

[Build and install Relaygrid Mono](examples/relaygrid/README.md) for Bilterm, iTerm2 and terminal applications. Regular and Bold pair clipped corners with rounded returns and a slashed zero.

![Relaygrid Mono terminal specimen](examples/relaygrid/RelaygridMono.png)

## Torc Mono · Celtic terminal family

[Build and use Torc Mono](examples/torc/README.md) in Regular and Bold with box drawing, Braille plots, Powerline separators and a woven knot.

![Torc Mono terminal specimen](examples/torc/TorcMono.png)

## Keelthorn · experimental display family

[Explore the four cuts](examples/keelthorn/README.md), [copy a Unicode rune row](examples/keelthorn/RUNES.md) or [compose a braid border](examples/keelthorn/ORNAMENTS.md). This standalone study includes an offline type tester and a reproducible build.

![Keelthorn Iron, Regular, Elder and Storm with Elder and Younger Futhark](examples/keelthorn/Keelthorn-Family.png)

## Quick start

Use a trusted local POSIX workspace. The tested setup is Linux with Python 3.13 and [uv](https://docs.astral.sh/uv/). The desktop editor also needs Tk and a display.

```sh
git clone https://github.com/bsommers/nibfire.git
cd nibfire
uv sync --locked --python 3.13
source .venv/bin/activate
nibfire init mythic-uncial --extended
nibfire web
```

Upgrading an existing checkout? Run `uv sync --locked` and skip initialization for existing projects. The original `font-forge` command and public `from font_forge import Workspace, ForgeError` imports still work. See the [migration notes](docs/MIGRATION.md) for updating the starter.

Open the private address printed in the terminal and choose **Build both cuts**. Try `North Star 42`. Change the Display stem width to 112, review the diff and rebuild. Stop the local server with Ctrl+C.

For a reproducible pair of self-contained HTML specimens, run `python scripts/demo.py` from the activated checkout. An uppercase E in an extended proof also shows the rounded alternate from OpenType stylistic set `ss01`.

Prefer a terminal? Run these in the same directory with the virtual environment active.

```sh
nibfire inspect mythic-uncial
nibfire build mythic-uncial --style text --json
nibfire build mythic-uncial --style display --json
nibfire tui
```

At the terminal prompt enter `proof HERO STONE`. Open the returned HTML file in your browser. Each build keeps a UFO 3 source export, static TTF and checksummed manifest in `output/<build_id>/`. Back up the editable files in `projects/`. Both directories are ignored by this checkout.

## Choose your tools

| Interface | Try it |
| --- | --- |
| [Desktop](docs/DESKTOP.md) | `nibfire gui` lets you drag a control point or set its coordinates. |
| [Web](docs/WEB.md) | `nibfire web` compares two fonts at the same size. |
| [Terminal](docs/USER-GUIDE.md#work-in-a-terminal) | `nibfire tui` offers a keyboard-only command loop. |
| [CLI](docs/EDITING.md) | Preview, apply, undo and redo a revision-checked edit. |
| [Python](docs/API.md) | Script a batch build with `nibfire.Workspace`. |
| [MCP](docs/MCP.md) | Connect Codex, Claude Desktop or VS Code over stdio. Eleven tools include letter coverage, glyph proposals, PNG previews, critique and variant comparison. |

![Local proof desk showing both Rillmark cuts at 72 pixels and the Display stem width control](docs/assets/web.png)

## Inside the starter

![Uppercase, lowercase, numerals and selected punctuation drawn with the extended Text font](docs/assets/alphabet.png)

`--extended` draws printable ASCII, additional Latin letters, monotonic Greek, combining marks and punctuation. Try `Straße`, `Œuvre`, `São` and `κόσμος`. Omit it for the eight-letter design exercise in the guide. Both modes include a visible missing-glyph symbol. Proofing rejects unsupported text before browser fallback can conceal a gap.

| ![Source](docs/assets/icons/icon-source.svg) | ![Build](docs/assets/icons/icon-build.svg) | ![Proof](docs/assets/icons/icon-proof.svg) |
| --- | --- | --- |
| [Edit](docs/FORMAT.md) shared JSON geometry and YAML recipes. | [Compile](docs/ARCHITECTURE.md) both cuts with PathOps and fontmake. | [Package](docs/PACKAGING.md) reviewed TTF and WOFF2 files with rights metadata. |

Regenerate the gallery with `uv run python scripts/gallery.py` and Inkscape. The title, letters and sample words are paths extracted directly from this project's fonts.

## Status and scope

Early developer preview. The starter is an original drawing exercise. It still needs optical spacing, more kerning pairs and language coverage review. Numeric editing covers a subset of the source format. There is no arbitrary font importer or hosted service. Work only with trusted projects. See [security limits](docs/SECURITY.md), [current status](docs/STATE.md) and [contributing](CONTRIBUTING.md).

This project is independent of the [FontForge editor](https://fontforge.org/). Nibfire software uses [Apache 2.0](LICENSE). Mythic Uncial and Rillmark font sources and binaries use the [SIL Open Font License 1.1](src/nibfire/OFL.txt). Keep OFL.txt with the fonts. See [NOTICE](NOTICE) for attribution.
