# Modern Greek print proof

[Download the four-page reading proof](assets/greek-proof.pdf). Each page uses a different cut. Give readers only the printed sheets. Keep the key below hidden until observations are recorded.

## Print and read

1. Choose US Letter, portrait, single-sided, monochrome, actual size (100%). Disable page fitting, toner saving and automatic enhancements. Use the same paper and printer settings throughout.
2. Measure between the centers of the two outer ticks on each bottom scale. The span should be 50 mm. If the scale is visibly off, correct the print settings before comparing point sizes.
3. Shuffle the sheets. Ask a fluent native Greek reader to read section A aloud in normal light at a comfortable distance. Record the first reading, pauses, mistaken words and the smallest comfortable size. The 8 pt line is a stress test. Assess each cut for its intended use.
4. In B01 check letter differentiation, especially σ and ς. In B02 inspect tonos, dialytika and their combinations on ΐ and ΰ. In B03 and B04 look for differences between equivalent composed and decomposed words. In B05 listen for accent-dependent readings. Ask what feels unfamiliar or tiring.
5. Write down sheet and row, printed word, first reading, issue and severity. Keep reader identity private. Record date, paper, printer, resolution, measured scale, reading distance and the 16-character font fingerprint in the footer. Compare observations before revealing the key.

Repetition across sheets can teach the words. Vary page order between readers and flag memorized passages. This is a qualitative comparison. A successful digital check cannot establish native-reader acceptance or physical print quality.

## Coordinator key

| Sheet | Family | Cut |
| --- | --- | --- |
| K7 | Rillmark | Display |
| M2 | Mythic Uncial | Text |
| P9 | Rillmark | Text |
| T4 | Mythic Uncial | Display |

A missed accent that changes the first reading, a merged mark or an ambiguous letter at an intended size deserves a recorded issue and another proof after correction. Keep cosmetic preferences separate. Report unresolved findings and attach the review decision to the specific font fingerprints.

## Rebuild and preflight

Run from the checkout with Python 3.13, uv and Ghostscript on the path. This regenerates the PDF from both extended starters and prints the full SHA-256 digest of each compiled TrueType file. The command sends no print jobs.

```sh
uv run --locked --extra qa --with reportlab==4.4.10 python scripts/print_proof.py --preflight
```

ReportLab is an isolated proofing dependency. Without Ghostscript omit `--preflight` to regenerate only. The generator shapes each sample in Greek with HarfBuzz and draws the TrueType outlines as PDF paths. The Greek samples are visual specimens and cannot be searched as text. Labels use standard PDF fonts. Source phrases are in [the generator](../scripts/print_proof.py).

The optional check renders every page to monochrome at 300 and 600 dpi. For B02 it expects 48 separate ink regions at 16 pt, counting corner contacts as connected. These are 20 base letters, 14 single accents, four pairs of dots and two groups of three marks. The check caught touching marks in early Display proofs. The revised specimens passed all eight checks using Ghostscript 10.06.0. This count covers one row at two resolutions. It can miss offsetting defects and does not model ink spread, paper texture, driver scaling or a reader's judgment.

For the wider release checks see [font quality](QUALITY.md) and [Greek shaping](SCRIPTS.md).
