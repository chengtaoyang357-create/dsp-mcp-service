import csv
import importlib.util
import io
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "source 1027.7z" / "Scope" / "show" / "bearing_session.py"
SPEC = importlib.util.spec_from_file_location("bearing_session", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class FakeClock:
    def __init__(self):
        self.value = 0.0

    def __call__(self):
        return self.value


def columns(counters):
    return {"pwm_cnt": list(counters), **{
        channel: [float(counter + index) for counter in counters]
        for index, channel in enumerate(MODULE.CHANNELS)
    }}


def test_verified_transition_timer_repeat_stop_and_reenable():
    clock = FakeClock()
    session = MODULE.BearingSession(sample_rate_hz=5, clock=clock,
                                    wall_clock=lambda: "host-now")
    with pytest.raises(ValueError, match="verified"):
        session.observe_feedback(True, source="command", counter=10)
    assert session.timer.state == "unknown"
    initial = session.observe_feedback(True, verified=True, source="test", counter=10)
    assert initial["kind"] == "initial_enabled_time_unknown"
    assert session.timer.elapsed_seconds() is None
    session.observe_feedback(False, verified=True, source="test", counter=10)
    event = session.observe_feedback(True, verified=True, source="test", counter=10)
    assert event["kind"] == "started"
    assert session.capture.trigger_counter == 11
    clock.value = 0.8
    assert session.observe_feedback(True, verified=True, source="test", counter=14) is None
    assert session.timer.elapsed_seconds() == pytest.approx(0.8)
    session.observe_feedback(False, verified=True, source="test", counter=14)
    clock.value = 1.2
    assert session.timer.elapsed_seconds() == pytest.approx(0.8)
    assert session.capture.status == "incomplete"
    clock.value = 2.0
    session.observe_feedback(True, verified=True, source="test", counter=20)
    assert session.timer.elapsed_seconds() == 0
    assert session.timer.session_number == 2


@pytest.mark.parametrize("rate", [5, 20, 20000])
def test_two_second_capture_counter_timebase_and_csv(rate, monkeypatch):
    capture = MODULE.CaptureWindow(sample_rate_hz=rate)
    capture.start(100, host_detected_at="2026-11-10T00:00:00Z",
                  feedback_source="offline_test")
    target = rate * 2
    for offset in range(0, target, 4000):
        block = list(range(100 + offset, 100 + min(offset + 4000, target)))
        capture.ingest(columns(block), host_received_at="2026-11-10T00:00:01Z")
        capture.ingest(columns(block), host_received_at="2026-11-10T00:00:01Z")
    assert capture.status == "complete"
    assert len(capture.rows) == target
    assert capture.rows[-1][1] == pytest.approx((target - 1) / rate)
    class Stream(io.StringIO):
        def close(self):
            pass

    stream = Stream()
    monkeypatch.setattr("builtins.open", lambda *args, **kwargs: stream)
    capture.export_csv("offline.csv")
    stream.seek(0)
    rows = list(csv.reader(stream))
    assert ["pwm_cnt", "relative_sample_time_s", *MODULE.CHANNELS] in rows
    assert rows[-1][0] == str(100 + target - 1)
    assert ["# channel_units", "unconfirmed raw displacement values"] in rows


def test_capture_marks_gaps_and_released_early_without_padding():
    session = MODULE.BearingSession(sample_rate_hz=5)
    session.observe_feedback(False, verified=True, source="test", counter=10)
    session.observe_feedback(True, verified=True, source="test", counter=10)
    session.ingest(columns([9, 10, 11, 12, 12, 14]),
                   host_received_at="2026-11-10T00:00:01Z")
    assert len(session.capture.rows) == 3
    assert session.capture.gap_count == 1
    session.observe_feedback(False, verified=True, source="test", counter=14)
    assert session.capture.status == "incomplete"
    assert session.capture.reason == "enable_released"


def test_capture_rejects_invalid_data_and_feedback_loss():
    session = MODULE.BearingSession(sample_rate_hz=5)
    session.observe_feedback(False, verified=True, source="test", counter=1)
    session.observe_feedback(True, verified=True, source="test", counter=1)
    session.ingest({"pwm_cnt": [2]}, host_received_at="2026-11-10T00:00:01Z")
    assert session.capture.reason == "invalid_data"
    assert session.feedback_unavailable("disconnect")["kind"] == "feedback_lost"
    assert session.timer.state == "unknown"


def test_timestamp_anomaly_and_uint32_wrap():
    capture = MODULE.CaptureWindow(sample_rate_hz=5)
    capture.start(0xFFFFFFFE, host_detected_at="2026-11-10T00:00:00Z",
                  feedback_source="offline_test")
    capture.ingest(columns([0xFFFFFFFE, 0xFFFFFFFF, 0, 1]),
                   host_received_at="2026-11-10T00:00:02Z")
    assert [row[1] for row in capture.rows] == pytest.approx([0, 0.2, 0.4, 0.6])
    capture.ingest(columns([2]), host_received_at="2026-11-10T00:00:01Z")
    assert capture.status == "incomplete"
    assert capture.reason == "timestamp_anomaly"


def test_pid_default_mapping_and_simulated_readback():
    source = (ROOT / "test_dual_double_ADC" / "test_dual_double_ADC" /
              "dual_cpu1_719_28388" / "cpu1_basic.c").read_text(encoding="utf-8")
    store = MODULE.PIDOfflineStore()
    for channel, values in store.values.items():
        suffix = channel.lower()
        for letter, value in zip("PID", values):
            name = f"pid_k{letter}_{suffix}"
            assert name in source
            assert isinstance(value, float)
    before = store.read("X1")
    result = store.simulate_write("X1", ("0.035", "0.04", "0.000025"))
    assert result["before"] == before
    assert result["consistent"] is True
    assert store.read("X1") == result["readback"]
    with pytest.raises(ValueError):
        store.simulate_write("X1", ("nan", "0.04", "0.000025"))
    with pytest.raises(ValueError):
        store.simulate_write("X1", ("1e99", "0.04", "0.000025"))
