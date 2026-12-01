"""
Local contributor authentication & role boundary enforcement.

Separates human researcher authority (approving research decisions) from
AI agent contributors (antigravity, codex) and system/importer roles.
Tokens are generated locally in config/tokens.json (gitignored) and never
hardcoded or exposed in logs/exports.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from fastapi import Header, HTTPException, Request, status

from app.core.config import settings


@dataclass(frozen=True)
class ContributorIdentity:
    contributor_id: str  # researcher | antigravity | codex | system
    display_name: str
    role: str  # human_owner | agent | system
    can_approve_decisions: bool
    can_edit_workspace: bool
    can_ingest_events: bool
    auth_source: str  # loopback_ui | bearer_token


DEFAULT_PROFILES = {
    "antigravity": {
        "display_name": "Antigravity",
        "role": "agent",
        "can_approve_decisions": False,
        "can_edit_workspace": True,
        "can_ingest_events": True,
    },
    "codex": {
        "display_name": "Codex",
        "role": "agent",
        "can_approve_decisions": False,
        "can_edit_workspace": True,
        "can_ingest_events": True,
    },
    "researcher_cli": {
        "display_name": "Researcher (Local CLI)",
        "role": "human_owner",
        "can_approve_decisions": True,
        "can_edit_workspace": True,
        "can_ingest_events": True,
    },
}

UI_SESSION_TOKEN = secrets.token_urlsafe(32)


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def ensure_local_tokens(tokens_file: Optional[Path] = None) -> dict:
    """
    Create or load local integration tokens in config/tokens.json.
    Stores plaintext tokens locally (gitignored) for local bridge auto-discovery
    and SHA-256 hashes for verification.
    """
    target = tokens_file or (settings.config_dir / "tokens.json")
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        try:
            data = json.loads(target.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "tokens" in data:
                return data
        except Exception:
            pass

    generated = {}
    for key, profile in DEFAULT_PROFILES.items():
        tok = f"lab_{key}_{secrets.token_urlsafe(24)}"
        generated[key] = {
            **profile,
            "contributor_id": "researcher" if key == "researcher_cli" else key,
            "token": tok,
            "token_sha256": _hash_token(tok),
        }

    payload = {
        "schema_version": "1.0",
        "note": "Local-only integration tokens. Do not commit or share publicly.",
        "tokens": generated,
    }
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def authenticate_bearer(token: str, tokens_file: Optional[Path] = None) -> Optional[ContributorIdentity]:
    data = ensure_local_tokens(tokens_file)
    candidate_hash = _hash_token(token.strip())
    for entry in data.get("tokens", {}).values():
        stored_hash = entry.get("token_sha256") or _hash_token(entry.get("token", ""))
        if hmac.compare_digest(candidate_hash, stored_hash):
            return ContributorIdentity(
                contributor_id=entry["contributor_id"],
                display_name=entry["display_name"],
                role=entry["role"],
                can_approve_decisions=bool(entry["can_approve_decisions"]),
                can_edit_workspace=bool(entry["can_edit_workspace"]),
                can_ingest_events=bool(entry["can_ingest_events"]),
                auth_source="bearer_token",
            )
    return None


async def resolve_contributor(
    request: Request,
    authorization: Optional[str] = Header(default=None),
    x_lab_token: Optional[str] = Header(default=None),
) -> ContributorIdentity:
    """
    Authenticate local API callers:
    - Explicit Bearer / X-Lab-Token maps to a scoped contributor identity (antigravity, codex, researcher).
    - Browser requests originating directly from local Lab UI on loopback (without agent token)
      resolve as the local Researcher UI session.
    """
    raw_token: Optional[str] = None
    if authorization and authorization.lower().startswith("bearer "):
        raw_token = authorization[7:].strip()
    elif x_lab_token:
        raw_token = x_lab_token.strip()

    if raw_token:
        ident = authenticate_bearer(raw_token)
        if not ident:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid local Lab integration token.",
            )
        return ident

    # Localhost browser UI requests (must still pass Host/Origin middleware)
    client_host = request.client.host if request.client else ""
    if client_host in {"127.0.0.1", "::1", "testclient"} and hmac.compare_digest(
        request.cookies.get("lab_ui", ""), UI_SESSION_TOKEN
    ) and request.headers.get("x-lab-ui") == "1":
        # Reject unauthenticated requests explicitly claiming to be an agent
        claimed_agent = request.headers.get("x-lab-contributor", "").strip().lower()
        if claimed_agent in {"antigravity", "codex"}:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Agent attribution requires a valid integration token.",
            )
        return ContributorIdentity(
            contributor_id="researcher",
            display_name="Researcher",
            role="human_owner",
            can_approve_decisions=True,
            can_edit_workspace=True,
            can_ingest_events=True,
            auth_source="loopback_ui",
        )

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Non-loopback access denied.",
    )


def require_human_approval(identity: ContributorIdentity) -> None:
    """Enforce that AI agents cannot approve/reject protected research decisions."""
    if not identity.can_approve_decisions or identity.role != "human_owner":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                f"Contributor '{identity.contributor_id}' ({identity.role}) cannot approve or reject "
                "research decisions. Human researcher approval is required."
            ),
        )
