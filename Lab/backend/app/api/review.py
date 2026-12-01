import uuid
from fastapi import APIRouter, Depends, HTTPException
from app.database.db import db_manager, record_activity
from app.schemas.workspace import FindingResponseRequest, DecisionProposeRequest, DecisionHumanActionRequest
from app.security.auth import resolve_contributor, require_human_approval
from app.api.workspace import decoded, now, require_row
import json

router = APIRouter(prefix="/api", tags=["review"])


@router.get("/review")
def review():
    with db_manager.read() as conn:
        result={name: [decoded(r) for r in conn.execute(f"SELECT * FROM {table}")] for name, table in (("findings", "review_findings"), ("claims", "review_claims"), ("proposed_claims", "proposed_claims"), ("insights", "review_insights"), ("questions", "review_qa"), ("responses", "finding_responses"))}
        result['proposed_findings']=[r for r in result['findings'] if r['issue_status']=='REPORTED_BY_AGENT']
        result['findings']=[r for r in result['findings'] if r['issue_status']!='REPORTED_BY_AGENT']
        return result


@router.post("/review/findings/{finding_id}/responses")
def response(finding_id: str, body: FindingResponseRequest, identity=Depends(resolve_contributor)):
    with db_manager.write() as conn:
        require_row(conn, "review_findings", "finding_id", finding_id)
        conn.execute("INSERT INTO finding_responses VALUES (?,?,?,?,?,?)", (str(uuid.uuid4()), finding_id, identity.contributor_id, body.response_text, body.proposed_resolution_status, now()))
    return {"status": "recorded", "reviewer_verdict": "unchanged"}


@router.get("/decisions")
def decisions():
    with db_manager.read() as conn:
        return {"decisions": [decoded(r) for r in conn.execute("SELECT * FROM research_decisions ORDER BY proposed_at DESC")]}


@router.post("/decisions")
def propose(body: DecisionProposeRequest, identity=Depends(resolve_contributor)):
    decision_id = body.decision_id or str(uuid.uuid4())
    with db_manager.write() as conn:
        if conn.execute("SELECT 1 FROM research_decisions WHERE decision_id=?", (decision_id,)).fetchone():
            raise HTTPException(409, "Decision ID already exists")
        conn.execute("INSERT INTO research_decisions (decision_id,title,category,proposed_statement,existing_statement,reason,supporting_evidence_json,affected_records_json,proposed_by,proposed_at,status) VALUES (?,?,?,?,?,?,?,?,?,?,'proposed')", (decision_id, body.title, body.category, body.proposed_statement, body.existing_statement, body.reason, json.dumps(body.supporting_evidence), json.dumps(body.affected_records), identity.contributor_id, now()))
    return {"decision_id": decision_id, "status": "proposed"}


@router.post("/decisions/{decision_id}/action")
def action(decision_id: str, body: DecisionHumanActionRequest, identity=Depends(resolve_contributor)):
    require_human_approval(identity)
    with db_manager.write() as conn:
        row = require_row(conn, "research_decisions", "decision_id", decision_id)
        allowed = {"proposed": {"under_review", "rejected"}, "under_review": {"approved", "rejected"}, "approved": {"superseded"}, "rejected": set(), "superseded": set()}
        if body.status not in allowed[row["status"]]:
            raise HTTPException(409, "Invalid decision status transition")
        conn.execute("UPDATE research_decisions SET status=?,decided_by=?,decided_at=?,decision_notes=? WHERE decision_id=?", (body.status, identity.contributor_id, now(), body.decision_notes, decision_id))
        record_activity(conn, "decision." + body.status, identity.contributor_id, row["title"], "decision", decision_id)
    return {"status": body.status}
