"""Own the local MCP web bridge when Scope is launched on its own."""

import importlib.util
import json
import threading
import urllib.request
from pathlib import Path
from urllib.parse import urlparse


def _web_client_path():
    for folder in Path(__file__).resolve().parents:
        candidate = folder / "web_client.py"
        if candidate.is_file() and (folder / "config.json").is_file():
            return candidate
    raise RuntimeError("找不到项目根目录的 web_client.py 和 config.json")


def _existing_bridge(api_url):
    try:
        with urllib.request.urlopen(f"{api_url.rstrip('/')}/api/status", timeout=0.5) as response:
            status = json.load(response)
        return isinstance(status, dict) and "server_running" in status and "tools" in status
    except (OSError, ValueError):
        return False


class ScopeBackend:
    """Run a local web bridge in a thread, with a clean shutdown on Scope exit."""

    def __init__(self, api_url):
        self.api_url = api_url.rstrip("/")
        parsed = urlparse(self.api_url)
        self.port = parsed.port if parsed.scheme == "http" and parsed.hostname in (
            "127.0.0.1", "localhost"
        ) else None
        self.error = None
        self.using_existing = False
        self._stop = threading.Event()
        self._thread = None

    def start(self):
        if self.port is None or self._thread is not None:
            return
        if _existing_bridge(self.api_url):
            self.using_existing = True
            return
        self._thread = threading.Thread(target=self._serve, name="scope-mcp-bridge", daemon=True)
        self._thread.start()

    def _serve(self):
        bridge = None
        server = None
        try:
            path = _web_client_path()
            spec = importlib.util.spec_from_file_location("scope_web_client", path)
            web_client = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(web_client)
            bridge = web_client.MCPBridge()
            server = web_client.LocalHTTPServer(("127.0.0.1", self.port), bridge)
            server.timeout = 0.25
            bridge.start()
            while not self._stop.is_set():
                server.handle_request()
        except OSError as exc:
            if _existing_bridge(self.api_url):
                self.using_existing = True
            else:
                self.error = f"本地 MCP 服务启动失败：{exc}"
        except Exception as exc:
            self.error = f"本地 MCP 服务启动失败：{type(exc).__name__}: {exc}"
        finally:
            if server is not None:
                server.server_close()
            if bridge is not None:
                bridge.stop()

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=20)
