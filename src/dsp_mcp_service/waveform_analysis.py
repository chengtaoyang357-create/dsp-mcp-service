"""Bounded descriptive statistics; no physical diagnosis or PID writes.

This module is pure computation. It does not open sockets, infer a sample rate,
read credentials, change configuration, or calculate a controller gain.
"""

import hashlib
import json
import math


DISPLACEMENT_FIELDS = ("disp_x1", "disp_y1", "disp_x2", "disp_y2", "disp_z")


def summarize_window(window: dict, preview_bins: int = 16) -> dict:
    """Summarize accepted samples, with explicit limits on their interpretation."""
    if type(preview_bins) is not int or not 4 <= preview_bins <= 32:
        raise ValueError("preview_bins must be an integer between 4 and 32")
    if window.get("status") != "success" or window.get("state") != "valid_data_fresh":
        raise ValueError("A fresh UDP analysis window is required")
    count = window.get("sample_count")
    if type(count) is not int or not 32 <= count <= 5000:
        raise ValueError("Need between 32 and 5000 samples")
    columns = window.get("columns", {})
    for name in (*DISPLACEMENT_FIELDS, "pwm_cnt"):
        values = columns.get(name)
        if not isinstance(values, list) or len(values) != count:
            raise ValueError(f"Missing or inconsistent column: {name}")
        if any(type(v) not in (int, float) or not math.isfinite(v) for v in values):
            raise ValueError(f"Non-finite or nonnumeric column: {name}")
    counter = columns["pwm_cnt"]
    if any(type(v) is not int or not 0 <= v < 2**32 for v in counter):
        raise ValueError("pwm_cnt must contain uint32 values")
    for key in ("first_host_received_at", "last_host_received_at"):
        if not isinstance(window.get(key), str) or not window[key]:
            raise ValueError(f"Missing host receive metadata: {key}")
    ages = [window.get("newest_host_age_seconds"), window.get("oldest_host_age_seconds")]
    limit = window.get("host_freshness_limit_seconds")
    if any(type(v) not in (int, float) or not math.isfinite(v) for v in [*ages, limit]):
        raise ValueError("Missing or non-finite freshness metadata")
    if not 0 <= ages[0] <= ages[1] <= limit or limit <= 0:
        raise ValueError("Stale or inconsistent waveform receive ages")

    channels = {}
    for name in DISPLACEMENT_FIELDS:
        values = columns[name]
        mean = math.fsum(values) / count
        rms = math.sqrt(math.fsum(v * v for v in values) / count)
        ac_rms = math.sqrt(math.fsum((v - mean)**2 for v in values) / count)
        bins = []
        for i in range(preview_bins):
            start, stop = i * count // preview_bins, (i + 1) * count // preview_bins
            segment = values[start:stop]
            bins.append({"start_index": start, "end_index": stop - 1,
                         "min": min(segment), "max": max(segment),
                         "mean": math.fsum(segment) / len(segment)})
        channels[name] = {
            "mean_raw": mean, "min_raw": min(values), "max_raw": max(values),
            "peak_to_peak_raw": max(values) - min(values),
            "sample_rms_raw": rms, "sample_ac_rms_raw": ac_rms,
            "first_raw": values[0], "last_raw": values[-1], "envelope_bins": bins,
        }
    deltas = [(b - a) % 2**32 for a, b in zip(counter, counter[1:])]
    unique_deltas = set(deltas)
    fingerprint = hashlib.sha256(json.dumps({
        "columns": columns, "last_host_received_at": window["last_host_received_at"],
        "valid_packets_at_capture": window.get("valid_packets_at_capture"),
    }, sort_keys=True, allow_nan=False).encode()).hexdigest()[:24]
    return {
        "window_id": fingerprint,
        "sample_count": count,
        "channels": channels,
        "time_basis": "sample index only; host packet receive time is NOT DSP sample time",
        "first_host_received_at": window["first_host_received_at"],
        "last_host_received_at": window["last_host_received_at"],
        "oldest_host_age_seconds": ages[1], "newest_host_age_seconds": ages[0],
        "host_freshness_limit_seconds": limit,
        "unit": None, "unit_confirmed": False,
        "sample_rate_hz": None, "sample_rate_confirmed": False,
        "continuity_confirmed": False,
        "counter_observations": {
            "first": counter[0], "last": counter[-1],
            "constant_positive_modulo_step": len(unique_deltas) == 1 and deltas[0] > 0,
            "observed_step": deltas[0] if len(unique_deltas) == 1 else None,
            "adjacent_repeats": deltas.count(0),
            "note": "pwm_cnt semantics/expected stride are unverified; this is NOT a lost-packet test",
        },
        "analysis_scope": "descriptive statistics of this finite raw-value window only",
        "physical_frequency_hz": None,
        "pid_tuning_ready_from_telemetry_alone": False,
        "automatic_pid_write_supported": False,
        "limitations": [
            "Host freshness does not prove device acquisition freshness or continuity.",
            "RMS and peak-to-peak describe these raw samples only, not calibrated vibration metrics.",
            "Envelope bins preserve local extrema, not all samples; do not FFT the envelope.",
            "No verified sample rate/timebase: no Hz, settling time, or stability-margin conclusions.",
            "No reference/setpoint/current PID/control-period/output-limit telemetry is provided.",
            "A displacement waveform alone does not identify a unique or safe PID setting.",
            "Compare before/after only with matched operating conditions, calibration and capture length.",
            "Overlapping windows are not independent experiments; record last_host_received_at and window_id.",
        ],
    }
