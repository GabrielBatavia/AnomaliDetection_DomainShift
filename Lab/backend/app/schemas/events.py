"""
Typed, versioned (v1.0) Lab event contracts with strict per-event payload validation.

Rejects unrestricted arbitrary payloads, negative/nonfinite metrics, invalid timestamps,
and unauthorized path fields.
"""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Annotated, Any, Dict, Literal, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

SCHEMA_VERSION = "1.0"


def _validate_iso_timestamp(v: str) -> str:
    try:
        dt = datetime.fromisoformat(v.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"Invalid ISO-8601 timestamp: '{v}'") from exc
    if dt.tzinfo is None:
        raise ValueError("Timestamp must include timezone offset or 'Z'.")
    return dt.astimezone(timezone.utc).isoformat()


def _validate_finite_float(v: float) -> float:
    if not math.isfinite(v):
        raise ValueError("Metric value must be finite (not NaN or Inf).")
    return v


class SessionStartedPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=300)
    description: str = Field(default="", max_length=4000)
    objective: str = Field(default="", max_length=2000)
    experiment_id: Optional[str] = Field(default=None, max_length=80)
    sanitized_prompt_ref: str = Field(default="", max_length=500)
    is_integration_test: bool = False


class SessionHeartbeatPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    stage: str = Field(default="", max_length=160)
    note: str = Field(default="", max_length=500)


class SessionEndedPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    summary: str = Field(default="", max_length=2000)
    exit_reason: str = Field(default="", max_length=500)


class TaskPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    task_id: str = Field(min_length=1, max_length=120)
    title: str = Field(min_length=1, max_length=300)
    status: Literal["pending", "in_progress", "completed", "failed", "blocked"]
    notes: str = Field(default="", max_length=2000)


class ProcessStartedPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    process_record_id: str = Field(min_length=1, max_length=120)
    pid: int = Field(ge=1)
    create_time: float = Field(ge=0.0)
    process_name: str = Field(min_length=1, max_length=200)
    working_dir: str = Field(default="", max_length=500)
    sanitized_cmdline: str = Field(default="", max_length=2000)
    parent_pid: Optional[int] = Field(default=None,ge=1)
    parent_create_time: Optional[float] = Field(default=None,ge=0,allow_inf_nan=False)


class ProcessExitedPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    process_record_id: str = Field(min_length=1, max_length=120)
    pid: int = Field(ge=1)
    create_time: float = Field(ge=0.0)
    exit_code: Optional[int] = None
    duration_sec: Optional[float] = Field(default=None, ge=0.0)
    status: Literal["exited", "interrupted", "unknown"] = "exited"


class LogReceivedPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    stream: Literal["stdout", "stderr", "system"] = "stdout"
    severity: Literal["info", "warning", "error", "debug"] = "info"
    message: str = Field(min_length=1, max_length=16000)
    process_record_id: Optional[str] = Field(default=None, max_length=120)


class ExperimentProgressPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    experiment_id: Optional[str] = Field(default=None, max_length=80)
    stage: str = Field(min_length=1, max_length=160)
    processed: int = Field(ge=0)
    total: Optional[int] = Field(default=None, ge=1)
    unit: str = Field(default="items", max_length=60)
    condition_id: Optional[str] = Field(default=None, max_length=80)
    batch: Optional[int] = Field(default=None, ge=0)

    @model_validator(mode="after")
    def _check_processed_vs_total(self):
        if self.total is not None and self.processed > self.total:
            raise ValueError("processed cannot exceed total.")
        return self


class MetricRecordedPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    experiment_id: Optional[str] = Field(default=None, max_length=80)
    name: str = Field(min_length=1, max_length=120)
    value: float
    status: Literal["provisional", "final", "diagnostic"] = "provisional"
    step: Optional[int] = Field(default=None, ge=0)
    sample_count: Optional[int] = Field(default=None, ge=0)
    class_counts: Dict[str, int] = Field(default_factory=dict)

    _check_val = field_validator("value")(_validate_finite_float)


class ArtifactEventPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    artifact_id: str = Field(min_length=1, max_length=160)
    logical_type: str = Field(min_length=1, max_length=80)
    root_id: str = Field(min_length=1, max_length=80)
    relative_path: str = Field(min_length=1, max_length=500)
    file_format: str = Field(min_length=1, max_length=40)
    file_size_bytes: int = Field(ge=0)
    content_hash: str = Field(default="", max_length=128)
    experiment_id: Optional[str] = Field(default=None, max_length=80)
    verification_status: str = Field(default="pending_validation", max_length=60)


class PageEventPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    page_id: str = Field(min_length=1, max_length=120)
    slug: Optional[str] = Field(default=None, max_length=160)
    title: str = Field(min_length=1, max_length=300)
    expected_revision: Optional[int] = Field(default=None, ge=1)
    blocks: list[Dict[str, Any]] = Field(default_factory=list)
    change_summary: str = Field(default="", max_length=500)


class FindingCreatedPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    finding_id: str = Field(min_length=1, max_length=60)
    title: str = Field(min_length=1, max_length=300)
    severity: Literal["CRITICAL", "MAJOR", "MODERATE", "MINOR", "INFORMATIONAL", "POSITIVE FINDING"]
    affected_experiments: str = Field(default="", max_length=200)
    evidence: str = Field(min_length=1, max_length=4000)
    recommended_corrective_action: str = Field(default="", max_length=2000)


class ClaimProposedPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    claim_id: str = Field(min_length=1, max_length=60)
    statement: str = Field(min_length=1, max_length=2000)
    evidence: str = Field(min_length=1, max_length=2000)
    limitations: str = Field(default="", max_length=2000)


class DecisionProposedPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision_id: str = Field(min_length=1, max_length=80)
    title: str = Field(min_length=1, max_length=300)
    category: str = Field(min_length=1, max_length=80)
    proposed_statement: str = Field(min_length=1, max_length=4000)
    existing_statement: str = Field(default="", max_length=4000)
    reason: str = Field(min_length=1, max_length=4000)
    supporting_evidence: list[str] = Field(default_factory=list)
    affected_records: list[str] = Field(default_factory=list)


class AlertReportedPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(default="GENERAL", max_length=80)
    message: str = Field(min_length=1, max_length=4000)
    details: str = Field(default="", max_length=4000)


EVENT_PAYLOAD_MAP: dict[str, type[BaseModel]] = {
    "session.started": SessionStartedPayload,
    "session.heartbeat": SessionHeartbeatPayload,
    "session.completed": SessionEndedPayload,
    "session.failed": SessionEndedPayload,
    "session.interrupted": SessionEndedPayload,
    "task.created": TaskPayload,
    "task.updated": TaskPayload,
    "process.started": ProcessStartedPayload,
    "process.exited": ProcessExitedPayload,
    "log.received": LogReceivedPayload,
    "experiment.progress": ExperimentProgressPayload,
    "metric.recorded": MetricRecordedPayload,
    "artifact.created": ArtifactEventPayload,
    "artifact.verified": ArtifactEventPayload,
    "page.created": PageEventPayload,
    "page.updated": PageEventPayload,
    "finding.created": FindingCreatedPayload,
    "claim.proposed": ClaimProposedPayload,
    "decision.proposed": DecisionProposedPayload,
    "error.reported": AlertReportedPayload,
    "warning.reported": AlertReportedPayload,
}


class LabEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"] = "1.0"
    event_id: str = Field(min_length=4, max_length=128)
    session_id: str = Field(min_length=2, max_length=128)
    producer_id: str = Field(min_length=2, max_length=128)
    sequence: int = Field(ge=0)
    occurred_at: str
    agent: Literal["antigravity", "codex", "researcher", "system"]
    event_type: Literal[
        "session.started",
        "session.heartbeat",
        "session.completed",
        "session.failed",
        "session.interrupted",
        "task.created",
        "task.updated",
        "process.started",
        "process.exited",
        "log.received",
        "experiment.progress",
        "metric.recorded",
        "artifact.created",
        "artifact.verified",
        "page.created",
        "page.updated",
        "finding.created",
        "claim.proposed",
        "decision.proposed",
        "error.reported",
        "warning.reported",
    ]
    payload: Dict[str, Any]

    _check_ts = field_validator("occurred_at")(_validate_iso_timestamp)

    @model_validator(mode="after")
    def _validate_typed_payload(self):
        model_cls = EVENT_PAYLOAD_MAP.get(self.event_type)
        if model_cls is None:
            raise ValueError(f"Unsupported event_type '{self.event_type}'.")
        validated = model_cls.model_validate(self.payload)
        self.payload = validated.model_dump()
        if self.event_type == "page.updated" and self.payload.get("expected_revision") is None:
            raise ValueError("page.updated requires expected_revision.")
        if self.event_type == "metric.recorded":
            counts = self.payload.get("class_counts", {})
            if any(n < 0 for n in counts.values()):
                raise ValueError("Class counts cannot be negative.")
            if self.payload["name"].lower() in {"auroc", "roc_auc"} and sum(n > 0 for n in counts.values()) < 2:
                raise ValueError("AUROC requires reported counts for both classes.")
        return self
