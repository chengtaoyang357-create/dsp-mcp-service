import json
import threading
import urllib.request
from types import SimpleNamespace

import pytest

from web_client import LocalHTTPServer, MCPBridge, result_to_json


def test_result_to_json_preserves_structured_fields_and_business_error():
    result = SimpleNamespace(
        is_error=False,
        structured_content={
            "status": "error",
            "simulated": False,
            "source": "dsp_udp",
            "error": "waiting for first valid packet",
            "custom_field": {"raw": 4},
        },
        content=[],
    )

    parsed = result_to_json(result)

    assert parsed["ok"] is False
    assert parsed["error"] == "waiting for first valid packet"
    assert parsed["result"]["custom_field"] == {"raw": 4}
    assert parsed["result"]["simulated"] is False


def test_result_to_json_preserves_text_content_when_no_structured_result():
    result = SimpleNamespace(
        is_error=True,
        structured_content=None,
        content=[SimpleNamespace(type="text", text="failed", data=None, mimeType=None)],
    )

    parsed = result_to_json(result)

    assert parsed["ok"] is False
    assert parsed["result"]["content"][0]["text"] == "failed"


def test_local_http_server_serves_page_and_status():
    class FakeBridge:
        tools = [{"name": "get_dsp_status"}]

        @staticmethod
        def status():
            return {"connected": True, "server_running": True, "mode": "udp"}

    httpd = LocalHTTPServer(("127.0.0.1", 0), FakeBridge())
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        root = f"http://127.0.0.1:{httpd.server_port}"
        with urllib.request.urlopen(root + "/") as response:
            page = response.read().decode("utf-8")
        assert "DSP MCP 控制与监测客户端" in page

        with urllib.request.urlopen(root + "/api/status") as response:
            status = json.load(response)
        assert status["connected"] is True
        assert status["mode"] == "udp"
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=2)


def test_http_call_reports_timeout():
    class SlowBridge:
        tools = []

        @staticmethod
        def call_blocking(_name, _arguments):
            raise TimeoutError("Tool call timed out after 0.01 seconds")

        @staticmethod
        def status():
            return {"connected": False, "server_running": False, "mode": "udp"}

    httpd = LocalHTTPServer(("127.0.0.1", 0), SlowBridge())
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        request = urllib.request.Request(
            f"http://127.0.0.1:{httpd.server_port}/api/call",
            data=json.dumps({"name": "get_dsp_status", "arguments": {}}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with pytest.raises(urllib.error.HTTPError) as raised:
            urllib.request.urlopen(request)
        assert raised.value.code == 504
        assert "timed out" in json.load(raised.value)["error"]
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=2)


def test_scope_snapshot_endpoint_uses_read_only_mcp_call_without_history():
    class ScopeBridge:
        tools = []

        def __init__(self):
            self.calls = []

        def call_blocking(self, name, arguments):
            self.calls.append((name, arguments))
            return {"ok": True, "error": None, "result": {"status": "success"}}

        @staticmethod
        def status():
            return {"connected": True, "server_running": True, "mode": "udp"}

    bridge = ScopeBridge()
    httpd = LocalHTTPServer(("127.0.0.1", 0), bridge)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        with urllib.request.urlopen(
            f"http://127.0.0.1:{httpd.server_port}/api/scope-snapshot"
        ) as response:
            result = json.load(response)
        assert result["ok"] is True
        assert bridge.calls[0][0] == "get_dsp_status"
        assert bridge.calls[0][1]["include_window"] is True
        assert bridge.calls[0][1]["max_samples"] == 5000
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=2)


def test_device_status_endpoint_uses_mcp_status_tool():
    class DeviceBridge:
        tools = []

        def __init__(self):
            self.calls = []

        def call_blocking(self, name, arguments):
            self.calls.append((name, arguments))
            return {"ok": True, "result": {"status": "success", "connected": True,
                                            "source": "dsp_udp", "simulated": False}}

    bridge = DeviceBridge()
    httpd = LocalHTTPServer(("127.0.0.1", 0), bridge)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        with urllib.request.urlopen(
            f"http://127.0.0.1:{httpd.server_port}/api/device-status"
        ) as response:
            result = json.load(response)
        assert result["result"]["connected"] is True
        assert result["result"]["simulated"] is False
        assert bridge.calls == [("get_dsp_status", {})]
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=2)


@pytest.mark.integration
def test_mcp_subprocess_discovers_and_calls_all_read_only_tools_over_http():
    bridge = MCPBridge(timeout=12, startup_timeout=20)
    httpd = None
    thread = None
    try:
        bridge.start()
        names = {tool["name"] for tool in bridge.tools}
        assert names == {
            "get_dsp_status",
            "read_displacement",
            "read_temperature",
            "read_recent_logs",
            "analyze_displacement_window",
        }
        schemas = {item["name"]: item["inputSchema"] for item in bridge.tools}
        assert schemas["read_temperature"]["properties"]["connected"]["type"] == "boolean"
        assert schemas["read_recent_logs"]["properties"]["lines"]["type"] == "integer"
        httpd = LocalHTTPServer(("127.0.0.1", 0), bridge)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        root = f"http://127.0.0.1:{httpd.server_port}"
        with urllib.request.urlopen(root + "/api/tools") as response:
            discovered = json.load(response)
        assert {item["name"] for item in discovered["tools"]} == names

        results = {}
        for name, args in (
            ("get_dsp_status", {}),
            ("read_displacement", {}),
            ("read_temperature", {}),
            ("read_recent_logs", {"lines": 2}),
            ("analyze_displacement_window", {}),
        ):
            request = urllib.request.Request(
                root + "/api/call",
                data=json.dumps({"name": name, "arguments": args}).encode(),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(request) as response:
                results[name] = json.load(response)
        assert all("result" in result for result in results.values())
        # This checkout is configured for UDP. Without fresh hardware telemetry,
        # errors are correct and must retain simulated=False and dsp_udp source.
        for name in ("get_dsp_status", "read_displacement", "read_temperature", "analyze_displacement_window"):
            payload = results[name]["result"]
            assert payload.get("simulated") is False
            assert payload.get("source") == "dsp_udp"
        assert bridge.status()["last_call"] is not None
        assert len(bridge.status()["history"]) == 5
    finally:
        if httpd:
            httpd.shutdown()
            httpd.server_close()
        if thread:
            thread.join(timeout=2)
        bridge.stop()
    assert bridge.thread is not None
    assert not bridge.thread.is_alive()
    assert bridge.status()["server_running"] is False
