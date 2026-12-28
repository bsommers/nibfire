# Keelthorn · North Sea study 01

A Viking-inspired Latin display face for short titles. Rising crossbars suggest a slanted cut across wood. The O has six sides, the T a pitched head and the I a short cross-stroke. Lowercase input sets small capitals at 78% scale with extra stroke weight.

![Keelthorn alphabet, Nordic names and longship](Keelthorn.png)

Use the TTF on desktop or the WOFF2 in a browser. Try **ÞÓR · ÆGIR · SKAÐI**, **North Wind** and **Fjord 975** at 36–96 px. This original design uses Latin characters. It has no encoded runes or conventional lowercase.

## Rebuild

From the Nibfire checkout root, with Inkscape on the path, run the following commands. If working from the ZIP, copy the two Python files and OFL.txt to examples/keelthorn first.

```sh
uv sync --locked --extra qa --python 3.13
.venv/bin/python examples/keelthorn/build.py
.venv/bin/python examples/keelthorn/specimen.py
```

Output goes to output/keelthorn. Edit the LETTERS and SIGNS paths in build.py to change the design. Each pair is an X and Y coordinate in a 1,000-unit grid, with baseline 0 and nominal cap line 700. Single points form diamond punches. The specimen uses the actual font outlines shaped by HarfBuzz.

The study has 132 mapped characters and 60 pair adjustments. FontBakery Universal offline reported 73 passes, three informational results, 50 skips and one contour-count warning. Small caps such as b and e have different counters from conventional lowercase. This standalone experiment is separate from the two registered release families.

Keelthorn drawings and fonts use [SIL OFL 1.1](OFL.txt). Keep the notice with copies of the fonts. The generator code follows Nibfire’s Apache-2.0 license.
