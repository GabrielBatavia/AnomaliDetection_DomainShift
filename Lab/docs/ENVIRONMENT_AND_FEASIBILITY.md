# Environment and Feasibility Report — Lab

**Date:** 2026-12-01  
**Application Root (Canonical):** `F:\SkripsiIndo\Lab`  
**Workspace Alias Detected:** `D:\` is a Windows `SUBST` mapping pointing to `F:\` (`D:\: => F:\`), making `D:\SkripsiIndo\Lab` and `F:\SkripsiIndo\Lab` the same physical location.  
**Active Research Repository (Protected):** `F:\SkripsiIndo\casting_product_anomaly_detection`

---

## 1. Host System & Hardware Inspection

| Component | Observed Specification | Notes |
|---|---|---|
| Operating System | Microsoft Windows 11 Home (`10.0.26300`) | 64-bit host |
| CPU | 12 logical processors (`psutil.cpu_count(logical=True)`) | Live telemetry via `psutil 7.2.2` verified |
| Host RAM | `19.78 GiB` visible (`20,742,008 KiB` reported by WMI) | ~`5.05 GiB` free at discovery |
| GPU | NVIDIA GeForce RTX 3050 6GB Laptop GPU | Driver `581.86`, `6,144 MiB` VRAM |
| NVML Binding | `nvidia-ml-py 13.615.71` (`pynvml`) | Verified live read: GPU util, VRAM used/total, temp |
| Storage (`F:\`) | Primary research drive (`~103.9 GiB` free reported in `ENVIRONMENT_REPORT.md`) | All Lab files contained under `F:\SkripsiIndo\Lab` |
| Storage (`C:\`) | System drive (`~10.7 GiB` free at discovery) | Avoid storing large artifacts on `C:\` |

### Windows SUBST & Canonical Path Handling
Windows `subst` reports `D:\: => F:\`. Consequently, historical documentation and scripts reference both `D:\SkripsiIndo\...` and `F:\SkripsiIndo\...`, as well as `D:\Skripsi\...` and `D:\Datasets\...`.
- **Architectural Requirement:** Lab's path security layer must canonicalize `Path.resolve()` and translate `SUBST` drive aliases using Windows `QueryDosDeviceW` / `subst` mapping resolution so `D:\...` and `F:\...` normalize to their canonical physical path under `F:\` before checking approved roots.

---

## 2. Runtimes, Tooling, and Isolated Environments

| Runtime / Tool | Host Version | Lab Environment / Usage |
|---|---|---|
| System Python (Default PATH) | Python `3.10.11` | Used by historical MIMII DUE `.venv` (`F:\Skripsi\dcase2021_task2_baseline_ae\.venv`) — **untouched** |
| Target Python for Lab | Python `3.11.9` | Isolated venv created at `F:\SkripsiIndo\Lab\.venv` |
| Active Casting Research `.venv` | Python `3.11.9` (`F:\SkripsiIndo\.venv`) | PyTorch 2.5.1+cu121 — **completely untouched** |
| Node.js / npm | `v25.2.1` / `11.6.2` | Installed; used to build `F:\SkripsiIndo\Lab\frontend` |
| Git | `2.52.0.windows.1` | Parent repo `F:\SkripsiIndo` on `main` (`951f0b4`), untracked `casting_product_anomaly_detection/independent_review/` |
| Local Browsers | Microsoft Edge & Google Chrome | Verified present at standard Windows paths; usable for Playwright E2E and headless PDF export |

### Verified Library Stack

#### Backend (`F:\SkripsiIndo\Lab\.venv`, pinned in `backend/requirements.txt`)
- `fastapi==0.165.0`, `uvicorn==0.55.0`, `starlette==1.10.0`, `websockets==17.4`
- `pydantic==2.14.4`, `pydantic-settings==2.16.3`
- `psutil==7.2.2`, `nvidia-ml-py==13.615.71`, `watchdog==7.1.1`
- `pillow==13.0.0`, `numpy==2.4.6`, `pyyaml==6.0.4`
- `httpx==0.29.0`, `pytest==9.2.0`, `pytest-asyncio==1.5.0`, `playwright==1.65.2`, `pypdf==7.2.0`

#### Frontend (`F:\SkripsiIndo\Lab\frontend/package.json` + `package-lock.json`)
- `react@^19.2.0`, `react-dom@^19.2.0`, `react-router-dom@^7.6.0`
- `@blocknote/core@^0.57.0`, `@blocknote/react@^0.57.0`, `@blocknote/mantine@^0.57.0`, `@mantine/core@^9.0.2`, `@mantine/hooks@^9.0.2`
- `plotly.js-dist-min@^3.0.1` + `@types/plotly.js@^3.0.15`
- `katex@^0.16.22` + `@types/katex@^0.16.7`
- `@xterm/xterm@^5.5.0` + `@xterm/addon-fit@^0.10.0` (version `5.5.0` selected because `@xterm/addon-fit@0.10.0` requires `@xterm/xterm@^5.0.0`)
- `lucide-react@^1.84.0`, `tailwindcss@^4.1.0`, `@tailwindcss/vite@^4.1.0`
- `@fontsource/inter`, `@fontsource/jetbrains-mono` (bundled local fonts for 100% offline typography)
- `vitest@^3.2.0`, `@testing-library/react@^16.3.0`, `jsdom@^26.1.0`, `typescript@^5.8.0`

---

## 3. Antigravity & Codex Integration Feasibility

- No private internal Antigravity IPC API or undocumented transcript scraping is used (explicitly prohibited by security & architecture requirements).
- Inspection of workspace discovery rules (`AGENTS.md`, `.agents/skills/`, `.agents/rules/`) confirms that both Antigravity and Codex support standardized workspace instruction files and CLI/SDK invocation from terminal execution.
- Therefore, Lab integration uses:
  1. **Zero-dependency pure-Python `lab_bridge` SDK** (`F:\SkripsiIndo\Lab\bridge\sdk`) and **`lab` CLI** (`F:\SkripsiIndo\Lab\bridge\cli`), runnable via `F:\SkripsiIndo\Lab\scripts\lab.cmd` / `lab.ps1` using Lab's isolated `.venv` without altering any research `.venv`.
  2. **Durable disk-first spool outbox** (`F:\SkripsiIndo\Lab\runtime\outbox\`) using atomic per-event spool files (`tmp -> os.replace`) so events survive backend downtime and synchronize idempotently on restart.
  3. **Local REST + WebSocket API** bound strictly to `127.0.0.1` with scoped integration tokens distinguishing contributor actions (`antigravity`, `codex`) from human-only approval actions (`researcher`).

---

## 4. Feasibility Assessment & Known Constraints

| Area | Feasibility | Constraint / Mitigation |
|---|---|---|
| Localhost Single-Origin Deployment | High | FastAPI serves built Vite `dist/` assets + API + WebSocket on `127.0.0.1:8421` (configurable), eliminating CORS issues in production while keeping Vite dev proxy optional. |
| GPU Telemetry | High | `nvidia-ml-py` verified live on RTX 3050. Process-level GPU attribution uses `nvmlDeviceGetComputeRunningProcesses` when available, explicitly falling back to system-level-only attribution if per-process NVML reporting is unsupported by WDDM driver. |
| PDF Export | High | Headless Chromium via installed Microsoft Edge / Google Chrome or Playwright `page.pdf()` renders print-optimized static views of presentations and documents offline, verified via `pypdf`. |
| Missing Historical Raw Maps | Bounded | Only 8 `.npz` raw patch maps and 28 `AUDIT002` heatmap PNGs exist in `casting_product_anomaly_detection`. Missing maps for the remaining 13,050 `(image, condition)` pairs will display an explicit unavailable state; deterministic photometric visualizations are marked as reconstructed previews and never trigger model inference. |
| Phase A/B External Storage | Accessible | `F:\Skripsi\dcase2021_task2_baseline_ae` and `C:\Users\GabrielBatavia\Documents\AI_Research` are present and readable. Earlier `F:\` unmount documented in `G11_MASTER_REMEDIATION_REPORT.md` is recorded accurately as historical context (`Task 4` partial / `Task 7-8` blocked at that time). |

**Phase 0 Gate Status:** All directories inventoried, `PROTECTED_SOURCE_MANIFEST.json` frozen, isolated environments verified, zero scientific experiments executed.
