"""Raw-window metrics, peak-aware waveform reduction, and reproducible exports."""

from dataclasses import dataclass
import csv
import json
import math
from pathlib import Path
from statistics import mean

from .capture import AXES, CaptureRecord, tick_delta


@dataclass(frozen=True)
class CaptureSettings:
    sample_rate_hz: float = 20_000.0
    window_seconds: float = 2.0
    error_band_um: float = 5.0
    tail_fraction: float = 0.25
    feedback_points: int = 501
    reference_um: float = 0.0
    displacement_um_per_dsp_unit: float = 1.0
    unit_basis: str = "cpu1_basic.c:795-802, sensor factor 390 um/V; bench calibration pending"

    def __post_init__(self):
        if not all(math.isfinite(v) and v > 0 for v in (
                self.sample_rate_hz, self.window_seconds, self.error_band_um,
                self.displacement_um_per_dsp_unit)):
            raise ValueError("sample rate, window, band and unit scale must be positive")
        if not 0 < self.tail_fraction <= 1 or self.feedback_points < 10:
            raise ValueError("invalid tail fraction or feedback point count")


def _axis_metrics(record: CaptureRecord, axis: str, settings: CaptureSettings):
    values = [(getattr(s, f"disp_{axis}") * settings.displacement_um_per_dsp_unit)
              - settings.reference_um for s in record.samples]
    times = [tick_delta(s.pwm_cnt, record.start_tick) / record.sample_rate_hz
             for s in record.samples]
    if not values:
        return {"valid_points": 0, "settling_time_s": None, "reason": "no_samples"}
    tail_count = max(1, math.ceil(record.window_samples * settings.tail_fraction))
    tail_start_tick = record.window_samples - tail_count
    tail = [v for s, v in zip(record.samples, values)
            if tick_delta(s.pwm_cnt, record.start_tick) >= tail_start_tick]
    initial = values[0]
    if initial > 0:
        reverse = max(0.0, -min(values))
    elif initial < 0:
        reverse = max(0.0, max(values))
    else:
        reverse = None
    settling = None
    settle_reason = None
    if "start_missing" in record.issues:
        settle_reason = "start_missing"
    elif not record.complete:
        settle_reason = "incomplete_capture"
    else:
        last_outside = max((i for i, v in enumerate(values)
                            if abs(v) > settings.error_band_um), default=-1)
        if last_outside + 1 < len(values):
            settling = times[last_outside + 1]
        else:
            settle_reason = "not_settled_within_window"
    return {
        "valid_points": len(values),
        "max_abs_displacement_um": max(map(abs, values)) if record.complete else None,
        "observed_max_abs_displacement_um": max(map(abs, values)),
        "initial_offset_um": None if "start_missing" in record.issues else initial,
        "reverse_overshoot_um": reverse if record.complete else None,
        "reverse_overshoot_reason": "incomplete_capture" if not record.complete else ("zero_initial_offset" if reverse is None else None),
        "settling_time_s": settling,
        "settling_reason": settle_reason,
        "tail_valid_points": len(tail),
        "tail_max_abs_error_um": max(map(abs, tail)) if tail else None,
        "tail_signed_mean_um": mean(tail) if tail else None,
        "tail_rms_um": math.sqrt(mean(v * v for v in tail)) if tail else None,
        "tail_peak_to_peak_um": max(tail) - min(tail) if tail else None,
    }


def evaluate_capture(record: CaptureRecord, settings: CaptureSettings):
    """Compute from every received raw sample, without smoothing or gap filling."""
    axes = {axis: _axis_metrics(record, axis, settings) for axis in AXES}
    times = [a["settling_time_s"] for a in axes.values()]
    worst_axis = (max(AXES, key=lambda name: axes[name]["max_abs_displacement_um"])
                  if all(a.get("max_abs_displacement_um") is not None for a in axes.values()) else None)
    return {
        "capture_id": record.capture_id,
        "host_epoch": record.host_epoch,
        "complete": record.complete,
        "end_reason": record.end_reason,
        "issues": list(record.issues),
        "phase": record.phase,
        "valid_points": len(record.samples),
        "expected_points": record.window_samples,
        "sample_rate_hz": record.sample_rate_hz,
        "window_seconds": record.window_samples / record.sample_rate_hz,
        "error_band_um": settings.error_band_um,
        "tail_fraction": settings.tail_fraction,
        "reference_um": settings.reference_um,
        "unit_basis": settings.unit_basis,
        "displacement_um_per_dsp_unit": settings.displacement_um_per_dsp_unit,
        "axis_metrics": axes,
        "system_settling_time_s": max(times) if all(t is not None for t in times) else None,
        "worst_axis_by_max_abs": worst_axis,
        "controller_history_reset": None,
        "controller_state_policy": "新版CPU1失能复位积分、误差/输出和两项微分历史；实际烧录与CCS Watch结果待人工确认",
        "pid_readback_confirmed_by_capture_process": False,
        "pid_update_atomicity_verified": False,
    }


def _selected_indices(record: CaptureRecord, points: int):
    return select_indices(len(record.samples), points,
                          lambda i, axis: getattr(record.samples[i], f"disp_{axis}"))


def select_indices(n, points, value_at):
    """Bounded common-time-axis reduction; metrics are computed before this."""
    if n <= points:
        return list(range(n))
    selected = {0, n - 1}
    bins = max(1, (points - 2) // 8)
    for b in range(bins):
        lo = 1 + (b * (n - 2)) // bins
        hi = 1 + ((b + 1) * (n - 2)) // bins
        if lo >= hi:
            continue
        for axis in AXES:
            selected.add(min(range(lo, hi), key=lambda i: value_at(i, axis)))
            selected.add(max(range(lo, hi), key=lambda i: value_at(i, axis)))
    if len(selected) < points:
        for k in range(points):
            selected.add(round(k * (n - 1) / (points - 1)))
            if len(selected) >= points:
                break
    return sorted(selected)


def build_llm_feedback(record: CaptureRecord, metrics, settings: CaptureSettings):
    indices = _selected_indices(record, settings.feedback_points)
    return {
        "capture_id": record.capture_id,
        "host_epoch": record.host_epoch,
        "capture_start_tick": record.start_tick,
        "xy1_enable_tick": record.xy1_enable_tick,
        "xy2_enable_tick": record.xy2_enable_tick,
        "phase": record.phase,
        "pid": record.gains,
        "pid_source": "per-sample DSP values loaded into PID controllers after telemetry in same ISR",
        "rotor_speed_hz": {
            "first": record.samples[0].rotor_speed_hz if record.samples else None,
            "minimum": min(s.rotor_speed_hz for s in record.samples) if record.samples else None,
            "maximum": max(s.rotor_speed_hz for s in record.samples) if record.samples else None,
            "mean": mean(s.rotor_speed_hz for s in record.samples) if record.samples else None,
        },
        "sample_rate_hz": record.sample_rate_hz,
        "displacement_unit": "um",
        "unit_basis": settings.unit_basis,
        "reference_um": settings.reference_um,
        "metrics": metrics,
        "complete": record.complete,
        "end_reason": record.end_reason,
        "issues": record.issues,
        "waveform_method": "per-bin four-axis min/max index preservation plus evenly spaced fill",
        "waveform": [{
            "t_s": tick_delta(record.samples[i].pwm_cnt, record.start_tick) / record.sample_rate_hz,
            "tick": record.samples[i].pwm_cnt,
            **{axis + "_um": getattr(record.samples[i], f"disp_{axis}") * settings.displacement_um_per_dsp_unit
               for axis in AXES},
        } for i in indices],
    }


def _preview_svg(feedback):
    points = feedback["waveform"]
    if not points:
        return '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="420"/>'
    max_t = max(p["t_s"] for p in points) or 1
    max_v = max(abs(p[a + "_um"]) for p in points for a in AXES) or 1
    paths = []
    for axis, color in zip(AXES, ("#e34a33", "#238b45", "#3182bd", "#88419d")):
        coords = " ".join(f'{60 + 710 * p["t_s"] / max_t:.2f},{205 - 160 * p[axis + "_um"] / max_v:.2f}'
                          for p in points)
        paths.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="1.3"/>')
        paths.append(f'<text x="{65 + 95 * AXES.index(axis)}" y="400" fill="{color}">{axis}</text>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="800" height="420" viewBox="0 0 800 420">'
            '<rect width="800" height="420" fill="white"/><path d="M60 205H770 M60 35V365" stroke="#999"/>'
            + ''.join(paths) + '<text x="360" y="392">time (s)</text>'
            '<text x="4" y="25">displacement (um)</text></svg>')


def save_capture(record: CaptureRecord, settings: CaptureSettings, output_dir):
    """Run after collection, preferably on a worker thread; never in a UDP callback."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    base_stem = f"capture_e{record.host_epoch}_id{record.capture_id}"
    stem = base_stem
    suffixes = ("raw.csv", "metrics.json", "feedback.json", "preview.svg")
    repeat = 2
    while any((output_dir / f"{stem}_{suffix}").exists() for suffix in suffixes):
        stem = f"{base_stem}_run{repeat}"
        repeat += 1
    metrics = evaluate_capture(record, settings)
    feedback = build_llm_feedback(record, metrics, settings)
    manifest = output_dir / "experiment.json"
    if manifest.exists():
        experiment = json.loads(manifest.read_text(encoding="utf-8"))
        feedback["experiment_id"] = experiment["experiment_id"]
        metrics["experiment_id"] = experiment["experiment_id"]
    csv_path = output_dir / f"{stem}_raw.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        f.write(f"# sample_rate_hz={record.sample_rate_hz}; unit=um; unit_basis={settings.unit_basis}\n")
        f.write(f"# capture_id={record.capture_id}; host_epoch={record.host_epoch}; complete={record.complete}; end_reason={record.end_reason}; issues={';'.join(record.issues)}\n")
        writer = csv.writer(f)
        writer.writerow(["t_s", "pwm_cnt", "capture_id", "capture_start_tick", "capture_active", "amb_enable_mask",
                         "xy1_enable_tick", "xy2_enable_tick", "capture_status", "capture_phase",
                         "capture_window_samples", "capture_protocol_version", "rotor_speed_hz",
                         *(a + "_um" for a in AXES), *record.gains.keys()])
        for sample in record.samples:
            writer.writerow([tick_delta(sample.pwm_cnt, record.start_tick) / record.sample_rate_hz,
                             sample.pwm_cnt, sample.capture_id, sample.capture_start_tick,
                             sample.capture_active, sample.amb_enable_mask, sample.xy1_enable_tick,
                             sample.xy2_enable_tick, sample.capture_status, sample.capture_phase,
                             sample.capture_window_samples, sample.capture_protocol_version,
                             sample.rotor_speed_hz,
                             *(getattr(sample, f"disp_{a}") * settings.displacement_um_per_dsp_unit for a in AXES),
                             *sample.gains.values()])
    (output_dir / f"{stem}_metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    temp = output_dir / f"{stem}_feedback.json.tmp"
    temp.write_text(json.dumps(feedback, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(output_dir / f"{stem}_feedback.json")
    (output_dir / f"{stem}_preview.svg").write_text(_preview_svg(feedback), encoding="utf-8")
    return metrics, feedback
