# Upgrade to Nibfire 0.3

Back up projects and history before updating. Run `uv sync --locked --extra qa` for the complete verification environment. Existing recipes and drawings stay in place. Build again to pick up compiler changes. Initialize a fresh extended project under another ID to compare the revised metrics, coverage and kerning. Review differences before transferring edits and renew revision-bound rights records after changes. See [history](EDITING.md).

# Moving from Font Forge 0.1 to Nibfire 0.2

The local checkout folder can retain its existing name. From that directory update the Git remote, refresh the environment and confirm the workspace.

```sh
git remote set-url origin https://github.com/bsommers/nibfire.git
uv sync --locked --python 3.13
source .venv/bin/activate
nibfire inspect mythic-uncial
```

The CLI executable is now `nibfire`. Update imports to `from nibfire import Workspace, ForgeError`. The former command and those two public imports remain aliases. Internal modules moved. Update the executable in [MCP configuration](MCP.md) and restart the client. Tool names and project IDs are unchanged.

## Preserve your designs

Existing sources stay in place. Back up projects outside the checkout before merging changes. A rebuild can produce different outlines because the engine has changed. Retain the old outputs for comparison.

To try the new starter alongside existing work, run `nibfire init study --extended`. Compare its glyphs.json and style recipes with your project. Use a fresh directory for a clean starter with the original project ID. Initialization refuses to overwrite projects.

## Font rights

Nibfire is Apache-2.0 software. The Mythic Uncial design, including its original drawing data and starter recipes, uses [SIL OFL 1.1](../src/nibfire/OFL.txt) with no Reserved Font Names. New starter projects record this in glyphs.json, include OFL.txt and provide a rights record. The generated UFO, TTF and WOFF2 carry the attribution. Each standalone HTML proof of the starter includes the license.

Legacy sources with no license marker retain their previous metadata behavior. For an older Mythic Uncial project, review the origin of all changes before adding the top-level `"license": "OFL-1.1"` field, copying OFL.txt and completing the [rights record](PACKAGING.md). Keep any additional required author notices. Never assume this license covers unrelated material.
