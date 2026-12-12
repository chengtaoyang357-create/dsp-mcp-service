"""Local saved-round access shared by MCP and Scope. No receiver or DSP writes."""
import csv
import json
import math
import os
from pathlib import Path

from .pid_policy import AXES, phase_from_readback
from .experiment import active_directory

ROOT = Path(__file__).resolve().parents[2]
CAPTURE_ROOT = ROOT / "integration/bearing_capture/live_runs"
POLICY_PATH = ROOT / "integration/dsh/pid_proposal_policy.json"


def capture_root(root=None):
    base = Path(root or os.environ.get("BEARING_CAPTURE_ROOT", CAPTURE_ROOT))
    active = active_directory(base)
    return active or base


def feedback_paths(root=None):
    base = Path(root or os.environ.get("BEARING_CAPTURE_ROOT", CAPTURE_ROOT))
    # An explicit root is available for offline inspection. Production readers
    # require the collector-created boundary and never scan unscoped history.
    if root is None and active_directory(base) is None:
        return []
    return sorted(capture_root(root).rglob("*_feedback.json"),
                  key=lambda p: (p.stat().st_mtime_ns, str(p)), reverse=True)


def _finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def read_feedback(path):
    path = Path(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("采集反馈格式错误")
    metrics = data.get("metrics")
    wave = data.get("waveform")
    if not isinstance(metrics, dict) or not isinstance(wave, list):
        raise ValueError("采集反馈缺少原始指标或减采样波形")
    phase_from_readback(data.get("pid"))
    for key in ("capture_id", "host_epoch", "capture_start_tick"):
        if type(data.get(key)) is not int:
            raise ValueError(f"采集反馈缺少轮次标识 {key}")
    last_time = -1.0
    for point in wave:
        if not isinstance(point, dict) or any(not _finite(point.get(k)) for k in
                ("t_s", "tick", "x1_um", "y1_um", "x2_um", "y2_um")):
            raise ValueError("采集反馈波形含缺失或无效字段")
        if point["t_s"] <= last_time:
            raise ValueError("采集反馈时间轴不递增")
        last_time = point["t_s"]
    window = metrics.get("window_seconds")
    rate = data.get("sample_rate_hz")
    count = metrics.get("expected_points")
    valid = bool(
        data.get("complete") is True and not data.get("issues")
        and data.get("end_reason") == "window_complete"
        and data.get("phase") == "simultaneous"
        and metrics.get("complete") is True and not metrics.get("issues")
        and all(metrics.get(k) == data[k] for k in ("capture_id", "host_epoch"))
        and type(count) is int and count > 0 and metrics.get("valid_points") == count
        and _finite(window) and abs(window - 2.0) < 1e-6
        and _finite(rate) and rate > 0 and abs(count / rate - window) < 1e-6
        and data.get("displacement_unit") == "um" and len(wave) >= 2
        and wave[0]["t_s"] == 0 and abs(wave[-1]["t_s"] - (count - 1) / rate) < 1e-6
        and all(isinstance(metrics.get("axis_metrics", {}).get(a), dict) for a in AXES))
    return {**data, "valid_for_tuning": valid, "feedback_file": str(path),
            "data_semantics": "已保存的实验轮次；不是实时状态；指标基于原始接收数据"}


def latest_feedback(root=None):
    """Never silently replace a failed newest round with older good data."""
    paths = feedback_paths(root)
    if not paths:
        raise ValueError("尚无采集反馈；请启动四轴采集器并完成人工使能采集")
    return read_feedback(paths[0])


def latest_valid_feedback(root=None):
    """Display-only fallback, explicitly labeled with its own round ID."""
    for path in feedback_paths(root):
        try:
            data = read_feedback(path)
        except (OSError, ValueError, TypeError):
            continue
        if data["valid_for_tuning"]:
            return data
    return None


def load_raw_plot(feedback):
    """Load all received points on a worker, never from the GUI timer thread."""
    path = Path(feedback["feedback_file"].removesuffix("_feedback.json") + "_raw.csv")
    times, columns = [], {axis: [] for axis in AXES}
    previous = None
    start = feedback["capture_start_tick"]
    rate = feedback["sample_rate_hz"]
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(line for line in stream if not line.startswith("#"))
        for row in rows:
            tick = int(row["pwm_cnt"])
            time = float(row["t_s"])
            if (int(row["capture_id"]) != feedback["capture_id"]
                    or int(row["capture_start_tick"]) != start
                    or (previous is not None and ((tick - previous) & 0xFFFFFFFF) != 1)
                    or not _finite(time) or abs(time - ((tick - start) & 0xFFFFFFFF) / rate) > 1e-8):
                raise ValueError("原始 CSV 的轮次、计数或时间轴不一致")
            if not times and tick != start:
                raise ValueError("原始 CSV 缺少起点")
            times.append(time)
            for axis in AXES:
                value = float(row[axis + "_um"])
                if not _finite(value):
                    raise ValueError("原始 CSV 含无效位移")
                columns[axis].append(value)
            previous = tick
    if len(times) != feedback["metrics"]["expected_points"]:
        raise ValueError("原始 CSV 点数与有效轮次不符")
    return {"times": times, "columns": columns, "raw_file": str(path)}


def latest_progress(root=None):
    if root is None and active_directory(Path(os.environ.get("BEARING_CAPTURE_ROOT", CAPTURE_ROOT))) is None:
        return None
    paths = sorted(capture_root(root).rglob("capture_progress.json"),
                   key=lambda p: p.stat().st_mtime_ns, reverse=True)
    return json.loads(paths[0].read_text(encoding="utf-8")) if paths else None


def _compact(data):
    # Explicit allowlist: the raw CSV and arbitrary extra fields never enter MCP.
    keys = ("experiment_id", "capture_id", "host_epoch", "capture_start_tick", "xy1_enable_tick",
            "xy2_enable_tick", "phase", "pid", "pid_source", "rotor_speed_hz",
            "sample_rate_hz", "displacement_unit", "unit_basis", "reference_um",
            "metrics", "complete", "end_reason", "issues", "waveform_method",
            "waveform", "valid_for_tuning", "feedback_file", "data_semantics")
    result = {key: data.get(key) for key in keys}
    wave = result["waveform"]
    if len(wave) > 501:
        from .analysis import select_indices
        indices = select_indices(len(wave), 501, lambda i, a: wave[i][a + "_um"])
        result["waveform"] = [wave[i] for i in indices]
        result["waveform_method"] = str(result["waveform_method"]) + "; host preview reduced to 501, metrics unchanged"
    result["waveform_points"] = len(result["waveform"])
    result["waveform_target_points"] = 501
    return result


def tuning_context(root=None, policy_path=POLICY_PATH):
    policy = json.loads(Path(policy_path).read_text(encoding="utf-8"))
    try:
        feedback = latest_feedback(root)
        capture = _compact(feedback)
    except (OSError, ValueError, TypeError) as exc:
        capture = {"valid_for_tuning": False, "reason": str(exc), "waveform": []}
    history = []
    for path in feedback_paths(root):
        if str(path) == capture.get("feedback_file"):
            continue
        try:
            old = read_feedback(path)
        except (OSError, ValueError, TypeError):
            continue
        if old["valid_for_tuning"]:
            history.append({k: old.get(k) for k in ("experiment_id", "capture_id", "host_epoch", "capture_start_tick",
                "pid", "metrics", "rotor_speed_hz", "unit_basis", "reference_um", "feedback_file")})
        if len(history) == 3:
            break
    return {"capture": capture, "history": history, "pid_policy": policy,
            "history_semantics": "最多三个先前有效轮次；比较前需核对工况、单位与PID；编号可跨进程重用"}
