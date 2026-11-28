"""Read-only integrity check for one exported four-axis capture round."""

import argparse
import csv
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET


AXES = ("x1", "y1", "x2", "y2")
GAINS = tuple(f"pid_k{term}_{axis}" for axis in AXES for term in "PID")


def verify(directory: Path, stem: str) -> dict:
    metrics = json.loads((directory / f"{stem}_metrics.json").read_text(encoding="utf-8"))
    feedback = json.loads((directory / f"{stem}_feedback.json").read_text(encoding="utf-8"))
    svg = ET.parse(directory / f"{stem}_preview.svg")
    errors = []
    count = 0
    first = last = None
    gain_values = {name: set() for name in GAINS}
    axis_bounds = {axis: [math.inf, -math.inf] for axis in AXES}
    with (directory / f"{stem}_raw.csv").open(newline="", encoding="utf-8") as handle:
        comments = [handle.readline().strip(), handle.readline().strip()]
        reader = csv.DictReader(handle)
        required = {"t_s", "pwm_cnt", "capture_id", "capture_start_tick", "capture_active",
                    "amb_enable_mask", "capture_status", "capture_phase", "capture_window_samples",
                    "xy1_enable_tick", "xy2_enable_tick", "capture_protocol_version", *GAINS,
                    *(axis + "_um" for axis in AXES)}
        missing_columns = required - set(reader.fieldnames or ())
        if missing_columns:
            errors.append(f"missing_columns:{sorted(missing_columns)}")
        for row in reader:
            if first is None:
                first = row
            last = row
            expected_tick = (int(first["pwm_cnt"]) + count) & 0xFFFFFFFF
            if int(row["pwm_cnt"]) != expected_tick:
                errors.append(f"tick_mismatch_at_row:{count}")
            expected_time = count / metrics["sample_rate_hz"]
            if not math.isclose(float(row["t_s"]), expected_time, abs_tol=1e-10):
                errors.append(f"time_mismatch_at_row:{count}")
            if int(row["capture_id"]) != metrics["capture_id"] or int(row["capture_start_tick"]) != int(first["pwm_cnt"]):
                errors.append(f"capture_identity_mismatch_at_row:{count}")
            if int(row["capture_active"]) != 1 or int(row["amb_enable_mask"]) != 3:
                errors.append(f"inactive_or_partial_enable_at_row:{count}")
            if (int(row["capture_status"]) != 1 or int(row["capture_phase"]) != 0 or
                    int(row["capture_window_samples"]) != metrics["expected_points"]):
                errors.append(f"capture_state_mismatch_at_row:{count}")
            if int(row["capture_protocol_version"]) != 2:
                errors.append(f"protocol_mismatch_at_row:{count}")
            for name in GAINS:
                gain_values[name].add(float(row[name]))
            for axis in AXES:
                value = float(row[axis + "_um"])
                if not math.isfinite(value):
                    errors.append(f"invalid_{axis}_at_row:{count}")
                axis_bounds[axis][0] = min(axis_bounds[axis][0], value)
                axis_bounds[axis][1] = max(axis_bounds[axis][1], value)
            count += 1
    if first is None:
        errors.append("empty_csv")
    if count != metrics["expected_points"] or count != metrics["valid_points"]:
        errors.append("point_count_mismatch")
    if not metrics["complete"] or metrics["issues"] or not feedback["complete"]:
        errors.append("capture_not_clean")
    if feedback["capture_id"] != metrics["capture_id"]:
        errors.append("feedback_id_mismatch")
    if any(len(values) != 1 for values in gain_values.values()):
        errors.append("pid_changed_during_capture")
    if first and any(feedback["pid"].get(name) != float(first[name]) for name in GAINS):
        errors.append("feedback_pid_mismatch")
    wave = feedback["waveform"]
    if not wave or wave[0]["tick"] != int(first["pwm_cnt"]) or wave[-1]["tick"] != int(last["pwm_cnt"]):
        errors.append("feedback_endpoints_mismatch")
    polyline_count = len(svg.findall("{http://www.w3.org/2000/svg}polyline"))
    if polyline_count != 4:
        errors.append("preview_axis_count_mismatch")
    return {
        "capture_id": metrics["capture_id"],
        "complete": metrics["complete"],
        "errors": errors,
        "csv_rows": count,
        "first_tick": int(first["pwm_cnt"]) if first else None,
        "last_tick": int(last["pwm_cnt"]) if last else None,
        "last_time_s": float(last["t_s"]) if last else None,
        "xy1_enable_tick": int(first["xy1_enable_tick"]) if first else None,
        "xy2_enable_tick": int(first["xy2_enable_tick"]) if first else None,
        "gain_distinct_values": {name: len(values) for name, values in gain_values.items()},
        "axis_range_um": axis_bounds,
        "feedback_points": len(wave),
        "preview_polylines": polyline_count,
        "csv_metadata": comments,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("stem")
    args = parser.parse_args()
    result = verify(args.directory, args.stem)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    raise SystemExit(bool(result["errors"]))


if __name__ == "__main__":
    main()
