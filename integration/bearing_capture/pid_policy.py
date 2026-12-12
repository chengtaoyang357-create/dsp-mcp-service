"""Phase-aware bounds shared by Scope and Linker's write preflight."""
import math
import struct

AXES = ("x1", "y1", "x2", "y2")
TERMS = ("P", "I", "D")
NAMES = tuple(f"pid_k{t}_{a}" for a in AXES for t in TERMS)


def phase_from_readback(values):
    if not isinstance(values, dict) or any(
        type(values.get(k)) not in (int, float) or not math.isfinite(values[k]) for k in NAMES
    ):
        raise ValueError("需要四轴 12 项完整且有限的独立回读")
    return "initialization" if all(values[k] == 0 for k in NAMES) else "adjustment"


def validate_phase(policy, values, phase):
    if phase not in ("initialization", "adjustment"):
        raise ValueError("PID 阶段未知，先读取当前 12 项 PID")
    if not isinstance(policy, dict) or policy.get("mode") == "offline_demo":
        raise ValueError("真实 PID 范围缺失或属于离线演示")
    bounds = phase_bounds(policy, phase)
    phase_from_readback(values)  # Check all 12 numbers, including unbounded Kd.
    for axis in AXES:
        for term in TERMS:
            limit = bounds[axis].get(f"K{term.lower()}")
            if limit is None:
                continue
            value = values[f"pid_k{term}_{axis}"]
            if not limit["min"] <= value <= limit["max"]:
                raise ValueError(f"{phase}: {axis}.K{term.lower()} 超出范围")
    return phase


def phase_bounds(policy, phase):
    """Validate configuration separately from proposed values."""
    if phase not in ("initialization", "adjustment"):
        raise ValueError("PID 阶段未知")
    if not isinstance(policy, dict) or policy.get("mode") == "offline_demo":
        raise ValueError("真实 PID 范围缺失或属于离线演示")
    bounds = policy.get("initial_bounds" if phase == "initialization" else "bounds")
    if not isinstance(bounds, dict):
        raise ValueError(f"{phase}: 缺少范围")
    for axis in AXES:
        row = bounds.get(axis)
        if not isinstance(row, dict):
            raise ValueError(f"{phase}: {axis} 范围缺失")
        for term in TERMS:
            limit = row.get(f"K{term.lower()}")
            if phase == "adjustment" and term == "D" and limit is None and not policy.get("require_kd_bounds"):
                continue  # Preserve the existing adjustment policy's unbounded Kd.
            if not isinstance(limit, dict) or any(
                type(limit.get(k)) not in (int, float) or not math.isfinite(limit[k]) for k in ("min", "max")
            ):
                raise ValueError(f"{phase}: {axis}.K{term.lower()} 上下限待确认")
            if limit["min"] > limit["max"]:
                raise ValueError(f"{axis}.K{term.lower()} 上下限颠倒")
    return bounds


def validate_step_limits(policy):
    limits = policy.get("max_delta_per_round", {})
    for axis in AXES:
        for term in TERMS:
            label = f"K{term.lower()}"
            limit = limits.get(axis, {}).get(label)
            if type(limit) not in (int, float) or not math.isfinite(limit) or limit < 0:
                raise ValueError(f"{axis}.{label} 单轮最大改变量待确认")
    return limits


def validate_step(policy, values, baseline):
    """Compare every term to independently read actual gains, before any write."""
    phase_from_readback(baseline)
    phase = phase_from_readback(baseline)
    if policy.get("initial_pid_source") == "operator" and phase == "initialization":
        raise ValueError("本次实验首组 PID 由操作者提供；请人工设置并采集首轮")
    validate_phase(policy, values, phase)
    changes = {}
    limits = validate_step_limits(policy)
    for axis in AXES:
        for term in TERMS:
            label = f"K{term.lower()}"
            name = f"pid_k{term}_{axis}"
            limit = limits.get(axis, {}).get(label)
            if type(limit) not in (int, float) or not math.isfinite(limit) or limit < 0:
                raise ValueError(f"{axis}.{label} 单轮最大改变量待确认")
            # Compare the exact float32 values that will reach DSP.
            old, new = (struct.unpack('<f', struct.pack('<f', v))[0]
                        for v in (baseline[name], values[name]))
            delta = new - old
            tolerance = max(abs(new), abs(old), abs(limit)) * 2**-22
            if (limit == 0 and delta != 0) or abs(delta) > limit + tolerance:
                raise ValueError(f"{axis}.{label} 单轮改变量 {delta:g} 超过 {limit:g}")
            changes[name] = {"old": old, "new": new, "delta": delta,
                             "percent": 100 * delta / abs(old) if old else None}
    if policy.get("require_current_capture"):
        from .host_feedback import latest_feedback
        round_data = latest_feedback()
        if not round_data["valid_for_tuning"]:
            raise ValueError("本次最新采集无效，请人工补采")
        for name in NAMES:
            if struct.pack('<f', baseline[name]) != struct.pack('<f', round_data['pid'][name]):
                raise ValueError("当前 PID 与本次最新轮次实际 PID 不一致，请先采集")
    return changes
