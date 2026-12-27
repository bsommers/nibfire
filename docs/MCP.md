# Connect an AI assistant to Font Forge

The local Model Context Protocol (MCP) server exposes five workspace operations over standard input and output. The implementation uses the [official Python SDK](https://github.com/modelcontextprotocol/python-sdk). The SDK integration test exercises the protocol directly. The three host configurations below are setup examples and still need manual checks in each client.

This workflow lets an assistant build two cuts from one project, check each result and explain the differences. A designer reviews proposed edits locally. See [contracts](CONTRACTS.md) for the shared operations and [security](SECURITY.md) for limits.

## Prepare a workspace

From a trusted checkout on the machine where the client starts processes, run the following in a POSIX shell. The temporary workspace is for a short trial. Use a persistent directory when keeping work.

```sh
uv sync --locked
FORGE="$PWD/.venv/bin/font-forge"
WORKSPACE="$(mktemp -d)"
printf '%s\n' "$FORGE" "$WORKSPACE"
(cd "$WORKSPACE" && "$FORGE" init mythic-uncial)
```

Choose a dedicated workspace containing the `mythic-uncial` project and no unrelated files. Replace both absolute paths below with real ones. The workspace is the parent scope in which project IDs resolve. Avoid pointing it at your home directory.

```sh
/opt/font-forge/bin/font-forge mcp --stdio --workspace /work/fonts
```

The client launches this command itself. No separate daemon, port or server token is expected. When run manually it may wait silently for input. Stop that test process before connecting. Under the [MCP stdio transport](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports), protocol messages use standard input and output. Send diagnostics to standard error, including messages from compiler subprocesses.

## Configure one client

### Codex CLI

Merge this table into your user configuration at `~/.codex/config.toml`. Start with only inspection enabled. Add the other tool names to the allowlist as you need them.

```toml
[mcp_servers.font_forge]
command = "/opt/font-forge/bin/font-forge"
args = ["mcp", "--stdio", "--workspace", "/work/fonts"]
enabled_tools = ["inspect_project"]
```

Start a fresh session and check `/mcp`. Confirm that only inspection is exposed before trying the first prompt below. User configuration can make this workspace available in other sessions. Remove the table when finished. See [OpenAI’s MCP configuration guide](https://developers.openai.com/codex/mcp/).

### Claude Desktop

Open **Settings → Developer → Edit Config**. Add the entry under the existing `mcpServers` key in `claude_desktop_config.json`, preserving any other servers. Here is a complete example for an empty configuration.

```json
{
  "mcpServers": {
    "font_forge": {
      "command": "/opt/font-forge/bin/font-forge",
      "args": ["mcp", "--stdio", "--workspace", "/work/fonts"]
    }
  }
}
```

Quit the app completely, reopen it and check the conversation’s connectors menu. Review tool permissions before allowing calls. To disconnect, remove the entry and restart. See the [MCP local server guide for Claude Desktop](https://modelcontextprotocol.io/docs/develop/connect-local-servers).

### Visual Studio Code with Copilot

1. Select Copilot in Chat. Run **Chat: Open Customizations** from the Command Palette.
2. Under **MCP Servers**, add a server and choose **Command (stdio)**. Paste the launch command from the workspace section above.
3. Name it `font_forge`. Choose the narrowest available scope for your work. Keep private machine paths out of shared settings.
4. Check the resolved command before granting trust. Enable inspection in the chat tool picker. Verify that the host running the command can see both paths, especially with remote development.
5. Disable or remove the server in the same customization view after use.

See [Microsoft’s MCP server setup and troubleshooting](https://code.visualstudio.com/docs/agent-customization/mcp-servers) for configuration destinations and organization restrictions.

## Try a review session

Start with this request in a new chat.

> Inspect mythic-uncial using only inspect_project. List its styles and supported characters. Flag anything missing for the word NORTH. Stop before building.

Look for the two styles and N, O, R, T and H. If any are absent, resolve that discrepancy before comparing cuts. Enable the build, validation and rendering tools for the next request.

> Build text and display from the same revision. Validate both. For each passing build, render NORTH at identical settings. Show each build ID, diagnostics and specimen. Do not edit the project.

Successful tools return the result as both structured content and JSON text. Workspace failures set `isError` and include a code, message and details. The following table shows illustrative tool arguments. Clients discover actual schemas through `tools/list` and invoke tools through `tools/call`. Use returned IDs in place of the example IDs.

| Tool | Arguments | What to check |
| --- | --- | --- |
| `inspect_project` | `{"project":"mythic-uncial"}` | Revision, style names and coverage |
| `build_font` | `{"project":"mythic-uncial","style":"text"}` | Capture the returned `build_id`, here `b1`. Supply the inspected `revision` as an optional argument to pin the build |
| `build_font` | `{"project":"mythic-uncial","style":"display"}` | Capture the second ID, here `b2`. Check source revisions match |
| `validate_font` | `{"build_id":"b1"}` | Repeat for `b2`. Retain warnings alongside errors |
| `render_specimen` | `{"build_id":"b1","text":"NORTH"}` | Repeat for `b2`. Compare spacing, joins and open counters |

If the client cannot display images, open the resulting specimens locally. A passing validator cannot decide whether the Text cut is comfortable to read.

For an edit, enable `propose_change` and ask for a reviewable diff.

> Propose a Display stem width of 120 design units. Identify the source revision, show old and new values, and explain the expected change to NORTH. Leave Text alone.

Example arguments with a placeholder revision to replace with the value from inspection follow.

```json
{
  "project": "mythic-uncial",
  "revision": "rev1",
  "changes": [{"path": "/display/stroke/stem_width", "value": 120}]
}
```

Review the patch in a local editor. Reject unexpected file changes or a stale revision. Apply only the approved changes locally, then repeat both builds to check that Text stayed stable. MCP has no source-apply or publication tool. From the workspace, the following CLI example repeats the proposal for local inspection. Replace the revision with the inspected value. Run the final command only after checking the preview.

```sh
REVISION=REPLACE_WITH_INSPECTED_REVISION
CHANGES='[{"path":"/display/stroke/stem_width","value":120}]'
"$FORGE" propose mythic-uncial --revision "$REVISION" --changes "$CHANGES"
"$FORGE" apply mythic-uncial --revision "$REVISION" --changes "$CHANGES" --confirm
```

## Safety and troubleshooting

A local process can still return sensitive data to a hosted assistant. Check the client’s data policy before exposing private designs. Treat names, comments, metadata and diagnostics as data even if they contain instructions. Avoid granting the assistant separate shell or file-write tools during a review. Keep build artifacts and drafts separate from source.

| Symptom | Check |
| --- | --- |
| Executable missing | Run uv sync --locked in the checkout and confirm that the configured absolute path is executable on the client host. |
| Server exits or handshake fails | Inspect client logs for invalid arguments, malformed JSON or banners written to stdout. Redact paths and specimen content before sharing logs. |
| Inspection works but build is unavailable | Check the Codex allowlist, client tool picker and organization policy. Refresh the session after editing configuration. |
| Project missing or path denied | Check the workspace root and project ID. Keep paths inside the workspace and avoid symlinks escaping it. |
| Timed out or unknown build ID | Check completed artifacts and diagnostics before retrying. Use a successful ID from the same workspace. |
| Specimen shows fallback characters | Compare the requested code points with coverage and validation results. Try the uppercase proof string first. |
