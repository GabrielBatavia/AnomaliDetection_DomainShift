# Implementation Plan — Lab (Personal Research Workspace)

**Target Root:** `F:\SkripsiIndo\Lab`  
**Mode:** Localhost Only (`127.0.0.1`), Single Project, Monitoring Mode, Light Mode Notion-Inspired Workspace  
**Status Gate:** Phase 0 Complete → Proceeding to Phase 1

---

## Architecture Overview

Lab uses a modular single-origin local architecture:
- **Backend (`F:\SkripsiIndo\Lab\backend`):** FastAPI + Pydantic v2 + SQLite (WAL mode, versioned SQL migrations) + WebSocket hub + background telemetry/file-watch/sync services. Strictly bound to `127.0.0.1` (default port `8421`), Host-header & WebSocket origin validation, zero arbitrary command execution or process-kill endpoints, canonical path + Windows `SUBST` enforcement.
- **Frontend (`F:\SkripsiIndo\Lab\frontend`):** React 19 + TypeScript + Vite + Tailwind CSS v4 + BlockNote (`@blocknote/react` + `@blocknote/mantine`) + Plotly (`plotly.js-dist-min`) + KaTeX + `@xterm/xterm` (strictly read-only `disableStdin: true`) + Lucide icons + local `@fontsource/inter` & `@fontsource/jetbrains-mono`. Built static assets served by FastAPI on `http://127.0.0.1:8421` (with dev HMR proxy supported).
- **Lab Bridge (`F:\SkripsiIndo\Lab\bridge`):** Pure-Python stdlib SDK (`lab_bridge`) + CLI (`lab`) + external monitored command wrapper (`lab monitor --session ... -- <cmd>`). Persists events atomically (`runtime/outbox/`) before HTTP synchronization so offline events survive backend restarts and replay idempotently without duplicates.

---

## Phased Delivery Roadmap

### Phase 0 — Discovery & Feasibility (Completed)
- Inventory filesystem, detect `D:\ => F:\` SUBST mapping, inspect Phase A–E repositories.
- Capture `docs/PROTECTED_SOURCE_MANIFEST.json`, create isolated `Lab\.venv` and `frontend/node_modules`.
- Write `ENVIRONMENT_AND_FEASIBILITY.md`, `RESEARCH_ARTIFACT_INVENTORY.md`, `IMPLEMENTATION_PLAN.md`.

### Phase 1 — Application Foundation & Windows Launcher
- `backend/app/core/`: config, canonical path + `SUBST` security validator, local integration token management, structured logging.
- `backend/app/database/`: SQLite connection manager + versioned migration runner (`migrations/001_initial.sql`, `002_fts_search.sql`) covering pages, blocks, revisions, sessions, events, processes, logs, telemetry, artifacts, experiments, claims, findings, decisions, meetings, presentations, slides, snapshots, activity feed, integration identities, settings.
- `backend/app/main.py`: FastAPI app with Host/Origin checks, API routers, WebSocket `/ws/live`, static SPA serving.
- `Setup Lab.bat`, `Launch Lab.bat`, `Stop Lab.bat` (stops only Lab PID recorded in `runtime/lab_server.pid`, never research processes).

### Phase 2 — Scientific Data Adapters & Historical Migration
- `backend/app/artifacts/`: central artifact registry, adapters for dataset manifests/splits, EXP001, AUDIT002, EXP002, EXP003, Independent Scientific Review, and Phase A–D summaries; safe partial-write checks and read-only source viewers.
- `backend/app/services/migration.py`: idempotent importer (source hash / import ID tracking; preserves human edits) populating:
  - Complete 15-stage Research Journey (Phases A → E)
  - Dataset registry (`1,300` `casting_512x512` + `7,348` excluded `casting_data` summary + `772` pHash pairs + candidate graphs + `15` strong train–test candidates)
  - Canonical Experiments (`EXP001`, `AUDIT002`, `EXP002`, `EXP003`, `REVIEW001`) + Historical Phase A/B/D benchmark records
  - Independent Review (`40` findings, `60` claims, `8` insights `I1–I8`, `25` Q&As, thesis readiness, literature gaps, recomputed metric verification)
  - Literature Registry (`REF01–REF05`, MVTec-C, MVTec AD 2, TRAC-AD, ORAIL-Inha)
  - Initial editable Research Pages (Overview, Theory 3-level knowledge base, Methodology & Official-vs-Simplified comparison, Limitations, Corrections)
  - Initial Supervisor Presentation (18 slides in English with linked live scientific blocks) and Draft Supervisor Meeting Agenda.

### Phase 3 — Scientific Research Workspace UI
- Minimalist Notion-inspired light shell (`#FFFFFF` canvas, `#F7F7F5` sidebar, `#37352F` text, `#337EA9` accent, `#E5E5E2` borders, collapsible sidebar, breadcrumbs, Cmd/Ctrl+K global SQLite FTS5 search).
- Modules: Overview, Research Journey, Dataset Explorer (virtualized/paginated thumbnails, multi-filters, integrity & candidate graph views), Theory (3-level tabs + KaTeX + source code links), Methodology (interactive pipeline + PatchCore comparison + read-only source viewer), Literature, Experiment Tracker, Results Explorer (Plotly charts for baseline, photometric bias, and 15-condition EXP003 stress tests with CI bands, exact percentages vs percentage points, denominator labels, and accessible data tables), Image Inspector (side-by-side original / deterministic reconstructed photometric preview labeled clearly / 32×32 raw & 256×256 smoothed `.npz` heatmaps with shared `[1.17, 3.79]` scale or explicit unavailable state), Scientific Review (findings, claims matrix, insights, 25 Q&As, editable researcher responses preserving immutable reviewer verdicts).

### Phase 4 — Collaborative Block-Based Workspace & Governance
- BlockNote editor (`workspace/pages`) with standard Notion blocks + custom embedded scientific blocks (referencing validated `experiment_id`, `metric_key`, `condition_id`, `image_id`, `finding_id`, `claim_id`, `literature_id` — never editable metric numbers).
- Page tree hierarchy, drag/reorder, duplicate, archive/restore, autosave with save status indicator, optimistic concurrency revision conflict detection (conflict banner preserving both versions + intentional resolution), full revision history + non-destructive restore-as-new-revision.
- Governance workflow: Research Decision Register requiring explicit human approval (`proposed` -> `under_review` -> `approved` / `rejected` / `superseded`); agent tokens can propose decisions and update editable pages (respecting revision IDs) but cannot approve decisions or touch protected paths.

### Phase 5 — Live Laboratory & System Telemetry
- Level 1 telemetry sampler (`psutil` + `nvidia-ml-py`): CPU %, RAM, disk space, RTX 3050 GPU/VRAM/temp, research candidate process detector (`PID + create_time` uniqueness, sanitized command summary), debounced `watchdog` monitor on approved directories.
- Level 2/3 connected monitoring views: Live Lab page (freshness badges, indeterminate vs reported progress bars, never fake numbers), Agent Sessions + Session Replay timeline (explicitly separating live captured sessions from reconstructed historical records), read-only xterm.js Terminal Log Viewer (stdout/stderr streaming, search, severity filter, pause scroll without pausing collection, export), Activity Feed.

### Phase 6 — Hybrid Agent Integration & Documentation
- Pure-Python `lab_bridge` SDK (`LabSession` context manager) & CLI (`lab session ...`, `lab event emit`, `lab progress report`, `lab metric record`, `lab artifact register`, `lab page ...`, `lab finding create`, `lab decision propose`, `lab monitor --session ... -- <cmd>`, `lab sync status/retry`, `lab doctor`).
- Typed versioned event schema (`v1.0`) covering all 21+ event types, atomic disk outbox + invalid-event quarantine + idempotent backend deduplication + out-of-order sequence preservation + WebSocket broadcast.
- `AGENTS.md`, `LAB_INTEGRATION.md`, `docs/ANTIGRAVITY_INTEGRATION_GUIDE.md`, `docs/CODEX_INTEGRATION_GUIDE.md`, `docs/AGENT_TASK_TEMPLATE.md`, `docs/LAB_BRIDGE_*`, plus harmless local integration demonstration (explicitly tagged `integration_test`, never mixed with scientific experiment records).

### Phase 7 — Presentation Studio, Snapshots & Academic Logbook
- 16:9 Slide Editor with layout templates, speaker notes, slide reordering, interactive scientific blocks (preserving source attribution), and live/snapshot toggle.
- Fullscreen Presentation Mode (`16:9` projector scaling, keyboard navigation, presenter speaker-notes drawer/window, Escape exit) + **Evidence Drill-Down with Return State Restoration** (navigating to Dataset/Results/Image Inspector/Review/Methodology and returning directly to the exact slide & interactive condition state).
- Immutable Snapshot Engine (freezes slide JSON, resolved metrics/chart series, referenced thumbnail copies/immutable digests inside `snapshots/<id>/` without duplicating full raw datasets).
- Static PDF Export via headless Chromium (`msedge`/`chrome` or Playwright) rendering clean print layouts of presentations/documents into `exports/`, verified with `pypdf`.
- Supervisor Meetings module (digital academic logbook with revisions + initial draft agenda based on verified research findings & pending decisions).

### Phase 8 — QA, Security, Performance & Integrity Verification
- Execute full `pytest` suite (backend API, scientific consistency against source CSVs/JSONs, security/path-traversal/subst/approval-boundary, offline bridge outbox replay, restart persistence, backup/restore).
- Execute `vitest` frontend component tests.
- Execute Playwright E2E browser suite across `1280×720`, `1366×768`, and `1920×1080`, capturing real screenshots of working application pages and inspecting them visually.
- Measure startup, load, search, ingestion, telemetry CPU/RAM overhead, and snapshot speed.
- Re-run `capture_protected_manifest.py --verify` to mathematically confirm 100% of protected research artifacts remain unchanged.
- Write all required documentation in `docs/` including `FINAL_DELIVERY_REPORT.md` and `ACCEPTANCE_CHECKLIST.md`.
