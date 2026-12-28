# Braids, dragon heads and ornamental staves

The four Keelthorn cuts share 15 original decorations. They occupy the Unicode Private Use Area (PUA) from U+E000 through U+E00E. Select a Keelthorn font before inserting them. Other fonts can assign entirely different designs to these positions.

The compass, stag and prow are modern bindrune-inspired illustrations. They have no assigned pronunciation, translation or historical meaning. For writing, use the [Unicode runic alphabets](RUNES.md).

## Ornament key

| Code | Name | Placement |
| --- | --- | --- |
| U+E000 | braidHorizontal | Repeat between corners or endcaps |
| U+E001 | braidVertical | Stack on the left and right edges |
| U+E002 | cornerNW | Upper left, joins right and down |
| U+E003 | cornerNE | Upper right, joins left and down |
| U+E004 | cornerSW | Lower left, joins right and up |
| U+E005 | cornerSE | Lower right, joins left and up |
| U+E006 | dragonLeft | Left endcap facing outward |
| U+E007 | dragonRight | Right endcap facing outward |
| U+E008 | dividerDiamond | Pierced lozenge between words |
| U+E009 | dividerArrow | Double-ended arrow between headings |
| U+E00A | staveCompass | Pointed compass with diamond braces |
| U+E00B | staveStag | Branching antlers on a central stave |
| U+E00C | staveProw | A mast, folded sail and keel |
| U+E00D | knotShield | Two interlocked lozenges |
| U+E00E | braidClasp | Replace a horizontal repeat with this central clasp |

## Make a heading

Each ornament advances 700 design units on the 1,000-unit grid. Set tracking to zero. Keep the same cut throughout a connected border so the ribbon widths match. The nine tiles below span 6.3 em.

```python
braid = "\ue000" * 3
heading = "\ue006" + braid + "\ue00e" + braid + "\ue007"
print(heading)
```

In HTML, assign the following element a Keelthorn font and keep it on one line. Use `aria-hidden` on purely decorative elements.

```html
<div aria-hidden="true" style="letter-spacing:0; white-space:nowrap">&#xE006;&#xE000;&#xE000;&#xE000;&#xE00E;&#xE000;&#xE000;&#xE000;&#xE007;</div>
```

## Tile a closed frame

Place each tile on a square grid at **0.7 em** steps horizontally and vertically. At 100 px, each step is 70 px. Text line height usually exceeds this distance, so position rows explicitly. Avoid adding spaces or changing the baseline between adjacent tiles. Use an independent layout for the enclosed text.

```python
def frame(columns, rows):
    if min(columns, rows) < 2:
        raise ValueError("A frame needs at least two rows and columns")
    for row in range(rows):
        if row in (0, rows - 1):
            left, right = ("\ue002", "\ue003") if row == 0 else ("\ue004", "\ue005")
            yield 0, row, left + "\ue000" * (columns - 2) + right
        else:
            yield 0, row, "\ue001"
            yield columns - 1, row, "\ue001"


for column, row, text in frame(12, 4):
    print(column * 70, row * 70, text)
```

The example reports the x position and downward baseline offset from the first row. A vector renderer can combine neighboring paths before painting to prevent hairlines at antialiased joins.
