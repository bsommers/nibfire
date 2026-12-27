# Product specification · draft 0.1

A person drawing a typeface and a program building it should agree on what changed. Keep editable intent, review decisions, compiler inputs and proofs connected. The engine must also accept a second family without changes to its source code.

## People and outcomes

* A type designer changes one contour, sees both cuts and can reject an awkward counter or distracting texture.
* A developer builds a known revision without a display, receives structured diagnostics and can archive the exact artifact.
* An assistant inspects coverage and proposes a small, reversible edit. A human owns the decision and publication.
* A reviewer can reconstruct a proof using only the recorded sources and toolchain.

## Requirements

FR-001 Document goals, source evidence, uncertainties, ownership and all six entry points.

FR-002 Initialize an original family, inspect coverage and reject malformed sources before invoking a compiler. Preserve stable glyph and primitive IDs across edits.

FR-003 Build Text and Display from one skeleton. Export UFO 3 and static TrueType with independent names, metrics and provenance.

FR-004 Reopen each binary, check mapping, contours and spacing, then proof supported strings and expose missing characters explicitly.

FR-005 Offer the same revision-aware operations through a Python API, CLI, MCP, terminal UI, desktop GUI and local web UI. Document intentional capability restrictions.

FR-006 Preview a diff, compare builds, accept or reject locally, undo by creating a new revision and prevent silent overwrites.

FR-007 Record authorship, license, dependencies and validation reports before packaging a family.

NFR-001 Verification works offline after setup. Identical pinned inputs on the same platform yield identical TTF bytes in two clean builds.

NFR-002 Local workflows require no account, cloud model, remote assets or telemetry. Constrain untrusted inputs as in [security](SECURITY.md).

NFR-003 Every edit has a keyboard path and accessible numeric representation. Label controls, show focus, support zoom and never encode errors by color alone.


## First proof · Mythic Uncial

Explore original broad pen forms and carved terminals. Start with H and O for straight and round rhythm, E and N for bars and diagonals, A and T for joins and overhang, R and S for curves. Include space and .notdef. Review HERO STONE, NORTH SEA and HEART at 14 and 72 CSS pixels for each cut using the same renderer. Compare actual glyph coverage before comparing appearance.

Text should retain open counters, consistent color and a stable baseline at 14 px. Display should show visibly heavier stems and deliberate terminal cuts at 72 px without broken joins. Record the renderer, scale, revision, word, defect and review decision. Reject touching neighbors, clipped overshoots and collapsed counters. Eight uppercase letters cannot establish paragraph readability.

After the proof, extend to A–Z, a–z, digits, punctuation and explicitly listed accented characters. Review paragraphs and spacing pairs before adding opt-in stylistic sets. Declare language support only after testing the full required repertoire and shaping.

## Scope decisions

First deliver local static builds. Defer variable axes until interpolation tests exist. Defer importing arbitrary binary fonts, hosted collaboration, remote MCP, automatic publishing, autonomous source changes and model training. Nibfire is the application name and Mythic Uncial and Rillmark are the reference families. See [acceptance](ACCEPTANCE.md) for measurable gates.
