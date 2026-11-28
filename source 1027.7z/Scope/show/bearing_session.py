"""Offline-testable bearing timer, counter-based capture, and PID staging.

No network or hardware write path exists in this module. A caller must supply
verified enable feedback explicitly; ordinary waveform samples cannot do so.
"""

import csv
import math
import time
from datetime import datetime, timezone


CHANNELS = ("disp_x1", "disp_y1", "disp_x2", "disp_y2", "disp_z")
PID_DEFAULTS = {
    "X1": (0.034, 0.04, 2.4e-5),
    "Y1": (0.032, 0.04, 2.4e-5),
    "X2": (0.037, 0.04, 3.3e-5),
    "Y2": (0.035, 0.04, 3.3e-5),
    "Z": (0.024, 0.06, 4.2e-5),
}


def _utc_now():
    return datetime.now(timezone.utc).isoformat()


class EnableTimer:
    """Start only on a verified disabled -> enabled transition."""

    def __init__(self, clock=time.monotonic, wall_clock=_utc_now):
        self.clock = clock
        self.wall_clock = wall_clock
        self.state = "unknown"
        self.started_monotonic = None
        self.started_host_at = None
        self.dsp_event_at = None
        self.stopped_monotonic = None
        self.events = []
        self.session_number = 0

    def observe(self, enabled, *, verified=False, source=None, dsp_event_at=None):
        if not verified or not source or type(enabled) is not bool:
            raise ValueError("A named, verified actual-enable feedback is required")
        now = self.clock()
        new_state = "enabled" if enabled else "disabled"
        if new_state == self.state:
            return None
        previous = self.state
        self.state = new_state
        event = {
            "from": previous, "to": new_state, "source": source,
            "host_detected_at": self.wall_clock(), "host_monotonic": now,
            "dsp_event_at": dsp_event_at,
        }
        if new_state == "enabled" and previous == "disabled":
            self.session_number += 1
            self.started_monotonic = now
            self.started_host_at = event["host_detected_at"]
            self.dsp_event_at = dsp_event_at
            self.stopped_monotonic = None
            event["session_number"] = self.session_number
            event["kind"] = "started"
        elif new_state == "disabled":
            if previous == "enabled":
                self.stopped_monotonic = now
            event["kind"] = "stopped" if previous == "enabled" else "baseline"
        else:
            # An initial enabled reading does not prove a transition time.
            event["kind"] = "initial_enabled_time_unknown"
        self.events.append(event)
        return event

    def unavailable(self, reason):
        if self.state == "unknown":
            return None
        now = self.clock()
        previous = self.state
        self.state = "unknown"
        if previous == "enabled":
            self.stopped_monotonic = now
        event = {"from": previous, "to": "unknown", "kind": "feedback_lost",
                 "reason": reason, "host_detected_at": self.wall_clock(),
                 "host_monotonic": now, "dsp_event_at": None}
        self.events.append(event)
        return event

    def elapsed_seconds(self):
        if self.started_monotonic is None:
            return None
        end = self.clock() if self.state == "enabled" else self.stopped_monotonic
        return None if end is None else max(0.0, end - self.started_monotonic)


class CaptureWindow:
    """Keep actual rows for [trigger counter, trigger counter + duration)."""

    def __init__(self, sample_rate_hz=20000, duration_seconds=2.0,
                 channels=CHANNELS):
        if not math.isfinite(sample_rate_hz) or sample_rate_hz <= 0:
            raise ValueError("sample_rate_hz must be positive")
        if not math.isfinite(duration_seconds) or duration_seconds <= 0:
            raise ValueError("duration_seconds must be positive")
        self.sample_rate_hz = float(sample_rate_hz)
        self.duration_seconds = float(duration_seconds)
        self.sample_count_target = math.ceil(self.sample_rate_hz * self.duration_seconds)
        if self.sample_count_target > 50000:
            raise ValueError("Capture exceeds the confirmed 50000-row receiver cache")
        self.channels = tuple(channels)
        self.rows = []
        self.status = "idle"
        self.reason = None
        self.trigger_counter = None
        self.last_counter = None
        self.gap_count = 0
        self.trigger_host_at = None
        self.last_host_received_at = None

    def start(self, trigger_counter, *, host_detected_at, feedback_source):
        if type(trigger_counter) is not int or not 0 <= trigger_counter <= 0xFFFFFFFF:
            raise ValueError("A valid DSP pwm_cnt at feedback detection is required")
        if not host_detected_at or not feedback_source:
            raise ValueError("Verified feedback provenance is required")
        self.rows = []
        self.status = "capturing"
        self.reason = None
        self.trigger_counter = trigger_counter
        self.last_counter = None
        self.gap_count = 0
        self.trigger_host_at = host_detected_at
        self.feedback_source = feedback_source
        self.last_host_received_at = None

    def ingest(self, columns, *, host_received_at):
        if self.status != "capturing":
            return
        required = ("pwm_cnt",) + self.channels
        if not host_received_at or not isinstance(columns, dict) or any(
                name not in columns or not isinstance(columns[name], list)
                for name in required):
            self.stop("invalid_data")
            return
        lengths = {len(columns[name]) for name in required}
        if len(lengths) != 1 or not lengths or 0 in lengths:
            self.stop("invalid_data")
            return
        try:
            host_time = datetime.fromisoformat(host_received_at.replace("Z", "+00:00"))
            previous_time = (datetime.fromisoformat(self.last_host_received_at.replace("Z", "+00:00"))
                             if self.last_host_received_at else None)
            if host_time.tzinfo is None or (previous_time and host_time < previous_time):
                raise ValueError("host receive timestamp went backwards")
        except (AttributeError, TypeError, ValueError):
            self.stop("timestamp_anomaly")
            return
        for index in range(next(iter(lengths))):
            counter = columns["pwm_cnt"][index]
            values = [columns[name][index] for name in self.channels]
            if type(counter) is not int or not 0 <= counter <= 0xFFFFFFFF or any(
                    isinstance(value, bool) or not isinstance(value, (int, float))
                    or not math.isfinite(value) for value in values):
                self.stop("invalid_data")
                return
            offset = (counter - self.trigger_counter) & 0xFFFFFFFF
            if offset >= 0x80000000:
                continue  # a sample preceding the trigger
            if offset >= self.sample_count_target:
                self.status = "complete" if self.gap_count == 0 and len(self.rows) == self.sample_count_target else "incomplete"
                self.reason = None if self.status == "complete" else "missing_samples"
                return
            if self.last_counter is not None:
                last_offset = (self.last_counter - self.trigger_counter) & 0xFFFFFFFF
                if offset <= last_offset:
                    continue  # older rows in a sliding snapshot or the same row
                step = (counter - self.last_counter) & 0xFFFFFFFF
                self.gap_count += step - 1
            elif offset:
                self.gap_count += offset
            self.rows.append((counter, offset / self.sample_rate_hz, *values))
            self.last_counter = counter
            self.last_host_received_at = host_received_at
            if offset + 1 == self.sample_count_target:
                self.status = "complete" if self.gap_count == 0 else "incomplete"
                self.reason = None if self.status == "complete" else "missing_samples"
                return

    def stop(self, reason="enable_released"):
        if self.status == "capturing":
            self.status = "incomplete"
            self.reason = reason

    def export_csv(self, path):
        if not self.rows:
            raise ValueError("No captured data to export")
        with open(path, "w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            for key, value in (
                ("capture_status", self.status), ("reason", self.reason or ""),
                ("trigger_host_detected_at_utc", self.trigger_host_at),
                ("last_host_received_at_utc", self.last_host_received_at),
                ("dsp_event_at", "unavailable"),
                ("time_basis", "pwm_cnt relative to host-detected trigger; no DSP event timestamp"),
                ("sample_rate_hz_nominal", self.sample_rate_hz),
                ("duration_seconds_requested", self.duration_seconds),
                ("sample_count_target", self.sample_count_target),
                ("sample_count_actual", len(self.rows)),
                ("missing_sample_count", self.gap_count),
                ("channel_units", "unconfirmed raw displacement values"),
                ("feedback_source", self.feedback_source),
            ):
                writer.writerow((f"# {key}", value))
            writer.writerow(("pwm_cnt", "relative_sample_time_s", *self.channels))
            writer.writerows(self.rows)


class BearingSession:
    """Couple a verified state transition to a single counter-based capture."""

    def __init__(self, sample_rate_hz=20000, duration_seconds=2.0,
                 clock=time.monotonic, wall_clock=_utc_now):
        self.timer = EnableTimer(clock, wall_clock)
        self.sample_rate_hz = sample_rate_hz
        self.duration_seconds = duration_seconds
        self.capture = CaptureWindow(sample_rate_hz, duration_seconds)
        self.previous_captures = []

    def observe_feedback(self, enabled, *, verified=False, source=None,
                         counter=None, dsp_event_at=None):
        if (verified and enabled is True and self.timer.state == "disabled"
                and (type(counter) is not int or not 0 <= counter <= 0xFFFFFFFF)):
            raise ValueError("A DSP pwm_cnt at the verified transition is required")
        event = self.timer.observe(enabled, verified=verified, source=source,
                                   dsp_event_at=dsp_event_at)
        if event and event["kind"] == "started":
            if self.capture.rows:
                self.previous_captures.append(self.capture)
            self.capture = CaptureWindow(self.sample_rate_hz, self.duration_seconds)
            self.capture.start((counter + 1) & 0xFFFFFFFF,
                               host_detected_at=event["host_detected_at"],
                               feedback_source=source)
        elif event and event["kind"] == "stopped":
            self.capture.stop("enable_released")
        return event

    def feedback_unavailable(self, reason):
        event = self.timer.unavailable(reason)
        if event:
            self.capture.stop(reason)
        return event

    def ingest(self, columns, *, host_received_at):
        self.capture.ingest(columns, host_received_at=host_received_at)


class PIDOfflineStore:
    """Explicitly simulated read/write/readback of source-code defaults."""

    def __init__(self):
        self.values = dict(PID_DEFAULTS)

    def read(self, channel):
        return self.values[channel]

    @staticmethod
    def validate(values):
        if len(values) != 3:
            raise ValueError("Kp, Ki and Kd are all required")
        parsed = tuple(float(value) for value in values)
        if any(not math.isfinite(value) or abs(value) > 3.4028235e38
               for value in parsed):
            raise ValueError("PID values must be finite float32 numbers")
        return parsed

    def simulate_write(self, channel, values):
        if channel not in self.values:
            raise ValueError("Unknown position channel")
        old = self.read(channel)
        new = self.validate(values)
        self.values[channel] = new
        readback = self.read(channel)
        return {"before": old, "after": new, "readback": readback,
                "consistent": readback == new, "source": "offline_simulation"}
