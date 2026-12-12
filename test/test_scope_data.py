import importlib.util
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytestmark = pytest.mark.usefixtures("qt_application")


SCOPE_PATH = (
    Path(__file__).resolve().parents[1]
    / "source 1027.7z"
    / "Scope"
    / "show"
    / "oscilloscope3.py"
)
SPEC = importlib.util.spec_from_file_location("dsp_scope_module", SCOPE_PATH)
SCOPE_MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCOPE_MODULE)
parse_mcp_scope_response = SCOPE_MODULE.parse_mcp_scope_response


def _scope_response(window):
    return {
        "ok": True,
        "result": {
            "status": "success",
            "source": "dsp_udp",
            "simulated": False,
            "connected": True,
            "data": {
                "device": "DSP_SIMULATOR",
                "source": "dsp_udp",
                "simulated": False,
                "connected": True,
                "telemetry": {"received_at": "2026-10-30T09:00:00+00:00"},
                "scope_window": window,
            },
        },
    }


def test_scope_parser_preserves_real_window_values_and_zeroes():
    response = _scope_response({
        "sample_count": 3,
        "fields": ["pwm_cnt", "disp_x1"],
        "columns": {"pwm_cnt": [100, 101, 102], "disp_x1": [0.0, 1.25, 0.0]},
    })

    parsed = parse_mcp_scope_response(response, ["pwm_cnt"], ["disp_x1"])

    assert parsed["columns"]["pwm_cnt"] == [100, 101, 102]
    assert parsed["columns"]["disp_x1"] == [0.0, 1.25, 0.0]
    assert parsed["sample_count"] == 3
    assert parsed["legacy_window"] is False


def test_scope_parser_reads_current_mcp_packet_samples_when_window_endpoint_is_old():
    response = _scope_response(None)
    response["result"]["data"].pop("scope_window")
    response["result"]["data"]["telemetry"]["samples"] = [
        {"pwm_cnt": 200, "disp_x1": 2.0},
        {"pwm_cnt": 201, "disp_x1": 2.5},
    ]

    parsed = parse_mcp_scope_response(response, ["pwm_cnt"], ["disp_x1"])

    assert parsed["columns"]["pwm_cnt"] == [200, 201]
    assert parsed["columns"]["disp_x1"] == [2.0, 2.5]
    assert parsed["legacy_window"] is True


def test_scope_parser_rejects_simulated_or_stale_responses():
    simulated = _scope_response({"columns": {"pwm_cnt": [1], "disp_x1": [1.0]}})
    simulated["result"]["simulated"] = True
    with pytest.raises(RuntimeError, match="real UDP"):
        parse_mcp_scope_response(simulated, ["pwm_cnt"], ["disp_x1"])

    stale = {"ok": False, "error": "Latest valid telemetry is stale"}
    with pytest.raises(RuntimeError, match="stale"):
        parse_mcp_scope_response(stale, ["pwm_cnt"], ["disp_x1"])


def test_scope_parser_rejects_missing_fields_and_nonfinite_samples():
    missing = _scope_response({"columns": {"pwm_cnt": [1]}})
    with pytest.raises(ValueError, match="missing field"):
        parse_mcp_scope_response(missing, ["pwm_cnt"], ["disp_x1"])

    nonfinite = _scope_response({"columns": {"pwm_cnt": [1], "disp_x1": [float("nan")]}})
    with pytest.raises(ValueError, match="non-finite"):
        parse_mcp_scope_response(nonfinite, ["pwm_cnt"], ["disp_x1"])


def test_scope_gui_updates_curves_and_clears_them_when_data_stale(monkeypatch):
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(SCOPE_MODULE.MCPPollingWorker, "start", lambda self: None)
    scope = SCOPE_MODULE.Oscilloscope({"tags": "pwm_cnt~disp_x1", "len": "20"})
    try:
        response = _scope_response({
            "columns": {"pwm_cnt": [100, 101, 102], "disp_x1": [0.0, 1.25, 0.0]}
        })
        scope.handle_mcp_snapshot(response)
        assert scope.curves[0].xData.tolist() == [100.0, 101.0, 102.0]
        assert scope.curves[0].yData.tolist() == [0.0, 1.25, 0.0]
        assert "3 点" in scope.status_label.text()

        scope.handle_mcp_snapshot({"ok": False, "error": "Latest valid telemetry is stale"})
        assert scope.curves[0].xData is None or len(scope.curves[0].xData) == 0
        assert "stale" in scope.status_label.text()
    finally:
        scope.close()
        app.processEvents()


def test_scope_channels_use_independent_y_scales(monkeypatch):
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(SCOPE_MODULE.MCPPollingWorker, "start", lambda self: None)
    scope = SCOPE_MODULE.Oscilloscope({"tags": "pwm_cnt~disp_x1;pwm_cnt~disp_y1"})
    try:
        scope.show()
        scope.handle_mcp_snapshot(_scope_response({
            "columns": {
                "pwm_cnt": [100, 101, 102],
                "disp_x1": [1.0, 2.0, 1.0],
                "disp_y1": [200.0, 201.0, 200.0],
            }
        }))
        app.processEvents()

        assert len(scope.mcp_plots) == 2
        assert scope.mcp_plots[0].viewRange()[1][1] < 100
        assert scope.mcp_plots[1].viewRange()[1][0] > 100
        assert scope.curves[0].yData.tolist() == [1.0, 2.0, 1.0]
        assert scope.curves[1].yData.tolist() == [200.0, 201.0, 200.0]
    finally:
        scope.close()
        app.processEvents()


def test_capture_snapshot_does_not_expand_live_display_point_limit(monkeypatch):
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(SCOPE_MODULE.MCPPollingWorker, "start", lambda self: None)
    scope = SCOPE_MODULE.Oscilloscope({"tags": "pwm_cnt~disp_x1", "len": "20"})
    try:
        counters = list(range(30))
        response = _scope_response({"columns": {
            "pwm_cnt": counters, "disp_x1": [float(x) for x in counters],
        }})
        accepted = []
        scope.snapshot_accepted.connect(accepted.append)
        scope.handle_mcp_snapshot(response)
        assert accepted[0]["sample_count"] == 30
        assert len(scope.curves[0].xData) == 20
        assert scope.curves[0].xData[0] == 10
    finally:
        scope.close()
        app.processEvents()
