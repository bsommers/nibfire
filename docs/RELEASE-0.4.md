# Nibfire 0.4.0rc1 · readiness report

**Hold the stable tag.** This is a software release candidate. Native Modern Greek reader sign-off and observation of the physical print remain pending. The latest published version stays at [v0.3.0](https://github.com/bsommers/nibfire/releases/tag/v0.3.0).

## What changed

- [Mythic Uncial and Rillmark](FAMILIES.md) have 232 mappings in each extended cut. Their seven core-letter profiles cover six Latin inventories and modern monotonic Greek.
- Six combining marks support composition and attachment. [Manual anchor overrides](SCRIPTS.md#adjust-an-attachment) are shared by Text and Display and can be reset to generated placement.
- The Greek review identified disappearing accent distinctions and merged marks. Revised vowel strokes and spacing are covered by [digital evidence](GREEK-REVIEW.md) and a [print preflight](PRINT.md).
- [Polytonic Greek](POLYTONIC.md) is scoped for later development. It is outside the 0.4 coverage claim.

## Reproduce the technical checks

From a clean clone, follow [verification](VERIFICATION.md). Install the QA extra, run the harness, build the source archive and wheel, and repeat the suite outside the checkout with the wheel installed. Run the [print packet preflight](PRINT.md) and verify its four font fingerprints before accepting any paper report.

The code license is Apache-2.0. Each family has its own OFL-1.1 copyright notice. The wheel must include LICENSE, LICENSE.codex-coding, NOTICE and the OFL text. Separate public font distribution requires its own approval. See [packaging](PACKAGING.md).

## Paper and reader gate

Give the reader the [four-page PDF](assets/greek-proof.pdf) without the coordinator key. Record the page codes, measured scale, comfortable sizes, accent errors and transcriptions as described in [the protocol](GREEK-REVIEW.md). The reviewed PDF has SHA-256 `cf863d802b7e5baf410ae7a5485d19bf20a6246b18568a1c36b19fcbea2ca9c0`. A changed proof requires a new review.

Do not recommend a minimum point size from a raster check. Investigate any missing or merged accents, clipped strokes or misread words. Record corrections and retest affected cuts. The maintainer decides whether the results support a stable release. Individual MCP host configurations and screen reader use also remain unverified.

## Upgrade and rollback

Keep an independent backup of projects, including hidden history and rights files. Start a new sibling with `nibfire init atlas --family rillmark --extended` to inspect the candidate. Opening older sources preserves their existing drawings.

For rollback, use a separate environment with the verified 0.3.0 wheel and the original 0.3 project copies. The previous parser cannot open new alphabet records or anchor overrides. Keep candidate sources in a separate folder for later use. Never strip glyphs or anchors to make a downgrade work. Rebuild from the intended version and recheck any revision-bound review packages.

## Local candidate evidence

The wheel rebuilt from the source archive matched byte for byte. A clean Python 3.13 installation ran 74 tests. Each cut recorded 78 FontBakery passes, three informational items and 46 skipped checks under the offline Universal profile. The wheel contained all four license and notice files. A v0.3.0 extended project returned identical inspection JSON before the upgrade, under the candidate, and after reinstalling the earlier wheel. Browser review exercised a β anchor override and automatic reset. All eight monochrome checks of the print row passed at 300 and 600 dpi.
