# Lab Bridge integration

Lab Bridge records authorized activity. It never authorizes scientific work. No existing research script was modified to integrate it.

Start Lab once to initialize contributor tokens in `config/tokens.json`. Treat this file as private. The CLI discovers its own scoped token; do not paste tokens into prompts, logs or browser code.

From a local PowerShell terminal:

```powershell
.\scripts\lab.ps1 --agent codex session start --title 'Documentation task'
.\scripts\lab.ps1 --agent codex session heartbeat --session SESSION_ID
.\scripts\lab.ps1 --agent codex monitor --session SESSION_ID -- .\.venv\Scripts\python.exe -c "print('non-scientific connection check')"
.\scripts\lab.ps1 --agent codex session finish --session SESSION_ID --summary 'Documentation completed'
.\scripts\lab.ps1 sync status
.\scripts\lab.ps1 sync retry
.\scripts\lab.ps1 doctor
```

CMD uses `scripts\lab.cmd` with the same arguments. JSON payload commands accept `--json @F:\SkripsiIndo\Lab\runtime\payload.json`, avoiding nested Windows quoting. Use `--agent antigravity` for Antigravity attribution.

Python SDK, with `Lab\bridge` on PYTHONPATH:

```python
from lab_bridge import LabSession

with LabSession(agent="codex", title="Documentation task") as session:
    session.log("Reading authorized evidence")
    session.progress(stage="documentation", processed=1, total=2, unit="sections")
```

The SDK persists each event with fsync and atomic replacement before synchronization. Backend downtime leaves `.event.json` files in runtime/outbox. Acknowledged events move to acked; revision conflicts move to conflicts; invalid events move to quarantine with a diagnostic. Producer sequences persist in runtime/bridge.db. Do not delete pending events to resolve an error.

`scripts/integration_demo.py` is a harmless connected stdout/stderr/process/progress check. `scripts/offline_demo.py` reports software-only events for recovery testing. Both are marked integration tests. They are not scientific experiment records.

Automatic monitoring reads hardware and research-scoped process candidates. It cannot capture arbitrary pre-existing terminal output or private Antigravity state. Connected terminal capture requires the external CLI wrapper. Scientific progress requires explicit SDK/CLI events. Actual execution inside Antigravity has not been demonstrated in this session; protocol compatibility is documented, not presented as private API integration.
