# Lab

Local scientific research workspace at `F:\SkripsiIndo\Lab`. Open **Launch Lab.bat**, then use `http://127.0.0.1:8421`. The isolated Python environment and frontend build are already present. Normal launch does not install dependencies.

Lab reads the existing Casting Product, MVTec and acoustic research artifacts. It does not train models, execute inference, start experiments or control research processes. EXP004 remains unauthorized. All application writes stay inside Lab.

Implemented workflows include source-backed research views, paginated dataset images and comparisons, experiment proposals and human lifecycle records, stored anomaly maps, independent review, nested BlockNote pages with revision conflicts, durable Bridge sessions and connected logs, measured hardware telemetry, presentations, frozen snapshots, static PDF exports, meeting records and checksummed state bundles. See [the acceptance checklist](docs/ACCEPTANCE_CHECKLIST.md), [test report](docs/TEST_REPORT.md) and [known limitations](docs/KNOWN_LIMITATIONS.md) for verified coverage and operating boundaries.

- Installation and maintenance: [INSTALLATION_GUIDE.md](docs/INSTALLATION_GUIDE.md)
- Daily use: [USER_GUIDE.md](docs/USER_GUIDE.md)
- Agent contributions: [LAB_INTEGRATION.md](LAB_INTEGRATION.md)
- Current engineering state: [IMPLEMENTATION_STATUS.md](docs/IMPLEMENTATION_STATUS.md)
- Next agent: [AGENT_HANDOVER.md](docs/AGENT_HANDOVER.md)
- Original authoritative brief: [PRODUCT_SPECIFICATION.md](docs/PRODUCT_SPECIFICATION.md)

Validation commands, run from the Lab directory:

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
npm --prefix frontend test
npm --prefix frontend run build
.\.venv\Scripts\python.exe scripts\browser_smoke.py
.\.venv\Scripts\python.exe scripts\capture_protected_manifest.py --verify --verify-output docs\INTEGRITY_AFTER_CODEX.json
```

Stop only Lab's owned service with **Stop Lab.bat**. See the security and test reports for verified boundaries and remaining limitations. Keep this application, dataset images, snapshots and exports private and local.
