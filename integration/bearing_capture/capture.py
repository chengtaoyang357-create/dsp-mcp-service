"""Decode fixed CPU1 records and collect complete or explicitly incomplete rounds.

This module never sends commands. The 32-byte Linker response tail is untouched.
"""

from collections import deque
from dataclasses import dataclass, field
import math
import struct
from typing import Iterable

AXES = ("x1", "y1", "x2", "y2")
GAIN_NAMES = tuple(f"pid_k{kind}_{axis}" for axis in AXES for kind in ("P", "I", "D"))
FIELD_NAMES = (
    "pwm_cnt", "rotor_speed_hz", "fake_sine", "fake_out", "psgi_out",
    "i_c_x1", "i_c_y1", "i_c_x2", "i_c_y2", "i_c_z",
    "disp_x1", "disp_y1", "disp_x2", "disp_y2", "disp_z",
    "capture_id", "capture_start_tick", "capture_active", "amb_enable_mask",
    "xy1_enable_tick", "xy2_enable_tick", "capture_status", "capture_phase",
    "capture_window_samples", *GAIN_NAMES, "capture_protocol_version",
)
SAMPLE_STRUCT = struct.Struct("<I14fIIHHIIHHI12fH")
SAMPLE_BYTES = 180
SAMPLES_PER_PACKET = 8
FAST_BYTES = SAMPLE_BYTES * SAMPLES_PER_PACKET
PROTOCOL_VERSION = 2


@dataclass(frozen=True)
class CaptureSample:
    pwm_cnt: int
    rotor_speed_hz: float
    fake_sine: float
    fake_out: float
    psgi_out: float
    i_c_x1: float
    i_c_y1: float
    i_c_x2: float
    i_c_y2: float
    i_c_z: float
    disp_x1: float
    disp_y1: float
    disp_x2: float
    disp_y2: float
    disp_z: float
    capture_id: int
    capture_start_tick: int
    capture_active: int
    amb_enable_mask: int
    xy1_enable_tick: int
    xy2_enable_tick: int
    capture_status: int
    capture_phase: int
    capture_window_samples: int
    pid_kP_x1: float
    pid_kI_x1: float
    pid_kD_x1: float
    pid_kP_y1: float
    pid_kI_y1: float
    pid_kD_y1: float
    pid_kP_x2: float
    pid_kI_x2: float
    pid_kD_x2: float
    pid_kP_y2: float
    pid_kI_y2: float
    pid_kD_y2: float
    capture_protocol_version: int

    @property
    def gains(self):
        return {name: getattr(self, name) for name in GAIN_NAMES}

    @property
    def displacements(self):
        return {axis: getattr(self, f"disp_{axis}") for axis in AXES}


def _sample(values):
    values = list(values)
    for name in ("pwm_cnt", "capture_id", "capture_start_tick", "capture_active",
                 "amb_enable_mask", "xy1_enable_tick", "xy2_enable_tick",
                 "capture_status", "capture_phase", "capture_window_samples",
                 "capture_protocol_version"):
        index = FIELD_NAMES.index(name)
        if not math.isfinite(float(values[index])) or int(values[index]) != values[index]:
            raise ValueError(f"invalid integer field {name}")
        values[index] = int(values[index])
    sample = CaptureSample(*values)
    if sample.capture_protocol_version != PROTOCOL_VERSION:
        raise ValueError(f"expected protocol v{PROTOCOL_VERSION}, got {sample.capture_protocol_version}")
    for name in ("pwm_cnt", "capture_id", "capture_start_tick", "xy1_enable_tick",
                 "xy2_enable_tick", "capture_window_samples"):
        if not 0 <= getattr(sample, name) <= 0xFFFFFFFF:
            raise ValueError(f"out-of-range field {name}")
    if (sample.capture_active not in (0, 1) or sample.amb_enable_mask & ~3 or
            sample.capture_status not in (0, 1, 2, 3) or sample.capture_phase not in (0, 1)):
        raise ValueError("invalid capture state or radial enable mask")
    if sample.capture_window_samples < 1 or sample.capture_window_samples > 2_000_000:
        raise ValueError("invalid capture window length")
    if not all(math.isfinite(getattr(sample, name)) for name in (*FIELD_NAMES[1:15], *GAIN_NAMES)):
        raise ValueError("non-finite telemetry or gain")
    return sample


def decode_packet(packet: bytes) -> list[CaptureSample]:
    """Read each 180-byte row; accept the existing 32-byte response tail."""
    if len(packet) not in (FAST_BYTES, FAST_BYTES + 32):
        raise ValueError(f"unexpected UDP length {len(packet)}")
    return [_sample(SAMPLE_STRUCT.unpack_from(packet, i * SAMPLE_BYTES))
            for i in range(SAMPLES_PER_PACKET)]


def decode_linker_rows(tags, rows):
    """Use Linker's already decoded rows; `time` is its alias for pwm_cnt."""
    names = ["pwm_cnt" if name == "time" else name for name in tags]
    if set(names) != set(FIELD_NAMES) or len(names) != len(FIELD_NAMES):
        missing = sorted(set(FIELD_NAMES) - set(names))
        extra = sorted(set(names) - set(FIELD_NAMES))
        raise ValueError(f"Linker format is not capture v2 (missing={missing}, extra={extra})")
    for row in rows:
        values = dict(zip(names, row))
        yield _sample(tuple(values[name] for name in FIELD_NAMES))


def tick_delta(new: int, old: int) -> int:
    return (int(new) - int(old)) & 0xFFFFFFFF


@dataclass
class CaptureRecord:
    capture_id: int
    host_epoch: int
    start_tick: int
    window_samples: int
    sample_rate_hz: float
    phase: str
    xy1_enable_tick: int
    xy2_enable_tick: int
    samples: list[CaptureSample] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)
    end_reason: str | None = None
    complete: bool = False

    @property
    def gains(self):
        return self.samples[0].gains if self.samples else {}

    def add_issue(self, issue):
        if issue not in self.issues:
            self.issues.append(issue)


class CaptureCollector:
    """One ordered stream, one raw buffer independent of Scope's display deque."""

    def __init__(self, sample_rate_hz=20_000.0):
        if not math.isfinite(sample_rate_hz) or sample_rate_hz <= 0:
            raise ValueError("sample_rate_hz must be positive")
        self.sample_rate_hz = float(sample_rate_hz)
        self.host_epoch = 0
        self.current: CaptureRecord | None = None
        self.completed = deque()
        self.last_tick = None
        self.last_id = None
        self.last_finished = None
        self.events = []

    def _finish(self, reason):
        record = self.current
        if record is None:
            return
        record.end_reason = reason
        if reason == "window_complete":
            if not record.samples or tick_delta(record.samples[-1].pwm_cnt, record.start_tick) != record.window_samples - 1:
                record.add_issue("tail_missing")
        else:
            record.add_issue(reason)
        record.complete = reason == "window_complete" and not record.issues and len(record.samples) == record.window_samples
        self.completed.append(record)
        self.last_finished = (record.host_epoch, record.capture_id)
        self.current = None

    def ingest(self, decoded_samples: Iterable[CaptureSample]):
        for sample in decoded_samples:
            restarted = False
            if self.last_tick is not None:
                step = tick_delta(sample.pwm_cnt, self.last_tick)
                if step == 0:
                    if self.current:
                        self.current.add_issue("duplicate_sample")
                    continue
                if step >= 0x80000000:
                    backwards = int(self.last_tick) - int(sample.pwm_cnt)
                    if (sample.capture_id == self.last_id and
                            backwards <= max(32, int(self.sample_rate_hz / 10))):
                        if self.current:
                            self.current.add_issue("out_of_order_sample")
                        self.events.append("out_of_order_sample")
                        continue
                    if self.current:
                        self._finish("counter_restart")
                    self.events.append("counter_restart")
                    self.host_epoch += 1
                    self.last_tick = None
                    self.last_id = None
                    restarted = True
                elif step > 1 and self.current:
                    self.current.add_issue(f"missing_{step - 1}_samples")
            if not restarted and self.last_id is not None and sample.capture_id < self.last_id:
                if self.current:
                    self._finish("capture_id_reset")
                self.host_epoch += 1
                self.events.append("capture_id_reset")
            elif not restarted and self.last_id is not None:
                skipped_ids = sample.capture_id - self.last_id - 1
                if skipped_ids > 0:
                    self.events.append(f"missed_{skipped_ids}_capture_ids_before_{sample.capture_id}")
            self.last_tick = sample.pwm_cnt
            self.last_id = sample.capture_id

            if self.current and sample.capture_id != self.current.capture_id:
                self._finish("next_capture_before_end")
            if sample.capture_active:
                if sample.amb_enable_mask != 3 or sample.capture_status != 1:
                    if self.current:
                        self._finish("invalid_active_state")
                    self.events.append("invalid_active_state")
                    continue
                if self.current is None:
                    record = CaptureRecord(
                        sample.capture_id, self.host_epoch, sample.capture_start_tick,
                        sample.capture_window_samples, self.sample_rate_hz,
                        "staged" if sample.capture_phase else "simultaneous",
                        sample.xy1_enable_tick, sample.xy2_enable_tick,
                    )
                    if sample.capture_id == 0:
                        record.add_issue("invalid_capture_id")
                    if tick_delta(sample.pwm_cnt, sample.capture_start_tick) != 0:
                        record.add_issue("start_missing")
                    if record.phase == "simultaneous" and record.xy1_enable_tick != record.xy2_enable_tick:
                        record.add_issue("phase_flag_mismatch")
                    self.current = record
                record = self.current
                offset = tick_delta(sample.pwm_cnt, record.start_tick)
                if sample.capture_start_tick != record.start_tick or sample.capture_window_samples != record.window_samples:
                    record.add_issue("capture_metadata_changed")
                if offset >= record.window_samples:
                    record.add_issue("sample_outside_window")
                    continue
                if record.samples and sample.gains != record.gains:
                    record.add_issue("pid_changed_during_capture")
                record.samples.append(sample)
            elif self.current and sample.capture_id == self.current.capture_id:
                reason = {2: "window_complete", 3: "enable_interrupted"}.get(sample.capture_status, "inactive_without_end_status")
                self._finish(reason)
            elif sample.capture_id and sample.capture_status in (2, 3) and (self.host_epoch, sample.capture_id) != self.last_finished:
                self.events.append(f"missed_capture_{sample.capture_id}")
                self.last_finished = (self.host_epoch, sample.capture_id)

    def ingest_packet(self, packet: bytes):
        self.ingest(decode_packet(packet))

    def get_completed_capture(self):
        return self.completed.popleft() if self.completed else None

    def flush(self, reason="stream_disconnected"):
        if self.current is not None:
            self._finish(reason)
            self.last_tick = None
            self.last_id = None
            self.host_epoch += 1
