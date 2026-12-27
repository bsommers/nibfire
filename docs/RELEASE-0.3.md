# Nibfire v0.3.0

Mythic Uncial remains the single reference family for this developer release.

- **Typography** — Text and Display share 90 kerning pairs, optical spacing corrections and revised line metrics. The extended starter covers 140 characters including uppercase accents and nonbreaking space.
- **Glyph Studio** — Drag Bézier handles, snap to guides, reuse linked components and walk persistent undo and redo history. A new edit branches from the current state and clears redo.
- **MCP** — Ten tools let an assistant propose drawings, inspect PNGs, critique spacing and compare variants. Saving remains a local review decision.
- **Quality** — Compare rendered builds at four sizes and run FontBakery Universal offline on both cuts.

## Install and check

Download the wheel and SHA256SUMS from the release. In a fresh Python 3.13 virtual environment on Linux, run the following after downloading both package archives.

```sh
sha256sum -c SHA256SUMS
python -m pip install './nibfire-0.3.0-py3-none-any.whl[qa]'
nibfire --version
nibfire init study --extended
nibfire inspect study
```

Use trusted local POSIX workspaces. Tk needs a display. MCP integration tests use the Python SDK. Individual host settings, screen reader support and printed legibility still need manual review. Existing projects retain their drawings. Start a separate study to compare the revised starter.

The software is Apache-2.0. Mythic Uncial is SIL OFL 1.1. This release distributes the workbench and its starter source. Separate font distribution and additional writing systems remain outside this release.

See the [versioned guides](https://github.com/bsommers/nibfire/tree/v0.3.0/docs).
