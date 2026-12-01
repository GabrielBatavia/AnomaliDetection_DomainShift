"""HTTP Host/Origin protection and untrusted content sanitization utilities."""

from __future__ import annotations

import html
import re
from urllib.parse import urlparse

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

ALLOWED_LOCAL_HOSTS = {
    "127.0.0.1",
    "localhost",
    "[::1]",
    "::1",
    "testserver",  # FastAPI/Starlette TestClient host
}


def is_allowed_host_header(host_header: str) -> bool:
    if not host_header:
        return False
    host_only = host_header.strip().lower()
    if host_only.startswith("["):
        # IPv6 host e.g. [::1]:8421
        bracket_end = host_only.find("]")
        if bracket_end == -1:
            return False
        host_only = host_only[: bracket_end + 1]
    elif ":" in host_only:
        host_only = host_only.split(":", 1)[0]
    return host_only in ALLOWED_LOCAL_HOSTS


def is_allowed_origin(origin: str) -> bool:
    if not origin:
        return True  # Non-browser local CLI/SDK calls omit Origin
    parsed = urlparse(origin)
    if parsed.scheme not in {"http", "https", "ws", "wss"}:
        return False
    host = (parsed.hostname or "").lower()
    return host in {"127.0.0.1", "localhost", "::1"}


class LoopbackSecurityMiddleware(BaseHTTPMiddleware):
    """Validates Host header and Origin header to prevent DNS rebinding and cross-site requests."""

    async def dispatch(self, request: Request, call_next):
        try:
            if int(request.headers.get("content-length", "0")) > 22 * 1024 * 1024:
                return JSONResponse(status_code=413, content={"detail": "Request exceeds the local upload limit"})
        except ValueError:
            return JSONResponse(status_code=400, content={"detail": "Invalid Content-Length"})
        host = request.headers.get("host", "")
        if host and not is_allowed_host_header(host):
            return JSONResponse(
                status_code=403,
                content={"detail": f"Forbidden Host header '{host}'. Lab only accepts loopback hosts."},
            )

        origin = request.headers.get("origin", "")
        expected_origin = f"{request.url.scheme}://{host}"
        if origin and origin.rstrip("/") != expected_origin:
            return JSONResponse(
                status_code=403,
                content={"detail": f"Forbidden Origin '{origin}'. Cross-origin access denied."},
            )

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self' ws://127.0.0.1:8421; object-src 'none'; base-uri 'self'; frame-ancestors 'self'"
        return response


_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_SECRET_PATTERNS = [
    (re.compile(r"(lab_(?:antigravity|codex|researcher_cli)_[A-Za-z0-9_\-]{8,})"), "[REDACTED_LAB_TOKEN]"),
    (re.compile(r"(?i)(kaggle_key|api[_-]?key|secret|password|token)\s*[:=]\s*['\"]?([A-Za-z0-9_\-\.]{8,})['\"]?"), r"\1=[REDACTED]"),
    (re.compile(r"(?i)bearer\s+[A-Za-z0-9_\-\.]{12,}"), "Bearer [REDACTED]"),
]


def sanitize_untrusted_text(text: str, redact_secrets: bool = True) -> str:
    """Strip unsafe control bytes and perform best-effort secret redaction on captured text/logs."""
    cleaned = _CONTROL_CHARS_RE.sub("", text)
    if redact_secrets:
        for pattern, replacement in _SECRET_PATTERNS:
            cleaned = pattern.sub(replacement, cleaned)
    return cleaned


def sanitize_markdown_html(raw: str) -> str:
    """
    Neutralize executable script/iframe/event-handler tags in imported markdown/text.
    Imported documents are rendered safely as structured text/Markdown, never raw trusted HTML.
    """
    # Strip <script>, <iframe>, <object>, <embed>, and inline on*= handlers
    no_scripts = re.sub(r"(?is)<\s*(script|iframe|object|embed|style)[^>]*>.*?<\s*/\s*\1\s*>", "", raw)
    no_handlers = re.sub(r"(?i)\son[a-z]+\s*=\s*(['\"]).*?\1", "", no_scripts)
    no_js_urls = re.sub(r"(?i)javascript\s*:", "blocked:", no_handlers)
    return no_js_urls


def escape_html_text(text: str) -> str:
    return html.escape(text, quote=True)
