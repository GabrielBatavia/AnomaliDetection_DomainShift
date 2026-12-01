import { createContext, useContext, useState, useEffect } from "react";
import { Link } from "react-router-dom";
import Plot from "./Plot";
import katex from "katex";
import {
  DataTable,
  pct,
  num,
  metricValue,
  Notice,
  useResource,
} from "./common";
export const EvidenceContext = createContext<any>(null);
export function ConditionChart({
  conditions,
  initialFamily = "brightness",
  compact = false,
  storageKey = "lab-results-chart",
}: {
  conditions: any[];
  initialFamily?: string;
  compact?: boolean;
  storageKey?: string;
}) {
  const [family, setFamily] = useState(() => {
      try {
        return (
          JSON.parse(sessionStorage.getItem(storageKey) ?? "{}").family ??
          initialFamily
        );
      } catch {
        return initialFamily;
      }
    }),
    [metric, setMetric] = useState(() => {
      try {
        return (
          JSON.parse(sessionStorage.getItem(storageKey) ?? "{}").metric ??
          "auroc"
        );
      } catch {
        return "auroc";
      }
    });
  useEffect(() => {
    sessionStorage.setItem(storageKey, JSON.stringify({ family, metric }));
  }, [family, metric, storageKey]);
  const selected = conditions
    .filter((c) => c.family === family || c.condition_id === "reference_1.00")
    .sort((a, b) => a.param - b.param);
  return (
    <>
      <div className="toolbar">
        <label>
          Transformation
          <select value={family} onChange={(e) => setFamily(e.target.value)}>
            {["brightness", "gamma", "contrast"].map((f) => (
              <option key={f}>{f}</option>
            ))}
          </select>
        </label>
        <label>
          Metric
          <select value={metric} onChange={(e) => setMetric(e.target.value)}>
            {["auroc", "fpr", "fnr", "balanced_accuracy"].map((f) => (
              <option key={f} value={f}>
                {f.replaceAll("_", " ")}
              </option>
            ))}
          </select>
        </label>
      </div>
      <Plot
        stateKey={storageKey + "-" + family + "-" + metric}
        height={compact ? 220 : 350}
        data={[
          {
            x: selected.map((c) => c.param),
            y: selected.map((c) => c[metric] * 100),
            text: selected.map((c) => c.condition_id),
            mode: "lines+markers",
            name: metric,
            hovertemplate: "%{text}<br>%{y:.2f}%<extra></extra>",
          },
        ]}
        layout={{
          title: `${metric.toUpperCase()} under synthetic ${family}`,
          xaxis: {
            title: { text: "Transformation parameter" },
            type: "linear",
          },
          yaxis: { title: { text: "Percent (%)" }, range: [0, 101] },
        }}
      />
      {!compact ? (
        <p className="muted">
          Same{" "}
          {(selected[0]?.tn ?? 0) +
            (selected[0]?.fp ?? 0) +
            (selected[0]?.fn ?? 0) +
            (selected[0]?.tp ?? 0)}{" "}
          source images: {(selected[0]?.tn ?? 0) + (selected[0]?.fp ?? 0)}{" "}
          normal and {(selected[0]?.fn ?? 0) + (selected[0]?.tp ?? 0)}{" "}
          defective. Reference at parameter 1.00. Transformation families are
          not severity matched.
        </p>
      ) : (
        <small>
          {(selected[0]?.tn ?? 0) + (selected[0]?.fp ?? 0)} normal /{" "}
          {(selected[0]?.fn ?? 0) + (selected[0]?.tp ?? 0)} defective images;
          rates in %. Reference parameter 1.00.
        </small>
      )}
      {!compact && (
        <>
          <small>
            Rate and area columns use proportions (0–1); confusion counts are
            images. Chart metrics use percentages (0–100).
          </small>
          <DataTable
            rows={selected}
            columns={[
              "condition_id",
              "auroc",
              "fpr",
              "fnr",
              "balanced_accuracy",
              "tn",
              "fp",
              "fn",
              "tp",
            ]}
          />
        </>
      )}
    </>
  );
}
export function ScientificBlock({
  block,
  evidence: override,
  compact = false,
  chartStorageKey,
}: {
  block: any;
  evidence?: any;
  compact?: boolean;
  chartStorageKey?: string;
}) {
  const shared = useContext(EvidenceContext),
    evidence = override ?? shared;
  const props = block.props ?? block;
  const type = block.type;
  const kind =
    props.kind ??
    {
      metricCard: "metric",
      metric_card: "metric",
      experimentChart: "chart",
      interactive_exp003_chart: "chart",
      reviewerFinding: "finding",
      finding_card: "finding",
      researchClaim: "claim",
      claim_badge: "claim",
      confusionMatrix: "confusion",
      confusion_matrix: "confusion",
      datasetGallery: "gallery",
      dataset_gallery: "gallery",
      dataset_sample_grid: "gallery",
      imageComparison: "image",
      image_comparison: "image",
      image_comparison_block: "image",
      anomalyHeatmap: "heatmap",
      literatureReference: "literature",
      artifactReference: "artifact",
      liveProgress: "progress",
      systemTelemetry: "telemetry",
      anomaly_heatmap: "heatmap",
      literature_reference: "literature",
    }[type];
  if (type === "text") return <p className="slide-text">{block.content}</p>;
  if (type === "equation")
    return (
      <div
        className="equation"
        dangerouslySetInnerHTML={{
          __html: katex.renderToString(props.latex ?? "", {
            trust: false,
            throwOnError: false,
            displayMode: true,
          }),
        }}
      />
    );
  if (!evidence) return <p>Loading connected evidence…</p>;
  if (type === "research_timeline")
    return (
      <ol className="slide-timeline">
        {evidence.research_journeys?.map((r) => (
          <li key={r.id}>
            <strong>
              {r.phase_code} · {r.title}
            </strong>
            <small>{r.period_label} · reconstructed from sources</small>
          </li>
        ))}
      </ol>
    );
  if (type === "session_summary") {
    const r = evidence.agent_sessions?.find(
      (s) => s.session_id === props.sessionId,
    );
    return r ? (
      <div className="evidence-block">
        <strong>
          {r.title} · {r.status}
        </strong>
        <p>{r.current_stage || "No stage reported"}</p>
        <small>
          {r.is_reconstructed
            ? "Reconstructed"
            : r.is_integration_test
              ? "Software integration test"
              : "Captured Bridge session"}
          ; reported status does not establish scientific verification.
        </small>
        <Link to={"/sessions?session=" + r.session_id}>
          Inspect session evidence
        </Link>
      </div>
    ) : (
      <Notice>Referenced session is unavailable.</Notice>
    );
  }
  const exp = evidence.experiments?.find(
    (e) => e.experiment_id === (props.experimentId ?? "EXP001"),
  );
  if (kind === "metric") {
    const value = exp?.metrics_summary?.[props.metricKey];
    return (
      <div className="metric-block">
        <span>{props.title || props.label || props.metricKey}</span>
        <strong>{metricValue(props.metricKey, value)}</strong>
        <small>
          Source: {props.experimentId}, {props.metricKey}
        </small>
        {props.caption && <p>{props.caption}</p>}
      </div>
    );
  }
  if (kind === "chart")
    return (
      <ConditionChart
        conditions={evidence.exp003_conditions ?? []}
        initialFamily={props.family ?? props.defaultFamily}
        compact={compact}
        storageKey={
          chartStorageKey ??
          "lab-workspace-chart-" + (block.id ?? props.title ?? "default")
        }
      />
    );
  if (kind === "confusion") {
    const cond = evidence.exp003_conditions?.find(
      (c) => c.condition_id === props.conditionId,
    );
    const m = cond ?? exp?.metrics_summary?.confusion_matrix;
    if (!m)
      return <Notice>No confusion matrix saved for this reference.</Notice>;
    return (
      <div>
        <h3>{props.title ?? props.conditionId ?? "Confusion matrix"}</h3>
        <DataTable
          rows={[
            {
              actual: "Normal",
              predicted_normal: m.tn ?? m.true_negatives,
              predicted_defective: m.fp ?? m.false_positives,
            },
            {
              actual: "Defective",
              predicted_normal: m.fn ?? m.false_negatives,
              predicted_defective: m.tp ?? m.true_positives,
            },
          ]}
        />
        <small>
          Rows: ground truth. Columns: fixed-threshold prediction. Source:{" "}
          {props.conditionId ?? props.experimentId}
        </small>
      </div>
    );
  }
  if (kind === "finding" || kind === "claim") {
    const finding = kind === "finding",
      id = props.referenceId ?? (finding ? props.findingId : props.claimId);
    const r = evidence[finding ? "review_findings" : "review_claims"]?.find(
      (r) => r[finding ? "finding_id" : "claim_id"] === id,
    );
    return (
      <div className="evidence-block">
        <strong>
          {id} · {r?.title ?? r?.verification_status ?? "Unavailable"}
        </strong>
        {r?.issue_status === "REPORTED_BY_AGENT" && (
          <small>
            Agent-proposed finding; not an original independent reviewer
            verdict.
          </small>
        )}
        <p>
          {compact
            ? (r?.recommended_corrective_action ??
              r?.suggested_corrected_wording ??
              r?.evidence)
            : (r?.evidence ?? "No verified evidence found for this reference.")}
        </p>
        {!finding && !compact && <p>{r?.suggested_corrected_wording}</p>}
        <Link to={`/review?record=${id}`}>Open independent review</Link>
      </div>
    );
  }
  if (kind === "heatmap") {
    const key = `${props.imageId ?? props.referenceId}|${props.conditionId ?? "reference_1.00"}`;
    if (evidence.snapshot_panels) {
      const panel = evidence.snapshot_panels[key];
      return panel?.url ? (
        <figure>
          <img
            src={panel.url}
            alt={"Frozen diagnostic panel " + key}
            style={{ maxWidth: "100%", maxHeight: compact ? 140 : 260 }}
          />
          <figcaption>
            Saved uncalibrated feature-distance response; no validated pixel
            localization. Source: {compact ? key : panel.source}
          </figcaption>
        </figure>
      ) : (
        <Notice>
          {panel?.reason ?? "No panel is included in this snapshot."}
        </Notice>
      );
    }
    return (
      <StoredMapBlock
        props={{ ...props, referenceId: props.imageId ?? props.referenceId }}
        compact={compact}
      />
    );
  }
  if (kind === "image") {
    const id = props.referenceId ?? props.imageId;
    return (
      <div className="image-block">
        <div className="mini-gallery">
          {[id, props.comparisonImageId].filter(Boolean).map((imageId) => (
            <figure key={imageId}>
              <img
                src={
                  evidence.snapshot_images?.[imageId]?.url ??
                  `/api/dataset/images/${imageId}/file`
                }
                alt={`Research image ${imageId}`}
                width="256"
                height="256"
                loading="lazy"
              />
              <figcaption>{imageId}</figcaption>
            </figure>
          ))}
        </div>
        <Link
          to={`/inspector?image=${id}&condition=${props.conditionId ?? "reference_1.00"}`}
        >
          Inspect image and available maps
        </Link>
      </div>
    );
  }
  if (kind === "gallery" && evidence.snapshot_gallery)
    return (
      <div className="mini-gallery">
        {(
          evidence.snapshot_galleries?.[
            `${props.split ?? ""}|${props.outcome ?? ""}|${Math.min(Math.max(Number(props.limit) || 6, 1), 12)}`
          ] ?? evidence.snapshot_gallery
        ).map((id) => (
          <img
            key={id}
            src={evidence.snapshot_images[id].url}
            width="128"
            height="128"
            alt={id}
          />
        ))}
      </div>
    );
  if (kind === "gallery") return <GalleryBlock props={props} />;
  if (kind === "artifact") {
    const artifact = evidence.artifacts?.find(
      (a) => a.artifact_id === props.referenceId,
    );
    return (
      <div className="evidence-block">
        {artifact?.relative_path ?? "Artifact unavailable"}
        <p>
          <Link
            to={"/archives?q=" + encodeURIComponent(props.referenceId ?? "")}
          >
            Open protected source
          </Link>
        </p>
      </div>
    );
  }
  if (kind === "literature") {
    const r = evidence.literature_entries?.find(
      (r) => r.id === (props.referenceId ?? props.literatureId),
    );
    return (
      <div className="evidence-block">
        {r?.title ?? "Literature reference unavailable"}
        <p>
          {r?.authors} {r?.year}
        </p>
        <Link to="/literature">Open literature registry</Link>
      </div>
    );
  }
  if (kind === "progress" || kind === "telemetry")
    return <LiveEvidenceBlock kind={kind} referenceId={props.referenceId} />;
  return (
    <Notice>
      Evidence block “{type}” is not rendered yet. Its original reference is
      preserved. <code>{JSON.stringify(props)}</code>
    </Notice>
  );
}
function StoredMapBlock({ props, compact = false }) {
  const { data, error } = useResource(
    `/inspector/images/${encodeURIComponent(props.referenceId ?? "")}?condition_id=${encodeURIComponent(props.conditionId ?? "reference_1.00")}`,
  );
  if (error) return <Notice>{error}</Notice>;
  if (!data) return <p>Loading saved map evidence…</p>;
  if (!data.stored_map.available)
    return <Notice>{data.stored_map.reason}</Notice>;
  return (
    <div>
      <img
        src={
          "/api/artifacts/image?root_id=casting_active&path=" +
          encodeURIComponent(data.stored_map.panel_relative_path)
        }
        alt={"Stored diagnostic panel for " + props.referenceId}
        width="800"
        height="400"
        style={{
          maxWidth: "100%",
          height: "auto",
          maxHeight: compact ? 140 : undefined,
          objectFit: "contain",
        }}
      />
      <small>
        {compact
          ? `${props.referenceId} · ${props.conditionId}. Saved uncalibrated distance response; no validated pixel localization.`
          : data.stored_map.localization_disclaimer}
      </small>
      <Link
        to={`/inspector?image=${props.referenceId}&condition=${props.conditionId}`}
      >
        Inspect stored map evidence
      </Link>
    </div>
  );
}
function LiveEvidenceBlock({ kind, referenceId }) {
  const { data, error } = useResource(
    kind === "telemetry" ? "/live/telemetry" : "/live/sessions",
    3000,
  );
  if (error) return <Notice>{error}</Notice>;
  if (!data) return <p>Connecting measured telemetry…</p>;
  if (kind === "telemetry") {
    const t = data.telemetry;
    return (
      <div className="evidence-block">
        <strong>System telemetry</strong>
        <p>
          CPU {num(t.cpu_percent, 1)}% · RAM {num(t.ram_percent, 1)}% · GPU{" "}
          {t.gpu_available ? num(t.gpu_util_percent, 1) + "%" : "Unavailable"}
        </p>
        <small>Measured {t.recorded_at}; system wide.</small>
      </div>
    );
  }
  const session =
    data.sessions.find((s) => s.session_id === referenceId) ??
    data.sessions.find((s) => !s.is_reconstructed && !s.is_integration_test);
  return session ? (
    <div className="evidence-block">
      <strong>
        {session.title} · {session.status}
      </strong>
      <p>{session.current_stage || "No stage reported"}</p>
      {session.progress_total ? (
        <progress
          value={session.progress_processed ?? 0}
          max={session.progress_total}
        />
      ) : (
        <p>No total reported; progress is indeterminate.</p>
      )}
      <Link to={"/sessions?session=" + session.session_id}>
        Inspect captured events
      </Link>
    </div>
  ) : (
    <Notice>
      No matching captured research session. Report a real session through Lab
      Bridge to populate this block.
    </Notice>
  );
}
function GalleryBlock({ props }: { props: any }) {
  const { data, error } = useResource(
    `/dataset/images?page_size=${Math.min(Number(props.limit) || 6, 12)}&split=${props.split ?? ""}&outcome=${props.outcome ?? ""}`,
  );
  return error ? (
    <Notice>{error}</Notice>
  ) : (
    <div className="mini-gallery">
      {data?.items.map((i) => (
        <Link key={i.image_id} to={`/inspector?image=${i.image_id}`}>
          <img
            src={i.image_url}
            alt={i.image_id}
            width="128"
            height="128"
            loading="lazy"
          />
        </Link>
      ))}
    </div>
  );
}
