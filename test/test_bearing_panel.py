import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def test_scope_bearing_tab_is_offline_and_write_disabled(monkeypatch, qt_application):
    from PySide6.QtWidgets import QApplication

    source_dir = (Path(__file__).resolve().parents[1] / "source 1027.7z" /
                  "Scope" / "show")
    monkeypatch.syspath_prepend(str(source_dir))
    from bearing_panel import BearingPanel
    monkeypatch.setattr(BearingPanel, "_check_hardware_status", lambda self: None)
    monkeypatch.setattr(BearingPanel, "_check_feedback", lambda self: None)
    from Log_scope import Log_scope
    from oscilloscope3 import MCPPollingWorker

    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(MCPPollingWorker, "start", lambda self: None)
    window = Log_scope({"source": "mcp", "capture_seconds": 2.0})
    try:
        panel = window.bearing_panel
        assert panel.session.timer.state == "unknown"
        assert panel.session.capture.status == "idle"
        assert not panel.hardware_button.isEnabled()
        assert window.scope.mcp_worker._max_samples == 1000
        assert "非设备回读" in panel.current_label.text()
        panel.inputs[0].setText("nan")
        panel.simulate_pid_write()
        assert "无效" in panel.pid_status.text()
        panel.inputs[0].setText("0.035")
        panel.simulate_pid_write()
        assert "未发送任何设备命令" in panel.pid_status.text()
        panel.observe_verified_enable(False, source="offline_test", counter=9)
        panel.observe_verified_enable(True, source="offline_test", counter=9)
        assert window.scope.mcp_worker._max_samples == 5000
        panel.on_scope_snapshot({
            "received_at": "2026-11-10T00:00:01Z",
            "columns": {"pwm_cnt": [10, 11], **{
                name: [float(index), float(index + 1)]
                for index, name in enumerate(("disp_x1", "disp_y1", "disp_x2",
                                               "disp_y2", "disp_z"))
            }},
        })
        assert len(panel.session.capture.rows) == 2
        panel.review_capture()
        assert len(panel.review_plots) == 5
        panel.observe_verified_enable(False, source="offline_test", counter=11)
        assert window.scope.mcp_worker._max_samples == 1000
    finally:
        window.close()
        app.processEvents()
