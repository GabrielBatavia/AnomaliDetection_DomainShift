import { useEffect, useRef, useState } from "react";
import { Terminal } from "@xterm/xterm";
import { FitAddon } from "@xterm/addon-fit";
import "@xterm/xterm/css/xterm.css";
import {
  api,
  DataTable,
  Details,
  Fields,
  Notice,
  State,
  useResource,
  date,
} from "./common";
import Plot from "./Plot";
import { useSearchParams } from "react-router-dom";

export function Live({ mode = "live" }: { mode?: string }) {
  const [params] = useSearchParams();
  const resource = useResource("/live/telemetry", 2000),
    sessions = useResource("/live/sessions", 3000);
  const health = useResource("/health", 5000);
  const [id, setId] = useState("");
  useEffect(() => {
    setId(params.get("session") ?? "");
  }, [params.get("session")]);
  const [connection, setConnection] = useState("Connecting");
  const [last, setLast] = useState("");
  const [history, setHistory] = useState<any[]>([]);
  useEffect(() => {
    let stopped = false,
      socket: WebSocket,
      timer: any;
    function connect() {
      socket = new WebSocket(`ws://${location.host}/ws/live`);
      socket.onopen = () => setConnection("Connected");
      socket.onmessage = (e) => {
        const event = JSON.parse(e.data);
        setLast(new Date().toLocaleTimeString());
        if (event.type === "telemetry.update")
          setHistory((h) => [...h.slice(-59), event.telemetry]);
      };
      socket.onerror = () => setConnection("Disconnected");
      socket.onclose = () => {
        setConnection("Disconnected; retrying");
        if (!stopped)
          timer = setTimeout(async () => {
            try {
              await api("/ui-session");
            } catch {}
            if (!stopped) connect();
          }, 3000);
      };
    }
    connect();
    return () => {
      stopped = true;
      clearTimeout(timer);
      socket?.close();
    };
  }, []);
  const d = resource.data?.telemetry;
  return (
    <>
      <h1>
        {
          {
            live: "Live laboratory",
            sessions: "Agent sessions",
            logs: "Terminal logs",
            resources: "System resources",
          }[mode]
        }
      </h1>
      <p className="lead">
        Measured hardware activity and explicitly connected research work.
      </p>
      <div className="summary-strip">
        <span>Live channel: {connection}</span>
        <span>Last live message: {last || "Not received"}</span>
        <span>Sample: {date(d?.recorded_at)}</span>
        <span>Telemetry: {d?.freshness ?? "Unknown"}</span>
      </div>
      {health.data?.storage?.event_ingestion_paused && <Notice>Event recording is paused: {health.data.storage.reason} Pending events remain in the durable outbox. Open Settings to review capacity.</Notice>}
      <Notice>
        Level 1 measures hardware and candidate processes. Level 2 captures
        commands explicitly connected through Lab Bridge. Level 3 shows only
        reported scientific progress. Reconstructed history has no captured
        terminal output.
      </Notice>
      <State data={d} error={resource.error}>
        {d && (
          <>
            <div className="resource-grid">
              {[
                ["CPU", d.cpu_percent, "%"],
                ["RAM", d.ram_percent, "%"],
                ["GPU", d.gpu_util_percent, "%"],
                ["GPU temperature", d.gpu_temp_c, "°C"],
              ].map(([label, value, unit]) => (
                <div className="metric-block" key={label}>
                  <span>{label}</span>
                  <strong>
                    {value == null
                      ? "Unavailable"
                      : Number(value).toFixed(1) + unit}
                  </strong>
                </div>
              ))}
            </div>
            <p>
              {d.gpu_name ?? d.gpu_unavailable_reason} · System-wide readings;
              no session attribution.
            </p>
            <Details title="Memory and storage measurements">
              <Fields
                record={d}
                keys={[
                  "ram_used_bytes",
                  "ram_total_bytes",
                  "vram_used_bytes",
                  "vram_total_bytes",
                  "disk_f_free_bytes",
                  "lab_db_bytes",
                  "runtime_logs_bytes",
                  "snapshots_bytes",
                ]}
              />
            </Details>
            {mode === "resources" && history.length > 0 && (
              <Plot
                data={[
                  {
                    x: history.map((v) => v.recorded_at),
                    y: history.map((v) => v.cpu_percent),
                    name: "CPU %",
                    mode: "lines",
                  },
                  {
                    x: history.map((v) => v.recorded_at),
                    y: history.map((v) => v.ram_percent),
                    name: "RAM %",
                    mode: "lines",
                  },
                ]}
                layout={{
                  title: "Measured utilization in this browser session",
                  yaxis: {
                    range: [0, 100],
                    title: { text: "Utilization (%)" },
                  },
                }}
              />
            )}
            <Details title="Automatically detected candidate research processes">
              <DataTable rows={resource.data?.candidate_processes ?? []} />
            </Details>
          </>
        )}
      </State>
      <h2>Registered sessions</h2>
      <div className="session-list">
        {sessions.data?.sessions.map((s) => (
          <button
            key={s.session_id}
            aria-pressed={id === s.session_id}
            onClick={() => setId(s.session_id)}
          >
            <strong>{s.title}</strong>
            <small>
              {s.agent_id} · {s.status} ·{" "}
              {s.is_reconstructed
                ? "Historical reconstruction"
                : s.is_integration_test
                  ? "Integration test"
                  : "Captured Bridge session"}
            </small>
            {s.progress_total ? (
              <progress
                value={s.progress_processed ?? 0}
                max={s.progress_total}
              />
            ) : (
              <span className="muted">No determinate progress reported</span>
            )}
          </button>
        ))}
      </div>
      {!sessions.data?.sessions?.length && (
        <p className="empty">
          No registered sessions. Use the Lab Bridge from an authorized local
          task.
        </p>
      )}
      {id && <SessionDetail key={id} id={id} />}
    </>
  );
}
function SessionDetail({ id }) {
  const { data, error } = useResource("/live/sessions/" + id, 2000);
  return (
    <State data={data} error={error}>
      {data && (
        <>
          <h2>{data.session.title}</h2>
          <Fields
            record={data.session}
            keys={[
              "status",
              "current_stage",
              "progress_processed",
              "progress_total",
              "last_event_at",
              "last_heartbeat_at",
            ]}
          />
          <DataTable rows={data.processes} />
          <Details title="Reported task stages">
            <DataTable rows={data.tasks ?? []} />
          </Details>
          <Details title="Recorded event replay in producer sequence">
            <DataTable
              rows={data.events}
              columns={[
                "producer_id",
                "sequence",
                "event_type",
                "occurred_at",
                "ingested_at",
                "payload",
              ]}
            />
          </Details>
          <Details title="Reported metrics (not automatically scientifically verified)">
            <ReportedMetrics rows={data.metrics} />
            <DataTable rows={data.metrics} />
          </Details>
          {data.session.is_reconstructed ? (
            <Notice>
              No live events or terminal logs were captured for this historical
              reconstruction.
            </Notice>
          ) : (
            <Logs key={id} id={id} processes={data.processes} />
          )}
        </>
      )}
    </State>
  );
}
function ReportedMetrics({ rows }) {
  const names = Array.from(new Set<string>(rows.map((r) => r.metric_name)));
  const [name, setName] = useState("");
  const selected = rows
    .filter((r) => r.metric_name === (name || names[0]))
    .slice()
    .reverse();
  if (!names.length)
    return <p>No metric has been reported for this session.</p>;
  return (
    <>
      <label>
        Reported metric
        <select
          aria-label="Reported metric"
          value={name || names[0]}
          onChange={(e) => setName(e.target.value)}
        >
          {names.map((n) => (
            <option key={n}>{n}</option>
          ))}
        </select>
      </label>
      <Plot
        data={[
          {
            x: selected.map((r) => r.recorded_at),
            y: selected.map((r) => r.metric_value),
            text: selected.map(
              (r) =>
                r.status + " · " + (r.sample_count ?? "Unknown") + " samples",
            ),
            mode: "lines+markers",
          },
        ]}
        layout={{
          title: "Reported " + (name || names[0]) + " over time",
          xaxis: { title: { text: "Event occurrence time" } },
          yaxis: { title: { text: "Reported value" } },
        }}
      />
      <p className="muted">
        Values come only from captured metric events. An emitter's final status
        does not establish independent scientific verification.
      </p>
    </>
  );
}
function Logs({ id, processes }) {
  const ref = useRef<HTMLDivElement>(null),
    term = useRef<Terminal>(null),
    [q, setQ] = useState(""),
    [severity, setSeverity] = useState(""),
    [processId, setProcessId] = useState(""),
    [paused, setPaused] = useState(false),
    [error, setError] = useState("");
  const pausedRef = useRef(paused);
  pausedRef.current = paused;
  useEffect(() => {
    const terminal = new Terminal({
      disableStdin: true,
      convertEol: true,
      fontFamily: "JetBrains Mono, monospace",
      fontSize: 13,
      rows: 18,
      scrollback: 10000,
      theme: { background: "#20211f", foreground: "#f2f1ec" },
    });
    term.current = terminal;
    const fit = new FitAddon();
    terminal.loadAddon(fit);
    terminal.open(ref.current);
    fit.fit();
    let alive = true,
      after = 0;
    const observer = new ResizeObserver(() => fit.fit());
    observer.observe(ref.current);
    const poll = async () => {
      try {
        const r = await api(
          `/live/logs?session_id=${id}&after=${after}&q=${encodeURIComponent(q)}&severity=${severity}&process_id=${encodeURIComponent(processId)}`,
        );
        if (!alive) return;
        const previousViewport = terminal.buffer.active.viewportY;
        for (const log of r.logs) {
          terminal.writeln(
            `[${log.occurred_at}] [${log.stream}/${log.severity}] ${log.message.replace(/\x1b\][^\x07]*(?:\x07|\x1b\\)/g, "").replace(/\x1b/g, "")}`,
          );
          after = log.id;
        }
        terminal.write("", () => {
          if (pausedRef.current) terminal.scrollToLine(previousViewport);
          else terminal.scrollToBottom();
        });
        setError("");
      } catch (e) {
        if (alive) setError(e.message);
      }
    };
    poll();
    const timer = setInterval(poll, 1000);
    return () => {
      alive = false;
      clearInterval(timer);
      observer.disconnect();
      terminal.dispose();
    };
  }, [id, q, severity, processId]);
  return (
    <>
      <h3>Connected terminal output</h3>
      <div className="toolbar">
        <label>
          Connected process
          <select
            aria-label="Connected process"
            value={processId}
            onChange={(e) => setProcessId(e.target.value)}
          >
            <option value="">All session processes</option>
            {processes.map((p) => (
              <option key={p.process_record_id} value={p.process_record_id}>
                {p.process_name} · PID {p.pid} · {p.status}
              </option>
            ))}
          </select>
        </label>
        <label>
          Search logs
          <input value={q} onChange={(e) => setQ(e.target.value)} />
        </label>
        <label>
          Severity
          <select
            value={severity}
            onChange={(e) => setSeverity(e.target.value)}
          >
            <option value="">All</option>
            {["info", "warning", "error", "debug"].map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </label>
        <button aria-pressed={paused} onClick={() => setPaused(!paused)}>
          {paused ? "Resume auto-scroll" : "Pause auto-scroll"}
        </button>
        <button
          onClick={() =>
            navigator.clipboard
              .writeText(term.current?.getSelection() ?? "")
              .catch((e) => setError(e.message))
          }
        >
          Copy selection
        </button>
        <a className="button" href={`/api/live/logs/export?session_id=${id}`}>
          Export logs
        </a>
      </div>
      {error && <p role="alert">{error}</p>}
      <div
        className="terminal"
        ref={ref}
        aria-label="Read-only connected terminal logs"
      />
      <p className="muted">
        Collection continues while scrolling is paused. The viewer accepts no
        commands.
      </p>
    </>
  );
}
