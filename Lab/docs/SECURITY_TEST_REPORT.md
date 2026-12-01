# Security test report

2 December 2026. This is an application-boundary review and executable test record, not a claim of formal penetration certification.

| Boundary | Verified behavior |
|---|---|
| Network | Service listens on 127.0.0.1; unrelated Host and cross-origin HTTP requests denied. WebSockets require matching origin and UI cookie. |
| UI/API authority | Mutations need scoped bearer credentials or local UI cookie/header. Agent attribution must match authenticated identity. |
| Human governance | Codex token cannot approve decisions, record protected lifecycle transitions, or create/download/restore a state bundle. Approved decisions must explicitly name a proposal ID. |
| Research files | Canonical traversal/SUBST containment; private configuration/runtime/DB/environment/git files denied to preview. Source routes are read only. |
| Untrusted content | React text escaping, CSP, disabled KaTeX trust, escaped PDF HTML, nested unsafe URL rejection and upload extension/size guards. xterm is read only and neutralizes control sequences. |
| Evidence | Source validation precedes cache mutation; frozen JSON/images/panels have digests. No model unpickling or browser shell endpoint. |
| Events | Ownership, event-ID deduplication, producer-sequence uniqueness, typed finite metrics, delayed-order reconciliation, conflict retention and secret redaction before persistence. |
| Recovery | Bundle digests/SQLite/schema validated before writes; unsafe archive paths, alternate streams and reparse destinations rejected. Damaged bundle cannot overwrite a destination fixture. |
| Windows service | Stop validates owned PID, creation time and command identity. Unrelated occupied-port listener is left running. |
| Dependencies | npm audit reported zero vulnerabilities after pinned Vitest/KaTeX updates. Python dependencies remained in Lab's environment; no claim of a complete Python supply-chain audit. |

There are no browser/API execute, kill, train, infer, experiment-start or agent-control operations. External CLI monitoring runs only a command explicitly supplied in the caller's terminal; all demonstrated commands printed harmless software diagnostics.

Same-user OS code is outside the isolation claim: it can access the token file and local UI authority. Redaction is best-effort. A malicious Windows administrator, compromised dependency or hostile filesystem mutation between validation and use is not solved by application-level contributor roles. Bundles and exports are private local research data.
