# Check a project's letters by language

Use a coverage report to decide what needs drawing before you proof a word. From a workspace with a new project ID, try Spanish, German and Greek.

```sh
nibfire init study --extended
nibfire coverage study --language es --json
nibfire coverage study --language de --json
nibfire coverage study --language el --json
```

The Spanish result has `covered` and `required` both equal to 66. New extended projects also score 60/60 for German and 69/69 for Greek. An older 140-character project scores 58/60 for German. Its `missing` entries are `U+00DF` and `U+1E9E`, corresponding to `ß` and `ẞ` in `missing_characters`. The arrays share the same code point order. An incomplete inventory is a successful measurement. Check `data.complete` in CLI JSON before using the result as a gate.

## Check every profile from Python

```python
from nibfire import Workspace
from nibfire.coverage import languages

with Workspace(".") as workspace:
    for language in languages():
        result = workspace.coverage("study", language)
        print(language, result["covered"], result["required"])
        if result["complete"]:
            print("Try this proof", result["sample"])
        else:
            print("Missing letters", result["missing_characters"])
```

## What counts

For the six Latin (`Latn`) profiles in `core-letters-v1`, start with A–Z and a–z. Add both cases of the letters below. The links point to the main Unicode CLDR 47 exemplar sets used to cross-check these inventories. Nibfire checks a single uppercase sharp S explicitly because uppercasing ß can yield SS.

| Profile | Extra lowercase letters | Required | Gaps closed since the 140-character starter |
| --- | --- | ---: | --- |
| [German de](https://github.com/unicode-org/cldr/blob/release-47/common/main/de.xml) | ä ö ü ß | 60 | ß ẞ |
| [English en](https://github.com/unicode-org/cldr/blob/release-47/common/main/en.xml) | None | 52 | None |
| [Spanish es](https://github.com/unicode-org/cldr/blob/release-47/common/main/es.xml) | á é í ñ ó ú ü | 66 | None |
| [French fr](https://github.com/unicode-org/cldr/blob/release-47/common/main/fr.xml) | à â æ ç é è ê ë î ï ô œ ù û ü ÿ | 84 | Æ æ ÿ Œ œ Ÿ |
| [Italian it](https://github.com/unicode-org/cldr/blob/release-47/common/main/it.xml) | à è é ì ò ù | 64 | None |
| [Portuguese pt](https://github.com/unicode-org/cldr/blob/release-47/common/main/pt.xml) | á à â ã ç é ê í ó ò ô õ ú | 78 | Ã Õ ã õ |

The [Greek el](https://github.com/unicode-org/cldr/blob/release-47/common/main/el.xml) profile uses `Grek` and a separate inventory of 69 letters. It includes 24 capitals, 25 lowercase forms including final sigma, and 20 vowels with tonos, dialytika or both. See [Greek and diacritics](SCRIPTS.md) for shaping tests. Both current extended families cover all seven inventories.

Use the exact lowercase IDs shown above. Unknown IDs, including regional variants, fail instead of falling back to a different inventory. Profiles ship with Nibfire and work offline.

The report reads the project's shared character mappings. A precomposed ñ counts only when U+00F1 is mapped. A separate n and combining tilde cannot satisfy that check. Alternate drawings without Unicode mappings do not affect the result.

**Complete** means every listed letter is mapped. The letter counts exclude punctuation, French spacing, decomposed accents and regional conventions. The extended starter separately maps ¡ and ¿. The sample is a short proof suggestion. It may omit some required letters or contain letters you still need to draw. The [source format](FORMAT.md) limits which characters can currently be added. Validate each compiled cut and [inspect rendered proofs](QUALITY.md) before making language support claims.
