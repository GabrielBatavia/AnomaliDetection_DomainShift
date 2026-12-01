import { useEffect, useRef, useState, useContext } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  BlockNoteSchema,
  defaultBlockSpecs,
  filterSuggestionItems,
  insertOrUpdateBlockForSlashMenu,
} from "@blocknote/core";
import {
  createReactBlockSpec,
  getDefaultReactSlashMenuItems,
  SuggestionMenuController,
  useCreateBlockNote,
} from "@blocknote/react";
import { BlockNoteView } from "@blocknote/mantine";
import "@blocknote/core/fonts/inter.css";
import "@blocknote/mantine/style.css";
import { api, ApiError, Notice, State, useResource } from "./common";
import { ScientificBlock, EvidenceContext } from "./Scientific";
import katex from "katex";

function ScientificEditorBlock({ block, editor }) {
  const evidence = useContext(EvidenceContext);
  const props = block.props;
  const change = (key, value) =>
    editor.updateBlock(block, { props: { [key]: value } });
  const exp = evidence?.experiments?.find(
    (e) => e.experiment_id === props.experimentId,
  );
  return (
    <div className="scientific-editor-block">
      <ScientificBlock block={block} />
      <details>
        <summary>Configure evidence reference</summary>
        <label>
          Block title
          <input
            value={props.title}
            onChange={(e) => change("title", e.target.value)}
          />
        </label>
        <label>
          Caption
          <textarea
            value={props.caption}
            onChange={(e) => change("caption", e.target.value)}
          />
        </label>
        {["metric", "chart", "confusion"].includes(props.kind) && (
          <label>
            Experiment reference
            <select
              aria-label="Experiment reference"
              value={props.experimentId}
              onChange={(e) => change("experimentId", e.target.value)}
            >
              {evidence?.experiments?.map((e) => (
                <option key={e.experiment_id}>{e.experiment_id}</option>
              ))}
            </select>
          </label>
        )}
        {props.kind === "metric" && (
          <label>
            Metric reference
            <select
              aria-label="Metric reference"
              value={props.metricKey}
              onChange={(e) => change("metricKey", e.target.value)}
            >
              {Object.keys(exp?.metrics_summary ?? {})
                .filter((k) => typeof exp.metrics_summary[k] === "number")
                .map((k) => (
                  <option key={k}>{k}</option>
                ))}
            </select>
          </label>
        )}
        {["confusion", "image", "heatmap"].includes(props.kind) && (
          <label>
            Condition reference
            <select
              aria-label="Condition reference"
              value={props.conditionId}
              onChange={(e) => change("conditionId", e.target.value)}
            >
              {evidence?.exp003_conditions?.map((c) => (
                <option key={c.condition_id}>{c.condition_id}</option>
              ))}
            </select>
          </label>
        )}
        {[
          "image",
          "heatmap",
          "finding",
          "claim",
          "literature",
          "artifact",
          "progress",
        ].includes(props.kind) && (
          <label>
            Source record identifier
            <input
              value={props.referenceId}
              onChange={(e) => change("referenceId", e.target.value)}
            />
          </label>
        )}
        {props.kind === "gallery" && (
          <>
            <label>
              Split
              <select
                aria-label="Gallery split"
                value={props.split}
                onChange={(e) => change("split", e.target.value)}
              >
                {["", "train", "validation", "test"].map((s) => (
                  <option key={s} value={s}>
                    {s || "All splits"}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Outcome
              <select
                aria-label="Gallery outcome"
                value={props.outcome}
                onChange={(e) => change("outcome", e.target.value)}
              >
                {["", "TN", "FP", "FN", "TP"].map((s) => (
                  <option key={s} value={s}>
                    {s || "All outcomes"}
                  </option>
                ))}
              </select>
            </label>
          </>
        )}
        <small>
          Only references and display text are editable. Result values remain
          read only.
        </small>
      </details>
    </div>
  );
}

const scientific = createReactBlockSpec(
  {
    type: "scientific",
    propSchema: {
      kind: { default: "metric" },
      title: { default: "" },
      experimentId: { default: "EXP001" },
      metricKey: { default: "auroc" },
      referenceId: { default: "" },
      conditionId: { default: "reference_1.00" },
      caption: { default: "" },
      family: { default: "brightness" },
      split: { default: "" },
      outcome: { default: "" },
      limit: { default: "6" },
    },
    content: "none",
  },
  { render: ScientificEditorBlock },
)();
const callout = createReactBlockSpec(
  { type: "callout", propSchema: {}, content: "inline" },
  { render: ({ contentRef }) => <aside className="notice" ref={contentRef} /> },
)();
const divider = createReactBlockSpec(
  { type: "divider", propSchema: {}, content: "none" },
  { render: () => <hr /> },
)();
const equation = createReactBlockSpec(
  {
    type: "equation",
    propSchema: {
      latex: {
        default: "s(x) = \\max_j \\min_{m \\in M} \\lVert z_j(x)-m \\rVert_2",
      },
    },
    content: "none",
  },
  {
    render: ({ block, editor }) => (
      <div className="equation">
        <div
          dangerouslySetInnerHTML={{
            __html: katex.renderToString(block.props.latex, {
              throwOnError: false,
              trust: false,
              displayMode: true,
            }),
          }}
        />
        <details>
          <summary>Edit mathematical expression</summary>
          <label>
            LaTeX expression
            <input
              value={block.props.latex}
              onChange={(e) =>
                editor.updateBlock(block, { props: { latex: e.target.value } })
              }
            />
          </label>
        </details>
      </div>
    ),
  },
)();
const schema = BlockNoteSchema.create({
  blockSpecs: { ...defaultBlockSpecs, scientific, callout, divider, equation },
});
const kindMap = {
  metricCard: "metric",
  experimentChart: "chart",
  reviewerFinding: "finding",
  researchClaim: "claim",
  datasetGallery: "gallery",
  confusionMatrix: "confusion",
  imageComparison: "image",
  anomalyHeatmap: "heatmap",
  literatureReference: "literature",
  artifactReference: "artifact",
  liveProgress: "progress",
  systemTelemetry: "telemetry",
};
function normalize(blocks) {
  return blocks.map((b) => {
    const kind = kindMap[b.type];
    if (kind) {
      const p = b.props ?? {};
      return {
        id: b.id,
        type: "scientific",
        props: {
          ...p,
          kind,
          referenceId:
            p.findingId ??
            p.claimId ??
            p.imageId ??
            p.literatureId ??
            p.artifactId ??
            "",
          limit: String(p.limit ?? 6),
        },
      };
    }
    return { ...b, children: normalize(b.children ?? []) };
  });
}

export function ResearchPages() {
  const { id } = useParams(),
    navigate = useNavigate();
  const [archived, setArchived] = useState(false);
  const list = useResource("/pages?archived=" + archived);
  const [message, setMessage] = useState("");
  const [dropTarget, setDropTarget] = useState("");
  const pages = list.data?.pages ?? [];
  const tree: any[] = [];
  const visited = new Set<string>();
  function branch(parent, depth) {
    pages
      .filter((p) => (p.parent_id ?? null) === parent)
      .sort(
        (a, b) => a.sort_order - b.sort_order || a.title.localeCompare(b.title),
      )
      .forEach((p) => {
        if (visited.has(p.id)) return;
        visited.add(p.id);
        tree.push({ ...p, depth });
        branch(p.id, depth + 1);
      });
  }
  branch(null, 0);
  // An archived or filtered parent must not hide a visible descendant.
  pages
    .filter((p) => !visited.has(p.id))
    .forEach((p) => {
      visited.add(p.id);
      tree.push({ ...p, depth: 0 });
      branch(p.id, 1);
    });
  async function moveBefore(sourceId, targetId) {
    if (sourceId === targetId) return;
    const source = pages.find((p) => p.id === sourceId),
      target = pages.find((p) => p.id === targetId);
    if (!source || !target) return;
    const siblings = pages
      .filter((p) => p.parent_id === target.parent_id && p.id !== sourceId)
      .sort(
        (a, b) => a.sort_order - b.sort_order || a.title.localeCompare(b.title),
      );
    siblings.splice(
      siblings.findIndex((p) => p.id === targetId),
      0,
      { ...source, parent_id: target.parent_id },
    );
    try {
      await api("/pages/reorder", "POST", {
        items: siblings.map((p, sort_order) => ({
          id: p.id,
          parent_id: p.parent_id,
          sort_order,
          expected_revision: p.current_revision,
        })),
      });
      list.reload();
      setMessage(
        "Page order saved. Reparenting is available in the page's Parent field.",
      );
    } catch (e) {
      setMessage(e.message);
      list.reload();
    }
    setDropTarget("");
  }
  async function create() {
    const title = window.prompt("Page title");
    if (!title) return;
    try {
      const p = await api("/pages", "POST", { title });
      list.reload();
      navigate("/pages/" + p.id);
    } catch (e) {
      setMessage(e.message);
    }
  }
  return (
    <>
      <h1>Research pages</h1>
      <div className="toolbar">
        <button className="primary" onClick={create}>
          Create page
        </button>
        <label className="inline-label">
          <input
            type="checkbox"
            checked={archived}
            onChange={(e) => setArchived(e.target.checked)}
          />{" "}
          Show archived
        </label>
        <span role="status">{message}</span>
      </div>
      <div className="page-workspace">
        <nav aria-label="Research page tree" className="page-tree">
          <small>
            Drag a page before another. Use Move up or the Parent field with a
            keyboard.
          </small>
          {tree.map((p) => (
            <div
              key={p.id}
              data-page-id={p.id}
              className={dropTarget === p.id ? "page-drop-target" : ""}
              style={{ paddingLeft: Math.min(p.depth, 8) * 16 }}
              draggable={!archived}
              onDragStart={(e) => {
                e.dataTransfer.setData("application/x-lab-page-id", p.id);
                e.dataTransfer.effectAllowed = "move";
              }}
              onDragOver={(e) => {
                if (
                  e.dataTransfer.types.includes("application/x-lab-page-id")
                ) {
                  e.preventDefault();
                  setDropTarget(p.id);
                }
              }}
              onDragLeave={() => setDropTarget("")}
              onDrop={(e) => {
                e.preventDefault();
                void moveBefore(
                  e.dataTransfer.getData("application/x-lab-page-id"),
                  p.id,
                );
              }}
            >
              <Link
                className={id === p.id ? "selected" : ""}
                to={"/pages/" + p.id}
              >
                {p.title}
              </Link>
              {!archived && (
                <button
                  aria-label={"Move " + p.title + " up"}
                  disabled={
                    !pages
                      .filter((v) => v.parent_id === p.parent_id)
                      .sort(
                        (a, b) =>
                          a.sort_order - b.sort_order ||
                          a.title.localeCompare(b.title),
                      )
                      .findIndex((v) => v.id === p.id)
                  }
                  onClick={async () => {
                    const siblings = pages
                      .filter((v) => v.parent_id === p.parent_id)
                      .sort(
                        (a, b) =>
                          a.sort_order - b.sort_order ||
                          a.title.localeCompare(b.title),
                      );
                    const i = siblings.findIndex((v) => v.id === p.id);
                    if (i > 0) await moveBefore(p.id, siblings[i - 1].id);
                  }}
                >
                  Move up
                </button>
              )}
            </div>
          ))}
        </nav>
        <section className="page-document">
          {id ? (
            <PageDocument
              key={id}
              id={id}
              onSaved={() => list.reload()}
              pages={list.data?.pages ?? []}
            />
          ) : (
            <Notice>
              Select a research page or create a new one. Edits and revisions
              are stored locally.
            </Notice>
          )}
        </section>
      </div>
    </>
  );
}
function PageDocument({ id, onSaved, pages }) {
  const { data, error, reload } = useResource("/pages/" + id);
  return (
    <State data={data} error={error}>
      {data && (
        <BlockEditor
          key={id}
          page={data}
          onSaved={onSaved}
          reload={() => {
            localStorage.removeItem("lab-page-draft-" + id);
            reload();
          }}
          pages={pages}
        />
      )}
    </State>
  );
}
function BlockEditor({ page, onSaved, reload, pages }) {
  const navigate = useNavigate();
  const draftKey = "lab-page-draft-" + page.id;
  const [draft] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem(draftKey) ?? "null");
    } catch {
      return null;
    }
  });
  const [title, setTitle] = useState(draft?.title ?? page.title),
    [parent, setParent] = useState(draft?.parent ?? page.parent_id ?? ""),
    [status, setStatus] = useState(
      draft ? "Recovered local draft" : "Saved locally",
    ),
    [history, setHistory] = useState<any[]>([]),
    [conflict, setConflict] = useState<any>(
      draft && draft.revision !== page.current_revision
        ? { current: page }
        : null,
    ),
    [dirty, setDirty] = useState(!!draft);
  const revision = useRef(page.current_revision),
    saving = useRef(false),
    generation = useRef(0),
    timer = useRef<any>(null),
    mounted = useRef(true),
    titleRef = useRef(title),
    parentRef = useRef(parent),
    saveRef = useRef<() => void>(() => {});
  const editor = useCreateBlockNote(
    {
      schema,
      initialContent: normalize(
        draft?.blocks ??
          (page.blocks.length
            ? page.blocks
            : [{ type: "paragraph", content: "" }]),
      ),
      uploadFile: async (file) => {
        const form = new FormData();
        form.append("file", file);
        const res = await fetch("/api/pages/attachments", {
          method: "POST",
          headers: { "X-Lab-UI": "1" },
          body: form,
        });
        const result = await res.json();
        if (!res.ok) throw new Error(result.detail);
        return result.url;
      },
    },
    [page.id],
  );
  titleRef.current = title;
  parentRef.current = parent;
  function changed() {
    generation.current++;
    setDirty(true);
    setStatus("Unsaved changes");
    queueMicrotask(() =>
      localStorage.setItem(
        draftKey,
        JSON.stringify({
          title: titleRef.current,
          parent: parentRef.current,
          blocks: editor.document,
          revision: revision.current,
        }),
      ),
    );
    clearTimeout(timer.current);
    timer.current = setTimeout(() => saveRef.current(), 900);
  }
  async function save() {
    if (saving.current || conflict) return;
    saving.current = true;
    const version = generation.current;
    setStatus("Saving…");
    try {
      const r = await api("/pages/" + page.id, "PATCH", {
        expected_revision: revision.current,
        title: titleRef.current,
        parent_id: parentRef.current || null,
        blocks: editor.document,
      });
      revision.current = r.current_revision;
      if (generation.current === version) localStorage.removeItem(draftKey);
      if (mounted.current) {
        setDirty(generation.current !== version);
        setStatus(
          generation.current === version
            ? "Saved locally · revision " + r.current_revision
            : "Saving newer changes…",
        );
        onSaved();
        if (generation.current !== version)
          timer.current = setTimeout(() => saveRef.current(), 150);
      }
    } catch (e) {
      if (mounted.current) {
        setStatus("Save failed; local content retained");
        if (e instanceof ApiError && e.status === 409) setConflict(e.detail);
        else setStatus(e.message);
      }
    } finally {
      saving.current = false;
    }
  }
  saveRef.current = save;
  useEffect(() => {
    mounted.current = true;
    const before = (e: BeforeUnloadEvent) => {
      if (localStorage.getItem(draftKey)) {
        e.preventDefault();
        e.returnValue = "";
      }
    };
    window.addEventListener("beforeunload", before);
    return () => {
      mounted.current = false;
      clearTimeout(timer.current);
      window.removeEventListener("beforeunload", before);
    };
  }, []);
  async function action(kind) {
    try {
      if (kind === "history") {
        const r = await api(`/pages/${page.id}/revisions`);
        setHistory(r.revisions);
      } else if (kind === "duplicate") {
        await api(`/pages/${page.id}/duplicate`, "POST");
        onSaved();
      } else {
        await api(
          `/pages/${page.id}/archive?archived=${!page.is_archived}`,
          "POST",
        );
        onSaved();
        setStatus(page.is_archived ? "Restored page" : "Archived page");
        reload();
      }
    } catch (e) {
      setStatus(e.message);
    }
  }
  return (
    <>
      <label>
        Page title
        <input
          className="document-title"
          value={title}
          onChange={(e) => {
            setTitle(e.target.value);
            changed();
          }}
        />
      </label>
      <div className="toolbar">
        <span className="save-status" role="status">
          {status}
        </span>
        <button disabled={!dirty || !!conflict} onClick={save}>
          Save now
        </button>
        <button onClick={() => action("history")}>Revision history</button>
        <button onClick={() => action("duplicate")}>Duplicate</button>
        <button onClick={() => action("archive")}>
          {page.is_archived ? "Restore page" : "Archive"}
        </button>
        <label>
          Parent page
          <select
            value={parent}
            onChange={(e) => {
              setParent(e.target.value);
              changed();
            }}
          >
            <option value="">Workspace root</option>
            {pages
              .filter((p) => p.id !== page.id)
              .map((p) => (
                <option key={p.id} value={p.id}>
                  {p.title}
                </option>
              ))}
          </select>
        </label>
      </div>
      {conflict && (
        <Notice>
          <strong>Concurrent edit detected.</strong>
          <p>
            Your content is still in this editor. The server has revision{" "}
            {conflict.current?.current_revision}.
          </p>
          <button
            onClick={async () => {
              const r = await api("/pages", "POST", {
                title: title + " (conflict copy)",
                blocks: editor.document,
              });
              setStatus("Local changes saved as a separate page");
              setConflict(null);
              localStorage.removeItem(draftKey);
              onSaved();
              navigate("/pages/" + r.id);
            }}
          >
            Preserve mine as a new page
          </button>
          <button
            onClick={() => {
              setConflict(null);
              reload();
            }}
          >
            Load server version
          </button>
        </Notice>
      )}
      {history.length > 0 && (
        <div className="revision-list">
          <h3>Revision history</h3>
          <button onClick={() => setHistory([])}>Close history</button>
          {history.map((r) => (
            <div key={r.id}>
              Revision {r.revision_number} · {r.contributor_id} ·{" "}
              {r.change_summary}{" "}
              <button
                onClick={async () => {
                  try {
                    await api(`/pages/${page.id}/restore`, "POST", {
                      revision_number: r.revision_number,
                      expected_revision: revision.current,
                    });
                    reload();
                    onSaved();
                  } catch (e) {
                    setStatus(e.message);
                  }
                }}
              >
                Restore as new revision
              </button>
              <details>
                <summary>Read revision</summary>
                <pre>{JSON.stringify(r.blocks, null, 2)}</pre>
              </details>
            </div>
          ))}
        </div>
      )}
      <BlockNoteView
        editor={editor}
        theme="light"
        slashMenu={false}
        onChange={changed}
      >
        <SuggestionMenuController
          triggerCharacter="/"
          getItems={async (query) =>
            filterSuggestionItems(
              [
                ...getDefaultReactSlashMenuItems(editor),
                ...["callout", "divider", "equation"].map((type) => ({
                  title: type[0].toUpperCase() + type.slice(1),
                  subtext: "Insert " + type,
                  group: "Document blocks",
                  aliases: [type],
                  onItemClick: () =>
                    insertOrUpdateBlockForSlashMenu(editor, { type } as any),
                })),
                ...[
                  "metric",
                  "chart",
                  "gallery",
                  "confusion",
                  "image",
                  "heatmap",
                  "finding",
                  "claim",
                  "literature",
                  "artifact",
                  "progress",
                  "telemetry",
                ].map((kind) => ({
                  title: "Scientific " + kind,
                  subtext: "Insert a source-linked " + kind,
                  group: "Research evidence",
                  aliases: [kind],
                  onItemClick: () => {
                    let referenceId = "";
                    if (
                      [
                        "image",
                        "heatmap",
                        "finding",
                        "claim",
                        "literature",
                        "artifact",
                      ].includes(kind)
                    ) {
                      referenceId =
                        window.prompt("Verified source identifier") ?? "";
                      if (!referenceId) return;
                    }
                    insertOrUpdateBlockForSlashMenu(editor, {
                      type: "scientific",
                      props: { kind, referenceId },
                    });
                  },
                })),
              ],
              query,
            )
          }
        />
      </BlockNoteView>
      <p className="muted">
        Use / for blocks, drag handles to reorder, Ctrl+Z / Ctrl+Shift+Z for
        undo and redo. Scientific values resolve from protected evidence.
      </p>
    </>
  );
}
