"""Offline protocol and pipeline tests; never contact the control board."""

import importlib.util
import json
import math
from pathlib import Path
import re
import struct
import sys
from types import SimpleNamespace

from integration.bearing_capture import (
    CaptureCollector, CaptureSample, CaptureSettings, build_llm_feedback,
    decode_packet, evaluate_capture, save_capture,
)
from integration.bearing_capture.capture import FIELD_NAMES, SAMPLE_STRUCT, decode_linker_rows

ROOT = Path(__file__).resolve().parents[1]


def sample(tick, **changes):
    values = {name: 0 for name in FIELD_NAMES}
    values.update({
        "pwm_cnt": tick, "capture_id": 1, "capture_start_tick": 100,
        "capture_active": 1, "amb_enable_mask": 3, "capture_status": 1,
        "capture_window_samples": 6, "xy1_enable_tick": 100,
        "xy2_enable_tick": 100, "capture_protocol_version": 2,
        "pid_kP_x1": struct.unpack("<f", struct.pack("<f", 0.034))[0],
        "pid_kI_x1": struct.unpack("<f", struct.pack("<f", 0.04))[0],
        "pid_kD_x1": struct.unpack("<f", struct.pack("<f", 2.4e-5))[0],
    })
    values.update(changes)
    return CaptureSample(*(values[name] for name in FIELD_NAMES))


def full_round(ticks=range(100, 106), **changes):
    collector = CaptureCollector(10)
    collector.ingest([sample(t, **changes) for t in ticks])
    collector.ingest([sample(106, capture_active=0, capture_status=2, **changes)])
    return collector.get_completed_capture()


def test_protocol_offsets_and_linker_parser():
    assert SAMPLE_STRUCT.size == 138
    assert len(FIELD_NAMES) == 37
    first = sample(100)
    row = SAMPLE_STRUCT.pack(*(getattr(first, name) for name in FIELD_NAMES))
    assert struct.unpack_from("<IIHHIIHHI", row, 60) == (1, 100, 1, 3, 100, 100, 1, 0, 6)
    packet = (row + bytes(42)) * 8 + bytes(32)
    assert len(decode_packet(packet)) == 8
    assert math.isclose(decode_packet(packet)[0].pid_kP_x1, first.pid_kP_x1, rel_tol=1e-6)
    spec = importlib.util.spec_from_file_location(
        "linker_format_parser", ROOT / "source 1027.7z/Linker/recv/data_format_parser.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    parser = module.Data_format_parser()
    assert parser.load(str(ROOT / "integration/bearing_capture/cpu1_capture_v2.formats.c"))
    assert (ROOT / "source 1027.7z/Linker/recv/cpu1_capture_v2.formats.c").read_bytes() == (
        ROOT / "integration/bearing_capture/cpu1_capture_v2.formats.c").read_bytes()
    assert parser.pack_byte_num == 1440 and parser.repeat_time == 8
    assert struct.calcsize(parser.str_formats) == 1440
    assert len(parser.tags) == len(FIELD_NAMES)
    assert parser.tags[0] == "time"
    decoded = list(decode_linker_rows(parser.tags, [dict(zip(("time", *FIELD_NAMES[1:]),
                                                            (getattr(first, n) for n in FIELD_NAMES))).values()]))
    assert decoded[0].pwm_cnt == 100


def test_cpu1_capture_module_pack_order_matches_host_protocol():
    source = (ROOT / "test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/"
              "bearing_capture_v2/amb_capture.c").read_text(encoding="utf-8")
    pack_body = source.split("void amb_capture_pack_sample(void)", 1)[1]
    packed_fields = re.findall(r"dump_(?:u16|u32|f32)_into_buffer\((\w+)\)", pack_body)
    assert packed_fields == [*FIELD_NAMES[15:-1], "AMB_CAPTURE_PROTOCOL_VERSION"]


def test_mid_packet_trigger_full_window_and_no_retrigger():
    collector = CaptureCollector(10)
    rows = [sample(t, capture_id=0, capture_active=0, capture_status=0, amb_enable_mask=0)
            for t in range(97, 100)] + [sample(t) for t in range(100, 105)]
    packet = b"".join(SAMPLE_STRUCT.pack(*(getattr(row, name) for name in FIELD_NAMES)) + bytes(42)
                      for row in rows) + bytes(32)
    collector.ingest(decode_packet(packet))
    assert collector.get_completed_capture() is None
    collector.ingest([sample(105), sample(106, capture_active=0, capture_status=2)])
    record = collector.get_completed_capture()
    assert record.complete and len(record.samples) == 6
    collector.ingest([sample(107, capture_active=0, capture_status=2)])
    assert collector.get_completed_capture() is None
    assert not collector.events
    collector.ingest([sample(t, capture_id=2, capture_start_tick=110,
                             xy1_enable_tick=110, xy2_enable_tick=110) for t in range(110, 116)])
    collector.ingest([sample(116, capture_id=2, capture_start_tick=110, capture_active=0, capture_status=2)])
    assert collector.get_completed_capture().capture_id == 2


def test_staged_and_early_disable():
    record = full_round(capture_phase=1, xy1_enable_tick=90, xy2_enable_tick=100)
    assert record.complete and record.phase == "staged"
    collector = CaptureCollector(10)
    collector.ingest([sample(100), sample(101), sample(102, capture_active=0,
                                                  amb_enable_mask=1, capture_status=3)])
    aborted = collector.get_completed_capture()
    assert not aborted.complete and aborted.end_reason == "enable_interrupted"
    assert len(aborted.samples) == 2


def test_loss_duplicate_disorder_wrap_and_restart():
    lost_start = full_round(range(101, 106))
    assert "start_missing" in lost_start.issues and not lost_start.complete
    lost_middle = full_round((100, 101, 103, 104, 105))
    assert any("missing_1_samples" == issue for issue in lost_middle.issues)
    collector = CaptureCollector(10)
    collector.ingest([sample(100), sample(101), sample(101), sample(103), sample(102),
                      sample(104), sample(105), sample(106, capture_active=0, capture_status=2)])
    record = collector.get_completed_capture()
    assert not record.complete
    assert any("duplicate" in item for item in record.issues)
    assert any("out_of_order" in item for item in record.issues)
    wrap = CaptureCollector(10)
    start = 0xFFFFFFFD
    wrap.ingest([sample((start + i) & 0xFFFFFFFF, capture_start_tick=start,
                        xy1_enable_tick=start, xy2_enable_tick=start) for i in range(6)])
    wrap.ingest([sample((start + 6) & 0xFFFFFFFF, capture_start_tick=start,
                        capture_active=0, capture_status=2)])
    assert wrap.get_completed_capture().complete
    reboot = CaptureCollector(10)
    reboot.ingest([sample(100, capture_id=3), sample(0, capture_id=0, capture_active=0,
                                                    amb_enable_mask=0, capture_status=0)])
    assert not reboot.get_completed_capture().complete
    assert reboot.host_epoch == 1
    skipped = CaptureCollector(10)
    skipped.ingest([sample(100, capture_id=1), sample(101, capture_id=3,
                                                       capture_start_tick=101)])
    assert "missed_1_capture_ids_before_3" in skipped.events
    tail = full_round(range(100, 104))
    assert "tail_missing" in tail.issues
    assert not tail.complete


def test_gain_change_and_40000_point_buffer():
    collector = CaptureCollector(20_000)
    collector.ingest([sample(100, capture_window_samples=40_000)])
    collector.ingest([sample(101, capture_window_samples=40_000, pid_kP_x1=0.05)])
    collector.flush("test_end")
    assert "pid_changed_during_capture" in collector.get_completed_capture().issues
    big = CaptureCollector(20_000)
    big.ingest(sample(100 + i, capture_window_samples=40_000) for i in range(40_000))
    big.ingest([sample(40_100, capture_window_samples=40_000,
                       capture_active=0, capture_status=2)])
    record = big.get_completed_capture()
    assert record.complete and len(record.samples) == 40_000
    assert len(record.gains) == 12


def test_metrics_downsample_export(tmp_path):
    waveform = (10, 6, 4, 3, 2, 1)
    collector = CaptureCollector(10)
    collector.ingest([sample(100 + i, disp_x1=value, disp_y1=value / 2,
                             disp_x2=-value, disp_y2=0.5) for i, value in enumerate(waveform)])
    collector.ingest([sample(106, capture_active=0, capture_status=2)])
    record = collector.get_completed_capture()
    settings = CaptureSettings(sample_rate_hz=10, window_seconds=0.6,
                               error_band_um=5, tail_fraction=0.25, feedback_points=10)
    metrics = evaluate_capture(record, settings)
    assert metrics["axis_metrics"]["x1"]["max_abs_displacement_um"] == 10
    assert metrics["axis_metrics"]["x1"]["settling_time_s"] == 0.2
    assert metrics["axis_metrics"]["x1"]["tail_signed_mean_um"] == 1.5
    assert metrics["axis_metrics"]["x1"]["tail_rms_um"] == math.sqrt(2.5)
    feedback = build_llm_feedback(record, metrics, settings)
    assert feedback["metrics"] == metrics
    assert feedback["waveform"][0]["t_s"] == 0
    assert feedback["waveform"][-1]["t_s"] == 0.5
    save_capture(record, settings, tmp_path)
    assert len(list(tmp_path.glob("capture_e0_id1_*"))) == 4
    assert len((tmp_path / "capture_e0_id1_raw.csv").read_text().splitlines()) == 9
    assert json.loads((tmp_path / "capture_e0_id1_metrics.json").read_text())["complete"]
    assert "<svg" in (tmp_path / "capture_e0_id1_preview.svg").read_text()
    for path in tmp_path.glob("capture_e0_id1_*"):
        path.unlink()


def test_export_same_capture_id_does_not_overwrite_previous_run(tmp_path):
    record = full_round()
    settings = CaptureSettings(sample_rate_hz=10, window_seconds=0.6)
    save_capture(record, settings, tmp_path)
    first_csv = tmp_path / "capture_e0_id1_raw.csv"
    first_csv.write_text("previous experiment", encoding="utf-8")

    save_capture(record, settings, tmp_path)

    assert first_csv.read_text(encoding="utf-8") == "previous experiment"
    assert (tmp_path / "capture_e0_id1_run2_raw.csv").exists()
    assert (tmp_path / "capture_e0_id1_run2_metrics.json").exists()
    assert (tmp_path / "capture_e0_id1_run2_feedback.json").exists()
    assert (tmp_path / "capture_e0_id1_run2_preview.svg").exists()


def test_linker_runner_reports_valid_stream_and_exports_offline(monkeypatch, tmp_path, capsys):
    from integration.bearing_capture.run_linker_capture import run

    def columns(rows):
        return {"time" if name == "pwm_cnt" else name:
                [getattr(row, name) for row in rows] for name in FIELD_NAMES}

    class FakeSocket:
        def __init__(self):
            self.messages = [
                columns([sample(99, capture_id=0, capture_active=0,
                                capture_status=0, amb_enable_mask=0)]),
                columns([sample(t) for t in range(100, 106)]),
                columns([sample(106, capture_active=0, capture_status=2)]),
            ]

        def setsockopt(self, *_args):
            pass

        def connect(self, _address):
            pass

        def recv_pyobj(self):
            if not self.messages:
                raise KeyboardInterrupt
            return self.messages.pop(0)

        def close(self, _linger):
            pass

    socket = FakeSocket()
    context = SimpleNamespace(socket=lambda _kind: socket, term=lambda: None)
    fake_zmq = SimpleNamespace(Context=lambda: context, SUB=1, SUBSCRIBE=2,
                               RCVTIMEO=3, Again=type("Again", (Exception,), {}))
    monkeypatch.setitem(sys.modules, "zmq", fake_zmq)

    run(11037, tmp_path, CaptureSettings(sample_rate_hz=10, window_seconds=0.6))

    output = capsys.readouterr().out
    assert "valid protocol-v2 samples received" in output
    assert "capture 1 started" in output
    assert "6/6 ticks" in output
    assert "capture 1: window_complete, complete=True" in output
    from integration.bearing_capture.experiment import active_directory
    output_dir = active_directory(tmp_path)
    assert (output_dir / "capture_e0_id1_raw.csv").exists()
    assert json.loads((output_dir / "capture_e0_id1_metrics.json").read_text())["complete"]


def test_missing_start_metrics_are_not_claimed():
    record = full_round(range(101, 106))
    metrics = evaluate_capture(record, CaptureSettings(sample_rate_hz=10, window_seconds=0.6))
    assert metrics["axis_metrics"]["x1"]["max_abs_displacement_um"] is None
    assert metrics["axis_metrics"]["x1"]["settling_time_s"] is None


def test_downsampling_preserves_early_spike_after_raw_metrics():
    collector = CaptureCollector(1000)
    collector.ingest(sample(100 + i, capture_window_samples=1001,
                            disp_x1=80 if i == 3 else 1) for i in range(1001))
    collector.ingest([sample(1101, capture_window_samples=1001,
                             capture_active=0, capture_status=2)])
    record = collector.get_completed_capture()
    settings = CaptureSettings(sample_rate_hz=1000, window_seconds=1.001, feedback_points=51)
    metrics = evaluate_capture(record, settings)
    feedback = build_llm_feedback(record, metrics, settings)
    assert len(feedback["waveform"]) <= 51
    assert feedback["waveform"][0]["t_s"] == 0
    assert feedback["waveform"][-1]["t_s"] == 1
    assert any(point["x1_um"] == 80 for point in feedback["waveform"])
    assert metrics["axis_metrics"]["x1"]["max_abs_displacement_um"] == 80


def test_invalid_version_or_nonfinite_data_rejected():
    first = sample(100)
    values = [getattr(first, name) for name in FIELD_NAMES]
    values[-1] = 1
    packet = (SAMPLE_STRUCT.pack(*values) + bytes(42)) * 8
    import pytest
    with pytest.raises(ValueError, match="protocol"):
        decode_packet(packet)
    values[-1] = 2
    values[FIELD_NAMES.index("disp_x1")] = float("nan")
    packet = (SAMPLE_STRUCT.pack(*values) + bytes(42)) * 8
    with pytest.raises(ValueError, match="non-finite"):
        decode_packet(packet)
