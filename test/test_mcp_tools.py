from types import SimpleNamespace

import mcp_server as mcp_server
from dsp_mcp_service.client_result import parse_tool_result


def _status_result(**overrides):
    result = {
        "device": "DSP_SIMULATOR",
        "connected": True,
        "status": "normal",
        "timestamp": "2026-10-20T00:00:00+00:00",
        "simulated": True,
    }
    result.update(overrides)
    return result


def _temperature_result(**overrides):
    result = {
        "device": "DSP_SIMULATOR",
        "value": 32.5,
        "unit": "°C",
        "timestamp": "2026-10-20T00:00:00+00:00",
        "status": "success",
        "simulated": True,
    }
    result.update(overrides)
    return result


def test_status_tool_returns_common_envelope_and_legacy_fields(monkeypatch):
    monkeypatch.setattr(mcp_server, "get_adapter_dsp_status", _status_result)

    result = mcp_server.get_dsp_status()

    assert result["status"] == "success"
    assert result["data"]["status"] == "normal"
    assert result["device"] == "DSP_SIMULATOR"
    assert result["connected"] is True
    assert result["timestamp"]
    assert result["simulated"] is True
    assert result["error"] is None


def test_status_tool_can_include_optional_scope_window_without_changing_default(monkeypatch):
    monkeypatch.setattr(mcp_server, "get_adapter_dsp_status", _status_result)
    monkeypatch.setattr(
        mcp_server,
        "get_udp_scope_window",
        lambda fields, max_samples: {
            "sample_count": 2,
            "fields": fields,
            "columns": {"pwm_cnt": [10, 11], "disp_x1": [1.0, 2.0]},
        },
    )

    result = mcp_server.get_dsp_status(
        include_window=True, max_samples=2, fields=["pwm_cnt", "disp_x1"]
    )

    assert result["status"] == "success"
    assert result["data"]["connected"] is True
    assert result["data"]["scope_window"]["columns"]["pwm_cnt"] == [10, 11]


def test_status_tool_scope_window_error_does_not_change_device_status(monkeypatch):
    monkeypatch.setattr(mcp_server, "get_adapter_dsp_status", _status_result)
    monkeypatch.setattr(
        mcp_server,
        "get_udp_scope_window",
        lambda *_args: (_ for _ in ()).throw(RuntimeError("scope window unavailable")),
    )

    result = mcp_server.get_dsp_status(include_window=True)

    assert result["status"] == "success"
    assert result["connected"] is True
    assert result["data"]["scope_window_error"] == "scope window unavailable"


def test_status_tool_reports_disconnected_device(monkeypatch):
    monkeypatch.setattr(
        mcp_server,
        "get_adapter_dsp_status",
        lambda: _status_result(connected=False),
    )

    result = mcp_server.get_dsp_status()

    assert result["status"] == "error"
    assert result["connected"] is False
    assert result["error"] == "DSP 设备未连接"


def test_udp_status_does_not_treat_bound_socket_as_connected(monkeypatch):
    monkeypatch.setattr(
        mcp_server,
        "get_adapter_dsp_status",
        lambda: {
            "device": "DSP_TEST",
            "connected": False,
            "status": "bound_waiting_for_data",
            "timestamp": None,
            "simulated": False,
            "source": "dsp_udp",
            "receiver_state": "bound_waiting_for_data",
            "receiver_started": True,
            "socket_bound": True,
            "bind_ip": "0.0.0.0",
            "bind_port": 5530,
            "datagrams_received": 0,
            "valid_packets": 0,
            "invalid_packets": 0,
            "last_valid_data_at": None,
            "last_error_reason": None,
            "error": "waiting for first valid packet",
        },
    )

    result = mcp_server.get_dsp_status()

    assert result["status"] == "error"
    assert result["connected"] is False
    assert result["socket_bound"] is True
    assert result["receiver_state"] == "bound_waiting_for_data"
    assert result["simulated"] is False
    assert result["source"] == "dsp_udp"


def test_status_tool_converts_adapter_exception_to_error(monkeypatch):
    def raise_adapter_error():
        raise RuntimeError("模拟适配层故障")

    monkeypatch.setattr(mcp_server, "get_adapter_dsp_status", raise_adapter_error)

    result = mcp_server.get_dsp_status()

    assert result["status"] == "error"
    assert result["data"] is None
    assert "模拟适配层故障" in result["error"]


def test_status_tool_rejects_incomplete_adapter_data(monkeypatch):
    monkeypatch.setattr(
        mcp_server,
        "get_adapter_dsp_status",
        lambda: _status_result(timestamp=None),
    )

    result = mcp_server.get_dsp_status()

    assert result["status"] == "error"
    assert "timestamp" in result["error"]


def test_temperature_tool_reports_disconnection(monkeypatch):
    monkeypatch.setattr(
        mcp_server,
        "get_simulated_temperature",
        lambda connected: _temperature_result(
            status="error",
            value=None,
            error="DSP 设备未连接",
        ),
    )

    result = mcp_server.read_temperature(connected=False)

    assert result["status"] == "error"
    assert result["data"] is None
    assert result["error"] == "DSP 设备未连接"


def test_udp_temperature_remains_unsupported_without_a_mapped_field(monkeypatch):
    monkeypatch.setattr(
        mcp_server,
        "get_simulated_temperature",
        lambda _connected: {
            "device": "DSP_TEST",
            "value": None,
            "unit": "°C",
            "timestamp": "2026-10-27T00:00:00+00:00",
            "status": "error",
            "state": "unsupported_field",
            "error": "Temperature is not present in the confirmed UDP telemetry field map",
            "simulated": False,
            "source": "dsp_udp",
        },
    )

    result = mcp_server.read_temperature()

    assert result["status"] == "error"
    assert result["data"] is None
    assert result["simulated"] is False
    assert result["source"] == "dsp_udp"
    assert result["state"] == "unsupported_field"


def test_displacement_tool_preserves_udp_source_and_unconfirmed_unit(monkeypatch):
    monkeypatch.setattr(
        mcp_server,
        "get_displacement_data",
        lambda: {
            "values": {"disp_x1": 1.25, "disp_y1": -2.5},
            "unit": None,
            "unit_confirmed": False,
            "timestamp": "2026-10-27T00:00:00+00:00",
            "timestamp_semantics": "host UDP receive time",
            "status": "success",
            "simulated": False,
            "source": "dsp_udp",
            "raw_fields": {"disp_x1": 1.25, "disp_y1": -2.5},
        },
    )

    result = mcp_server.read_displacement()

    assert result["status"] == "success"
    assert result["data"]["values"]["disp_x1"] == 1.25
    assert result["data"]["unit"] is None
    assert result["data"]["unit_confirmed"] is False
    assert result["simulated"] is False
    assert result["source"] == "dsp_udp"


def test_temperature_tool_converts_adapter_exception_to_error(monkeypatch):
    def raise_adapter_error(_connected):
        raise RuntimeError("模拟适配层故障")

    monkeypatch.setattr(mcp_server, "get_simulated_temperature", raise_adapter_error)

    result = mcp_server.read_temperature()

    assert result["status"] == "error"
    assert result["data"] is None
    assert "模拟适配层故障" in result["error"]


def test_temperature_tool_rejects_incomplete_success_data(monkeypatch):
    monkeypatch.setattr(
        mcp_server,
        "get_simulated_temperature",
        lambda _connected: _temperature_result(value=None),
    )

    result = mcp_server.read_temperature()

    assert result["status"] == "error"
    assert result["data"] is None
    assert "value" in result["error"]


def test_temperature_tool_rejects_non_object_adapter_data(monkeypatch):
    monkeypatch.setattr(mcp_server, "get_simulated_temperature", lambda _connected: None)

    result = mcp_server.read_temperature()

    assert result["status"] == "error"
    assert "未返回对象" in result["error"]


def test_recent_logs_keeps_legacy_fields_and_adds_common_envelope(monkeypatch):
    monkeypatch.setattr(
        mcp_server,
        "get_recent_logs",
        lambda _lines: {"status": "success", "logs": ["模拟日志"], "count": 1},
    )

    result = mcp_server.read_recent_logs(1)

    assert result["status"] == "success"
    assert result["data"] == {"logs": ["模拟日志"], "count": 1}
    assert result["logs"] == ["模拟日志"]
    assert result["count"] == 1
    assert result["timestamp"]
    assert result["error"] is None


def test_recent_logs_converts_adapter_exception_to_error(monkeypatch):
    def raise_adapter_error(_lines):
        raise OSError("模拟日志读取故障")

    monkeypatch.setattr(mcp_server, "get_recent_logs", raise_adapter_error)

    result = mcp_server.read_recent_logs()

    assert result["status"] == "error"
    assert result["logs"] == []
    assert result["count"] == 0
    assert "模拟日志读取故障" in result["error"]


def test_client_parser_rejects_success_with_null_data():
    result = SimpleNamespace(
        is_error=False,
        structured_content={"status": "success", "data": None},
        content=[],
    )

    parsed = parse_tool_result(result)

    assert parsed["status"] == "error"
    assert parsed["data"]["data"] is None
    assert parsed["error"] == "工具成功响应缺少 data 数据"
