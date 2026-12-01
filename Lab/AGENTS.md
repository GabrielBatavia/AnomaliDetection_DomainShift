# Lab agent instructions

The authoritative product requirements are in docs/PRODUCT_SPECIFICATION.md. Read docs/AGENT_HANDOVER.md, docs/IMPLEMENTATION_STATUS.md and docs/ACCEPTANCE_CHECKLIST.md before continuing.

Lab is a single-project, localhost-only, monitoring-only personal research workspace. Work inside `F:\SkripsiIndo\Lab`. Do not recreate the application or replace working components unnecessarily. Follow the existing FastAPI/SQLite and React/TypeScript/BlockNote architecture and docs/DESIGN.md.

Protected read-only roots are listed in docs/PROTECTED_SOURCE_MANIFEST.json and backend/app/core/config.py. They include the active casting repository, MVTec docs/experiments, historical MIMII repository, AI_Research and bulk datasets. Never modify these sources, their environments, configurations, predictions, reviewer outputs or literature. Do not run model training, inference, mitigation or EXP004. Do not bind to 0.0.0.0 or publish data.

Use `.venv\Scripts\python.exe` for Lab. Frontend dependencies belong under frontend/node_modules; put new tool caches under runtime. Do not stage tokens, runtime, databases, snapshots, exports or restricted images.

For software implementation sessions, use Lab Bridge if available and mark harmless demonstrations `is_integration_test=True`. Read LAB_INTEGRATION.md for CLI and SDK use. Agent tokens may edit workspace pages and propose decisions; human approval is required for protected decisions. Never represent reported metrics as independently verified evidence. Do not infer computation progress from CPU usage or heartbeats.

Pages require expected_revision on update. Handle HTTP 409 by preserving the local proposal and fetching the current revision; never silently force overwrite. Scientific blocks store identifiers and metric keys, not independently editable result numbers. Source viewers are read only. Imported reviewer verdicts stay intact; add researcher responses separately.

Run relevant backend, frontend and browser checks listed in README.md. Use non-scientific fixtures; tests keep databases under runtime/tests. Verify protected hashes after work. Record actual commands, results, defects, limitations and next steps in the four continuity files. Do not mark an untested feature complete. Avoid opening private application internals from other agents or scraping their transcripts.
