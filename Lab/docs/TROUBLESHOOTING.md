# Troubleshooting

If launch reports a missing environment or frontend build, run Setup Lab.bat or the documented build command. The launcher never silently reinstalls packages. If startup fails, read runtime/server.stderr.log. If port 8421 is occupied by something else, Lab refuses to take it over; do not terminate research processes to free it.

If a source is missing or changed, inspect its registered artifact path. Canonical SUBST paths are supported, but private configuration, traversal and environment paths are rejected. Do not repair historical evidence from inside Lab. Record a migration warning instead. Force refresh is owner-only and should follow a database backup.

If pages report a revision conflict, preserve your local copy or reload the server revision intentionally. Browser drafts remain in local storage until a successful save. Do not clear browser storage before recovering a valuable draft.

If live logs are empty, check that the session is a captured Bridge session and that the command used `lab monitor`. Lab cannot recover arbitrary old terminal output. A reconstructed historical session has no captured live logs. A stale session may still have a running process; inspect timestamps rather than inferring progress.

If events remain pending, run `scripts\lab.cmd sync status`, then `sync retry`. Keep quarantine diagnostics and conflicting proposals. Invalid events need a corrected new event ID; replaying an accepted ID is intentionally deduplicated. PDF export requires installed Microsoft Edge. GPU telemetry depends on NVML and Windows driver support and reports unavailable when unsupported.
