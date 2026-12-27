# Interface contracts · v1 developer preview

CON-001 All adapters call one application service. Only local callers may create and edit projects. The API is an embedded Python library. The browser gateway is private to the local UI. A public network API would need a separate authentication and compatibility proposal.

| Operation | Arguments | Success | Authority |
| --- | --- | --- | --- |
| families | none | family IDs mapped to names | read only |
| coverage | project, language | core letters and gaps | read only |
| init | project, optional family and extended | project, revision, styles and coverage | local user, create only |
| inspect_project | project | revision, styles, coverage and diagnostics | read |
| build_font | project, style, optional revision | build_id, revision and manifest | bounded worker, output only |
| validate_font | build_id | passed, diagnostics and coverage | read build, write report |
| render_specimen | build_id, text | proof ID and relative location | read build, write proof |
| propose_change | project, revision, changes | normalized diff and affected styles | preview only |
| apply_change | project, revision, reviewed diff | new revision and undo reference | local write access |
| quality | project, style, build ID, optional baseline | PNGs and JSON report | writes proof artifacts |
| undo or redo | project, revision | restored revision and reverse reference | local write access |
| package (CLI) | project, revision, rights | review archive path, builds and SHA-256 | local files only |

The [CLI](USER-GUIDE.md) maps inspect, build, validate and specimen to the corresponding service calls. A project or style mismatch with a build fails before processing. Specimen defaults to HERO STONE at 14 and 72 px. The [MCP subset](MCP.md) exposes inspect, check_coverage, build, validate, render, propose and five [glyph workflows](MCP.md). See [editing](EDITING.md) for /drawing and /components paths. TUI supports numeric edits and report navigation. Desktop adds drawing. Web provides local comparisons and reviewed edits. None of these interfaces publish.

Use lowercase text or display as style IDs. Revision and build IDs are opaque strings scoped to the workspace. Treat them as lookup keys, never paths. Resolve a missing build revision argument by snapshotting the current source and returning its revision. To compare cuts, pin or compare revisions. Patch paths address allowlisted fields of the logical project, for example `/display/stroke/stem_width`. Each change replaces one existing value. Validate the complete proposal atomically. Reject duplicate targets and stale revisions. Applying requires a new revision check and the exact reviewed diff.

## Results and recovery

CLI `--json` writes one UTF-8 envelope to stdout and diagnostics to stderr. The Python binding returns the data object or raises ForgeError with code, message and details. MCP uses structured results and signals tool errors separately from protocol errors. Failed validation raises VALIDATION_FAILED and exits with status 4. The sample IDs below abbreviate 64-character hexadecimal values.

```json
{"version":1,"ok":true,"data":{"project":"mythic-uncial","style":"text","revision":"rev1","build_id":"b1","manifest":"output/b1/manifest.json"}}
```

```json
{"version":1,"ok":false,"error":{"code":"MISSING_GLYPHS","message":"Proof requires unavailable characters","details":{"missing":["I","V"]}}}
```

| CLI exit | Example codes | Recovery |
| --- | --- | --- |
| 0 | successful operation | use returned IDs |
| 2 | INVALID_SOURCE, MISSING_GLYPHS, INVALID_ARGUMENT | fix the named input |
| 3 | NOT_FOUND, STALE_REVISION, ALREADY_EXISTS | inspect and rebase |
| 4 | COMPILER_FAILED, VALIDATION_FAILED | inspect the stage and report |
| 5 | ACCESS_DENIED, LIMIT_EXCEEDED | check scope and workload |
| 1 | INTERNAL | preserve evidence and report |
| 130 | CANCELLED | retry from last complete state |

Within v1 allow additive optional response fields. Clients ignore unknown response fields and fail closed on unsupported major versions. Reject unknown write fields. Breaking changes need a new major version, migration guide, backup and dry run. No automatic source upgrade.
