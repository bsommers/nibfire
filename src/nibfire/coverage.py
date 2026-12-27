"""Offline letter inventories for source review. See docs/COVERAGE.md."""

from string import ascii_letters

from .errors import ForgeError

# Each Latin profile adds these lowercase letters to A–Z and a–z.
# Keep samples within the inventory plus a plain space.
_LATIN = {
    "de": ("äöüß", "Grüße aus Köln"),
    "en": ("", "Amber light"),
    "es": ("áéíñóúü", "El pingüino soñó"),
    "fr": ("àâæçéèêëîïôœùûüÿ", "Le cœur de Noël"),
    "it": ("àèéìòù", "Caffè in città"),
    "pt": ("áàâãçéêíóòôõú", "Canções de verão"),
}


_GREEK = "ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩαβγδεζηθικλμνξοπρσςτυφχψωΆΈΉΊΌΎΏάέήίόύώΪΫϊϋΐΰ"


def languages() -> list[str]:
    """Return the available profile IDs in stable order."""
    return sorted([*_LATIN, "el"])


def report(characters, language: str) -> dict:
    """Count exact mapped scalars without case folding or normalization."""
    if not isinstance(language, str) or language not in languages():
        raise ForgeError(
            "INVALID_ARGUMENT", "Unknown language profile", available=languages()
        )
    if language == "el":
        required = set(_GREEK)
        sample = "Καλημέρα κόσμε"
    else:
        extra, sample = _LATIN[language]
        # Default Unicode uppercasing expands ß into two S characters.
        capitals = extra.replace("ß", "ẞ").upper()
        required = set(ascii_letters + extra + capitals)
    missing = sorted(required.difference(characters))
    return {
        "language": language,
        "script": "Grek" if language == "el" else "Latn",
        "profile": "core-letters-v1",
        "required": len(required),
        "covered": len(required) - len(missing),
        "complete": not missing,
        "missing": [f"U+{ord(char):04X}" for char in missing],
        "missing_characters": missing,
        "sample": sample,
    }
