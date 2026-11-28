
import io
import json
import logging
import struct
import sys
import time
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import dsp_mcp_service.adapter as adapter
from dsp_mcp_service.adapter import (
    UdpTelemetryReceiver,
    get_simulated_temperature,
    get_displacement_data,
    get_recent_logs,
    load_config,
)


def _use_simulated_config(monkeypatch):
    config = load_config()
    config["mode"] = "simulated"
    monkeypatch.setattr(adapter, "load_config", lambda: config)


def test_temperature_success(monkeypatch):
    _use_simulated_config(monkeypatch)
    result = get_simulated_temperature(True)

    assert result["status"] == "success"
    assert result["value"] is not None
    assert result["unit"] == "°C"
    assert result["simulated"] is True


def test_temperature_disconnected(monkeypatch):
    _use_simulated_config(monkeypatch)
    result = get_simulated_temperature(False)

    assert result["status"] == "error"
    assert result["value"] is None
    assert result["error"] == "DSP 设备未连接"
    assert result["simulated"] is True


def test_displacement_data(monkeypatch):
    _use_simulated_config(monkeypatch)
    result = get_displacement_data()

    assert result["status"] == "success"
    assert result["unit"] == "um"
    assert len(result["values"]) > 0
    assert result["simulated"] is True


def test_recent_logs():
    logs = get_recent_logs()

    assert isinstance(logs, list)
    assert len(logs) > 0


def _make_receiver():
    return UdpTelemetryReceiver(load_config())


def test_linker_transport_uses_existing_publication_without_udp_bind(monkeypatch):
    config = load_config()
    config["dsp_udp"]["transport"] = "linker_zmq"
    receiver = adapter.LinkerTelemetryReceiver(config)
    _mark_bound(receiver)
    monkeypatch.setattr(receiver, "_log_diagnostics_if_due", lambda force=False: None)

    fields = receiver.sample_fields
    values = {name: [float(index + 1)] for index, name in enumerate(fields)}
    values.pop("pwm_cnt")
    values["time"] = [1234]
    assert receiver._handle_linker_columns(values)
    result = receiver.snapshot(start=False)
    assert result["transport"] == "linker_zmq"
    assert result["data"]["samples"][0]["pwm_cnt"] == 1234
    assert receiver.scope_sample_window(["disp_x1"])["sample_count"] == 1
    assert receiver._socket is None

    values.pop("disp_x1")
    assert not receiver._handle_linker_columns(values)
    assert receiver.diagnostics()["invalid_packets"] == 1


def test_linker_subscriber_receive_loop_never_binds_udp(monkeypatch):
    config = load_config()
    config["dsp_udp"]["transport"] = "linker_zmq"
    receiver = adapter.LinkerTelemetryReceiver(config)
    monkeypatch.setattr(receiver, "_log_diagnostics_if_due", lambda force=False: None)
    monkeypatch.setattr(adapter.socket, "socket", lambda *_args: pytest.fail("UDP opened"))
    values = {name: [1.0] for name in receiver.sample_fields if name != "pwm_cnt"}
    values["time"] = [42]

    class FakeSubscriber:
        def setsockopt(self, *_args):
            pass

        def connect(self, address):
            assert address == "tcp://localhost:11037"

        def recv_pyobj(self):
            receiver._stop_event.set()
            return values

        def close(self, _linger):
            pass

    subscriber = FakeSubscriber()
    context = SimpleNamespace(socket=lambda _kind: subscriber, term=lambda: None)
    monkeypatch.setitem(sys.modules, "zmq", SimpleNamespace(
        Context=lambda: context, SUB=1, SUBSCRIBE=2, RCVTIMEO=3,
        Again=type("Again", (Exception,), {})))

    receiver._receive_loop()
    assert receiver._latest["samples"][0]["pwm_cnt"] == 42
    assert receiver._valid_packets == 1


def test_original_displacement_reader_uses_linker_cache(monkeypatch):
    config = load_config()
    config["dsp_udp"]["transport"] = "linker_zmq"
    receiver = adapter.LinkerTelemetryReceiver(config)
    _mark_bound(receiver)
    monkeypatch.setattr(receiver, "_log_diagnostics_if_due", lambda force=False: None)
    columns = {name: [float(index)] for index, name in enumerate(receiver.sample_fields)
               if name != "pwm_cnt"}
    columns["time"] = [2026]
    assert receiver._handle_linker_columns(columns)
    monkeypatch.setattr(adapter, "load_config", lambda: config)
    monkeypatch.setattr(adapter, "_receiver", receiver)
    monkeypatch.setattr(adapter, "_receiver_config_signature",
                        json.dumps(config["dsp_udp"], sort_keys=True))

    result = get_displacement_data()
    assert result["status"] == "success"
    assert result["values"]["disp_x1"] == receiver.sample_fields.index("disp_x1")
    assert result["values"]["disp_z"] == receiver.sample_fields.index("disp_z")
    assert "Linker" in result["timestamp_semantics"]


def _make_udp_packet(first_float=1.0):
    config = load_config()["dsp_udp"]
    rows = []
    for row_index in range(config["sample_count"]):
        floats = [float(row_index * 100 + value) for value in range(1, 15)]
        if row_index == 0:
            floats[0] = first_float
        row = struct.pack("<I14f", 1000 + row_index, *floats)
        # Deliberately nonzero and row-specific: parser must skip all 120 bytes.
        row += bytes([0xA0 + row_index]) * (config["sample_bytes"] - len(row))
        rows.append(row)
    sync_area = b"".join(rows)
    # Feedback ID plus a recognizable tail marker; neither is sample data.
    feedback_tail = struct.pack("<h", 37) + bytes([0x5A]) * (config["tail_bytes"] - 2)
    return sync_area + feedback_tail


def _mark_bound(receiver):
    receiver._started = True
    receiver._started_monotonic = time.monotonic()
    receiver._socket_bound = True


def test_udp_receiver_starts_unstarted_and_stop_marks_stopped():
    receiver = _make_receiver()
    assert receiver.snapshot(start=False)["state"] == "receiver_not_started"

    receiver.stop()
    assert receiver.snapshot(start=False)["state"] == "stopped"


def test_udp_receiver_rejects_non_linker_endianness():
    config = load_config()
    config["dsp_udp"]["sample_data_format"] = ">I14f"

    with pytest.raises(RuntimeError, match="little-endian"):
        UdpTelemetryReceiver(config)


def test_udp_receiver_cleanup_hook_stops_worker_and_closes_bound_socket(monkeypatch):
    receiver = _make_receiver()
    _mark_bound(receiver)
    udp_socket = Mock()
    worker = Mock()
    receiver._socket = udp_socket
    receiver._thread = worker
    monkeypatch.setattr(adapter, "_receiver", receiver)
    monkeypatch.setattr(receiver, "_log_diagnostics_if_due", lambda force=False: None)

    adapter.stop_udp_receiver()

    assert receiver._stop_event.is_set()
    udp_socket.close.assert_called_once()
    worker.join.assert_called_once()
    assert receiver.snapshot(start=False)["state"] == "stopped"


def test_udp_receiver_accepts_valid_datagram_and_reports_fresh_cache(monkeypatch):
    receiver = _make_receiver()
    _mark_bound(receiver)
    monkeypatch.setattr(receiver, "_log_diagnostics_if_due", lambda force=False: None)

    accepted = receiver._handle_datagram(
        _make_udp_packet(), (receiver.device_ip, receiver.device_port)
    )
    snapshot = receiver.snapshot(start=False)

    assert accepted is True
    assert snapshot["state"] == "valid_data_fresh"
    assert snapshot["datagrams_received"] == 1
    assert snapshot["valid_packets"] == 1
    assert snapshot["invalid_packets"] == 0
    assert snapshot["socket_bound"] is True
    assert snapshot["data"]["feedback_id"] == 37
    samples = snapshot["data"]["samples"]
    assert len(samples) == 8
    assert samples[0] == dict(zip(receiver.sample_fields, (1000, *map(float, range(1, 15)))))
    assert samples[-1] == dict(
        zip(receiver.sample_fields, (1007, *map(float, range(701, 715))))
    )


def test_udp_receiver_scope_window_keeps_latest_real_samples_in_order(monkeypatch):
    receiver = _make_receiver()
    _mark_bound(receiver)
    monkeypatch.setattr(receiver, "_log_diagnostics_if_due", lambda force=False: None)

    assert receiver._handle_datagram(
        _make_udp_packet(), (receiver.device_ip, receiver.device_port)
    ) is True

    window = receiver.scope_sample_window(["pwm_cnt", "disp_x1", "disp_z"], max_samples=4)

    assert window["sample_count"] == 4
    assert window["fields"] == ["pwm_cnt", "disp_x1", "disp_z"]
    assert window["columns"]["pwm_cnt"] == [1004, 1005, 1006, 1007]
    assert window["columns"]["disp_x1"] == [410.0, 510.0, 610.0, 710.0]
    assert window["columns"]["disp_z"] == [414.0, 514.0, 614.0, 714.0]


def test_udp_receiver_scope_window_rejects_unknown_fields_and_unbounded_sizes():
    receiver = _make_receiver()

    with pytest.raises(ValueError, match="Unknown telemetry field"):
        receiver.scope_sample_window(["not_a_dsp_field"])
    with pytest.raises(ValueError, match="max_samples"):
        receiver.scope_sample_window(["pwm_cnt"], max_samples=50_001)


def test_udp_displacement_mapping_uses_confirmed_adc_field_names(monkeypatch):
    config = load_config()
    config["mode"] = "udp"
    sample = {
        "pwm_cnt": 123,
        "rotor_speed_hz": 1.0,
        "fake_sine": 2.0,
        "fake_out": 3.0,
        "psgi_out": 4.0,
        "i_c_x1": 5.0,
        "i_c_y1": 6.0,
        "i_c_x2": 7.0,
        "i_c_y2": 8.0,
        "i_c_z": 9.0,
        "disp_x1": 10.0,
        "disp_y1": 11.0,
        "disp_x2": 12.0,
        "disp_y2": 13.0,
        "disp_z": 14.0,
    }
    monkeypatch.setattr(adapter, "load_config", lambda: config)
    monkeypatch.setattr(
        adapter,
        "_udp_snapshot",
        lambda _config: {
            "status": "success",
            "state": "valid_data_fresh",
            "data": {
                "samples": [sample] * 8,
                "received_at": "2026-10-27T00:00:00+00:00",
            },
        },
    )

    result = get_displacement_data()

    assert result["simulated"] is False
    assert result["source"] == "dsp_udp"
    assert result["values"] == {
        "disp_x1": 10.0,
        "disp_y1": 11.0,
        "disp_x2": 12.0,
        "disp_y2": 13.0,
        "disp_z": 14.0,
    }
    assert result["unit"] is None


@pytest.mark.parametrize(
    ("packet", "reason"),
    [
        (lambda: _make_udp_packet()[:-1], "invalid packet length"),
        (lambda: _make_udp_packet(float("nan")), "non-finite float"),
    ],
)
def test_udp_receiver_rejects_bad_length_and_non_finite_float(packet, reason, monkeypatch):
    receiver = _make_receiver()
    _mark_bound(receiver)
    monkeypatch.setattr(receiver, "_log_diagnostics_if_due", lambda force=False: None)

    accepted = receiver._handle_datagram(
        packet(), (receiver.device_ip, receiver.device_port)
    )
    snapshot = receiver.snapshot(start=False)

    assert accepted is False
    assert snapshot["state"] == "invalid_packets_only"
    assert snapshot["datagrams_received"] == 1
    assert snapshot["invalid_packets"] == 1
    assert reason in snapshot["last_error_reason"]
    assert "data" not in snapshot


def test_udp_receiver_rejects_unexpected_source(monkeypatch):
    receiver = _make_receiver()
    _mark_bound(receiver)
    monkeypatch.setattr(receiver, "_log_diagnostics_if_due", lambda force=False: None)

    accepted = receiver._handle_datagram(_make_udp_packet(), ("192.0.2.99", 9999))
    snapshot = receiver.snapshot(start=False)

    assert accepted is False
    assert snapshot["state"] == "invalid_packets_only"
    assert snapshot["invalid_packets"] == 1
    assert "does not match configured device" in snapshot["last_error_reason"]


def test_udp_receiver_distinguishes_no_data_timeout_and_stale_data(monkeypatch):
    receiver = _make_receiver()
    _mark_bound(receiver)
    receiver._started_monotonic -= receiver.stale_after_seconds + 0.1
    monkeypatch.setattr(receiver, "_log_diagnostics_if_due", lambda force=False: None)

    timeout_snapshot = receiver.snapshot(start=False)
    assert timeout_snapshot["state"] == "receive_timeout"
    assert timeout_snapshot["socket_bound"] is True

    assert receiver._handle_datagram(
        _make_udp_packet(), (receiver.device_ip, receiver.device_port)
    ) is True
    receiver._latest["received_monotonic"] -= receiver.stale_after_seconds + 0.1
    stale_snapshot = receiver.snapshot(start=False)
    assert stale_snapshot["state"] == "valid_data_stale"
    assert stale_snapshot["status"] == "error"
    assert "data" not in stale_snapshot

    assert receiver._handle_datagram(
        _make_udp_packet(), (receiver.device_ip, receiver.device_port)
    ) is True
    recovered_snapshot = receiver.snapshot(start=False)
    assert recovered_snapshot["state"] == "valid_data_fresh"
    assert recovered_snapshot["status"] == "success"


def test_udp_receiver_reports_socket_bind_failure_without_opening_network(monkeypatch):
    receiver = _make_receiver()
    receiver._started = True
    receiver._started_monotonic = time.monotonic()
    fake_socket = Mock()
    fake_socket.bind.side_effect = OSError("address already in use")
    monkeypatch.setattr(adapter.socket, "socket", lambda *_args: fake_socket)
    monkeypatch.setattr(adapter, "_configure_udp_logger", lambda: Mock())

    receiver._receive_loop()

    snapshot = receiver.snapshot(start=False)

    assert snapshot["state"] == "socket_bind_failed"
    assert snapshot["socket_bound"] is False
    assert "address already in use" in snapshot["last_error_reason"]
    fake_socket.close.assert_called_once()


def test_udp_receiver_throttles_repeated_invalid_packet_logs(monkeypatch):
    receiver = _make_receiver()
    _mark_bound(receiver)
    logger = Mock()
    monkeypatch.setattr(adapter, "_configure_udp_logger", lambda: logger)

    receiver._handle_datagram(_make_udp_packet(), ("192.0.2.99", 9999))
    receiver._handle_datagram(_make_udp_packet(), ("192.0.2.99", 9999))

    assert receiver.diagnostics()["invalid_packets"] == 2
    assert logger.error.call_count == 1


def test_udp_receiver_writes_diagnostic_counts_and_latest_time_to_log(monkeypatch):
    stream = io.StringIO()
    logger = logging.Logger("test_dsp_udp_diagnostics")
    handler = logging.StreamHandler(stream)
    handler._dsp_udp_handler = True
    handler.setFormatter(logging.Formatter("%(levelname)s | %(message)s"))
    logger.addHandler(handler)
    monkeypatch.setattr(adapter, "UDP_LOGGER", logger)
    receiver = _make_receiver()
    _mark_bound(receiver)
    receiver._datagrams_received = 5
    receiver._valid_packets = 3
    receiver._invalid_packets = 2
    receiver._last_error_reason = "invalid packet length"
    receiver._latest = {
        "received_at": "2026-10-27T00:00:00+00:00",
        "received_monotonic": time.monotonic(),
    }

    receiver._log_diagnostics_if_due(force=True)
    handler.flush()
    logged = stream.getvalue()

    assert "state=valid_data_fresh" in logged
    assert "datagrams=5 valid=3 invalid=2" in logged
    assert "last_valid_at=2026-10-27T00:00:00+00:00" in logged
    assert "last_error=invalid packet length" in logged

    logger.removeHandler(handler)
    handler.close()
