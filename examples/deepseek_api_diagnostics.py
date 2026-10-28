"""Safe formatting helpers for DeepSeek API error diagnostics."""

from __future__ import annotations

import re
from collections.abc import Mapping
from urllib.parse import urlsplit, urlunsplit


_SENSITIVE_HEADERS = {
    "authorization",
    "proxy-authorization",
    "proxy-authenticate",
    "www-authenticate",
    "cookie",
    "set-cookie",
    "x-api-key",
    "api-key",
}
_BEARER_PATTERN = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+")
_SECRET_FIELD_PATTERN = re.compile(
    r"(?i)([\"']?(?:api[_-]?key|access[_-]?token|refresh[_-]?token|token|"
    r"authorization|password|secret|client[_-]?secret|private[_-]?key|"
    r"credential)[\"']?\s*[:=]\s*)"
    r"([\"']?)[^\s,}\]]+"
)


def _redact(value: object, api_key: str | None = None) -> str:
    text = str(value)
    if api_key:
        text = text.replace(api_key, "[REDACTED]")
    text = _BEARER_PATTERN.sub("Bearer [REDACTED]", text)
    return _SECRET_FIELD_PATTERN.sub(r"\1[REDACTED]", text)


def _safe_url(value: object, api_key: str | None = None) -> str:
    """Keep the destination and path, but omit user info and query secrets."""
    try:
        parts = urlsplit(str(value))
        host = parts.hostname or ""
        if ":" in host and not host.startswith("["):
            host = f"[{host}]"
        if parts.port:
            host = f"{host}:{parts.port}"
        return _redact(
            urlunsplit((parts.scheme, host, parts.path, "", "")), api_key
        )
    except (TypeError, ValueError):
        return "[unavailable]"


def _safe_headers(
    headers: Mapping[str, object] | None, api_key: str | None = None
) -> dict[str, str]:
    safe: dict[str, str] = {}
    if not headers:
        return safe
    for name, value in headers.items():
        if str(name).lower() in _SENSITIVE_HEADERS:
            safe[str(name)] = "[REDACTED]"
        else:
            safe[str(name)] = _redact(value, api_key)
    return safe


def format_api_status_error(exc: object, api_key: str | None = None) -> list[str]:
    """Return useful HTTP diagnostics without exposing credentials."""
    response = getattr(exc, "response", None)
    headers = getattr(response, "headers", {}) if response is not None else {}
    request = getattr(response, "request", None) if response is not None else None
    raw_url = getattr(request, "url", None)
    request_id = getattr(exc, "request_id", None)
    trace_id = next(
        (value for name, value in headers.items() if name.lower() == "x-ds-trace-id"),
        None,
    ) if headers else None

    try:
        body = getattr(response, "text", "") if response is not None else ""
    except Exception:
        body = "[unavailable]"

    return [
        f"HTTP 状态码：{getattr(exc, 'status_code', getattr(response, 'status_code', '未提供'))}",
        f"请求地址：{_safe_url(raw_url, api_key) if raw_url is not None else '未提供'}",
        f"Request ID：{_redact(request_id, api_key) if request_id else '未提供'}",
        f"x-ds-trace-id：{_redact(trace_id, api_key) if trace_id else '未提供'}",
        f"响应头：{_safe_headers(headers, api_key)}",
        f"响应正文：{_redact(body, api_key)!r}",
    ]
