# Agent handover

Updated 2 December 2026 (Asia/Taipei). Work only in F:\SkripsiIndo\Lab. Read AGENTS.md, PRODUCT_SPECIFICATION.md, IMPLEMENTATION_STATUS.md, ACCEPTANCE_CHECKLIST.md and KNOWN_LIMITATIONS.md. The continuation is delivered; do not scaffold, restart the project or replace working components.

## Operating boundaries

Protected roots are read only. Never modify research environments or run scientific training/inference/mitigation/EXP004. Do not bind publicly or publish restricted images. Original protected manifest must never be overwritten. Eight roots verified with zero discrepancies using its recorded full-hash/bounded-census/sample policy.

Lab uses `.venv\Scripts\python.exe`, FastAPI/SQLite and frontend/dist at 127.0.0.1:8421. Launch Lab.bat reuses the running installation; Stop Lab.bat validates actual PID, creation time and command identity. Read runtime/lab_server.json or `/api/health` for current PID; do not reuse a number from a report. Backend edits require restart; frontend edits require `npm --prefix frontend run build`. Private tokens are in config/tokens.json, never print/stage them. No git commit was requested or made.

Migrations 002–005 add contribution/task projections, editable theory revisions, process parent identity and experiment proposals/history. Source experiment cache and mutable proposal protocols are separate. Agent tokens cannot authorize scientific decisions/lifecycle actions or restore/download state bundles. Revision-sensitive operations require expected_revision. Preserve local drafts on 409.

## Verified delivery

- Backend: 59 passes (latest runtime/pytest.log). Component: four passes. Build passed; Plotly chunk warning remains. Npm audit zero findings.
- Browser: 20 main routes/no errors; six editor/workspace and six continuation/academic workflow groups; exact mouse-zoom/family/metric return; 36 projector cases fit with loaded map panels.
- Complete briefing: 18 pages, every title, eight image copies and two stored map panels. Current snapshot/PDF IDs are in runtime/qa/academic-report.json. Rendered map page is runtime/qa/verified-maps-page.png.
- Actual Bridge stdout/stderr, parent/PID/create_time/exit, 1,000-line Unicode framing, busy-file retry and real offline recovery passed. The last offline demonstration persisted three events while stopped, then showed exactly three after two synchronizations and zero pending.
- Bundle restore into isolated QA state recovers files/database and rejects corruption before writes. Last software fixture cleanup has a recovery DB named in runtime/qa/fixture-cleanup.json.
- Performance measurements and conditions are in PERFORMANCE_REPORT.md. High process-sampling overhead was fixed by querying CPU/RAM only after scope matching; quiet sample median is 2.35% of one core.
- Private final state/source bundle: backups/lab_bundle_20261201T170319039659Z.zip; creation receipt runtime/qa/final-bundle.json. The final manifest verification is 2026-12-02 01:02:35 Asia/Taipei, zero discrepancies. Software implementation session 223c5ce90f6f408e8a487ed0a45d94a2 is completed.

Recent late fixes: misplaced condition charts crashed Inspector; they now consume the proper condition-results response in Results. Explicit PDF panel dimensions prevent images painting over headings. UTF-8 streaming preserves full lines; capture errors surface without killing the connected process. Sharing-lock races retain pending files; WAL size checks tolerate disappearing sidecars. Idle outbox polling avoids acknowledged-file scans. Historical causal/equivalence overclaims in authored summaries were narrowed. The untouched default draft's map slide was upgraded; edited decks and old snapshots were preserved.

## Exact next steps for maintenance

There is no unfinished ordinary implementation step from the prior checklist. If changing code, run the relevant subset first, then:

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
npm --prefix frontend test
npm --prefix frontend run build
.\.venv\Scripts\python.exe scripts\browser_smoke.py
.\.venv\Scripts\python.exe scripts\browser_workflows.py
.\.venv\Scripts\python.exe scripts\browser_remaining.py
.\.venv\Scripts\python.exe scripts\browser_chart_return.py
.\.venv\Scripts\python.exe scripts\browser_presentation.py
.\.venv\Scripts\python.exe scripts\academic_validation.py
.\.venv\Scripts\python.exe scripts\capture_protected_manifest.py --verify --verify-output docs\INTEGRITY_AFTER_CODEX.json
```

Do not rebuild dist while browser QA is navigating: replacing chunk filenames can invalidate an already-open page. Wait for asynchronous evidence and actual panel images in tests. Run performance sampling separately from other QA when claiming quiet overhead. archive_qa_fixtures.py cleans only exact software demo titles with a recovery backup; it preserves the default scientific draft and all snapshots.

External follow-up, only when available/authorized: demonstrate the documented Bridge calls from the actual Antigravity application; retain unavailable-map states unless new authorized saved artifacts are supplied. Optional later hardening: stricter frontend domain types, broader accessibility certification, additional scientific-format adapters and long-duration load tests. These do not authorize new research experiments.
