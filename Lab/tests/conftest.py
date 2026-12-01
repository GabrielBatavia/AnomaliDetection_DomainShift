import os
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "bridge")]
os.environ["LAB_DB_PATH"] = str(ROOT / "runtime" / "tests" / f"test-{uuid.uuid4().hex}.db")

import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        c.get("/api/ui-session")
        c.headers["X-Lab-UI"] = "1"
        yield c
