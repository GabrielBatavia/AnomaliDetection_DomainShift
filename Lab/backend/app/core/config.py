"""Core configuration for the Lab local research application."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict
from pydantic import BaseModel, Field


def _default_lab_root() -> Path:
    return Path(__file__).resolve().parents[3]


class ApprovedRoot(BaseModel):
    id: str
    path: Path
    description: str
    phase: str
    writable: bool = False


class LabSettings(BaseModel):
    app_name: str = "Lab"
    app_subtitle: str = "Personal Research Workspace"
    host: str = "127.0.0.1"
    port: int = 8421

    lab_root: Path = Field(default_factory=_default_lab_root)

    # Read-only protected research roots
    casting_root: Path = Path(r"F:\SkripsiIndo\casting_product_anomaly_detection")
    mvtec_docs_root: Path = Path(r"F:\SkripsiIndo\docs")
    mvtec_exp_root: Path = Path(r"F:\SkripsiIndo\experiments\visual_patchcore_illumination")
    skripsi_root: Path = Path(r"F:\SkripsiIndo")
    mimii_repo_root: Path = Path(r"F:\Skripsi\dcase2021_task2_baseline_ae")
    ai_research_root: Path = Path(r"C:\Users\GabrielBatavia\Documents\AI_Research")

    # Bounded telemetry & storage retention
    telemetry_interval_sec: float = 1.5
    process_poll_interval_sec: float = 3.0
    telemetry_max_rows: int = 7200  # ~3 hours at 1.5s sampling; bounded DB growth
    stale_session_seconds: int = 90
    max_upload_bytes: int = 20 * 1024 * 1024  # 20 MiB attachment limit
    max_text_preview_bytes: int = 2 * 1024 * 1024  # 2 MiB read-only source viewer cap
    event_database_budget_bytes: int = Field(default_factory=lambda: int(os.environ.get("LAB_EVENT_DATABASE_BUDGET_BYTES", 2 * 1024**3)))
    minimum_free_disk_bytes: int = 256 * 1024**2

    @property
    def db_path(self) -> Path:
        candidate = Path(os.environ.get("LAB_DB_PATH", str(self.lab_root / "workspace" / "database" / "lab.db"))).resolve()
        if not any(candidate.is_relative_to((self.lab_root / directory).resolve()) for directory in ("workspace", "runtime")):
            raise ValueError("LAB_DB_PATH must be inside Lab/workspace or Lab/runtime")
        return candidate

    @property
    def attachments_dir(self) -> Path:
        return self.lab_root / "workspace" / "attachments"

    @property
    def runtime_dir(self) -> Path:
        return self.lab_root / "runtime"

    @property
    def outbox_dir(self) -> Path:
        return self.runtime_dir / "outbox"

    @property
    def quarantine_dir(self) -> Path:
        return self.runtime_dir / "outbox" / "quarantine"

    @property
    def logs_dir(self) -> Path:
        return self.runtime_dir / "logs"

    @property
    def snapshots_dir(self) -> Path:
        return self.lab_root / "snapshots"

    @property
    def exports_dir(self) -> Path:
        return self.lab_root / "exports"

    @property
    def backups_dir(self) -> Path:
        return self.lab_root / "backups"

    @property
    def config_dir(self) -> Path:
        return self.lab_root / "config"

    @property
    def frontend_dist_dir(self) -> Path:
        return self.lab_root / "frontend" / "dist"

    @property
    def migrations_dir(self) -> Path:
        return self.lab_root / "backend" / "migrations"

    @property
    def approved_roots(self) -> Dict[str, ApprovedRoot]:
        return {
            "lab_root": ApprovedRoot(
                id="lab_root",
                path=self.lab_root,
                description="Lab application mutable workspace, runtime, snapshots, exports, and backups",
                phase="Application",
                writable=True,
            ),
            "casting_active": ApprovedRoot(
                id="casting_active",
                path=self.casting_root,
                description="Active Phase E Casting Product PatchCore research repository (read-only)",
                phase="Phase E",
                writable=False,
            ),
            "mvtec_docs": ApprovedRoot(
                id="mvtec_docs",
                path=self.mvtec_docs_root,
                description="Phase D MVTec AD 2 reports and verified metrics (read-only)",
                phase="Phase D",
                writable=False,
            ),
            "mvtec_experiments": ApprovedRoot(
                id="mvtec_experiments",
                path=self.mvtec_exp_root,
                description="Phase D MVTec AD 2 experimental code and outputs (read-only)",
                phase="Phase D",
                writable=False,
            ),
            "mimii_dl_repo": ApprovedRoot(
                id="mimii_dl_repo",
                path=self.mimii_repo_root,
                description="Phase A MIMII DUE deep learning acoustic repository (read-only)",
                phase="Phase A",
                writable=False,
            ),
            "ai_research_classical": ApprovedRoot(
                id="ai_research_classical",
                path=self.ai_research_root,
                description="Phase B Classical FFT & Mahalanobis baselines + Phase G/G11 audit (read-only)",
                phase="Phase B",
                writable=False,
            ),
        }


settings = LabSettings()
