# Project state

## Relaygrid Mono terminal study

[Relaygrid Mono](../examples/relaygrid/README.md) redraws the ASCII alphabet, digits and selected punctuation on DejaVu Sans Mono 2.37. It shares the terminal compiler and symbols with Torc. The local ZIP contains both faces, setup notes and the upstream license.

Bilterm's native GUI displayed the Regular TTF under Xvfb. Alacritty showed both weights at 13 pt. Enabling built-in box drawing closed small vertical gaps at that size. The installed aibterm GUI has a fixed font list. Use its TUI in a configured host. Check iTerm2 on macOS and review rights before any font release.

## Torc Mono terminal study

[Torc Mono](../examples/torc/README.md) derives two fixed-width faces from DejaVu Sans Mono 2.37 under its upstream license. Local tests checked shaping, grid coverage and raster differences at 12–20 px. An isolated xterm session at 13 pt showed aligned borders, Braille, status symbols and both weights. Review other terminal renderers and font rights before distribution.

The executable torc-demo and torc-glyphs scripts exercise the status symbols and display the generated character maps. The glyph browser needs the built fonts and project environment.

The bare xterm command fell back to DejaVu Sans Mono on a system without Torc installed. The torc-xterm launcher checks both local faces before startup. An Xvfb capture showed all twelve private symbols at 14 pt.

## Keelthorn standalone study

[Keelthorn](../examples/keelthorn/README.md) has four cuts and an offline sampler. Fixed ZIP timestamps and permissions keep local file metadata out of the kit. Two local builds including Inkscape produced identical archives. All eight extracted font checksums passed. Regression coverage includes embedded web fonts, license files and rejection of a mislabeled cut. Next, review the sampler in a browser before distribution.

## v0.4 release candidate

See [release readiness](RELEASE-0.4.md). Anchor overrides and automatic reset work across the shared revision system. Physical legibility and native reader approval remain pending.

The extended starter now contains 232 mappings. The seven [letter profiles](COVERAGE.md) pass on both families. Shaping tests cover precomposed and decomposed text, mark stacking and Greek punctuation in four cuts. See [Greek and diacritics](SCRIPTS.md) for the manual checks that remain.

### Earlier family expansion

The new milestones introduce [reusable starters](FAMILIES.md), six [letter profiles](COVERAGE.md) and Rillmark. The original 140-character Mythic Uncial project retains its v0.3 revision when reopened. Tests exercise eleven MCP tools, family-specific attribution and proof rasters for both cuts of both families. Printed reading trials, host-specific MCP checks and rights review for separate font publication remain open.

## v0.3.0

Mythic Uncial remains the reference family. See the [release notes](RELEASE-0.3.md) and [quality checks](QUALITY.md) for the current scope. The SDK exercises ten tools. Host-specific discovery, accessibility and printed proofs still need manual review.

## Earlier milestones

Owner @bsommers. The initial checkout contained three local notes and a codex-coding scaffold without an application. [Research](RESEARCH.md) records the evidence. Private notes remain local.

The first implementation compiles Text and Display as UFO 3 and static TTF from one original eight-letter starter. An independent read-back checks metrics, coverage, counters and names. HarfBuzz checks proof strings before HTML generation. Deterministic build tests exercise two fresh workspaces. Drawing uses PathOps before compilation. A redundant compiler overlap pass failed on mixed curves in R, so the compiler preserves the premerged contours.

Local source edits support preview, revision checks, a single-file replacement and one undo. The five stdio MCP operations were exercised using a child process. Host-specific configuration needs separate review. Terminal and Tk clients use the same Python operations.

Use trusted local POSIX workspaces. The complete isolation and accessibility targets remain open. An automated gate reports checks only. A maintainer must review original family rights, visual quality, name availability and distribution terms before public font releases.

The extended starter adds printable ASCII, 22 lowercase accents and an unencoded rounded E through ss01. Tests check kerning with HarfBuzz and both source and binary coverage. Terminal and Tk controls edit scalar geometry and individual curve coordinates. An Xvfb exercise covers drag, cancellation and save. Chromium exercised the web desk, including its narrow layout, proposal review, undo and unsupported characters. Tests also prepare deterministic local archives from a renamed family and reopen WOFF2 outputs.

Remaining manual checks include assistive technology trials, real host launches in Codex, Claude Desktop and VS Code, and optical review at paragraph length. There is no support claim for an entire language. The local compiler is intended for a trusted user. Release preparation ends at the local review ZIP. No registry upload, hosted deployment or public font release has been performed.

Verification on Linux and Python 3.13 passed 38 tests in the source environment and again from a clean wheel installation. Both installations produced matching extended build IDs. The desktop drag test ran under Xvfb. The [CI run](https://github.com/bsommers/nibfire/actions/runs/52068735142) also ran all 38 tests.

Version 0.2 renamed the project to Nibfire. The application remains Apache-2.0. Mythic Uncial uses OFL-1.1 without reserved names. The extended design now carries 42 pairs. Its cuts share refined terminals and dot shapes. The Display cut adds stress to round counters. The gallery uses HarfBuzz positioning. New starter rights records are tied to the exact initial revision. Review any changes before packaging.
