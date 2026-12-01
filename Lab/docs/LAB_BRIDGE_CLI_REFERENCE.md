# CLI reference

Run `scripts\lab.cmd --help` or `scripts\lab.ps1 --help`. Global `--agent` selects codex, antigravity or researcher and precedes the command. The local default URL is 127.0.0.1:8421; LAB_URL accepts only loopback HTTP origins.

Commands: `session start --title TEXT [--experiment-id ID] [--integration-test]`; `session heartbeat|finish|fail --session ID [--summary TEXT]`; `event emit --session ID --type EVENT --json @FILE`; `progress report`, `metric record`, `artifact register`, `finding create`, `decision propose`, `page create|update` each accept `--session ID --json @FILE`. Payloads follow EVENT_SCHEMA.md and the typed Python schema. Page payloads require page_id/title/blocks and expected_revision for updates.

`monitor --session ID -- COMMAND ARGS` is an external terminal wrapper, captures separate stdout/stderr, reports actual PID/create_time and exit status, and returns the command's exit code. Only invoke commands already authorized by the researcher. Shell builtins require an explicitly chosen shell, for example `cmd /c` or `powershell -File`; Lab does not silently interpret shell strings.

`sync status` lists pending/quarantine counts; `sync retry` delivers durable events; `doctor` checks the local service. Failed HTTP synchronization retains pending files. Conflict files retain proposed page content. Token values are not printed by doctor or stored in docs.
