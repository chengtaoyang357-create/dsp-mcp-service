"""Scope client for the local PID endpoint hosted by the running Linker."""

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


BASE_URL = "http://127.0.0.1:11038"


class BridgeError(RuntimeError):
    def __init__(self, message, report=None):
        super().__init__(message)
        self.report = report or {}


def _request(path, payload=None, timeout=2.0, base_url=BASE_URL):
    body = None if payload is None else json.dumps(payload, allow_nan=False).encode("utf-8")
    request = Request(base_url + path, data=body,
                      headers={"Content-Type": "application/json"} if body is not None else {})
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except HTTPError as exc:
        try:
            detail = json.load(exc)
        except (ValueError, UnicodeDecodeError):
            detail = {}
        raise BridgeError(detail.get("error", f"Linker HTTP {exc.code}"),
                          detail.get("report")) from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise BridgeError(f"Linker PID bridge unavailable: {exc}") from exc


def status():
    return _request("/pid/status")


def apply(suggested_pid):
    return _request("/pid/apply", {"operator_confirmed": True,
                                   "suggested_pid": suggested_pid}, timeout=90.0)


def readback():
    return _request("/pid/readback", timeout=12.0)
