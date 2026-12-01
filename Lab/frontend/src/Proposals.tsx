import { useState } from "react";
import { Link } from "react-router-dom";
import {
  api,
  DataTable,
  Details,
  Fields,
  Notice,
  State,
  useResource,
} from "./common";

const empty = {
  title: "",
  description: "",
  objective: "",
  research_question: "",
  hypotheses: [],
  configuration: {},
  dataset_refs: [],
  model_refs: [],
  evaluation_protocol: "",
  evidence_refs: [],
  limitations: [],
  interpretation: "",
};
const lists = new Set([
  "hypotheses",
  "dataset_refs",
  "model_refs",
  "evidence_refs",
  "limitations",
]);

export function ExperimentProposals() {
  const { data, error, reload } = useResource("/experiment-proposals");
  const [editing, setEditing] = useState<any>(null);
  const [status, setStatus] = useState("");
  const [history, setHistory] = useState<any>(null);
  const [action, setAction] = useState<any>(null);
  const [actionState, setActionState] = useState("");
  const [notes, setNotes] = useState("");
  const [decision, setDecision] = useState("");
  const [evidence, setEvidence] = useState("");
  function edit(p = null) {
    setEditing({
      id: p?.experiment_id ?? "",
      revision: p?.current_revision,
      content: { ...empty, ...p?.content },
      configText: JSON.stringify(p?.content?.configuration ?? {}, null, 2),
    });
  }
  async function save(e) {
    e.preventDefault();
    try {
      const content = {
        ...editing.content,
        configuration: JSON.parse(editing.configText),
      };
      // Lifecycle metadata is written by the human transition endpoint.
      delete content.authorization_decision_id;
      delete content.last_lifecycle_record;
      await api(
        "/experiment-proposals" + (editing.revision ? "/" + editing.id : ""),
        editing.revision ? "PATCH" : "POST",
        {
          ...content,
          ...(editing.revision
            ? { expected_revision: editing.revision }
            : { experiment_id: editing.id }),
        },
      );
      setEditing(null);
      reload();
      setStatus("Proposal saved. No scientific execution was requested.");
    } catch (error) {
      setStatus(error.message);
    }
  }
  return (
    <section aria-label="Experiment proposals">
      <h2>Workspace proposals</h2>
      <Notice>
        Record a proposed protocol and human-reported lifecycle here.
        Authorization requires an approved{" "}
        <Link to="/decisions">research decision</Link> naming its ID. Lab
        records status and evidence; it cannot start or schedule an experiment.
        Imported records below remain source evidence.
      </Notice>
      <button onClick={() => edit()}>Create experiment proposal</button>
      <p role="status">{status}</p>
      {editing && (
        <form onSubmit={save} className="proposal-form">
          <h3>
            {editing.revision
              ? "Edit proposed protocol"
              : "New proposed protocol"}
          </h3>
          <label>
            Stable experiment ID
            <input
              required
              pattern="(EXP|AUDIT|LABTEST)[0-9]{3,6}"
              placeholder="EXP005"
              disabled={!!editing.revision}
              value={editing.id}
              onChange={(e) => setEditing({ ...editing, id: e.target.value })}
            />
          </label>
          {Object.keys(empty).map((key) => (
            <label key={key}>
              {key.replaceAll("_", " ")}
              {key === "configuration" ? (
                <textarea
                  aria-label="Proposal configuration JSON"
                  value={editing.configText}
                  onChange={(e) =>
                    setEditing({ ...editing, configText: e.target.value })
                  }
                />
              ) : (
                <textarea
                  required={key === "title"}
                  aria-label={"Proposal " + key.replaceAll("_", " ")}
                  value={
                    lists.has(key)
                      ? editing.content[key].join("\n")
                      : editing.content[key]
                  }
                  onChange={(e) =>
                    setEditing({
                      ...editing,
                      content: {
                        ...editing.content,
                        [key]: lists.has(key)
                          ? e.target.value.split("\n")
                          : e.target.value,
                      },
                    })
                  }
                />
              )}
              {lists.has(key) && (
                <small>One reference or statement per line.</small>
              )}
            </label>
          ))}
          <div className="toolbar">
            <button className="primary" type="submit">
              Save proposed protocol
            </button>
            <button type="button" onClick={() => setEditing(null)}>
              Cancel
            </button>
          </div>
        </form>
      )}
      <State data={data} error={error}>
        {data?.proposals.map((p) => (
          <Details
            key={p.experiment_id}
            title={`${p.experiment_id} · ${p.title} · ${p.lifecycle_state.replaceAll("_", " ")}`}
          >
            <Fields record={p.content} keys={Object.keys(p.content)} />
            <p className="muted">
              Revision {p.current_revision} · {p.updated_by} · {p.updated_at}
            </p>
            <div className="toolbar">
              {["proposed", "awaiting_approval"].includes(
                p.lifecycle_state,
              ) && <button onClick={() => edit(p)}>Edit protocol</button>}
              <button
                onClick={() => {
                  setAction(p);
                  setActionState(data.transitions[p.lifecycle_state][0] ?? "");
                  setNotes("");
                  setEvidence("");
                  setDecision("");
                }}
              >
                Record lifecycle status
              </button>
              <button
                onClick={async () => {
                  try {
                    setHistory({
                      id: p.experiment_id,
                      ...(await api(
                        `/experiment-proposals/${p.experiment_id}/revisions`,
                      )),
                    });
                  } catch (e) {
                    setStatus(e.message);
                  }
                }}
              >
                View proposal revisions
              </button>
            </div>
            {action?.experiment_id === p.experiment_id && (
              <form
                onSubmit={async (e) => {
                  e.preventDefault();
                  try {
                    await api(
                      `/experiment-proposals/${p.experiment_id}/lifecycle`,
                      "POST",
                      {
                        expected_revision: p.current_revision,
                        state: actionState,
                        notes,
                        decision_id: decision || null,
                        evidence_refs: evidence
                          .split("\n")
                          .map((s) => s.trim())
                          .filter(Boolean),
                      },
                    );
                    setAction(null);
                    reload();
                    setStatus(
                      "Human lifecycle record saved. Lab executed no command.",
                    );
                  } catch (error) {
                    setStatus(error.message);
                  }
                }}
              >
                <label>
                  Reported lifecycle state
                  <select
                    value={actionState}
                    onChange={(e) => setActionState(e.target.value)}
                  >
                    {data.transitions[p.lifecycle_state].map((s) => (
                      <option key={s} value={s}>
                        {s.replaceAll("_", " ")}
                      </option>
                    ))}
                  </select>
                </label>
                {actionState === "authorized" && (
                  <label>
                    Approved decision ID
                    <input
                      required
                      value={decision}
                      onChange={(e) => setDecision(e.target.value)}
                    />
                  </label>
                )}
                <label>
                  Lifecycle evidence references
                  <textarea
                    value={evidence}
                    onChange={(e) => setEvidence(e.target.value)}
                    placeholder="One source or artifact reference per line"
                  />
                </label>
                <label>
                  Lifecycle notes
                  <textarea
                    required
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                  />
                </label>
                <div className="toolbar">
                  <button type="submit">Save human status record</button>
                  <button type="button" onClick={() => setAction(null)}>
                    Cancel
                  </button>
                </div>
              </form>
            )}
            {history?.id === p.experiment_id && (
              <DataTable rows={history.revisions} />
            )}
          </Details>
        ))}
      </State>
    </section>
  );
}
