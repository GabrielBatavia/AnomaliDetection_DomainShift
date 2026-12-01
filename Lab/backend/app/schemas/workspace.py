"""Pydantic schemas for Workspace, Governance, Presentations, and Meetings APIs."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


class PageCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=300)
    slug: Optional[str] = Field(default=None, max_length=160)
    parent_id: Optional[str] = Field(default=None, max_length=120)
    icon: str = Field(default="file-text", max_length=60)
    category: str = Field(default="note", max_length=60)
    blocks: List[Dict[str, Any]] = Field(default_factory=list)
    change_summary: str = Field(default="Page created", max_length=500)


class PageUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(ge=1)
    title: Optional[str] = Field(default=None, min_length=1, max_length=300)
    parent_id: Optional[str] = Field(default=None, max_length=120)
    icon: Optional[str] = Field(default=None, max_length=60)
    category: Optional[str] = Field(default=None, max_length=60)
    sort_order: Optional[int] = None
    blocks: Optional[List[Dict[str, Any]]] = None
    change_summary: str = Field(default="Updated page", max_length=500)
    force_overwrite: bool = False  # Only used when user resolves conflict intentionally


class PageReorderItem(BaseModel):
    id: str
    expected_revision: int = Field(ge=1)
    parent_id: Optional[str] = None
    sort_order: int


class PageReorderRequest(BaseModel):
    items: List[PageReorderItem]


class PageRestoreRevisionRequest(BaseModel):
    revision_number: int = Field(ge=1)
    expected_revision: int = Field(ge=1)
    change_summary: Optional[str] = None


class DecisionProposeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision_id: Optional[str] = Field(default=None, max_length=80)
    title: str = Field(min_length=1, max_length=300)
    category: str = Field(min_length=1, max_length=80)
    proposed_statement: str = Field(min_length=1, max_length=4000)
    existing_statement: str = Field(default="", max_length=4000)
    reason: str = Field(min_length=1, max_length=4000)
    supporting_evidence: List[str] = Field(default_factory=list)
    affected_records: List[str] = Field(default_factory=list)


class DecisionHumanActionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["under_review", "approved", "rejected", "superseded"]
    decision_notes: str = Field(default="", max_length=2000)


class FindingResponseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    response_text: str = Field(min_length=1, max_length=4000)
    proposed_resolution_status: Literal["open", "in_progress", "addressed_in_draft", "accepted_limitation"]


class PresentationCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=300)
    subtitle: str = Field(default="", max_length=400)
    description: str = Field(default="", max_length=2000)
    slides: List[Dict[str, Any]] = Field(default_factory=list)


class PresentationUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(ge=1)
    title: Optional[str] = Field(default=None, min_length=1, max_length=300)
    subtitle: Optional[str] = Field(default=None, max_length=400)
    description: Optional[str] = Field(default=None, max_length=2000)
    default_mode: Optional[Literal["live", "snapshot"]] = None
    slides: Optional[List[Dict[str, Any]]] = None
    change_summary: str = Field(default="Updated presentation", max_length=500)


class SnapshotCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=300)
    notes: str = Field(default="", max_length=2000)
    visualization_state: Dict[str, Any] = Field(default_factory=dict)


class PDFExportRequest(SnapshotCreateRequest):
    title: str = Field(default="PDF export evidence", min_length=1, max_length=300)


class MeetingCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=300)
    meeting_date: Optional[str] = Field(default=None, max_length=40)
    supervisor_name: str = Field(default="", max_length=200)
    status: Literal["draft", "scheduled", "completed", "archived"] = "draft"
    presentation_id: Optional[str] = Field(default=None, max_length=120)
    snapshot_id: Optional[str] = Field(default=None, max_length=120)
    research_status_summary: str = Field(default="", max_length=4000)
    agenda: List[Dict[str, Any]] = Field(default_factory=list)
    discussion_notes: str = Field(default="", max_length=8000)
    supervisor_feedback: str = Field(default="", max_length=8000)
    requested_revisions: List[str] = Field(default_factory=list)
    decision_ids: List[str] = Field(default_factory=list)
    action_items: List[Dict[str, Any]] = Field(default_factory=list)
    evidence_refs: List[str] = Field(default_factory=list)


class MeetingUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(ge=1)
    title: Optional[str] = None
    meeting_date: Optional[str] = None
    supervisor_name: Optional[str] = None
    status: Optional[Literal["draft", "scheduled", "completed", "archived"]] = None
    presentation_id: Optional[str] = None
    snapshot_id: Optional[str] = None
    research_status_summary: Optional[str] = None
    agenda: Optional[List[Dict[str, Any]]] = None
    discussion_notes: Optional[str] = None
    supervisor_feedback: Optional[str] = None
    requested_revisions: Optional[List[str]] = None
    decision_ids: Optional[List[str]] = None
    action_items: Optional[List[Dict[str, Any]]] = None
    evidence_refs: Optional[List[str]] = None
    change_summary: str = Field(default="Updated meeting record", max_length=500)
