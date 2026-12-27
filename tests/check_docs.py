"""Offline checks for the public documentation and proof fixture."""

import ast
import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    fixture = json.loads((ROOT / "examples/proof.json").read_text(encoding="utf-8"))
    alphabet = set("HOENARTS ")
    check(set(fixture["coverage"]) == alphabet, "pilot coverage changed")
    check(fixture["styles"] == ["text", "display"], "expected both cuts")
    check(fixture["sizes_px"] == [14, 72], "proof sizes changed")
    check(bool(fixture["samples"]), "empty sample list")
    for sample in fixture["samples"]:
        check(sample and set(sample) <= alphabet, f"fallback risk in {sample!r}")
    negative = fixture["negative"]
    check(
        sorted(set(negative["text"]) - alphabet) == negative["missing"] == ["I", "V"],
        "negative coverage mismatch",
    )
    documents = [ROOT / "README.md", ROOT / "CONTRIBUTING.md", *ROOT.glob("docs/*.md")]
    parsers = {"json": json.loads, "toml": tomllib.loads, "python": ast.parse}
    proposals = []
    for path in documents:
        text = path.read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)]+)\)", text):
            if target.startswith(("https://", "http://", "#")):
                continue
            linked = (path.parent / target.split("#")[0]).resolve()
            check(linked.is_relative_to(ROOT) and linked.is_file(), f"{path}: {target}")
        for lang, body in re.findall(
            r"^```(\w+)\n(.*?)^```", text, re.MULTILINE | re.DOTALL
        ):
            if lang in parsers:
                result = parsers[lang](body)
                if path.name == "MCP.md" and lang == "json" and "changes" in result:
                    proposals.append(result)
    check(proposals == [fixture["proposal"]], "MCP example and fixture disagree")
    print(f"Checked {len(documents)} documents and the pilot proof fixture.")


if __name__ == "__main__":
    main()
