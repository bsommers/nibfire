# Acceptance ledger

The harness runs the shared automated suite for each milestone. Manual criteria are tracked separately in [project state](STATE.md). Green checks alone cannot certify font quality.

AC-001 **FR-001** — Review the inventory in STATE, three source assessments in RESEARCH and six surfaces in SPEC. Verify local documentation links.

AC-002 **CON-001, NFR-001** — Harness dependency validation, parsed client examples, matching proposal fixture and proof coverage checks. Review contracts manually.

AC-003 **FR-002, FR-003, NFR-001** — Two clean builds per cut match byte for byte. Reopen UFO and TTF. Check names, units, glyph zero, space, eight nonempty letters and surviving counters. Invalid coordinates and unknown primitives produce no artifact.

AC-004 **FR-004** — Shape all positive samples with no missing glyphs. Reject RIVER with I and V. Review both sizes and cuts visually. Simulate a failing second cut. Preserve prior pair.

AC-005 **FR-006** — Competing saves reject stale edits. Undo restores geometry. Kill the writer mid-save and recover a complete revision.

AC-006 **FR-005, NFR-002** — Exercise all eleven tools in a test host, then verify discovery in each documented client. Reject escaping paths and unauthorized edits.

AC-007 **FR-005, NFR-003** — Compare build IDs across six interfaces. Complete keyboard-only edits, screen reader review and local origin rejection tests.

AC-008 **FR-007** — Rebuild a second family without engine edits, inspect packaging notices, verify coverage and archive approved proofs with hashes and QA reports.

AC-009 Compare Text and Display at reading and title sizes. Verify accented capitals match their lowercase repertoire and both fonts contain a nonbreaking space. Compare stored rasters with fresh builds.

AC-010 Move a Bézier control, snap a node and reject an unwanted change. Confirm component translation, cycle rejection, undo across restarts, redo invalidation on a branch and recovery after interruption.

AC-011 Exercise all eleven MCP operations over stdio. Compare three distinct proposed builds, inspect real PNGs and verify that source and history remain unchanged.

AC-012 Run the Universal profile offline for both reference cuts, check deterministic font bytes, verify regression failures, install and test the wheel, and verify distribution checksums against the tagged commit. The automated harness covers the product tests and font checks. Artifact installation and release verification are separate release steps.

AC-013 — Preserve the v0.3 extended revision, isolate new project data and fail before writing an unknown starter.

AC-014 — Check complete and incomplete letter inventories, missing scalars and invalid languages through automated profile and adapter tests.

AC-015 — Compile Text and Display for both families, verify distinct rendered specimens and inspect embedded attribution and packaged OFL notices.

AC-016 — All six Latin profiles complete in new extended projects, including both cases of sharp S, ligature letters and the missing accented letters. Verify old sources without rewriting them.

AC-017 — Check mark widths, OpenType attachment features, canonical composition and actual shaping positions.

AC-018 — Inspect modern monotonic Greek mappings, distinguish final sigma, check punctuation and verify mixed-script proofs and language reports.

AC-019 — Validate and reset base and mark coordinates across cuts. Check shaping offsets, stale edits, undo and redo, GUI input and the API adapters.

AC-020 — Exercise accent distinctions, all four font builds and automated verification. Record the separate [candidate gates](RELEASE-0.4.md). A passing technical checklist does not authorize publication.
