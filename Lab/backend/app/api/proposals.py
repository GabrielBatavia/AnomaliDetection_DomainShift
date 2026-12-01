import json
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from app.api.workspace import now, require_row, check_revision, decoded
from app.database.db import db_manager, record_activity
from app.security.auth import resolve_contributor, require_human_approval

router = APIRouter(prefix="/api/experiment-proposals", tags=["experiment proposals"])


class ProposalFields(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    title: str = Field(min_length=1, max_length=300)
    description: str = Field(default="", max_length=4000)
    objective: str = Field(default="", max_length=4000)
    research_question: str = Field(default="", max_length=4000)
    hypotheses: list[str] = Field(default_factory=list, max_length=30)
    configuration: dict = Field(default_factory=dict)
    dataset_refs: list[str] = Field(default_factory=list, max_length=30)
    model_refs: list[str] = Field(default_factory=list, max_length=30)
    evaluation_protocol: str = Field(default="", max_length=6000)
    evidence_refs: list[str] = Field(default_factory=list, max_length=100)
    limitations: list[str] = Field(default_factory=list, max_length=30)
    interpretation: str = Field(default="", max_length=6000)


class ProposalCreate(ProposalFields):
    experiment_id: str = Field(pattern=r"^(?:EXP|AUDIT|LABTEST)[0-9]{3,6}$")


class ProposalUpdate(ProposalFields):
    expected_revision: int = Field(ge=1)


StateName = Literal["proposed", "awaiting_approval", "authorized", "running", "interrupted", "failed", "execution_completed", "awaiting_verification", "verified_with_limitations", "reviewed", "archived"]


class LifecycleAction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(ge=1)
    state: StateName
    notes: str = Field(min_length=1, max_length=2000)
    decision_id: str | None = None
    evidence_refs: list[str] = Field(default_factory=list, max_length=100)


TRANSITIONS = {
    "proposed": {"awaiting_approval", "archived"},
    "awaiting_approval": {"proposed", "authorized", "archived"},
    "authorized": {"running", "archived"},
    "running": {"interrupted", "failed", "execution_completed"},
    "interrupted": {"running", "failed", "archived"},
    "failed": {"awaiting_approval", "archived"},
    "execution_completed": {"awaiting_verification"},
    "awaiting_verification": {"verified_with_limitations", "reviewed"},
    "verified_with_limitations": {"reviewed", "archived"},
    "reviewed": {"archived"},
    "archived": {"proposed"},
}


def save_revision(conn, experiment_id, identity, summary):
    row = require_row(conn, "experiment_proposals", "experiment_id", experiment_id)
    conn.execute("INSERT INTO experiment_proposal_revisions VALUES (?,?,?,?,?,?,?)", (experiment_id, row["current_revision"], row["content_json"], row["lifecycle_state"], identity.contributor_id, now(), summary))
    db_manager.upsert_search_entry(conn, "experiment", experiment_id, row["title"], "Workspace proposal · " + row["lifecycle_state"], row["content_json"])
    record_activity(conn, "experiment_proposal.updated", identity.contributor_id, summary, "experiment", experiment_id)
    return decoded(row)


@router.get("")
def proposals():
    with db_manager.read() as conn:
        return {"proposals": [decoded(r) for r in conn.execute("SELECT * FROM experiment_proposals ORDER BY updated_at DESC")], "transitions": {k: sorted(v) for k, v in TRANSITIONS.items()}}


@router.post("")
def create(body: ProposalCreate, identity=Depends(resolve_contributor)):
    content = body.model_dump(exclude={"experiment_id"})
    with db_manager.write() as conn:
        if conn.execute("SELECT 1 FROM experiment_proposals WHERE experiment_id=? UNION SELECT 1 FROM experiments WHERE experiment_id=?", (body.experiment_id, body.experiment_id)).fetchone():
            raise HTTPException(409, "This ID already belongs to a source record or workspace proposal. Use a new stable ID.")
        conn.execute("INSERT INTO experiment_proposals VALUES (?,?,?,'proposed',1,?,?,?,?)", (body.experiment_id, body.title, json.dumps(content, allow_nan=False), identity.contributor_id, now(), identity.contributor_id, now()))
        return save_revision(conn, body.experiment_id, identity, "Created proposed experiment (no execution)")


@router.patch("/{experiment_id}")
def update(experiment_id: str, body: ProposalUpdate, identity=Depends(resolve_contributor)):
    with db_manager.write() as conn:
        row = require_row(conn, "experiment_proposals", "experiment_id", experiment_id)
        check_revision(row, body.expected_revision)
        if row["lifecycle_state"] not in {"proposed", "awaiting_approval"}:
            raise HTTPException(409, "Protocol is frozen after authorization. Archive and make a new proposal for protocol changes.")
        content = body.model_dump(exclude={"expected_revision"})
        # An edited protocol needs a fresh approval, even while awaiting review.
        conn.execute("UPDATE experiment_proposals SET title=?,content_json=?,lifecycle_state='proposed',current_revision=current_revision+1,updated_by=?,updated_at=? WHERE experiment_id=?", (body.title, json.dumps(content, allow_nan=False), identity.contributor_id, now(), experiment_id))
        return save_revision(conn, experiment_id, identity, "Edited proposed protocol; approval reset")


@router.post("/{experiment_id}/lifecycle")
def lifecycle(experiment_id: str, body: LifecycleAction, identity=Depends(resolve_contributor)):
    require_human_approval(identity)
    with db_manager.write() as conn:
        row = require_row(conn, "experiment_proposals", "experiment_id", experiment_id)
        check_revision(row, body.expected_revision)
        if body.state not in TRANSITIONS[row["lifecycle_state"]]:
            raise HTTPException(409, "Invalid lifecycle transition")
        content = json.loads(row["content_json"])
        if body.state == "authorized":
            decision = require_row(conn, "research_decisions", "decision_id", body.decision_id or "")
            if decision["status"] != "approved" or experiment_id not in json.loads(decision["affected_records_json"]):
                raise HTTPException(409, "An approved human decision must explicitly name this experiment ID")
            content["authorization_decision_id"] = body.decision_id
        if body.state == "running":
            decision = require_row(conn, "research_decisions", "decision_id", content.get("authorization_decision_id", ""))
            if decision["status"] != "approved":
                raise HTTPException(409, "The authorization decision is no longer approved")
        if body.state in {"execution_completed", "verified_with_limitations", "reviewed"} and not body.evidence_refs:
            raise HTTPException(422, "Completion or review requires explicit evidence references")
        content["last_lifecycle_record"] = body.model_dump(exclude={"expected_revision"})
        conn.execute("UPDATE experiment_proposals SET content_json=?,lifecycle_state=?,current_revision=current_revision+1,updated_by=?,updated_at=? WHERE experiment_id=?", (json.dumps(content), body.state, identity.contributor_id, now(), experiment_id))
        return save_revision(conn, experiment_id, identity, "Human recorded " + body.state + ": " + body.notes)


@router.get("/{experiment_id}/revisions")
def history(experiment_id: str):
    with db_manager.read() as conn:
        require_row(conn, "experiment_proposals", "experiment_id", experiment_id)
        return {"revisions": [decoded(r) for r in conn.execute("SELECT * FROM experiment_proposal_revisions WHERE experiment_id=? ORDER BY revision_number DESC", (experiment_id,))]}
