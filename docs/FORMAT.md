# Source and artifact format · v1 developer preview

Keep each project in `projects/<project>/`. A project ID matches `[a-z][a-z0-9-]{0,62}` in full. Reject reserved device names and duplicates after case folding. All text is UTF-8. Require schema version 1 on each source. Reject duplicate keys, unknown fields, nonfinite numbers and executable expressions. Preserve original files on incompatible versions.

## Shared drawing

Existing drawings without `family_id` retain Mythic Uncial attribution. Rillmark stores `"family_id": "rillmark"` alongside `"license": "OFL-1.1"`. Both participate in the revision. Recipe family names are editable labels. Keep the starter identity intact.

The following excerpt from `glyphs.json` illustrates H. Coordinates are design units, positive up from baseline zero. An ID belongs to a primitive within a glyph. A Unicode scalar may map to only one default glyph. The optional E.ss01 uses null for its Unicode value.

```json
{
  "schema": 1,
  "upm": 1000,
  "license": "OFL-1.1",
  "glyphs": [{
    "id": "H", "unicode": 72,
    "primitives": [
      {"id": "left", "type": "stem", "x": 110, "y0": 0, "y1": 700},
      {"id": "right", "type": "stem", "x": 510, "y0": 0, "y1": 700},
      {"id": "bridge", "type": "bar", "x0": 110, "x1": 510, "y": 336}
    ]
  }]
}
```

Stem and bar coordinates describe centerlines. A diagonal takes two distinct endpoints. A ring takes a center and positive outer radii. Use explicit cubic contours for R and S with a start point and ordered triples of two controls and an endpoint per segment. Close paths explicitly and mark holes. Reject unknown types, open paths, empty ink except space, and self-intersections after expansion. The engine adds a visible .notdef at glyph zero and space with advance 280 and no contours. The excerpt omits the seven other required pilot letters.

## Extended repertoire

The loader requires the eight pilot records. The [repertoire](../src/nibfire/characters.py) permits additional printable ASCII, Latin, Greek and six combining marks. The engine supplies space and nonbreaking space. Use Adobe glyph names where available and uniXXXX for the remaining BMP mappings. Precomposed letters keep their own editable outlines. [Diacritics](SCRIPTS.md) describes generated anchors and shaping rules.

A stroke primitive has an id, type stroke, start coordinate and segments. Each segment contains one endpoint for a line or two control points and an endpoint for a cubic. A final endpoint equal to the start closes the stroke. The engine expands strokes using the cut's horizontal and vertical widths. A cubic primitive instead describes a closed filled shape with a boolean hole flag.

The optional kerning object in glyphs.json maps two covered characters to integer adjustments from −150 through 150 design units. 120 Mythic Uncial starter pairs include AV at −62. Existing pairs are editable through paths such as /kerning/AV. The compiler generates OpenType positioning. When E.ss01 is present the compiler also generates a substitution for uppercase E. Standalone proofs with an E show both forms. No arbitrary feature source is executed.

## Style recipe

Example `display.yaml` uses a restricted YAML mapping of scalar values. Units are relative to the shared 1000 units per em. Widths must be positive. Derive contrast as bar width divided by stem width.

```yaml
schema: 1
family: Mythic Uncial Display
style: Regular
metrics: {cap_height: 700, x_height: 510, ascender: 990, descender: -250, line_gap: 0}
stroke: {stem_width: 118, bar_width: 72}
terminals: {serif_width: 64, serif_height: 46, bevel: 12}
carve: {baseline_jitter: 9, edge_roughness: 2.5, seed: 42}
spacing: {left_sb: 72, right_sb: 72, tracking: 28}
```

For `text.yaml` use family Mythic Uncial, Regular. Keep cap height 700. Use x-height 490, ascender 980, descender −250 and line gap 0. Set stem and bar widths to 68 and 54, serif width and height to 24 and 18, bearings to 55 each, seed to 42 and all effects and tracking to zero.

Expand strokes with terminals, apply bounded bevels and deterministic texture keyed by glyph, contour and point identity, then union overlaps and round once. Reject collapsed counters. Apply optical corrections to round and diagonal edges. Math symbols share an advance. For an unadjusted glyph, translate the final ink minimum to the left bearing. Advance equals ink width plus both bearings plus tracking. For 500 units of ink in Display, advance is 672. Do not add CSS tracking again. Space uses its own advance. Record overshoot and bounds against line metrics.

## Build record

An immutable `output/<build_id>/manifest.json` lists schema, project, revision, style, code points, tool versions, options, timestamp policy, warnings and artifacts with relative paths, byte sizes and SHA-256 digests. Hash directory contents via a sorted list of relative paths and file digests. Never include the manifest in its own digest list. Individual cuts are independent. A comparison requires two successful builds of the same revision and records both IDs. A failed second cut cannot replace an accepted pair.

See [packaging](PACKAGING.md) for the six required fields in `rights.json`. Rights bind to a revision and are included in the archive separately. Missing rights block distribution. Optional feature source `features.fea` enters the revision only once feature support ships. Reject unsupported files that claim to affect compilation.

## Anchor overrides

A glyph may carry a nonempty `anchors` object such as `{"top":[310,810]}`. Its keys must be attachment names available on that glyph. The loader rejects unknown names, fractions, booleans and coordinates outside ±4096. The compiler applies overrides to the named parent after component expansion and automatic anchor generation. Reset removes the key and removes the object when empty. The source revision includes overrides. See [editing](SCRIPTS.md#adjust-an-attachment).
