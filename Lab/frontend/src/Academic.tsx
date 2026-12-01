import { useEffect, useRef, useState } from "react";
import {
  Link,
  useNavigate,
  useParams,
  useSearchParams,
} from "react-router-dom";
import {
  api,
  DataTable,
  Details,
  Fields,
  Notice,
  State,
  useResource,
} from "./common";
import { ScientificBlock } from "./Scientific";

export function Studio() {
  const { id } = useParams(),
    navigate = useNavigate();
  const list = useResource("/presentations");
  const [error, setError] = useState("");
  return (
    <>
      <h1>Presentation studio</h1>
      <p className="lead">
        Build supervisor briefings around the evidence, then freeze a meeting
        record.
      </p>
      <div className="toolbar">
        <button
          className="primary"
          onClick={async () => {
            const title = window.prompt("Presentation title");
            if (!title) return;
            try {
              const r = await api("/presentations", "POST", {
                title,
                slides: [
                  {
                    title,
                    subtitle: "",
                    layout: "title_slide",
                    blocks: [{ type: "text", content: "" }],
                    speaker_notes: "",
                  },
                ],
              });
              list.reload();
              navigate("/presentations/" + r.id);
            } catch (e) {
              setError(e.message);
            }
          }}
        >
          Create presentation
        </button>
        <span role="alert">{error}</span>
      </div>
      <div className="deck-links">
        {list.data?.presentations.map((p) => (
          <Link key={p.id} to={"/presentations/" + p.id}>
            {p.title}
          </Link>
        ))}
      </div>
      {id ? (
        <Deck key={id} id={id} />
      ) : (
        <Notice>
          Select a presentation to edit or present it. The migrated supervisor
          briefing is a draft and contains no supervisor approval.
        </Notice>
      )}
    </>
  );
}
function Deck({ id }) {
  const [params, setParams] = useSearchParams();
  const snapshotId = params.get("snapshot");
  const resource = useResource(
    snapshotId ? "/snapshots/" + snapshotId : "/presentations/" + id,
  );
  return (
    <State data={resource.data} error={resource.error}>
      {resource.data && (
        <DeckEditor
          key={id + (snapshotId ?? "") + resource.data.current_revision}
          initial={resource.data}
          reload={resource.reload}
          params={params}
          setParams={setParams}
        />
      )}
    </State>
  );
}
function DeckEditor({ initial, reload, params, setParams }) {
  const navigate = useNavigate();
  const [newBlock, setNewBlock] = useState("text");
  const sampleImages = useResource("/dataset/images?page_size=1");
  const [deck, setDeck] = useState(() => {
      if (initial.snapshot_id && initial.visualization_state)
        for (const [key, value] of Object.entries(initial.visualization_state))
          sessionStorage.setItem(key, JSON.stringify(value));
      return initial;
    }),
    [index, setIndex] = useState(
      Math.min(Number(params.get("slide") ?? 0), initial.slides.length - 1),
    ),
    [present, setPresent] = useState(params.get("present") === "1"),
    [notes, setNotes] = useState(false),
    [status, setStatus] = useState(""),
    [dirty, setDirty] = useState(false),
    [deckHistory, setDeckHistory] = useState<any[]>([]);
  const snapshots = useResource(`/presentations/${initial.id}/snapshots`);
  const frame = useRef<HTMLDivElement>(null);
  const slide = deck.slides[index];
  const frozen = !!initial.snapshot_id;
  function go(i) {
    setIndex(Math.max(0, Math.min(i, deck.slides.length - 1)));
  }
  function update(patch) {
    setDeck({
      ...deck,
      slides: deck.slides.map((s, i) => (i === index ? { ...s, ...patch } : s)),
    });
    setDirty(true);
  }
  function reorder(direction) {
    const slides = [...deck.slides];
    const next = index + direction;
    if (next < 0 || next >= slides.length) return;
    [slides[index], slides[next]] = [slides[next], slides[index]];
    setDeck({ ...deck, slides });
    setIndex(next);
    setDirty(true);
  }
  async function save() {
    try {
      const r = await api("/presentations/" + deck.id, "PATCH", {
        expected_revision: deck.current_revision,
        title: deck.title,
        subtitle: deck.subtitle,
        slides: deck.slides,
      });
      setDeck({ ...r, evidence: deck.evidence });
      setDirty(false);
      setStatus("Presentation saved");
    } catch (e) {
      setStatus(e.message);
    }
  }
  useEffect(() => {
    if (!present) return;
    const handler = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).closest("input,textarea,select")) return;
      if (e.key === "Escape") {
        setPresent(false);
        document.fullscreenElement && document.exitFullscreen();
      }
      if (e.key === "ArrowRight" || e.key === "PageDown") go(index + 1);
      if (e.key === "ArrowLeft" || e.key === "PageUp") go(index - 1);
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [present, index, deck.slides.length]);
  useEffect(() => {
    const before = (e: BeforeUnloadEvent) => {
      if (dirty) {
        e.preventDefault();
        e.returnValue = "";
      }
    };
    window.addEventListener("beforeunload", before);
    return () => window.removeEventListener("beforeunload", before);
  }, [dirty]);
  function evidenceLink(path) {
    const back = `/presentations/${deck.id}?present=1&slide=${index}${frozen ? "&snapshot=" + initial.snapshot_id : ""}`;
    sessionStorage.setItem("lab-presentation-return", back);
    return path;
  }
  return (
    <div
      className={present ? "present-overlay" : "studio-editor"}
      ref={frame}
      onClickCapture={(e) => {
        if (present && (e.target as HTMLElement).closest("a")) evidenceLink("");
      }}
    >
      <div className="toolbar">
        <button
          className="primary"
          onClick={() => {
            setPresent(!present);
            if (!present)
              frame.current
                ?.requestFullscreen()
                .catch(() =>
                  setStatus(
                    "Browser fullscreen unavailable; presentation view remains active.",
                  ),
                );
            else if (document.fullscreenElement) document.exitFullscreen();
          }}
        >
          {present ? "Exit presentation" : "Present"}
        </button>
        <button onClick={() => setNotes(!notes)}>
          {notes ? "Hide notes" : "Speaker notes"}
        </button>
        {!frozen && (
          <button disabled={!dirty} onClick={save}>
            Save presentation
          </button>
        )}
        {!frozen && !present && (
          <button
            onClick={async () => {
              if (dirty) {
                setStatus(
                  "Save the current presentation before duplicating it.",
                );
                return;
              }
              try {
                const copy = await api(
                  `/presentations/${deck.id}/duplicate`,
                  "POST",
                );
                navigate("/presentations/" + copy.id);
              } catch (e) {
                setStatus(e.message);
              }
            }}
          >
            Duplicate presentation
          </button>
        )}
        <span role="status">{status}</span>
        {frozen && <strong>Frozen snapshot · {initial.frozen_at}</strong>}
      </div>
      {!present && (
        <>
          <label>
            Presentation title
            <input
              value={deck.title}
              disabled={frozen}
              onChange={(e) => {
                setDeck({ ...deck, title: e.target.value });
                setDirty(true);
              }}
            />
          </label>
          <div className="toolbar">
            <label>
              Evidence mode
              <select
                value={initial.snapshot_id ?? ""}
                onChange={(e) =>
                  setParams(e.target.value ? { snapshot: e.target.value } : {})
                }
              >
                <option value="">Live evidence</option>
                {snapshots.data?.snapshots.map((s) => (
                  <option value={s.id} key={s.id}>
                    {s.title} · {s.created_at}
                  </option>
                ))}
              </select>
            </label>
            <button
              disabled={dirty || frozen}
              onClick={async () => {
                try {
                  const r = await api(
                    `/presentations/${deck.id}/snapshots`,
                    "POST",
                    {
                      title: deck.title + " snapshot",
                      visualization_state: Object.fromEntries(
                        Object.keys(sessionStorage)
                          .filter((key) => key.includes("lab-pres-" + deck.id))
                          .map((key) => [
                            key,
                            JSON.parse(sessionStorage.getItem(key) ?? "null"),
                          ]),
                      ),
                    },
                  );
                  snapshots.reload();
                  setStatus("Snapshot saved: " + r.id);
                } catch (e) {
                  setStatus(e.message);
                }
              }}
            >
              Freeze snapshot
            </button>
            <button
              disabled={dirty}
              onClick={async () => {
                try {
                  setStatus("Rendering PDF…");
                  const r = await api(
                    `/presentations/${deck.id}/pdf${frozen ? "?snapshot_id=" + initial.snapshot_id : ""}`,
                    "POST",
                    frozen
                      ? undefined
                      : {
                          title: deck.title + " PDF evidence",
                          visualization_state: Object.fromEntries(
                            Object.keys(sessionStorage)
                              .filter((key) =>
                                key.includes("lab-pres-" + deck.id),
                              )
                              .map((key) => [
                                key,
                                JSON.parse(
                                  sessionStorage.getItem(key) ?? "null",
                                ),
                              ]),
                          ),
                        },
                  );
                  setStatus("PDF exported");
                  window.open(r.url, "_blank", "noopener");
                } catch (e) {
                  setStatus(e.message);
                }
              }}
            >
              Export static PDF
            </button>
            <button
              onClick={async () => {
                try {
                  const result = await api(
                    "/presentations/" + deck.id + "/revisions",
                  );
                  setDeckHistory(result.revisions);
                } catch (e) {
                  setStatus(e.message);
                }
              }}
            >
              Presentation revisions
            </button>
          </div>
        </>
      )}
      {deckHistory.length > 0 && !present && (
        <Details title="Presentation revision history" open>
          <button onClick={() => setDeckHistory([])}>Close revisions</button>
          {deckHistory.map((r) => (
            <div key={r.id}>
              <p>
                Revision {r.revision_number} · {r.contributor_id} ·{" "}
                {r.change_summary}
              </p>
              <button
                disabled={dirty || frozen}
                onClick={async () => {
                  try {
                    await api(
                      "/presentations/" + deck.id + "/restore",
                      "POST",
                      {
                        expected_revision: deck.current_revision,
                        revision_number: r.revision_number,
                      },
                    );
                    reload();
                  } catch (e) {
                    setStatus(e.message);
                  }
                }}
              >
                Restore as new presentation revision
              </button>
            </div>
          ))}
        </Details>
      )}
      <div className="slide-workspace">
        {!present && (
          <nav aria-label="Slides" className="slide-list">
            {deck.slides.map((s, i) => (
              <button
                key={s.id ?? i}
                aria-pressed={index === i}
                onClick={() => go(i)}
              >
                <span className="slide-thumbnail" aria-hidden="true">
                  <strong>{s.title}</strong>
                  <span>
                    {s.blocks?.find((b) => b.type === "text")?.content ??
                      s.subtitle}
                  </span>
                </span>
                {i + 1}. {s.title}
              </button>
            ))}
            {!frozen && (
              <button
                onClick={() => {
                  setDeck({
                    ...deck,
                    slides: [
                      ...deck.slides,
                      {
                        title: "Untitled slide",
                        subtitle: "",
                        layout: "content",
                        blocks: [{ type: "text", content: "" }],
                        speaker_notes: "",
                      },
                    ],
                  });
                  setIndex(deck.slides.length);
                  setDirty(true);
                }}
              >
                Add slide
              </button>
            )}
          </nav>
        )}
        <div className="slide-main">
          <article className="slide-canvas" data-layout={slide?.layout}>
            <small>
              Lab · Research supervisor briefing{" "}
              {frozen ? "· Snapshot" : "· Live evidence"}
            </small>
            <h1>{slide?.title}</h1>
            <p className="slide-subtitle">{slide?.subtitle}</p>
            <div
              className="slide-content"
              onClickCapture={(e) => {
                const link = (e.target as HTMLElement).closest("a");
                if (link?.getAttribute("href")?.startsWith("/"))
                  evidenceLink(link.getAttribute("href"));
              }}
            >
              {slide?.blocks.map((b, i) => (
                <div className="slide-block" data-type={b.type} key={i}>
                  <ScientificBlock
                    block={b}
                    evidence={deck.evidence}
                    compact
                    chartStorageKey={
                      "lab-pres-" +
                      deck.id +
                      "-" +
                      (slide.id ?? index) +
                      "-" +
                      i
                    }
                  />
                </div>
              ))}
            </div>
            <footer>
              {index + 1} / {deck.slides.length}
            </footer>
          </article>
          <div className="toolbar">
            <button disabled={index === 0} onClick={() => go(index - 1)}>
              Previous slide
            </button>
            <span>
              Slide {index + 1} of {deck.slides.length}
            </span>
            <button
              disabled={index >= deck.slides.length - 1}
              onClick={() => go(index + 1)}
            >
              Next slide
            </button>
            {present && (
              <>
                <Link onClick={() => evidenceLink("/results")} to="/results">
                  Drill into results
                </Link>
                <Link onClick={() => evidenceLink("/review")} to="/review">
                  Drill into review
                </Link>
                <Link onClick={() => evidenceLink("/dataset")} to="/dataset">
                  Drill into dataset
                </Link>
                <Link
                  onClick={() => evidenceLink("/methodology")}
                  to="/methodology"
                >
                  Drill into methodology
                </Link>
              </>
            )}
          </div>
          {notes && (
            <aside className="speaker-notes">
              <h3>Speaker notes</h3>
              <p>{slide?.speaker_notes || "No speaker notes recorded."}</p>
            </aside>
          )}
          {!present && !frozen && slide && (
            <Details title="Edit selected slide" open>
              <div className="toolbar">
                <button disabled={!index} onClick={() => reorder(-1)}>
                  Move slide up
                </button>
                <button
                  disabled={index >= deck.slides.length - 1}
                  onClick={() => reorder(1)}
                >
                  Move slide down
                </button>
                <button
                  disabled={deck.slides.length <= 1}
                  onClick={() => {
                    const slides = deck.slides.filter((_, i) => i !== index);
                    setDeck({ ...deck, slides });
                    setIndex(Math.min(index, slides.length - 1));
                    setDirty(true);
                  }}
                >
                  Delete selected slide
                </button>
              </div>
              <label>
                Slide layout
                <select
                  aria-label="Slide layout"
                  value={slide.layout}
                  onChange={(e) => update({ layout: e.target.value })}
                >
                  {[
                    ...new Set([
                      slide.layout,
                      "title_slide",
                      "section_introduction",
                      "text_figure",
                      "two_column",
                      "scientific_chart",
                      "dataset_gallery",
                      "metric_comparison",
                      "methodology_pipeline",
                      "scientific_findings",
                      "limitations_discussion",
                      "meeting_conclusions",
                    ]),
                  ].map((layout) => (
                    <option key={layout} value={layout}>
                      {layout.replaceAll("_", " ")}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Slide title
                <input
                  value={slide.title}
                  onChange={(e) => update({ title: e.target.value })}
                />
              </label>
              <label>
                Subtitle
                <input
                  value={slide.subtitle}
                  onChange={(e) => update({ subtitle: e.target.value })}
                />
              </label>
              <label>
                Speaker notes
                <textarea
                  value={slide.speaker_notes}
                  onChange={(e) => update({ speaker_notes: e.target.value })}
                />
              </label>
              {slide.blocks.map((b, i) => (
                <div className="block-edit" key={i}>
                  <strong>{b.type.replaceAll("_", " ")}</strong>
                  <div className="toolbar">
                    <button
                      aria-label={"Move block " + (i + 1) + " up"}
                      disabled={!i}
                      onClick={() => {
                        const blocks = [...slide.blocks];
                        [blocks[i - 1], blocks[i]] = [blocks[i], blocks[i - 1]];
                        update({ blocks });
                      }}
                    >
                      Move block up
                    </button>
                    <button
                      aria-label={"Move block " + (i + 1) + " down"}
                      disabled={i === slide.blocks.length - 1}
                      onClick={() => {
                        const blocks = [...slide.blocks];
                        [blocks[i + 1], blocks[i]] = [blocks[i], blocks[i + 1]];
                        update({ blocks });
                      }}
                    >
                      Move block down
                    </button>
                    <button
                      aria-label={"Remove block " + (i + 1)}
                      onClick={() =>
                        update({
                          blocks: slide.blocks.filter((_, j) => i !== j),
                        })
                      }
                    >
                      Remove block
                    </button>
                  </div>
                  {b.type === "text" ? (
                    <label>
                      Slide text
                      <textarea
                        value={b.content}
                        onChange={(e) =>
                          update({
                            blocks: slide.blocks.map((v, j) =>
                              i === j ? { ...v, content: e.target.value } : v,
                            ),
                          })
                        }
                      />
                    </label>
                  ) : (
                    Object.keys(b)
                      .filter((k) => k !== "type" && typeof b[k] === "string")
                      .map((k) => (
                        <label key={k}>
                          {k}
                          <input
                            value={b[k]}
                            onChange={(e) =>
                              update({
                                blocks: slide.blocks.map((v, j) =>
                                  i === j ? { ...v, [k]: e.target.value } : v,
                                ),
                              })
                            }
                          />
                        </label>
                      ))
                  )}
                </div>
              ))}
              <div className="toolbar">
                <label>
                  Scientific slide block
                  <select
                    aria-label="Scientific slide block"
                    value={newBlock}
                    onChange={(e) => setNewBlock(e.target.value)}
                  >
                    {[
                      "text",
                      "metric_card",
                      "interactive_exp003_chart",
                      "confusion_matrix",
                      "image_comparison_block",
                      "dataset_sample_grid",
                      "anomaly_heatmap",
                      "equation",
                      "literature_reference",
                      "finding_card",
                      "claim_badge",
                      "research_timeline",
                      "session_summary",
                    ].map((type) => (
                      <option key={type} value={type}>
                        {type.replaceAll("_", " ")}
                      </option>
                    ))}
                  </select>
                </label>
                <button
                  onClick={() => {
                    const defaults = {
                      text: { content: "" },
                      metric_card: {
                        experimentId: "EXP001",
                        metricKey: "auroc",
                        label: "Baseline AUROC",
                      },
                      interactive_exp003_chart: { defaultFamily: "brightness" },
                      confusion_matrix: {
                        experimentId: "EXP003",
                        conditionId: "reference_1.00",
                      },
                      image_comparison_block: {
                        imageId: sampleImages.data?.items[0]?.image_id ?? "",
                        comparisonImageId: "",
                      },
                      dataset_sample_grid: {
                        split: "test",
                        outcome: "",
                        limit: "6",
                      },
                      anomaly_heatmap: {
                        imageId: sampleImages.data?.items[0]?.image_id ?? "",
                        conditionId: "reference_1.00",
                      },
                      equation: {
                        latex:
                          "s(x)=\\max_j\\min_{m\\in M}\\lVert z_j(x)-m\\rVert_2",
                      },
                      literature_reference: {
                        literatureId:
                          deck.evidence?.literature_entries?.[0]?.id ?? "",
                      },
                      finding_card: {
                        findingId:
                          deck.evidence?.review_findings?.[0]?.finding_id ?? "",
                      },
                      claim_badge: {
                        claimId:
                          deck.evidence?.review_claims?.[0]?.claim_id ?? "",
                      },
                      research_timeline: {},
                      session_summary: {
                        sessionId:
                          deck.evidence?.agent_sessions?.[0]?.session_id ?? "",
                      },
                    };
                    update({
                      blocks: [
                        ...slide.blocks,
                        { type: newBlock, ...defaults[newBlock] },
                      ],
                    });
                  }}
                >
                  Add selected block
                </button>
                <button
                  onClick={() =>
                    update({
                      blocks: [...slide.blocks, { type: "text", content: "" }],
                    })
                  }
                >
                  Add text
                </button>
                <button
                  onClick={() =>
                    update({
                      blocks: [
                        ...slide.blocks,
                        {
                          type: "metric_card",
                          experimentId: "EXP001",
                          metricKey: "auroc",
                          label: "Baseline AUROC",
                        },
                      ],
                    })
                  }
                >
                  Add connected metric
                </button>
                <button
                  onClick={() =>
                    update({
                      blocks: [
                        ...slide.blocks,
                        {
                          type: "interactive_exp003_chart",
                          defaultFamily: "brightness",
                        },
                      ],
                    })
                  }
                >
                  Add interactive chart
                </button>
              </div>
            </Details>
          )}
        </div>
      </div>
    </div>
  );
}

export function Meetings() {
  const [params] = useSearchParams();
  const { data, error, reload } = useResource("/meetings");
  const [selected, setSelected] = useState(""),
    [status, setStatus] = useState("");
  useEffect(() => {
    if (params.get("meeting")) setSelected(params.get("meeting")!);
  }, [params.get("meeting")]);
  const item = data?.meetings.find((m) => m.id === selected);
  return (
    <>
      <h1>Supervisor meetings</h1>
      <p className="lead">
        A local academic logbook. Draft agendas remain drafts until you record
        the meeting.
      </p>
      <div className="toolbar">
        <button
          onClick={async () => {
            const title = window.prompt("Meeting title");
            if (!title) return;
            try {
              const r = await api("/meetings", "POST", { title });
              setSelected(r.id);
              reload();
            } catch (e) {
              setStatus(e.message);
            }
          }}
        >
          Create meeting record
        </button>
        <span role="status">{status}</span>
      </div>
      <State data={data} error={error}>
        {data?.meetings.map((m) => (
          <button
            className="meeting-link"
            key={m.id}
            onClick={() => setSelected(m.id)}
          >
            {m.title}
            <small>
              {m.meeting_date ?? "Date not recorded"} · {m.status}
            </small>
          </button>
        ))}
        {item && (
          <MeetingEditor
            key={item.id + item.current_revision}
            item={item}
            reload={reload}
          />
        )}
      </State>
    </>
  );
}
function MeetingEditor({ item, reload }) {
  const [values, setValues] = useState(item),
    [status, setStatus] = useState(""),
    [history, setHistory] = useState<any[]>([]);
  const presentations = useResource("/presentations");
  const snapshots = useResource(
    "/presentations/" + (values.presentation_id ?? "none") + "/snapshots",
  );
  return (
    <section className="meeting-editor">
      <h2>{item.title}</h2>
      {[
        "title",
        "meeting_date",
        "supervisor_name",
        "research_status_summary",
        "discussion_notes",
        "supervisor_feedback",
      ].map((k) => (
        <label key={k}>
          {k.replaceAll("_", " ")}
          {[
            "discussion_notes",
            "supervisor_feedback",
            "research_status_summary",
          ].includes(k) ? (
            <textarea
              value={values[k] ?? ""}
              onChange={(e) => setValues({ ...values, [k]: e.target.value })}
            />
          ) : (
            <input
              type={k === "meeting_date" ? "date" : "text"}
              value={values[k] ?? ""}
              onChange={(e) => setValues({ ...values, [k]: e.target.value })}
            />
          )}
        </label>
      ))}
      <label>
        Status
        <select
          aria-label="Meeting status"
          value={values.status}
          onChange={(e) => setValues({ ...values, status: e.target.value })}
        >
          {["draft", "scheduled", "completed", "archived"].map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>
      </label>
      <div className="toolbar">
        <label>
          Linked presentation
          <select
            aria-label="Linked presentation"
            value={values.presentation_id ?? ""}
            onChange={(e) =>
              setValues({
                ...values,
                presentation_id: e.target.value || null,
                snapshot_id: null,
              })
            }
          >
            <option value="">No presentation linked</option>
            {presentations.data?.presentations.map((p) => (
              <option key={p.id} value={p.id}>
                {p.title}
              </option>
            ))}
          </select>
        </label>
        <label>
          Frozen meeting evidence
          <select
            aria-label="Frozen meeting evidence"
            value={values.snapshot_id ?? ""}
            onChange={(e) =>
              setValues({ ...values, snapshot_id: e.target.value || null })
            }
          >
            <option value="">No snapshot linked</option>
            {snapshots.data?.snapshots.map((s) => (
              <option key={s.id} value={s.id}>
                {s.title}
              </option>
            ))}
          </select>
        </label>
      </div>
      <h3>Draft agenda</h3>
      {values.agenda.map((a, i) => (
        <div className="block-edit" key={i}>
          <label>
            Agenda topic
            <input
              value={a.topic ?? ""}
              onChange={(e) =>
                setValues({
                  ...values,
                  agenda: values.agenda.map((v, j) =>
                    j === i ? { ...v, topic: e.target.value } : v,
                  ),
                })
              }
            />
          </label>
          <label>
            Suggested duration (minutes)
            <input
              type="number"
              min="0"
              value={a.duration_min ?? ""}
              onChange={(e) =>
                setValues({
                  ...values,
                  agenda: values.agenda.map((v, j) =>
                    j === i
                      ? { ...v, duration_min: Number(e.target.value) }
                      : v,
                  ),
                })
              }
            />
          </label>
          <label className="inline-label">
            <input
              type="checkbox"
              checked={!!a.confirmed}
              onChange={(e) =>
                setValues({
                  ...values,
                  agenda: values.agenda.map((v, j) =>
                    j === i ? { ...v, confirmed: e.target.checked } : v,
                  ),
                })
              }
            />{" "}
            Confirmed agenda topic
          </label>
          <button
            onClick={() =>
              setValues({
                ...values,
                agenda: values.agenda.filter((_, j) => i !== j),
              })
            }
          >
            Remove agenda topic
          </button>
        </div>
      ))}
      <button
        onClick={() =>
          setValues({
            ...values,
            agenda: [
              ...values.agenda,
              { order: values.agenda.length + 1, topic: "", confirmed: false },
            ],
          })
        }
      >
        Add agenda topic
      </button>
      <h3>Requested revisions</h3>
      <label>
        One requested revision per line
        <textarea
          value={values.requested_revisions.join("\n")}
          onChange={(e) =>
            setValues({
              ...values,
              requested_revisions: e.target.value.split("\n"),
            })
          }
        />
      </label>
      <h3>Action items</h3>
      {values.action_items.map((a, i) => (
        <div className="block-edit" key={i}>
          {["title", "owner", "due_date"].map((key) => (
            <label key={key}>
              {key.replaceAll("_", " ")}
              <input
                type={key === "due_date" ? "date" : "text"}
                value={a[key] ?? ""}
                onChange={(e) =>
                  setValues({
                    ...values,
                    action_items: values.action_items.map((v, j) =>
                      j === i ? { ...v, [key]: e.target.value } : v,
                    ),
                  })
                }
              />
            </label>
          ))}
          <label>
            Action status
            <select
              aria-label={"Action status " + (i + 1)}
              value={a.status ?? "pending"}
              onChange={(e) =>
                setValues({
                  ...values,
                  action_items: values.action_items.map((v, j) =>
                    j === i ? { ...v, status: e.target.value } : v,
                  ),
                })
              }
            >
              {["pending", "in_progress", "completed"].map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </label>
          <button
            onClick={() =>
              setValues({
                ...values,
                action_items: values.action_items.filter((_, j) => i !== j),
              })
            }
          >
            Remove action item
          </button>
        </div>
      ))}
      <button
        onClick={() =>
          setValues({
            ...values,
            action_items: [
              ...values.action_items,
              { title: "", owner: "", due_date: "", status: "pending" },
            ],
          })
        }
      >
        Add action item
      </button>
      <label>
        Related decision identifiers (one per line)
        <textarea
          value={values.decision_ids.join("\n")}
          onChange={(e) =>
            setValues({
              ...values,
              decision_ids: e.target.value.split("\n").filter(Boolean),
            })
          }
        />
      </label>
      <label>
        Evidence references (one per line)
        <textarea
          value={values.evidence_refs.join("\n")}
          onChange={(e) =>
            setValues({
              ...values,
              evidence_refs: e.target.value.split("\n").filter(Boolean),
            })
          }
        />
      </label>
      <div className="toolbar">
        <button
          className="primary"
          onClick={async () => {
            try {
              const {
                id,
                current_revision,
                created_by,
                updated_by,
                created_at,
                updated_at,
                ...body
              } = values;
              await api("/meetings/" + id, "PATCH", {
                ...body,
                expected_revision: current_revision,
              });
              setStatus("Meeting saved");
              reload();
            } catch (e) {
              setStatus(e.message);
            }
          }}
        >
          Save meeting record
        </button>
        <button
          onClick={async () => {
            const r = await api("/meetings/" + item.id + "/revisions");
            setHistory(r.revisions);
          }}
        >
          Revision history
        </button>
        <span role="status">{status}</span>
      </div>
      {history.map((r) => (
        <Details
          key={r.id}
          title={"Revision " + r.revision_number + " · " + r.contributor_id}
        >
          <Fields record={r.content} keys={Object.keys(r.content)} />
        </Details>
      ))}
    </section>
  );
}
