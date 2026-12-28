# Local web proof desk

Start in the root of a **trusted** workspace after [installing Nibfire](../README.md).

```sh
nibfire web
```

Open the printed one-time link within five minutes on the same computer. Keep the terminal open. The local server uses a random loopback port. The launch secret is exchanged for a one-hour session, then removed from the address bar. To restart or open a new session, stop the process with Ctrl+C and launch it again. Keep the URL and terminal output private.

## Compare two cuts

1. In an empty workspace choose **Create starter project**. Choose Mythic Uncial or Rillmark, check **Extended Latin repertoire** for lowercase and accents, and enter a unique lowercase project ID. Expand **Core letter coverage by language** after creation to inspect missing letters. For existing projects use the selector in the header.
2. The desk compiles Text and Display from the same revision, validates the binaries and loads them directly in the browser. Wait for **Both builds validated**. The initial proof reads HERO STONE at 72 px.
3. Try NORTH SEA and use the size slider to compare both at 14 px. Change the size with arrow keys when the slider has focus. Watch the inside of O and the shape of S. The desk hides unsupported samples and lists missing characters.
4. Expand **Source revision** and the two **Build ID** entries to copy the full identifiers into review notes. The generated files live under `output/<build_id>/`. Changes to sample text or zoom use the loaded fonts. Select **Build both cuts** to repeat compilation and shaping for your current sample.

## Save or reject an edit

Choose **Display stem width**, enter 120 units and select **Review change**. Check the old and new values and affected styles. Cancel to discard the proposed edit or select **Save change** to write it and build the pair again. Editing **Shared H crossbar height** changes both cuts. **Undo last edit** asks for confirmation before restoring the previous file. Redo reapplies the last undone edit. See [editing](EDITING.md) for formatting, history and concurrency limits.

| Problem | Recovery |
| --- | --- |
| Stale revision | Note your proposed value. Select **Reload source**, inspect what changed and review again. |
| Proof fails after an edit | The save can succeed before a later build fails. Undo the edit or correct its value, then rebuild. |
| Session unavailable | Stop and restart the local launcher. A copied old link cannot start a second session. |
| Unsupported sample | Use only characters listed under Coverage. The starter includes uppercase H O E N A R T S and space. |

The desk serves its own HTML, CSS and JavaScript. It needs no remote services, model or external fonts. It has access to the selected workspace and uses the same local compiler as the CLI. Do not expose its port through a tunnel or use it for untrusted submissions.

## Review an anchor

In an extended project select **Shared attachment anchor**. Choose `beta` and `top`, then enter β́ in the proof text. The initial fields show the Text position. Compare both original positions in the hint before changing X or Y. **Review change** shows the shared override. Saving rebuilds both cuts. Use **Restore automatic placement** and review again to clear an override. The option is disabled when no override exists. See [manual positioning](SCRIPTS.md#adjust-an-attachment).
