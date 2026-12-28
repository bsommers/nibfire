# Keelthorn · Runic writing

For a Viking Age Scandinavian title, start with **Younger Futhark**. For an older Germanic inscription, try **Elder Futhark**. The names Regular, Iron, Elder and Storm select a visual cut. Every cut includes both rune rows. The Elder cut can display Younger Futhark just as Iron can display Elder Futhark.

## Copy a row

Select one of the following lines, paste it into a Unicode-aware editor and apply a Keelthorn font. The spaces show the conventional groups within each row. Remove them for a continuous alphabet.

### Elder Futhark · 24 letters

```text
ᚠᚢᚦᚨᚱᚲᚷᚹ ᚺᚾᛁᛃᛇᛈᛉᛊ ᛏᛒᛖᛗᛚᛜᛞᛟ
```

### Younger Futhark · long-branch · 16 letters

```text
ᚠᚢᚦᚬᚱᚴ ᚼᚾᛁᛅᛋ ᛏᛒᛘᛚᛦ
```

### Younger Futhark · short-twig · 16 letters

```text
ᚠᚢᚦᚭᚱᚴ ᚽᚿᛁᛆᛌ ᛐᛓᛙᛚᛧ
```

### Runic punctuation

Use ᛫ (U+16EB) for a single point, ᛬ (U+16EC) for multiple points and ᛭ (U+16ED) for a cross. Try `ᚠᚢᚦᚬᚱᚴ᛬ᚼᚾᛁᛅᛋ᛬ᛏᛒᛘᛚᛦ`. These are punctuation characters. Keep decorative borders outside the inscription.

## Choose the encoded forms

Unicode gives these traditions a shared Runic script. Keelthorn maps **40 distinct letters and three punctuation characters**. Nine positions distinguish the two Younger rows. The remaining seven positions use the same code points. For example, the fourth rune in each Younger row has a separate encoding, while both start with ᚠ (U+16A0). The [Unicode Runic chart](https://www.unicode.org/charts/PDF/U16A0.pdf) lists the character names.

| Younger position | Long-branch | Short-twig |
| --- | --- | --- |
| 4 | ᚬ U+16AC | ᚭ U+16AD |
| 7 | ᚼ U+16BC | ᚽ U+16BD |
| 8 | ᚾ U+16BE | ᚿ U+16BF |
| 10 | ᛅ U+16C5 | ᛆ U+16C6 |
| 11 | ᛋ U+16CB | ᛌ U+16CC |
| 12 | ᛏ U+16CF | ᛐ U+16D0 |
| 13 | ᛒ U+16D2 | ᛓ U+16D3 |
| 14 | ᛘ U+16D8 | ᛙ U+16D9 |
| 16 | ᛦ U+16E6 | ᛧ U+16E7 |

For the long-branch h, use **ᚼ U+16BC**. The similar ᛡ U+16E1 belongs to a different tradition. The [Medieval Nordic Text Archive handbook, chapter 18](https://www.menota.org/handbook/v4/ch18) identifies the relevant Scandinavian forms and describes regional variation. When reading short twigs, compare the upper half-stave ᛌ with the lower half-stave ᛧ at the same baseline.

## Historical scope

The rows follow the alphabetic tradition described in [The Unicode Standard, section 8.7](https://www.unicode.org/versions/Unicode16.0.0/core-spec/chapter-8/), with the named Runic chart assignments for each branch variant. These are modern display drawings of historical characters. Individual inscriptions vary in shape, direction and spelling. Keelthorn presents upright left-to-right specimens. Its Latin text remains Latin. Transliteration, dating, translation and editorial reconstruction require separate language and inscription evidence.

The editable definitions in [runes.py](runes.py) provide `ELDER`, `YOUNGER`, `SHORT_TWIG`, `PUNCTUATION` and the `RUNES` path dictionary. To preserve the original character identities, copy the appropriate row directly. Font changes alone cannot convert Latin words to historical spellings.
