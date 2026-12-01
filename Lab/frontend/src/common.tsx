import { useEffect, useState, isValidElement, type ReactNode } from "react";

export type RecordData = Record<string, any>;
export class ApiError extends Error {
  constructor(
    public status: number,
    public detail: any,
  ) {
    super(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
}
export async function api(
  path: string,
  method = "GET",
  body?: any,
  renew = true,
) {
  const response = await fetch("/api" + path, {
    method,
    headers: { "Content-Type": "application/json", "X-Lab-UI": "1" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await response.json();
  if (
    response.status === 403 &&
    renew &&
    method !== "GET" &&
    path !== "/ui-session"
  ) {
    const session = await fetch("/api/ui-session");
    if (session.ok) return api(path, method, body, false);
  }
  if (!response.ok) throw new ApiError(response.status, data.detail ?? data);
  return data;
}
export function useResource(path: string, interval = 0) {
  const [data, setData] = useState<any>(null),
    [error, setError] = useState(""),
    [version, setVersion] = useState(0);
  useEffect(() => {
    let active = true;
    setData(null);
    setError("");
    const run = () =>
      api(path)
        .then((d) => {
          if (active) {
            setData(d);
            setError("");
          }
        })
        .catch((e) => {
          if (active) setError(e.message);
        });
    run();
    const timer = interval ? setInterval(run, interval) : null;
    return () => {
      active = false;
      if (timer) clearInterval(timer);
    };
  }, [path, version, interval]);
  return { data, error, reload: () => setVersion((v) => v + 1) };
}
export function State({
  data,
  error,
  children,
}: {
  data: any;
  error: string;
  children: ReactNode;
}) {
  if (error)
    return (
      <div role="alert" className="notice error">
        Could not load this view. {error}{" "}
        <button onClick={() => location.reload()}>Retry</button>
      </div>
    );
  if (!data)
    return (
      <p role="status" className="loading">
        Loading research evidence…
      </p>
    );
  return <>{children}</>;
}
export const pct = (n: any) =>
  typeof n === "number" ? (n * 100).toFixed(2) + "%" : "Unavailable";
export const num = (n: any, digits = 4) =>
  typeof n === "number"
    ? n.toLocaleString("en", { maximumFractionDigits: digits })
    : (n ?? "Unavailable");
const proportionMetrics = new Set([
  "auroc",
  "average_precision",
  "ap",
  "accuracy",
  "balanced_accuracy",
  "precision",
  "recall",
  "recall_sensitivity",
  "specificity",
  "f1",
  "f1_score",
  "fpr",
  "fnr",
  "false_positive_rate",
  "false_negative_rate",
  "flip_rate_vs_ref",
]);
export const metricValue = (key: string, value: any) =>
  typeof value !== "number"
    ? "Unavailable"
    : proportionMetrics.has(key)
      ? pct(value)
      : num(value, key.includes("threshold") ? 6 : 4);
export const date = (v: any) =>
  v ? new Date(v).toLocaleString("en-GB") : "Not recorded";
export function Value({ value }: { value: any }) {
  if (value == null || value === "")
    return <span className="muted">Not recorded</span>;
  if (isValidElement(value)) return value;
  if (typeof value === "object")
    return <pre className="data">{JSON.stringify(value, null, 2)}</pre>;
  return <span style={{ whiteSpace: "pre-wrap" }}>{String(value)}</span>;
}
export function Fields({
  record,
  keys,
}: {
  record: RecordData;
  keys: string[];
}) {
  return (
    <dl className="fields">
      {keys.map((k) => (
        <div key={k}>
          <dt>{k.replaceAll("_", " ")}</dt>
          <dd>
            <Value value={record[k]} />
          </dd>
        </div>
      ))}
    </dl>
  );
}
export function DataTable({
  rows,
  columns,
  max = 200,
}: {
  rows: any[];
  columns?: string[];
  max?: number;
}) {
  const [page, setPage] = useState(0);
  const totalPages = Math.max(1, Math.ceil((rows?.length ?? 0) / max));
  const selectedPage = Math.min(page, totalPages - 1);
  if (!rows?.length)
    return (
      <p className="empty">
        No matching records. Change the filters to widen the selection.
      </p>
    );
  const cols = columns ?? Object.keys(rows[0]);
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            {cols.map((k) => (
              <th key={k}>{k.replaceAll("_", " ")}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows
            .slice(selectedPage * max, (selectedPage + 1) * max)
            .map((r, i) => (
              <tr key={i}>
                {cols.map((k) => (
                  <td key={k}>
                    <Value value={r[k]} />
                  </td>
                ))}
              </tr>
            ))}
        </tbody>
      </table>
      {rows.length > max && (
        <div className="toolbar">
          <button
            disabled={!selectedPage}
            onClick={() => setPage(selectedPage - 1)}
          >
            Previous rows
          </button>
          <span>
            Rows {selectedPage * max + 1}–
            {Math.min((selectedPage + 1) * max, rows.length)} of {rows.length}
          </span>
          <button
            disabled={selectedPage === totalPages - 1}
            onClick={() => setPage(selectedPage + 1)}
          >
            Next rows
          </button>
        </div>
      )}
    </div>
  );
}
export function Details({
  title,
  children,
  open = false,
  id,
}: {
  title: ReactNode;
  children: ReactNode;
  open?: boolean;
  id?: string;
}) {
  return (
    <details id={id} open={open || undefined}>
      <summary>{title}</summary>
      <div className="detail-body">{children}</div>
    </details>
  );
}
export function Notice({ children }: { children: ReactNode }) {
  return <div className="notice">{children}</div>;
}
