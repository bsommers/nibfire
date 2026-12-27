# Start a family study

A project ID names your working folder. A family ID selects the starting drawings and recipes. Create several projects from one family to try independent directions. Each gets its own revision history.

![A shared proof in Mythic Uncial and Rillmark](assets/families.png)

| Family ID | Design | Text and Display stems | Extended kerning |
| --- | --- | --- | --- |
| mythic-uncial | Flared terminals and carved Display edges | 68 and 118 units | 120 pairs |
| rillmark | Circular bowls, low bridges and flat terminals | 76 and 116 units | 87 pairs |

## Compare the same words

Run these commands in a fresh workspace with the current checkout installed.

```sh
nibfire families
nibfire init book --family mythic-uncial --extended
nibfire init signs --family rillmark --extended
nibfire coverage signs --language es
nibfire web
```

Choose **signs** and enter “Orbit 42   Café   Mañana” without quotation marks. Compare the width of O and the terminal of t at 72 px. Switch to **book** and repeat at 14 px. Use **Core letter coverage by language** to see gaps before choosing other words. The [profile guide](COVERAGE.md) explains exactly what each count measures.

Omit `--extended` for the eight-letter exercise. The [desktop and terminal](DESKTOP.md) can open either project. Coordinate paths depend on the drawing, so inspect the selected glyph before applying a change copied from another family.

## Build from Python

```python
from nibfire import Workspace

with Workspace(".") as work:
    for family in work.families():
        project = work.init("demo-" + family, family=family, extended=True)
        audit = work.coverage(project.project, "es")
        if audit["complete"]:
            for style in project.styles:
                cut = work.build_font(project.project, style, project.revision)
                print(work.render_specimen(cut.build_id, audit["sample"]).location)
```

## Add another starter

Register a stable key and a Family in [families.py](../src/nibfire/families.py). Supply a display name, a drawings factory accepting a boolean and a recipe factory accepting text or display. Return fresh dictionaries on each call. Use [Rillmark](../src/nibfire/rillmark.py) as an example. Keep executable code in the installed package. Projects contain editable data only.

Preserve the shared pilot, unique scalar mappings, the supported [source schema](FORMAT.md) and distinct recipe names. The current registry assumes original OFL starters with the same notice convention. Review rights and attribution before registering new material. Add geometry tests, inspect both cuts at reading sizes and commit reviewed raster fixtures. Run [verification](VERIFICATION.md) including the FontBakery sweep. New scripts also require repertoire, drawing, shaping and reader review.
