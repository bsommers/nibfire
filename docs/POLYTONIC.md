# Polytonic Greek engineering study

**Decision for 0.4** — Keep `el` scoped to modern monotonic letters. A separate proposed `el-polyton` profile should require character coverage, canonical equivalence and reviewed placement. Classical language tagging such as `grc` is a separate editorial decision. Historical letterforms, epigraphy, papyrological symbols and specialist musical or editorial marks need explicit scope.

## Inventory and evidence

Run `python scripts/polytonic_inventory.py > /tmp/nibfire-polytonic.json` from the activated checkout. The script compares both fresh extended starters with every assigned code point from U+1F00 through U+1FFF. It records the Unicode data version, original mapping, NFC and NFD sequences and unavailable parts. It does not draw or install anything.

Under Python 3.13 with Unicode 15.1.0, both starters map zero of the 218 letter-category entries in Greek Extended. The block has 233 assigned entries in total. Seventeen letters normalize to existing mappings. Today's proof validator checks exact input before shaping, so even these aliases can currently be rejected. The other 15 assigned entries are outside the letter category. Inventory them separately as spacing signs. The block alone cannot define language support.

The [Unicode chapter 7, Greek and Greek Extended](https://www.unicode.org/versions/Unicode17.0.0/core-spec/chapter-7/) describes breathing marks, iota placement and precomposed forms. Follow [Unicode normalization](https://www.unicode.org/reports/tr15/) for equivalence and ordering. Use the [OpenType GPOS specification](https://learn.microsoft.com/en-us/typography/opentype/spec/gpos) for contextual placement and mark attachment.

| Missing mark | Use in a first implementation |
| --- | --- |
| U+0304, U+0306 | Macron and breve for vowel length |
| U+0313, U+0314 | Smooth and rough breathings, including rho cases |
| U+0342 | Greek perispomeni with a Greek-specific outline |
| U+0345 | Iota subscript below lowercase vowels and adscript with capitals |

Reuse acute U+0301, grave U+0300 and diaeresis U+0308. Handle canonical aliases such as U+0343 and U+0344 in the input policy. Keep the original scalar inventory visible in coverage reports. Avoid compatibility folding, which can erase distinctions.

## Implementation sequence

1. Freeze a reviewed corpus and a versioned manifest for Greek and Coptic, Greek Extended and Combining Diacritical Marks. Include uppercase, lowercase, standalone accents and spacing punctuation. Record intentional exclusions and test raw scalar coverage independently from shapeable text.
2. Extend the drawing factories and `characters.repertoire()`. Use reusable base and mark geometry for canonical forms so edits propagate. Preserve independent overrides. Check source size against the 1 MiB limit and the expanded component budget. Benchmark the actual files before raising limits.
3. Extend `marks.py` beyond a vertical stack. A breathing next to an acute or grave needs horizontal placement. Design combined mark clusters or contextual substitutions, with separate attachment positions for perispomeni, dialytika and iota. Place titlecase marks to the upper left as appropriate. Allow uppercase iota adscript to consume space. Review uppercase words and titlecase separately. Generic top and bottom anchors cannot fully specify these combinations.
4. Generate longest-match `ccmp` substitutions and contextual forms, then position residual marks with `mark` and `mkmk`. Retain script-specific registration. Preserve canonical order for marks of equal combining class. Treat casing as a text operation and check expansions before shaping. Keep CLI, web, MCP and Python proof input policy consistent.
5. Test all four cuts against the corpus in HarfBuzz and browser engines. Compare NFC, NFD and partly composed input for advance, placement and visible equivalence. Reject .notdef, collisions and clipped line boxes. Check adjacent capitals, punctuation, stacked marks and 8–24 pt paper proofs. Require fluent polytonic reader review and record their decisions before making a language claim.

## Minimum regression cases

| Input | Canonical sequence | Watch for |
| --- | --- | --- |
| ἄ | 03B1 0313 0301 | Smooth breathing beside acute |
| ᾄ | 03B1 0313 0301 0345 | Independent upper and lower clusters |
| ᾧ | 03C9 0314 0342 0345 | Rough breathing, perispomeni and subscript |
| ᾈ | 0391 0313 0345 | Capital bearing and adscript advance |
| ῗ | 03B9 0308 0342 | Clearance above diaeresis |
| Ῥ | 03A1 0314 | Initial breathing on rho |

This is a research plan. The candidate implements modern monotonic Greek and automatic or manually adjusted anchors only.
