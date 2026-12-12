"""Offline saved-round / MCP / Scope regressions. No real DSP exchanges."""
from dataclasses import replace
import io
import json
import os
from pathlib import Path
import time

import pytest

from integration.bearing_capture.analysis import CaptureSettings, save_capture
from integration.bearing_capture.capture import CaptureRecord, CaptureSample, FIELD_NAMES
from integration.bearing_capture.host_feedback import latest_feedback, load_raw_plot, tuning_context
from integration.bearing_capture.pid_policy import NAMES, phase_from_readback, validate_phase

ROOT = Path(__file__).resolve().parents[1]


def record(capture_id=1, count=600, complete=True):
    values = dict.fromkeys(FIELD_NAMES, 0)
    values.update(capture_id=capture_id, capture_start_tick=100, capture_active=1,
                  amb_enable_mask=3, xy1_enable_tick=100, xy2_enable_tick=100,
                  capture_status=1, capture_window_samples=count, capture_protocol_version=2)
    values.update({name: 1.0 for name in NAMES})
    base = CaptureSample(**values)
    samples = [replace(base, pwm_cnt=100+i, disp_x1=99.0 if i == 3 else 1.0,
                       disp_y1=-2.0, disp_x2=3.0, disp_y2=-4.0) for i in range(count)]
    return CaptureRecord(capture_id, 0, 100, count, count/2, "simultaneous", 100, 100,
                         samples, [] if complete else ["missing_8_samples"],
                         "window_complete", complete)


def export(root, capture_id=1, complete=True, count=600):
    save_capture(record(capture_id, count, complete), CaptureSettings(sample_rate_hz=count/2), root)
    return root / f"capture_e0_id{capture_id}_feedback.json"


def test_host_feedback_501_and_raw_40000_are_independent(tmp_path):
    path = export(tmp_path, count=40000)
    data = latest_feedback(tmp_path)
    assert data["valid_for_tuning"]
    assert len(data["waveform"]) == 501
    assert data["metrics"]["axis_metrics"]["x1"]["max_abs_displacement_um"] == 99
    raw = load_raw_plot(data)
    assert len(raw["times"]) == 40000
    assert raw["times"][-1] == 39999/20000
    assert raw["columns"]["x1"][3] == 99
    document = json.loads(path.read_text(encoding="utf-8"))
    document["raw_samples"] = [123] * 40000
    path.write_text(json.dumps(document), encoding="utf-8")
    context = tuning_context(tmp_path)
    assert "raw_samples" not in context["capture"]
    assert context["capture"]["pid"] == dict.fromkeys(NAMES, 1.0)


def test_new_incomplete_round_is_reported_without_old_success(tmp_path):
    first = export(tmp_path)
    second = export(tmp_path, 2, complete=False)
    os.utime(second, (time.time()+1, time.time()+1))
    context = tuning_context(tmp_path)
    assert context["capture"]["capture_id"] == 2
    assert not context["capture"]["valid_for_tuning"]
    assert context["capture"]["issues"] == ["missing_8_samples"]
    assert context["history"][0]["capture_id"] == 1
    assert "waveform" not in context["history"][0]
    assert first.exists()


def test_mcp_returns_host_round_and_separate_zero_readback(monkeypatch, tmp_path):
    from integration.bearing_capture.experiment import start_experiment
    export(start_experiment(tmp_path))
    monkeypatch.setenv("BEARING_CAPTURE_ROOT", str(tmp_path))
    import urllib.request
    import mcp_server
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_a, **_k:
        io.StringIO(json.dumps({"verified": True, "pid": dict.fromkeys(NAMES, 0.0)})))
    result = mcp_server.read_displacement()
    data = result["data"]
    assert result["source"] == "host_capture_export"
    assert len(data["capture"]["waveform"]) == 501
    assert data["capture"]["pid"]["pid_kP_x1"] == 1.0
    assert data["current_pid_readback"]["pid"]["pid_kP_x1"] == 0.0
    assert data["proposal_phase"] == "initialization"
    assert data["phase_bounds_ready"] is False  # Confirmed ranges have not been supplied.
    assert not hasattr(mcp_server, "read_temperature")


def test_initial_bounds_are_separate_and_include_kd():
    zeros = dict.fromkeys(NAMES, 0.0)
    assert phase_from_readback(zeros) == "initialization"
    policy = {"bounds": {a: {t: {"min": -10, "max": 10} for t in ("Kp", "Ki")}
                         for a in ("x1", "y1", "x2", "y2")}}
    with pytest.raises(ValueError, match="缺少范围"):
        validate_phase(policy, zeros, "initialization")
    policy["initial_bounds"] = {a: {t: {"min": 0, "max": 0.1} for t in ("Kp", "Ki", "Kd")}
                                for a in ("x1", "y1", "x2", "y2")}
    proposed = dict.fromkeys(NAMES, 0.05)
    validate_phase(policy, proposed, "initialization")
    proposed["pid_kD_y2"] = 0.2
    with pytest.raises(ValueError, match="y2.Kd"):
        validate_phase(policy, proposed, "initialization")
    validate_phase(policy, proposed, "adjustment")


def test_zero_initialization_without_waveform_and_retry(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(ROOT / "source 1027.7z/Scope/show"))
    import pid_model
    import pid_bridge_client
    monkeypatch.setattr(pid_bridge_client, "readback", lambda:
        {"verified": True, "pid": dict.fromkeys(NAMES, 0.0)})
    limits = tmp_path / "policy.json"
    limits.write_text(json.dumps({"initial_bounds": {a: {t: {"min": 0, "max": 0.1}
        for t in ("Kp", "Ki", "Kd")} for a in ("x1", "y1", "x2", "y2")}}))
    calls = []
    def model(prompt):
        calls.append(prompt)
        if len(calls) == 1:
            return "本轮表现较好"  # The exact omission reported by the operator.
        return json.dumps({"capture_id": 0, "host_epoch": 0, "capture_start_tick": 0,
            "rationale": "synthetic initialization test", "suggested_pid": {
                a: {t: 0.05 for t in ("Kp", "Ki", "Kd")} for a in ("x1", "y1", "x2", "y2")}})
    result = pid_model.generate_model_proposal("开始整定", policy_path=limits, runner=model)
    assert result["proposal"]["phase"] == "initialization"
    assert len(calls) == 2
    assert "尚无波形" in calls[0]


@pytest.fixture
def panel(monkeypatch, qt_application):
    monkeypatch.syspath_prepend(str(ROOT / "source 1027.7z/Scope/show"))
    import bearing_panel
    monkeypatch.setattr(bearing_panel.BearingPanel, "_check_hardware_status", lambda _s: None)
    monkeypatch.setattr(bearing_panel.BearingPanel, "_check_feedback", lambda _s: None)
    class Signal:
        def connect(self, _callback):
            pass
    class Scope:
        snapshot_accepted, snapshot_failed = Signal(), Signal()
        def set_capture_polling(self, _value):
            pass
    obj = bearing_panel.BearingPanel(Scope())
    yield obj
    obj.close()
    qt_application.processEvents()


def test_static_raw_plot_survives_udp_invalid_round_and_next_round(panel, tmp_path):
    export(tmp_path)
    data = latest_feedback(tmp_path)
    panel._feedback_results.put({"latest": data, "display": data, "raw": load_raw_plot(data)})
    panel._poll_feedback()
    assert len(panel.review_plots) == 4
    first_plot = panel.review_plots[0]
    assert len(first_plot.listDataItems()[0].getData()[0]) == 600
    panel.on_scope_snapshot({"columns": {}, "received_at": "offline"})
    panel.on_scope_error("offline stream disconnected")
    assert panel.review_plots[0] is first_plot
    panel._feedback_results.put({"latest": {"capture_id": 2, "valid_for_tuning": False,
        "end_reason": "enable_interrupted", "issues": ["missing_8_samples"]}})
    panel._poll_feedback()
    assert panel.review_plots[0] is first_plot
    assert "不完整" in panel.export_status.text() and "1" in panel.export_status.text()
    export(tmp_path, 3)
    data = latest_feedback(tmp_path)
    panel._feedback_results.put({"latest": data, "display": data, "raw": load_raw_plot(data)})
    panel._poll_feedback()
    assert panel.review_plots[0] is not first_plot
    assert panel._displayed_feedback["capture_id"] == 3


def test_write_report_retains_twelve_results_on_status_refresh(panel):
    values = dict.fromkeys(NAMES, 1.0)
    report = {"status": "verified", "readback": values, "before": values,
              "recorded_at_utc": "offline-test"}
    panel._hardware_results.put((True, report))
    panel._poll_hardware_result()
    text = panel.last_write_label.toPlainText()
    assert all(name in text for name in NAMES)
    panel._hardware_status_results.put({"ready": False, "reason": "offline disconnected"})
    panel._poll_hardware_status()
    assert panel.last_write_label.toPlainText() == text
    failed = {"status": "incomplete", "attempted": [NAMES[0]], "written": [NAMES[0]],
              "checks": {NAMES[0]: {"actual": 9, "requested": 1, "matched": False}},
              "rollback": {NAMES[0]: True}, "error": "offline mismatch"}
    panel._hardware_results.put((False, {"error": "offline mismatch", "report": failed}))
    panel._poll_hardware_result()
    assert "回退=True" in panel.last_write_label.toPlainText()
    assert all(name in panel.last_write_label.toPlainText() for name in NAMES)
