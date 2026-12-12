import json
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def _scope_source(monkeypatch):
    path = Path(__file__).resolve().parents[1] / "source 1027.7z" / "Scope" / "show"
    monkeypatch.syspath_prepend(str(path))


@pytest.fixture(autouse=True)
def isolated_pid_ui(monkeypatch, tmp_path, qt_application):
    _scope_source(monkeypatch)
    import bearing_panel
    from integration.bearing_capture.pid_policy import NAMES
    values = {name: 0.01 for name in NAMES}
    monkeypatch.setattr(bearing_panel.BearingPanel, "_check_hardware_status", lambda self: None)
    monkeypatch.setattr(bearing_panel.BearingPanel, "_check_feedback", lambda self: None)
    original = bearing_panel.BearingPanel.__init__
    def init(self, *args, **kwargs):
        original(self, *args, **kwargs)
        self._verified_pid = dict(values)
    monkeypatch.setattr(bearing_panel.BearingPanel, "__init__", init)
    limits = tmp_path / "policy.json"
    limits.write_text(json.dumps({"max_delta_per_round": {a: {t: 1.0 for t in ("Kp", "Ki", "Kd")} for a in ("x1", "y1", "x2", "y2")}, "bounds": {a: {t: {"min": -10, "max": 10} for t in ("Kp", "Ki", "Kd")}
                                               for a in ("x1", "y1", "x2", "y2")}}))
    monkeypatch.setattr(bearing_panel, "POLICY_PATH", limits)


def _proposal():
    return {"suggested_pid": {
        axis: {"Kp": 0.01, "Ki": 0.02, "Kd": 0.00001}
        for axis in ("x1", "y1", "x2", "y2")
    }}


def test_proposal_requires_explicit_complete_advice(monkeypatch):
    _scope_source(monkeypatch)
    from pid_suggestion import parse_suggested_pid

    values = parse_suggested_pid(json.dumps(_proposal()))
    assert len(values) == 12
    assert values["pid_kP_x1"] == 0.01
    with pytest.raises(ValueError, match="suggested_pid"):
        parse_suggested_pid({"pid": values})
    incomplete = _proposal()
    del incomplete["suggested_pid"]["x2"]["Kd"]
    with pytest.raises(ValueError, match="pid_kD_x2"):
        parse_suggested_pid(incomplete)
    invalid = _proposal()
    invalid["suggested_pid"]["x1"]["Kp"] = float("nan")
    with pytest.raises(ValueError, match="pid_kP_x1"):
        parse_suggested_pid(invalid)

    fenced = "Here is the proposal:\n```json\n" + json.dumps(_proposal()) + "\n```"
    assert parse_suggested_pid(fenced) == values
    assert parse_suggested_pid("Proposed values: " + json.dumps(_proposal()) + " Review first.") == values
    with pytest.raises(ValueError, match="one suggested_pid JSON"):
        parse_suggested_pid("No structured proposal was provided")


def test_scope_prefill_does_not_send(monkeypatch):
    _scope_source(monkeypatch)
    from PySide6.QtWidgets import QApplication
    from bearing_panel import BearingPanel

    class Scope:
        class Signal:
            def connect(self, _callback):
                pass
        snapshot_accepted = Signal()
        snapshot_failed = Signal()

    app = QApplication.instance() or QApplication([])
    panel = BearingPanel(Scope())
    try:
        panel.prefill_pid_proposal(_proposal())
        assert panel.proposal_table.item(3, 2).text() == "1e-05"
        assert not panel.hardware_button.isEnabled()
        clipboard = QApplication.clipboard()
        updated = _proposal()
        updated["suggested_pid"]["y2"]["Kp"] = 0.031
        clipboard.setText("```json\n" + json.dumps(updated) + "\n```")
        app.processEvents()
        assert panel.proposal_table.item(3, 0).text() == "0.031"
        clipboard.setText(json.dumps({"pid": updated["suggested_pid"]}))
        app.processEvents()
        assert panel.proposal_table.item(3, 0).text() == "0.031"
        response = {**updated, "host_epoch": 1, "capture_id": 5,
                    "rationale": "离线测试", "uncertainties": []}
        panel._proposal_results.put((True, {"proposal": response}))
        panel._poll_model_proposal()
        assert "轮次 1/5 已自动预填" in panel.model_status.text()
        assert "离线测试" in panel.model_analysis.toPlainText()
        panel._proposal_results.put((False, "模型未给出建议"))
        panel._poll_model_proposal()
        assert panel.proposal_table.item(3, 0).text() == "0.031"
        assert not panel.hardware_button.isEnabled()
    finally:
        panel.close()
        app.processEvents()


def test_offline_demo_prefill_and_local_batch_readback(monkeypatch):
    _scope_source(monkeypatch)
    from PySide6.QtWidgets import QApplication
    from bearing_panel import BearingPanel

    class Scope:
        class Signal:
            def connect(self, _callback):
                pass
        snapshot_accepted = Signal()
        snapshot_failed = Signal()

    app = QApplication.instance() or QApplication([])
    panel = BearingPanel(Scope())
    try:
        proposal = {
            "capture_id": 0, "host_epoch": 0, "capture_start_tick": 0,
            "rationale": "离线合成测试值，非设备建议",
            "uncertainties": ["未连接台架"],
            "suggested_pid": {
                axis: {term: 1.1 for term in ("Kp", "Ki", "Kd")}
                for axis in ("x1", "y1", "x2", "y2")
            },
        }
        panel._proposal_results.put((True, {
            "proposal": proposal, "status": "offline_demo_not_sent"
        }))
        panel._poll_model_proposal()
        assert panel.proposal_table.item(3, 2).text() == "1.1"
        assert "离线演示" in panel.model_status.text()
        assert not panel.hardware_button.isEnabled()
        before = panel.pid.read("X1")
        panel.proposal_table.item(2, 1).setText("nan")
        panel.simulate_all_pid_write()
        assert panel.pid.read("X1") == before
        panel.proposal_table.item(2, 1).setText("1.1")
        panel.simulate_all_pid_write()
        assert all(panel.pid.read(axis) == (1.1, 1.1, 1.1)
                   for axis in ("X1", "Y1", "X2", "Y2"))
        assert "DSP 参数未改变" in panel.pid_status.text()
    finally:
        panel.close()
        app.processEvents()


def test_scope_batch_button_uses_linker_bridge_after_confirmation(monkeypatch):
    _scope_source(monkeypatch)
    import time
    from PySide6.QtWidgets import QApplication, QMessageBox
    import bearing_panel
    from bearing_panel import BearingPanel
    from pid_suggestion import parse_suggested_pid

    class Scope:
        class Signal:
            def connect(self, _callback):
                pass
        snapshot_accepted = Signal()
        snapshot_failed = Signal()

    app = QApplication.instance() or QApplication([])
    panel = BearingPanel(Scope())
    sent = []

    def fake_apply(proposal):
        sent.append(proposal)
        values = parse_suggested_pid({"suggested_pid": proposal})
        return {"status": "verified", "before": values, "readback": values}

    try:
        monkeypatch.setattr(bearing_panel, "apply_device_pid", fake_apply)
        monkeypatch.setattr(QMessageBox, "question", lambda *_args: QMessageBox.StandardButton.Yes)
        panel.prefill_pid_proposal(_proposal())
        panel._hardware_status_results.put({"ready": True, "readback": {"verified": True, "pid": panel._verified_pid}})
        panel._poll_hardware_status()
        assert panel.hardware_button.isEnabled()
        panel._proposal_origin = "offline_demo"
        panel._update_hardware_button()
        assert not panel.hardware_button.isEnabled()
        panel._proposal_origin = "manual"
        panel._update_hardware_button()
        panel.start_hardware_write()
        for _ in range(100):
            if not panel._hardware_results.empty():
                break
            time.sleep(0.01)
        panel._poll_hardware_result()
        assert len(sent) == 1 and len(parse_suggested_pid({"suggested_pid": sent[0]})) == 12
        assert "逐项独立回读一致" in panel.proposal_status.text()
        assert "DSP 独立回读" in panel.current_label.text()
    finally:
        panel.close()
        app.processEvents()


def test_default_model_instruction_prefills_without_manual_pid_values(monkeypatch):
    _scope_source(monkeypatch)
    import time
    from PySide6.QtWidgets import QApplication
    import bearing_panel
    from bearing_panel import BearingPanel

    class Scope:
        class Signal:
            def connect(self, _callback):
                pass
        snapshot_accepted = Signal()
        snapshot_failed = Signal()

    app = QApplication.instance() or QApplication([])
    panel = BearingPanel(Scope())
    instructions = []

    def fake_model(instruction):
        instructions.append(instruction)
        return {"proposal": {**_proposal(), "host_epoch": 1, "capture_id": 5,
                             "rationale": "synthetic test", "uncertainties": []},
                "status": "unapproved_not_sent"}

    try:
        monkeypatch.setattr(bearing_panel, "generate_model_proposal", fake_model)
        assert all(panel.proposal_table.item(row, column) is None
                   for row in range(4) for column in range(3))
        panel.start_model_proposal()
        for _ in range(100):
            if not panel._proposal_results.empty():
                break
            time.sleep(0.01)
        panel._poll_model_proposal()
        assert instructions and "Kp/Ki" in instructions[0]
        assert panel.proposal_table.item(3, 2).text() == "1e-05"
        assert panel._proposal_origin == "real"
    finally:
        panel.close()
        app.processEvents()
