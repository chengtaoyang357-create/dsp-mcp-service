"""Offline checks for the read-only DSH to Scope PID proposal handoff."""

import json
from pathlib import Path

import pytest


@pytest.fixture
def model(monkeypatch):
    source = Path(__file__).resolve().parents[1] / "source 1027.7z" / "Scope" / "show"
    monkeypatch.syspath_prepend(str(source))
    import pid_model
    return pid_model


def feedback():
    axes = ("x1", "y1", "x2", "y2")
    terms = ("P", "I", "D")
    return {
        "capture_id": 7, "host_epoch": 2, "capture_start_tick": 100,
        "complete": True, "issues": [], "end_reason": "window_complete",
        "phase": "simultaneous",
        "sample_rate_hz": 1.0,
        "displacement_unit": "um", "pid": {
            f"pid_k{term}_{axis}": 1.0 for axis in axes for term in terms
        },
        "metrics": {"complete": True, "capture_id": 7, "host_epoch": 2, "window_seconds": 2.0,
                    "valid_points": 2, "expected_points": 2},
        "waveform": [
            {"t_s": time, "tick": tick, **{f"{axis}_um": 0.0 for axis in axes}}
            for time, tick in ((0.0, 100), (1.0, 101))
        ],
    }


def policy():
    return {
        "max_delta_per_round": {a: {t: 2.0 for t in ("Kp", "Ki", "Kd")} for a in ("x1", "y1", "x2", "y2")},
        "bounds": {
            axis: {f"K{term.lower()}": {"min": 0.5, "max": 1.5}
                   for term in ("P", "I")}
            for axis in ("x1", "y1", "x2", "y2")
        },
    }


def reply():
    return {
        "capture_id": 7, "host_epoch": 2, "capture_start_tick": 100,
        "rationale": "offline test", "uncertainties": ["offline only"],
        "suggested_pid": {
            axis: {f"K{term.lower()}": 1.1 for term in ("P", "I", "D")}
            for axis in ("x1", "y1", "x2", "y2")
        },
    }


def test_rejects_newer_incomplete_capture_and_missing_policy(model, tmp_path):
    complete = tmp_path / "capture_1_feedback.json"
    complete.write_text(json.dumps(feedback()), encoding="utf-8")
    latest = tmp_path / "capture_2_feedback.json"
    invalid = feedback()
    invalid["issues"] = ["missing_start"]
    latest.write_text(json.dumps(invalid), encoding="utf-8")
    with pytest.raises(ValueError, match="不完整"):
        model.latest_complete_feedback(tmp_path)
    latest.unlink()
    path, _ = model.latest_complete_feedback(tmp_path)
    assert path == complete
    with pytest.raises(ValueError, match="bounds"):
        model.validate_policy({})


def test_model_proposal_is_bound_to_capture_and_kp_ki_ranges(model, tmp_path):
    capture = tmp_path / "capture_7_feedback.json"
    capture.write_text(json.dumps(feedback()), encoding="utf-8")
    limits = tmp_path / "policy.json"
    limits.write_text(json.dumps(policy()), encoding="utf-8")
    seen = []

    def fake_model(prompt):
        seen.append(prompt)
        return json.dumps(reply())

    result = model.generate_model_proposal("检查四轴", feedback_path=capture,
                                           policy_path=limits, runner=fake_model)
    assert result["status"] == "unapproved_not_sent"
    assert result["proposal"]["suggested_pid"]["x1"]["Kp"] == 1.1
    assert len(seen) == 1 and "完整采集反馈" in seen[0]
    assert "检查四轴" in seen[0]

    stale = reply()
    stale["capture_id"] = 6
    with pytest.raises(ValueError, match="capture_id"):
        model.validate_model_reply(stale, feedback(), policy()["bounds"])
    too_large = reply()
    too_large["suggested_pid"]["y2"]["Ki"] = 1.6
    with pytest.raises(ValueError, match="Kp/Ki 范围"):
        model.validate_model_reply(too_large, feedback(), policy()["bounds"])
    kd_unbounded = reply()
    kd_unbounded["suggested_pid"]["y2"]["Kd"] = 1.6
    assert model.validate_model_reply(kd_unbounded, feedback(), policy()["bounds"]) == kd_unbounded
    with pytest.raises(ValueError, match="证据不足"):
        model.validate_model_reply('{"status":"insufficient_evidence","missing":["control model"]}',
                                   feedback(), policy()["bounds"])


def test_invalid_feedback_does_not_call_model(model, tmp_path):
    capture = tmp_path / "capture_7_feedback.json"
    invalid = feedback()
    invalid["metrics"]["valid_points"] = 1
    capture.write_text(json.dumps(invalid), encoding="utf-8")
    limits = tmp_path / "policy.json"
    limits.write_text(json.dumps(policy()), encoding="utf-8")

    def unexpected(_prompt):
        raise AssertionError("model must not run for an incomplete capture")

    with pytest.raises(ValueError, match="点数不完整"):
        model.generate_model_proposal("检查", feedback_path=capture,
                                      policy_path=limits, runner=unexpected)


def test_offline_demo_is_synthetic_and_does_not_use_real_policy(model, monkeypatch):
    monkeypatch.setattr(model, "latest_complete_feedback",
                        lambda: (_ for _ in ()).throw(AssertionError("real capture accessed")))
    seen = []

    def fake_model(prompt):
        seen.append(prompt)
        return json.dumps({
            "capture_id": 0, "host_epoch": 0, "capture_start_tick": 0,
            "rationale": "离线合成测试值，非设备建议",
            "uncertainties": ["没有真实设备数据"],
            "suggested_pid": {
                axis: {term: 1.1 for term in ("Kp", "Ki", "Kd")}
                for axis in ("x1", "y1", "x2", "y2")
            },
        })

    result = model.generate_offline_demo_proposal("验证预填", runner=fake_model)
    assert result["status"] == "offline_demo_not_sent"
    assert result["feedback_path"] is None
    assert result["proposal"]["suggested_pid"]["y2"]["Kd"] == 1.1
    assert len(seen) == 1 and "synthetic_offline_demo" in seen[0]
    assert "验证预填" in seen[0]
    with pytest.raises(ValueError, match="离线演示约束"):
        model.validate_policy({"mode": "offline_demo"})


def test_model_rejects_complete_but_wrong_timebase(model):
    wrong = feedback()
    wrong["sample_rate_hz"] = 20000
    with pytest.raises(ValueError, match="2秒"):
        model.validate_feedback(wrong)
