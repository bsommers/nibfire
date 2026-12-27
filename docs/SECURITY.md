# Security model and reporting

**Current boundary.** Use trusted local projects only. The compiler subprocess has a minimal environment and a timeout. It inherits user permissions and network access. Geometry runs in the client process. There is no OS sandbox, memory quota or guarantee against a hostile process concurrently replacing output files. The table records hardening targets and test cases.

SEC-001 Treat every project, font, sample, assistant response and tool diagnostic as untrusted. The local user selects a dedicated workspace. Keep credentials outside it. No project may provide scripts, plugins, shell arguments or network endpoints.

| Boundary | Proposed enforcement | Failure test |
| --- | --- | --- |
| Source reader | Strict JSON and restricted YAML, no tags, aliases, includes or evaluation. Bound depth, count, coordinates and bytes before allocation. | Duplicate key, alias expansion, huge curve list and nonfinite coordinate fail before worker launch. |
| Workspace | Resolve IDs against a trusted root with handle-relative traversal and no link following. Deny device files, absolute paths and parent segments. | Swap a directory for a symlink during save. Outside files remain untouched. |
| Worker | Fixed executable and argument array, minimal environment, read-only input snapshot, private staging, no network, bounded CPU, memory, time and output. Fail closed if isolation is unavailable for untrusted jobs. | Timeout or malformed binary leaves no published build. |
| Preview | Escape text and metadata, reject raw HTML and external URLs, restrict assets to verified artifacts. | Markup stays inert. Missing code points never trigger silent fallback. |
| Web | Bind loopback only, validate Host and Origin, exchange a single-use launch secret for a short-lived session, require CSRF protection, deny wildcard CORS. | Expired token, foreign origin and cross-site write fail. |
| MCP | Explicit tool allowlist, workspace capability, no shell, source apply, upload or release tool. Keep stdout protocol-only. | Instructions hidden in a glyph name cannot broaden access. |

Start trials at 1 MiB per source, depth 16, 256 primitives per glyph, 1024 sample code points, 60 seconds and 512 MiB per worker. These are candidate budgets. Measure on target platforms before adopting limits. Keep secrets, samples and personal paths out of logs. Delete transient job data after failure. Users control retention of successful local outputs.

Report suspected vulnerabilities through GitHub private vulnerability reporting if available. Otherwise request a private channel from the maintainer without posting exploit details, credentials or private designs. Include the affected revision and sanitized reproduction when a private channel is established.
