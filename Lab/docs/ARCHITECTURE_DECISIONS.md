# Architecture decisions

2026-12-01 continuation retained FastAPI, SQLite, React, BlockNote, Plotly, xterm, local fonts and the existing isolated environment. The inherited scientific importer was functional on actual sources and was extended rather than replaced.

- A single production origin avoids CORS and keeps local UI authority distinct from bearer-token agent attribution. Loopback origins on other ports are rejected for mutations.
- Scientific values are resolved from imported experiment keys and condition records. The original source precision remains visible; no hardcoded expected metric is substituted into adapters.
- Optimistic revision conflicts retain the event proposal and the browser draft. Restoration appends a new revision. Force-overwrite is not used.
- Out-of-order events preserve producer sequence and reconcile progress and process exit state using occurrence time. Timestamps normalize to UTC for ordering.
- Automatic process discovery now requires an approved canonical working directory before reading command metadata. Processes launched elsewhere should explicitly connect with Bridge.
- The Windows venv executable is a launcher stub. Readiness reports the actual server PID, whose creation time and command identity are checked before stopping.
- Guessed exact timestamps on reconstructed historical sessions were removed. Experiment dates now parse explicit UTC timestamps or day-only dates from protected execution logs and record their source. Unestablished early-phase dates are labeled unknown while preserving their ordering.
- Vitest and KaTeX were upgraded after the inherited dependency audit reported vulnerabilities; exact installed versions are recorded by package-lock.json. Prettier is an isolated frontend development dependency.
- PDF export uses a server-rendered static evidence layout; it is not an exact screenshot of every interactive slide state. See KNOWN_LIMITATIONS.md.
