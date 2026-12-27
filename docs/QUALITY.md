# Check a font before handoff

From a checkout, run `uv sync --locked --extra qa --python 3.13` and activate the environment. The extra installs FontBakery. For a new study, run these commands from the workspace root.

```sh
nibfire init study --extended
REV=$(nibfire inspect study --json | python -c 'import json,sys; print(json.load(sys.stdin)["data"]["revision"])')
BASE=$(nibfire build study --style text --revision "$REV" --json | python -c 'import json,sys; print(json.load(sys.stdin)["data"]["build_id"])')
nibfire quality study --style text --build-id "$BASE" --text "AVATAR To Wa Yo Élan café" --fontbakery
```

Inspect the PNGs at native size. Read counters and accent clearance at 14 and 18 px. Look for dark joins, uneven spacing and awkward terminals at 32 and 72 px. Repeat with Display. A technical pass still needs a reader.

After a reviewed change, rebuild the same project and cut using its new revision. Set NEW to that build ID. Keep the original build on disk.

```sh
nibfire quality study --style text --build-id "$NEW" --baseline "$BASE" --text "AVATAR To Wa Yo Élan café" --json
```

The report includes current, baseline and difference images and a count of changed grayscale pixels at each size. The default tolerance is zero so even a one-pixel change triggers review. Use `--tolerance 8` only if up to eight changed pixels **per size** are acceptable. A change in advance can shift an entire line. Review the images before adopting a new baseline. Use the same renderer and platform for repeatable results.

`Workspace.quality("study", "text", build_id, baseline=old_id, fontbakery=True)` runs both checks. The CLI returns status 4 for a failed comparison or failed validation. The offline Universal profile records skipped checks separately. A skip provides no evidence of conformance. Inspect fontbakery.json for details.

Run `python scripts/verify_fonts.py` from the checkout to build the four extended reference cuts in a disposable workspace. This release check also rejects warnings. The test suite compares the two endpoint sizes against the committed PNGs in tests/fixtures. Review any intentional fixture change alongside its source diff.
