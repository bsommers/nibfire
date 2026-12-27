"""Build all reference cuts in an empty workspace and require FontBakery."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from nibfire import Workspace


def main():
    with TemporaryDirectory() as folder, Workspace(Path(folder)) as forge:
        for family in forge.families():
            snapshot = forge.init(family, family=family, extended=True)
            for style in snapshot.styles:
                build = forge.build_font(snapshot.project, style, snapshot.revision)
                report = forge.quality(
                    snapshot.project,
                    style,
                    build.build_id,
                    text="AVATAR To Wa Yo Élan café",
                    fontbakery=True,
                )
                print(family, style, json.dumps(report.fontbakery, sort_keys=True))
                if report.fontbakery.get("WARN"):
                    raise SystemExit("Review FontBakery warnings before release")


if __name__ == "__main__":
    main()
