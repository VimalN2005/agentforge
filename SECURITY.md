# Security Policy

## Reporting a Vulnerability

Please do **not** open a public GitHub issue for security vulnerabilities.
Report privately via GitHub Security Advisories on the repository (`VimalN2005/agentforge`).

Include:
- Affected module and version
- Minimal reproduction steps
- Potential impact (data leak, side-effect bypass, XSS, unsafe chaos execution)

## Security Boundaries in AgentForge

- **Secret redaction**: `RecordingConfig.redact_secrets` defaults to `True`, masking sensitive keys and inline credential patterns (`Bearer`, `sk-`, `gh*`, `AKIA`).
- **Replay safety**: `AgentVCRReplayAdapter.replay()` defaults to `block_side_effects=True`, blocking listed mutating tools during `re_execute` mode.
- **Chaos isolation**: `ensure_safe_chaos_environment()` unconditionally blocks `prod`, `production`, and `live`.
- **Safe HTML reports**: `render_html_report()` escapes all agent-provided output and metadata with `html.escape()`.
- **Optional API auth**: `create_app(api_key=...)` enforces constant-time `X-API-Key` validation on all endpoints except `/health`.
- **Untrusted outputs**: tool and agent outputs are always treated as data, never executed.
