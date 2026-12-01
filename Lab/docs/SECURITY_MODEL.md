# Security model

Lab binds only to 127.0.0.1. Host validation blocks unrelated hostnames. HTTP Origin must match the current origin; WebSockets require the local UI cookie and matching origin. UI session establishment rejects cross-site fetch context. Mutations without either scoped bearer authentication or the UI cookie/header are denied.

Paths normalize Windows SUBST mappings, symlinks, junctions and traversal before containment checks. Source previews reject private Lab configuration, runtime, databases, environments and repository internals. Binary checkpoints and archives are metadata-only. NPZ uses allow_pickle=False; no scientific model is loaded.

Research evidence has no write endpoint. Attachments are size and extension restricted and stored with generated filenames under Lab. Imported text is rendered as text; PDF HTML is escaped; KaTeX trust is disabled. The terminal has disableStdin and neutralizes terminal escape sequences before display. Best-effort log redaction runs before event persistence and broadcast, but cannot guarantee removal of every secret format.

Agent identities cannot approve research decisions, restore the database or impersonate another session contributor through the authenticated ingestion API. The disk outbox and token file rely on the local Windows account's filesystem trust. An arbitrary process already running with the researcher's OS privileges can read those files; Lab does not claim isolation from such a process.

The external monitor CLI executes only an explicitly supplied terminal command. No browser route invokes it. Stop Lab validates only its owned service's PID, creation time and command identity; independent research processes are outside its authority.
