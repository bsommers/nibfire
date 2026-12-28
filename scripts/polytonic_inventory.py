"""Quantify Greek Extended against an installed Nibfire starter, without changing it."""

import json
import unicodedata as u
from tempfile import TemporaryDirectory

from nibfire import Workspace


def scalars(text):
    return [f"U+{ord(c):04X}" for c in text]


def inventory(coverage):
    mapped = set(coverage)
    rows = []
    marks = set()
    for code in range(0x1F00, 0x2000):
        char = chr(code)
        if u.category(char) == "Cn":
            continue
        parts = u.normalize("NFD", char)
        is_letter = u.category(char).startswith("L")
        if is_letter:
            marks.update(m for m in parts if u.combining(m))
        rows.append(
            {
                "code": scalars(char)[0],
                "name": u.name(char),
                "letter": is_letter,
                "nfd": scalars(parts),
                "nfc": scalars(u.normalize("NFC", char)),
                "mapped": char in mapped,
                "nfc_mapped": set(u.normalize("NFC", char)) <= mapped,
                "missing_parts": scalars(c for c in parts if c not in mapped),
            }
        )
    letters = [r for r in rows if r["letter"]]
    return {
        "unicode": u.unidata_version,
        "assigned": len(rows),
        "letters": len(letters),
        "direct_letters": sum(r["mapped"] for r in letters),
        "letters_with_mapped_nfc": sum(r["nfc_mapped"] for r in letters),
        "missing_combining_marks": scalars(sorted(marks - mapped)),
        "entries": rows,
    }


if __name__ == "__main__":
    with TemporaryDirectory() as root, Workspace(root) as work:
        reports = {
            family: inventory(work.init(family, family=family, extended=True).coverage)
            for family in work.families()
        }
    print(json.dumps(reports, indent=2))
