import { useState, useEffect } from "react";
import { useSearchParams } from "react-router-dom";
import {
  api,
  DataTable,
  Details,
  Fields,
  Notice,
  State,
  useResource,
} from "./common";

export function Decisions() {
  const { data, error, reload } = useResource("/decisions");
  const [status, setStatus] = useState("");
  return (
    <>
      <h1>Research decisions</h1>
      <Notice>
        Approval records a human decision in Lab. It does not execute or
        schedule an experiment.
      </Notice>
      <button
        onClick={async () => {
          const title = window.prompt("Decision title");
          if (!title) return;
          const proposed_statement = window.prompt("Proposed statement");
          if (!proposed_statement) return;
          const reason = window.prompt("Evidence-based reason");
          if (!reason) return;
          const affected = window.prompt(
            "Affected record IDs, comma separated (include a proposed experiment ID to authorize it)",
            "",
          );
          if (affected === null) return;
          try {
            await api("/decisions", "POST", {
              title,
              proposed_statement,
              reason,
              category: "research_scope",
              affected_records: affected
                .split(",")
                .map((s) => s.trim())
                .filter(Boolean),
            });
            reload();
          } catch (e) {
            setStatus(e.message);
          }
        }}
      >
        Propose decision
      </button>
      <p role="status">{status}</p>
      <State data={data} error={error}>
        {data?.decisions.map((d) => (
          <Details
            key={d.decision_id}
            title={
              <>
                {d.title} <span className="status-label">{d.status}</span>
              </>
            }
          >
            <Fields
              record={d}
              keys={[
                "proposed_statement",
                "existing_statement",
                "reason",
                "supporting_evidence",
                "affected_records",
                "proposed_by",
                "proposed_at",
                "decided_by",
                "decided_at",
                "decision_notes",
              ]}
            />
            <div className="toolbar">
              {(
                {
                  proposed: ["under_review", "rejected"],
                  under_review: ["approved", "rejected"],
                  approved: ["superseded"],
                }[d.status] ?? []
              ).map((action) => (
                <button
                  key={action}
                  onClick={async () => {
                    const notes = window.prompt("Decision notes");
                    if (notes === null) return;
                    try {
                      await api(`/decisions/${d.decision_id}/action`, "POST", {
                        status: action,
                        decision_notes: notes,
                      });
                      reload();
                      setStatus("Human action recorded: " + action);
                    } catch (e) {
                      setStatus(e.message);
                    }
                  }}
                >
                  {action.replaceAll("_", " ")}
                </button>
              ))}
            </div>
          </Details>
        ))}
      </State>
    </>
  );
}

export function Archives() {
  const [params] = useSearchParams();
  const { data, error } = useResource("/artifacts");
  const [q, setQ] = useState(""),
    [selected, setSelected] = useState<any>(null);
  useEffect(() => {
    const id = params.get("q") ?? "";
    setQ(id);
    if (params.get("root") && params.get("path"))
      setSelected({
        root_id: params.get("root"),
        relative_path: params.get("path"),
      });
    else if (data?.artifacts)
      setSelected(data.artifacts.find((a) => a.artifact_id === id) ?? null);
  }, [params.get("q"), params.get("root"), params.get("path"), data]);
  return (
    <>
      <h1>Documents and archives</h1>
      {selected && (
        <SourceViewer root={selected.root_id} path={selected.relative_path} />
      )}
      <label>
        Search registered artifacts
        <input value={q} onChange={(e) => setQ(e.target.value)} />
      </label>
      <State data={data} error={error}>
        {data?.artifacts
          .filter((a) =>
            JSON.stringify(a).toLowerCase().includes(q.toLowerCase()),
          )
          .map((a) => (
            <div className="artifact-row" key={a.artifact_id}>
              <button onClick={() => setSelected(a)}>{a.relative_path}</button>
              <small>
                {a.research_phase} · {a.logical_type} · {a.state}
              </small>
            </div>
          ))}
      </State>
    </>
  );
}
export function SourceViewer({ root, path }) {
  const { data, error } = useResource(
    `/artifacts/read?root_id=${encodeURIComponent(root)}&path=${encodeURIComponent(path)}`,
  );
  return (
    <State data={data} error={error}>
      {data && (
        <section>
          <h2>{data.path}</h2>
          <p className="muted">
            Protected source · read only
            {data.truncated ? " · preview truncated at 2 MiB" : ""}
          </p>
          <pre className="source">{data.content ?? data.message}</pre>
        </section>
      )}
    </State>
  );
}
export function Settings() {
  const { data, error, reload } = useResource("/settings");
  const health = useResource("/health", 5000);
  const [status, setStatus] = useState("");
  return (
    <>
      <h1>Settings and maintenance</h1>
      <State data={data} error={error}>
        {data && (
          <>
            <Fields
              record={data}
              keys={[
                "deployment",
                "mode",
                "db_path",
                "db_size_bytes",
                "telemetry_interval_sec",
                "stale_session_seconds",
                "license_notice",
                "redaction_notice",
              ]}
            />
            <h2>Approved source roots</h2>
            <DataTable rows={data.approved_roots} />
            <h2>Integration connection</h2>
            <Fields
              record={health.data ?? {}}
              keys={[
                "active_live_sessions",
                "outbox_pending",
                "outbox_quarantined",
                "ws_clients",
                "checked_at",
              ]}
            />
            <Notice>
              Agent tokens are local in config/tokens.json and are never shown
              in the browser. Read LAB_INTEGRATION.md before connecting a task.
            </Notice>
            <h2>Database backups</h2>
            <h2>Storage and retention</h2>
            <Fields
              record={data.storage ?? {}}
              keys={Object.keys(data.storage ?? {})}
            />
            <h2>Complete state bundles</h2>
            <p>
              Packages the database, attachments, snapshots, PDF exports and
              application source with SHA-256 checksums. Tokens, environments,
              pending events and protected research sources are excluded. Keep
              this archive private.
            </p>
            <button
              onClick={async () => {
                try {
                  const b = await api("/bundles", "POST");
                  reload();
                  setStatus("Verified state bundle created: " + b.filename);
                } catch (e) {
                  setStatus(e.message);
                }
              }}
            >
              Create complete state bundle
            </button>
            {data.bundles?.map((b) => (
              <div key={b.filename} className="artifact-row">
                {b.filename} · {b.size_bytes} bytes
                <button
                  onClick={async () => {
                    try {
                      const response = await fetch(
                        "/api/bundles/" + b.filename,
                        { headers: { "X-Lab-UI": "1" } },
                      );
                      if (!response.ok)
                        throw new Error("Bundle download failed");
                      const url = URL.createObjectURL(await response.blob());
                      const a = document.createElement("a");
                      a.href = url;
                      a.download = b.filename;
                      a.click();
                      setTimeout(() => URL.revokeObjectURL(url), 1000);
                    } catch (e) {
                      setStatus(e.message);
                    }
                  }}
                >
                  Download private bundle
                </button>
                <button
                  onClick={async () => {
                    if (
                      !window.confirm(
                        "Restore this workspace state? A complete recovery bundle will be created first. Application code, tokens, pending events and extra current files are retained.",
                      )
                    )
                      return;
                    try {
                      const result = await api(
                        "/bundles/" + b.filename + "/restore",
                        "POST",
                      );
                      reload();
                      setStatus(
                        "Workspace restored; recovery bundle: " +
                          result.recovery_bundle,
                      );
                    } catch (e) {
                      setStatus(e.message);
                    }
                  }}
                >
                  Restore workspace state
                </button>
              </div>
            ))}
            <h2>Database-only backups</h2>
            <button
              onClick={async () => {
                try {
                  await api("/backups", "POST");
                  reload();
                  setStatus("Database backup created");
                } catch (e) {
                  setStatus(e.message);
                }
              }}
            >
              Create database backup
            </button>
            <p role="status">{status}</p>
            {data.backups.map((b) => (
              <div key={b.filename} className="artifact-row">
                {b.filename} · {b.size_bytes} bytes{" "}
                <button
                  onClick={async () => {
                    if (
                      !window.confirm(
                        "Restore this database backup? A recovery backup of the current database will be made first.",
                      )
                    )
                      return;
                    try {
                      await api("/backups?label=before-restore", "POST");
                      await api("/backups/" + b.filename + "/restore", "POST");
                      reload();
                      setStatus("Database restored");
                    } catch (e) {
                      setStatus(e.message);
                    }
                  }}
                >
                  Restore database backup
                </button>
              </div>
            ))}
          </>
        )}
      </State>
    </>
  );
}
