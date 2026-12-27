# Prepare a local review archive

Use this command to hand a reviewer two static cuts of one revision. It builds in a trusted local [workspace](USER-GUIDE.md), writes a ZIP under `output/` and makes no network requests. It has no publication or upload step.

## Record the rights

Both Mythic Uncial and Rillmark start with a family-specific copyright line, the [shared OFL body](../src/nibfire/OFL.txt) and a revision-specific `rights.json` in the project directory. The unedited starters are ready to package. The starter identity in `glyphs.json` determines the required original attribution. Projects without a family ID retain Mythic Uncial attribution. Changing the recipe names leaves that attribution intact in both fonts, proofs and the archive.

For the Mythic Uncial example, use `projects/mythic-uncial/rights.json`. Run `nibfire inspect mythic-uncial` to see its revision. After editing, review authorship and permissions before updating the revision in rights.json. Keep all six fields. The following template illustrates the record for an edited project.

```json
{
  "creator": "REPLACE_WITH_AUTHORS",
  "source": "REPLACE_WITH_DESIGN_ORIGIN",
  "permission": "REPLACE_WITH_EVIDENCE_OF_AUTHORITY",
  "license": "OFL-1.1",
  "notices": "REPLACE_WITH_REQUIRED_NOTICE_TEXT",
  "revision": "REPLACE_WITH_CURRENT_REVISION"
}
```

The record covers both cuts. Use this workflow only when one rights statement covers their entire content. Do not put credentials, private correspondence or sensitive paths in the file. Its values are included in the ZIP. The command checks structure and revision. It rejects the exact bundled notice of a different starter. A human must verify the truth of the statement, authorization for each asset and license obligations. The project's Apache-2.0 license does not select the font license.

## Prepare both cuts

```sh
REV=$(nibfire inspect mythic-uncial --json | python -c 'import json,sys; print(json.load(sys.stdin)["data"]["revision"])')
nibfire package mythic-uncial --revision "$REV" \
  --rights projects/mythic-uncial/rights.json --json
```

The result includes the relative `location`, archive `sha256`, revision and two build IDs. Keep the ZIP and digest together in your review notes. The filename includes the digest. Repeating the same input with the same pinned toolchain on one platform should yield identical bytes. Changing the rights record changes the package digest independently of the design revision.

| Member | Review |
| --- | --- |
| `OFL.txt` | Keep the complete license and copyright notice with both cuts of the chosen family. |
| `package.json`, `rights.json` | Confirm the two build IDs, source revision, permissions and notices. |
| `text/`, `display/` | Each contains `font.ttf`, `font.woff2`, `proof.html`, `validation.json` and the original build `manifest.json`. UFO files referenced in the build manifests remain in the workspace. |
| `SHA256SUMS` | Compare the hashes of every other member after extraction. On Linux, run `sha256sum -c SHA256SUMS` from the extraction directory. |

The conversion check decompresses each WOFF2 and verifies the binary and coverage. Open both self-contained HTML proofs and compare HERO STONE at 14 and 72 px. Check spacing, counters and joins. Review additional samples and intended language coverage separately. The archive includes the bundled OFL text. Additional third-party notices, source files and release approval remain separate.

## Recover from failures

* **NOT_FOUND or ACCESS_DENIED** — Use an existing, regular, single-link file under the workspace. Avoid parent components and symlinks.
* **INVALID_SOURCE** — Check the field list, duplicate keys, blank values and UTF-8 encoding.
* **STALE_REVISION** — Inspect again, review the new material and update the rights record only after confirming it still applies.
* **Compilation or validation failure** — Check the affected cut separately. No new ZIP appears until both cuts succeed. Earlier builds and proofs may remain.
