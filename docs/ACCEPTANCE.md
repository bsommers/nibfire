# Acceptance ledger

The harness runs the shared automated suite for each milestone. Manual criteria are tracked separately in [project state](STATE.md). Green checks alone cannot certify font quality.

AC-001 **FR-001** — Review the inventory in STATE, three source assessments in RESEARCH and six surfaces in SPEC. Verify local documentation links.

AC-002 **CON-001, NFR-001** — Harness dependency validation, parsed client examples, matching proposal fixture and proof coverage checks. Review contracts manually.

AC-003 **FR-002, FR-003, NFR-001** — Two clean builds per cut match byte for byte. Reopen UFO and TTF. Check names, units, glyph zero, space, eight nonempty letters and surviving counters. Invalid coordinates and unknown primitives produce no artifact.

AC-004 **FR-004** — Shape all positive samples with no missing glyphs. Reject RIVER with I and V. Review both sizes and cuts visually. Simulate a failing second cut. Preserve prior pair.

AC-005 **FR-006** — Competing saves reject stale edits. Undo restores geometry. Kill the writer mid-save and recover a complete revision.

AC-006 **FR-005, NFR-002** — Exercise all five tools in a test host, then verify discovery in each documented client. Reject escaping paths and unauthorized edits.

AC-007 **FR-005, NFR-003** — Compare build IDs across six interfaces. Complete keyboard-only edits, screen reader review and local origin rejection tests.

AC-008 **FR-007** — Rebuild a second family without engine edits, inspect packaging notices, verify coverage and archive approved proofs with hashes and QA reports.
