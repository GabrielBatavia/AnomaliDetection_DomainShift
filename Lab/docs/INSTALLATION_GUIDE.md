# Installation and startup

The existing Lab-specific Python 3.11 environment is `.venv`; frontend dependencies are under frontend/node_modules. Research environments are not used. The production build is frontend/dist.

Open `Launch Lab.bat` from any working directory. It validates the environment and build, checks whether this installation is ready, rejects an unrelated occupied port, starts its service hidden, waits for readiness and opens `http://127.0.0.1:8421`. Reopening the launcher reuses the running service. Errors are recorded in runtime/server.stderr.log and runtime/server.stdout.log.

For a fresh installation or an intentional dependency repair, run `Setup Lab.bat`. It creates only Lab's venv if absent, installs backend/requirements.txt, runs npm ci against the existing lockfile and builds the frontend. Normal launch performs none of these installations. Node, npm and Python 3.11 must be installed locally. PDF export additionally requires Microsoft Edge, which is present on the inspected machine.

For source changes: `npm --prefix frontend run build`, then restart Lab if backend code changed. PowerShell diagnostics can use `scripts/launcher.ps1 -NoBrowser`. Stop with `Stop Lab.bat`; it verifies its own service identity rather than killing arbitrary Python processes. If a port belongs to an unrelated process, investigate it manually; Lab does not stop it.
