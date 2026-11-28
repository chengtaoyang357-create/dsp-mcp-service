"""Software fixtures only: never transmit UDP packets or claim hardware success."""

from copy import deepcopy
import math
import struct

import pytest

import mcp_server
from dsp_mcp_service import adapter
from dsp_mcp_service.waveform_analysis import DISPLACEMENT_FIELDS, summarize_window


def make_window():
    return {
        "status": "success", "state": "valid_data_fresh", "sample_count": 32,
        "columns": {"pwm_cnt": list(range(32)),
                    **{name: [-2.0, 2.0] * 16 for name in DISPLACEMENT_FIELDS}},
        "first_host_received_at": "2026-11-03T12:00:00+00:00",
        "last_host_received_at": "2026-11-03T12:00:00.100000+00:00",
        "oldest_host_age_seconds": 0.2, "newest_host_age_seconds": 0.1,
        "host_freshness_limit_seconds": 1.0, "valid_packets_at_capture": 4,
    }


def test_known_raw_metrics_and_minmax_envelope_are_not_physical_claims():
    window = make_window()
    result = summarize_window(window, 4)
    channel = result["channels"]["disp_x1"]
    assert channel["mean_raw"] == 0
    assert channel["sample_rms_raw"] == 2
    assert channel["sample_ac_rms_raw"] == 2
    assert channel["peak_to_peak_raw"] == 4
    assert channel["envelope_bins"][0] == {
        "start_index": 0, "end_index": 7, "min": -2.0, "max": 2.0, "mean": 0.0}
    assert result["sample_rate_hz"] is None
    assert result["unit"] is None
    assert result["continuity_confirmed"] is False
    assert result["automatic_pid_write_supported"] is False
    assert result["pid_tuning_ready_from_telemetry_alone"] is False
    assert result["window_id"] == summarize_window(window)["window_id"]
    window["last_host_received_at"] = "2026-11-03T12:00:01+00:00"
    assert result["window_id"] != summarize_window(window)["window_id"]


def test_constant_offset_and_zero_are_preserved():
    window = make_window()
    window["columns"]["disp_x1"] = [3.0] * 32
    window["columns"]["disp_z"] = [0.0] * 32
    result = summarize_window(window)
    assert result["channels"]["disp_x1"]["sample_rms_raw"] == 3
    assert result["channels"]["disp_x1"]["sample_ac_rms_raw"] == 0
    assert result["channels"]["disp_z"]["max_raw"] == 0


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), "1", True])
def test_rejects_invalid_samples(bad):
    window = make_window()
    window["columns"]["disp_x1"][0] = bad
    with pytest.raises(ValueError):
        summarize_window(window)


def test_rejects_missing_short_stale_and_invalid_metadata():
    base = make_window()
    cases = []
    window = deepcopy(base)
    window["columns"].pop("disp_y2")
    cases.append(window)
    window = deepcopy(base)
    window["sample_count"] = 8
    cases.append(window)
    window = deepcopy(base)
    window["state"] = "valid_data_stale"
    cases.append(window)
    window = deepcopy(base)
    window["oldest_host_age_seconds"] = 1.1
    cases.append(window)
    window = deepcopy(base)
    window["columns"]["pwm_cnt"][0] = -1
    cases.append(window)
    for window in cases:
        with pytest.raises(ValueError):
            summarize_window(window)


def test_counter_anomalies_do_not_become_confirmed_continuity():
    window = make_window()
    window["columns"]["pwm_cnt"][1] = 0
    result = summarize_window(window)
    assert result["counter_observations"]["adjacent_repeats"] == 1
    assert result["counter_observations"]["constant_positive_modulo_step"] is False
    assert result["continuity_confirmed"] is False


def test_receiver_excludes_old_rows_and_preserves_original_scope(monkeypatch):
    # Direct in-memory injection; no socket is opened and no datagram is sent.
    now = [10.0]
    monkeypatch.setattr(adapter.time, "monotonic", lambda: now[0])
    config = adapter.load_config()
    receiver = adapter.UdpTelemetryReceiver(config)
    receiver._started = True
    receiver._socket_bound = True
    receiver._started_monotonic = now[0]
    monkeypatch.setattr(receiver, "_log_diagnostics_if_due", lambda **_: None)
    settings = config["dsp_udp"]

    def ingest(value):
        row = struct.pack(settings["sample_data_format"], 1, *([value] * 14))
        row += bytes(settings["sample_bytes"] - len(row))
        packet = row * settings["sample_count"] + bytes(settings["tail_bytes"])
        assert receiver._handle_datagram(packet, (receiver.device_ip, receiver.device_port))

    for _ in range(4):
        ingest(99.0)
    assert receiver.analysis_window()["sample_count"] == 32
    now[0] = 12.0
    assert receiver.analysis_window()["state"] == "valid_data_stale"
    ingest(2.0)
    assert receiver.analysis_window()["state"] == "insufficient_samples"
    for _ in range(3):
        ingest(2.0)
    fresh = receiver.analysis_window()
    assert fresh["sample_count"] == 32
    assert fresh["columns"]["disp_x1"] == [2.0] * 32
    assert receiver.scope_sample_window(["disp_x1"])["sample_count"] == 64
    receiver._stopped = True
    assert receiver.analysis_window()["state"] == "stopped"


@pytest.mark.parametrize("value", [0, 31, 5001, True, 32.5])
def test_window_bounds(value):
    receiver = adapter.UdpTelemetryReceiver(adapter.load_config())
    with pytest.raises(ValueError):
        receiver.analysis_window(value)


def test_simulated_mode_never_opens_a_receiver_or_generates_analysis(monkeypatch):
    monkeypatch.setattr(adapter, "load_config", lambda: {"mode": "simulated"})
    monkeypatch.setattr(adapter, "_get_udp_receiver", lambda _: pytest.fail("must not start"))
    result = mcp_server.analyze_displacement_window()
    assert result["status"] == "error" and result["data"] is None
    assert "no simulated fallback" in result["error"]


def test_tool_timeout_has_no_metrics_or_pid_values(monkeypatch):
    monkeypatch.setattr(mcp_server, "get_udp_analysis_window", lambda _: {
        "status": "error", "state": "receive_timeout", "error": "no UDP data"})
    result = mcp_server.analyze_displacement_window()
    assert result["data"] is None
    assert result["state"] == "receive_timeout"
    assert result["simulated"] is False
    assert result["automatic_pid_write_supported"] is False


def test_tool_success_uses_bounded_summary_not_full_columns(monkeypatch):
    monkeypatch.setattr(mcp_server, "get_udp_analysis_window", lambda _: make_window())
    result = mcp_server.analyze_displacement_window()
    assert result["status"] == "success"
    assert "columns" not in result["data"]
    assert len(result["data"]["channels"]) == 5
    assert math.isfinite(result["data"]["channels"]["disp_x1"]["sample_rms_raw"])
    assert mcp_server.analyze_displacement_window(preview_bins=33)["status"] == "error"
