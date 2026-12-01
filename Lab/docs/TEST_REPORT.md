# Test report

2 December 2026, Asia/Taipei. Tests ran in Lab's existing isolated environment. No scientific training/inference was executed.

| Check | Result / evidence |
|---|---|
| `.venv\Scripts\python.exe -m pytest tests -q` | 59 passed in 30.51 s; one Starlette/httpx deprecation warning. Isolated databases under runtime/tests. |
| `npm --prefix frontend test` | Four component tests passed: source missing states, numeric units/thresholds and untrusted text. |
| `npm --prefix frontend run build` | TypeScript/Vite production build passed; known dynamically loaded Plotly size warning. |
| `npm --prefix frontend audit --json` | Zero reported vulnerabilities; runtime/npm-audit-final.json. |
| browser_smoke.py | 20 routes, responsive gallery, actual BlockNote/scientific rendering, search and presentation return; runtime/qa/browser-report.json. |
| browser_workflows.py | Six workflow groups: creation, typing/autosave/reload, scientific slash block, revisions, concurrent edit/copy, connected terminal controls and dataset comparison. |
| browser_remaining.py | Contrast controls; three-level native page drag/drop; proposal/lifecycle form; slide narrative/equation/layout/notes/delete/duplicate; meeting fields and private bundle creation. Six groups, no browser errors. |
| browser_chart_return.py | Actual mouse zoom, family/metric selection, drill-down and exact axis return passed. |
| browser_presentation.py | 18 slides × two projector sizes = 36 cases without canvas overflow, including loaded saved map panels. |
| academic_validation.py | Complete briefing: 18 slides, 18 PDF pages, all titles, eight frozen image copies and two saved map panels. |
| launcher_validation.py | Owned stop, occupied-port rejection without stopping its listener, readiness and reuse passed. Cold launch 8,784 ms including PowerShell/WMI/readiness. |
| integration_demo.py | Actual harmless stdout/stderr, PID/create_time, parent identity, progress and observed exit verified. |
| offline recovery | Three disk events persisted during an actual Lab stop and replayed once after restart; deduplication tested in the backend suite too. |
| Protected manifest | Eight roots intact, zero discrepancies under the original full-hash/bounded-census/sample policy. |

The backend suite covers source counts/splits/image hashes, all condition confusion matrices and Cartesian coverage, stored NPZ identity, incomplete CSV rejection before cache mutation, atomic migration failure, refresh preservation, page hierarchy/reorder/stale revisions/restore, full bundle recovery and damaged-digest rejection, governance scopes, event ordering/ownership/quarantine/conflicts, single-class AUROC rejection, native watcher behavior, theory, meetings, frozen evidence, unsafe nested links, attachment round-trip/extension/size rejection, scoped process sampling, Unicode log framing and Windows busy-file acknowledgement retries.

Defects discovered during actual QA were fixed rather than waived: incomplete routers/entry point; SUBST root error; private file previews; cross-origin authority; deleted researcher responses on refresh; guessed execution times; source read completeness; incorrect number units; meeting status; incorrect PDF matrix; chart return state; projector overflow; SQLite backup validation connection leak; mid-line/UTF-8 log framing; busy spool/WAL-file races; image inspector response-shape mismatch; and PDF map panels painting over headings.

Rendered PDF pages 4, 7, 11 and 12 were visually inspected. The final map-page rendering has readable title, two genuine panels, provenance and localization disclaimer. All exports remain local. Software fixtures are explicitly labeled and are not scientific experiment results. Raw QA evidence is under runtime/qa; do not publish it with restricted images or private notes.
