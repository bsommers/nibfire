# Keelthorn · four cuts for the North Sea

![Keelthorn Iron, the four cuts, three historical rune rows and original ornaments](Keelthorn-Family.png)

Use **Iron** for a shield, poster or masthead. Squared shoulders give the O a broad octagonal counter. A heavy lintel spans the T, and the R opens into a diagonal leg. Compare the same words across the other three cuts at 48–96 px.

| Cut | Design | Nominal stave |
| --- | --- | ---: |
| Regular | Original chisel cuts and rising crossbars | 99 units |
| Iron | Wide, flared hammer ends and reinforced joints | 166 units |
| Elder | Narrower staves, a diamond O and open angular skeletons | 66 units |
| Storm | Heavy silhouette with repeatable edge chips | 122 units |

Each cut covers 190 characters. The 132 Latin and symbol mappings include printable ASCII, selected Nordic letters and typographic punctuation. Lowercase input produces small capitals. The [Runic guide](RUNES.md) lists 40 distinct letters shared across the 24-letter Elder row and the two 16-letter Younger rows, plus three separators. The [ornament key](ORNAMENTS.md) gives all 15 private-use mappings, including braid tiles, corners, dragon terminals and modern decorative staves.

## Try an inscription

Open **Keelthorn.html** from the generated ZIP in a browser. It embeds all four WOFF2 fonts, works offline and sends no text to a server. Choose a cut and a character row independently. Clear the sample, click individual characters or insert a row. Copy the Unicode string into a document with the matching font installed. For a joined border, disable tracking. Selecting a font leaves spelling unchanged.

Install the four TTF files for desktop work. Some menus group the cuts under Keelthorn, while older menus may show Keelthorn Iron, Elder and Storm separately. Use the WOFF2 files for websites. Keep OFL.txt with redistributed fonts.

## Rebuild and verify

This is a standalone design study, separate from Nibfire’s registered starter projects. Run from the Nibfire checkout root with Inkscape available. If using the kit, place its Python files, sampler.html, guides and OFL.txt under examples/keelthorn before rebuilding.

```sh
uv sync --locked --extra qa --python 3.13
.venv/bin/python examples/keelthorn/build.py
.venv/bin/python examples/keelthorn/verify.py
.venv/bin/python examples/keelthorn/family.py
```

The output folder is `output/keelthorn`. Open the HTML or extract Keelthorn.zip. Run `sha256sum -c SHA256SUMS` inside the extracted kit to check the eight binaries. The optional specimen.py script redraws the [original Regular study](Keelthorn.png).

Edit paths in build.py and runes.py on a 1,000-unit grid with baseline 0 and cap height 700. A single point punches a diamond. The Storm edge cuts use the character code as the random seed. The standalone verifier compares both formats, the full repertoire, outlines, advances, shaping and cut differences. Offline FontBakery Universal recorded 73 passes, 3 informational results, 50 skips and a contour-count warning per cut. The small-cap drawings differ from typical lowercase counter patterns.

Keelthorn drawings and fonts use [SIL OFL 1.1](OFL.txt). The generator code follows Nibfire’s Apache-2.0 license.
