"""Read-only bearing status and offline PID trial tab for the existing Scope."""

from queue import Empty, Queue
import threading

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QFileDialog, QFormLayout, QGroupBox,
                               QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPlainTextEdit,
                               QPushButton, QScrollArea, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)
import pyqtgraph as pg

from bearing_session import BearingSession, CHANNELS, PIDOfflineStore
from pid_model import (POLICY_PATH, generate_model_proposal,
                       generate_offline_demo_proposal)
from pid_suggestion import AXES, TERMS, parse_suggested_pid
from pid_bridge_client import BridgeError, apply as apply_device_pid, status as pid_bridge_status


class BearingPanel(QWidget):
    def __init__(self, scope, duration_seconds=2.0, sample_rate_hz=20000,
                 parent=None):
        super().__init__(parent)
        self.scope = scope
        self.session = BearingSession(sample_rate_hz=sample_rate_hz,
                                      duration_seconds=duration_seconds)
        self.pid = PIDOfflineStore()
        self._proposal_results = Queue()
        self._proposal_running = False
        self._hardware_results = Queue()
        self._hardware_status_results = Queue()
        self._hardware_status_running = False
        self._hardware_request_running = False
        self._hardware_ready = False
        self._proposal_origin = None
        self._device_pid = {}
        self._linker_map_path = None
        self._build_ui()
        QApplication.clipboard().dataChanged.connect(self._maybe_prefill_clipboard)
        scope.snapshot_accepted.connect(self.on_scope_snapshot)
        scope.snapshot_failed.connect(self.on_scope_error)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_status)
        self.timer.timeout.connect(self._poll_model_proposal)
        self.timer.timeout.connect(self._poll_hardware_status)
        self.timer.timeout.connect(self._poll_hardware_result)
        self.timer.start(100)
        self.hardware_timer = QTimer(self)
        self.hardware_timer.timeout.connect(self._check_hardware_status)
        self.hardware_timer.start(3000)
        self._check_hardware_status()

    def _build_ui(self):
        outer = QVBoxLayout(self)
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        content = QWidget(scroll)
        layout = QVBoxLayout(content)
        scroll.setWidget(content)
        outer.addWidget(scroll)
        self.enable_label = QLabel("实际使能状态：未验证（当前 UDP 包无反馈字段）")
        self.elapsed_label = QLabel("运行时间：--（未检测到可信使能转换）")
        self.event_label = QLabel("最近事件：无")
        self.capture_label = QLabel("2.0 秒采集：待可信使能反馈；当前不会自动触发")
        for label in (self.enable_label, self.elapsed_label,
                      self.event_label, self.capture_label):
            label.setWordWrap(True)
            layout.addWidget(label)

        actions = QHBoxLayout()
        self.save_button = QPushButton("保存本次采集 CSV")
        self.save_button.setEnabled(False)
        self.save_button.clicked.connect(self.save_capture)
        self.review_button = QPushButton("回看本次采集")
        self.review_button.setEnabled(False)
        self.review_button.clicked.connect(self.review_capture)
        actions.addWidget(self.save_button)
        actions.addWidget(self.review_button)
        layout.addLayout(actions)

        group = QGroupBox("位置环 PID（设备回读 / 离线模拟）")
        form = QFormLayout(group)
        self.channel_box = QComboBox()
        self.channel_box.addItems(self.pid.values)
        self.channel_box.currentTextChanged.connect(self.refresh_pid)
        form.addRow("通道", self.channel_box)
        self.current_label = QLabel()
        form.addRow("当前显示", self.current_label)
        self.inputs = [QLineEdit() for _ in range(3)]
        for name, field in zip(("Kp", "Ki", "Kd"), self.inputs):
            form.addRow(name, field)
        self.compare_label = QLabel("修改前后：尚无离线修改")
        self.compare_label.setWordWrap(True)
        form.addRow("对比", self.compare_label)
        buttons = QHBoxLayout()
        self.refresh_button = QPushButton("刷新离线值")
        self.refresh_button.clicked.connect(self.refresh_pid)
        self.simulate_button = QPushButton("模拟写入并回读")
        self.simulate_button.clicked.connect(self.simulate_pid_write)
        self.hardware_button = QPushButton("真实设备写入（禁用）")
        self.hardware_button.setEnabled(False)
        buttons.addWidget(self.refresh_button)
        buttons.addWidget(self.simulate_button)
        form.addRow(buttons)
        self.pid_status = QLabel("设备参数回读：未接入。此页仅显示固件源码默认值。")
        self.pid_status.setWordWrap(True)
        form.addRow(self.pid_status)
        layout.addWidget(group)

        proposal_group = QGroupBox("四轴 PID 建议值（仅本机预填）")
        proposal_layout = QVBoxLayout(proposal_group)
        self.proposal_table = QTableWidget(len(AXES), len(TERMS), self)
        self.proposal_table.setVerticalHeaderLabels([axis.upper() for axis in AXES])
        self.proposal_table.setHorizontalHeaderLabels([f"K{term.lower()}" for term in TERMS])
        self.proposal_table.itemChanged.connect(self._update_hardware_button)
        proposal_layout.addWidget(self.proposal_table)
        self.load_proposal_button = QPushButton("从本机 JSON 预填四轴建议值")
        self.load_proposal_button.clicked.connect(self.load_pid_proposal)
        proposal_layout.addWidget(self.load_proposal_button)
        self.paste_proposal_button = QPushButton("从剪贴板预填四轴建议值")
        self.paste_proposal_button.clicked.connect(self.paste_pid_proposal)
        proposal_layout.addWidget(self.paste_proposal_button)
        self.auto_prefill_box = QCheckBox("复制 DSH 建议 JSON 后自动预填（不发送）")
        self.auto_prefill_box.setChecked(True)
        proposal_layout.addWidget(self.auto_prefill_box)
        self.model_instruction = QPlainTextEdit(self)
        self.model_instruction.setPlaceholderText("给 DSH 模型的本轮分析指令")
        self.model_instruction.setPlainText(
            "分析最近一轮完整的 2 秒四轴起始响应；在 Kp/Ki 范围内提出一次待人工审核的四轴 PID 候选，说明依据与不确定性。"
        )
        self.model_instruction.setMaximumHeight(68)
        proposal_layout.addWidget(self.model_instruction)
        self.model_button = QPushButton("让 DSH 分析最近完整采集并自动预填")
        self.model_button.clicked.connect(self.start_model_proposal)
        proposal_layout.addWidget(self.model_button)
        self.demo_button = QPushButton("断电离线演示：让 DSH 生成合成测试值并预填")
        self.demo_button.clicked.connect(self.start_offline_demo)
        proposal_layout.addWidget(self.demo_button)
        self.simulate_all_button = QPushButton("离线模拟应用四轴建议并回读（不发送 DSP）")
        self.simulate_all_button.clicked.connect(self.simulate_all_pid_write)
        proposal_layout.addWidget(self.simulate_all_button)
        self.model_status = QLabel("模型建议仅需在 integration/dsh/pid_proposal_policy.json 填写四轴 Kp/Ki 上下限")
        self.model_status.setToolTip(str(POLICY_PATH))
        self.model_status.setWordWrap(True)
        self.model_status.setTextInteractionFlags(Qt.TextSelectableByMouse)
        proposal_layout.addWidget(self.model_status)
        self.model_analysis = QPlainTextEdit(self)
        self.model_analysis.setReadOnly(True)
        self.model_analysis.setPlaceholderText("模型分析及建议依据将在此显示")
        self.model_analysis.setMaximumHeight(100)
        proposal_layout.addWidget(self.model_analysis)
        self.proposal_status = QLabel(
            "仅接受 suggested_pid 中完整的 12 个数值；采集反馈中的 pid 是实测快照，不是建议。"
        )
        self.proposal_status.setWordWrap(True)
        proposal_layout.addWidget(self.proposal_status)
        self.hardware_button.setText("一键写入四轴 PID 并逐项回读")
        self.hardware_button.setToolTip("需 Linker 在线、实测 v2、Kp/Ki 上下限、位置环失能及人工确认")
        self.hardware_button.clicked.connect(self.start_hardware_write)
        proposal_layout.addWidget(self.hardware_button)
        self.hardware_status = QLabel("真实写入条件检查中；未满足时按钮保持禁用。")
        self.hardware_status.setWordWrap(True)
        proposal_layout.addWidget(self.hardware_status)
        layout.addWidget(proposal_group)

        self.review_widget = pg.GraphicsLayoutWidget(self)
        self.review_widget.setVisible(False)
        self.review_plots = []
        layout.addWidget(self.review_widget)
        self.refresh_pid()
        layout.addStretch()

    def prefill_pid_proposal(self, document):
        """Populate four-axis inputs without sending any device command."""
        values = parse_suggested_pid(document)
        for row, axis in enumerate(AXES):
            for column, term in enumerate(TERMS):
                self.proposal_table.setItem(
                    row, column,
                    QTableWidgetItem(format(values[f"pid_k{term}_{axis}"], ".9g")),
                )
        self.proposal_status.setText("已预填四轴共 12 个建议值；尚未发送到 DSP。")
        self._proposal_origin = "manual"
        self._update_hardware_button()
        return values

    def load_pid_proposal(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "读取本机 PID 建议 JSON", "", "JSON (*.json)"
        )
        if not path:
            return
        try:
            with open(path, encoding="utf-8") as stream:
                document = stream.read()
            self.prefill_pid_proposal(document)
        except (OSError, ValueError, TypeError) as error:
            self.proposal_status.setText(f"建议值未载入：{error}")

    def paste_pid_proposal(self):
        try:
            self.prefill_pid_proposal(QApplication.clipboard().text())
        except (ValueError, TypeError) as error:
            self.proposal_status.setText(f"建议值未载入：{error}")

    def _maybe_prefill_clipboard(self):
        if not self.auto_prefill_box.isChecked():
            return
        content = QApplication.clipboard().text()
        if "suggested_pid" not in content:
            return
        try:
            self.prefill_pid_proposal(content)
        except (ValueError, TypeError):
            # Unrelated or incomplete clipboard contents must not replace a
            # previously reviewed proposal or interrupt the live scope.
            return

    def start_model_proposal(self):
        """Run the real-capture proposal path away from the GUI event loop."""
        self._start_model_request(demo=False)

    def start_offline_demo(self):
        """Use synthetic test data, never the real capture or policy."""
        self._start_model_request(demo=True)

    def _start_model_request(self, *, demo):
        if self._proposal_running:
            return
        instruction = ("验证断电离线四轴 12 项预填" if demo
                       else self.model_instruction.toPlainText().strip())
        if not instruction:
            self.model_status.setText("请先填写给模型的分析指令")
            return
        self._proposal_running = True
        self.model_button.setEnabled(False)
        self.demo_button.setEnabled(False)
        self.model_status.setText(
            "离线演示：正在使用无量纲合成测试值调用 DSH，不读取台架、不发送 DSP。"
            if demo else "正在读取最近完整采集并调用 DSH；现有波形继续显示。"
        )

        def work():
            try:
                result = (generate_offline_demo_proposal(instruction) if demo
                          else generate_model_proposal(instruction))
                self._proposal_results.put((True, result))
            except (OSError, ValueError, RuntimeError, TypeError) as error:
                self._proposal_results.put((False, str(error)))

        threading.Thread(target=work, name="dsh-pid-proposal", daemon=True).start()

    def _poll_model_proposal(self):
        try:
            success, result = self._proposal_results.get_nowait()
        except Empty:
            return
        self._proposal_running = False
        self.model_button.setEnabled(True)
        self.demo_button.setEnabled(True)
        if not success:
            self.model_status.setText(f"未生成数值建议：{result}；原有预填值未变。")
            return
        try:
            self.prefill_pid_proposal(result["proposal"])
        except (ValueError, TypeError) as error:
            self.model_status.setText(f"模型输出校验失败：{error}；原有预填值未变。")
            return
        proposal = result["proposal"]
        if result.get("status") == "offline_demo_not_sent":
            self._proposal_origin = "offline_demo"
            self._update_hardware_button()
            self.model_status.setText(
                "离线演示：12 项合成测试值已自动预填；不是磁轴承参数建议，未发送 DSP。"
            )
            self.proposal_status.setText("离线合成测试值，非设备建议；未发送 DSP。")
            self.model_analysis.setPlainText(
                str(proposal.get("rationale", "")) + "\n" +
                "不确定性：" + "；".join(str(item) for item in proposal.get("uncertainties", []))
            )
            return
        self._proposal_origin = "real"
        self._update_hardware_button()
        self.model_status.setText(
            f"轮次 {proposal['host_epoch']}/{proposal['capture_id']} 已自动预填；"
            "待人工审核，未发送到 DSP。"
        )
        self.model_analysis.setPlainText(
            str(proposal.get("rationale", "")) + "\n" +
            "不确定性：" + "；".join(str(item) for item in proposal.get("uncertainties", []))
        )

    def refresh_pid(self, *_):
        channel = self.channel_box.currentText()
        device_values = self._device_pid.get(channel)
        values = device_values if device_values is not None else self.pid.read(channel)
        self.current_label.setText(" / ".join(f"{value:.8g}" for value in values)
                                   + ("（DSP 独立回读）" if device_values is not None
                                      else "（离线值，非设备回读）"))
        for field, value in zip(self.inputs, values):
            field.setText(f"{value:.8g}")

    def simulate_pid_write(self):
        try:
            result = self.pid.simulate_write(
                self.channel_box.currentText(), [field.text() for field in self.inputs]
            )
        except (TypeError, ValueError, OverflowError) as error:
            self.pid_status.setText(f"离线输入无效：{error}")
            return
        self.compare_label.setText(
            f"{result['before']} → {result['after']}；回读 {result['readback']}"
        )
        self.pid_status.setText(
            "离线模拟成功，回读一致。未发送任何设备命令。"
            if result["consistent"] else "离线模拟回读不一致"
        )
        self.refresh_pid()

    def _check_hardware_status(self):
        if self._hardware_status_running or self._hardware_request_running:
            return
        self._hardware_status_running = True

        def work():
            try:
                self._hardware_status_results.put(pid_bridge_status())
            except Exception as error:
                self._hardware_status_results.put({"ready": False, "reason": str(error)})

        threading.Thread(target=work, name="linker-pid-status", daemon=True).start()

    def _poll_hardware_status(self):
        try:
            result = self._hardware_status_results.get_nowait()
        except Empty:
            return
        self._hardware_status_running = False
        self._hardware_ready = result.get("ready") is True
        self._linker_map_path = result.get("map_path") if self._hardware_ready else None
        self.hardware_status.setText(
            f"Linker PID {result.get('linker_pid')} 写入条件就绪；map: {self._linker_map_path}。"
            "点击写入仍会核对失能状态、范围和回读。"
            if self._hardware_ready else f"真实写入禁用：{result.get('reason', '未知原因')}"
        )
        self._update_hardware_button()

    def _update_hardware_button(self, *_):
        complete = all(self.proposal_table.item(row, column) is not None
                       for row in range(len(AXES)) for column in range(len(TERMS)))
        self.hardware_button.setEnabled(
            self._hardware_ready and complete and
            self._proposal_origin != "offline_demo" and not self._hardware_request_running
        )

    def start_hardware_write(self):
        if not self.hardware_button.isEnabled() or self._hardware_request_running:
            return
        try:
            proposal = {
                axis: {f"K{term.lower()}": float(self.proposal_table.item(row, column).text())
                       for column, term in enumerate(TERMS)}
                for row, axis in enumerate(AXES)
            }
            parse_suggested_pid({"suggested_pid": proposal})
        except (TypeError, ValueError, AttributeError) as error:
            self.hardware_status.setText(f"四轴 PID 输入无效：{error}")
            return
        summary = "\n".join(
            f"{axis.upper()}: Kp={values['Kp']:.9g}, Ki={values['Ki']:.9g}, Kd={values['Kd']:.9g}"
            for axis, values in proposal.items()
        )
        answer = QMessageBox.question(
            self, "确认写入 DSP 四轴位置环 PID",
            f"请核对芯片已加载镜像与 Linker 当前 map 一致：\n{self._linker_map_path}\n"
            "并确认当前允许调参状态。"
            "Linker 将在位置环失能时逐项写入并独立回读；Kp/Ki 按配置上下限核对，Kd 不设范围。"
            "失败会在状态允许时尝试回退。\n\n"
            + summary + "\n\n确认发送到真实 DSP？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        self._hardware_request_running = True
        self._update_hardware_button()
        self.hardware_status.setText("Linker 正在逐项写入并回读；请勿关闭 Linker。")

        def work():
            try:
                self._hardware_results.put((True, apply_device_pid(proposal)))
            except BridgeError as error:
                self._hardware_results.put((False, {"error": str(error), "report": error.report}))
            except Exception as error:
                self._hardware_results.put((False, {"error": str(error), "report": {}}))

        threading.Thread(target=work, name="linker-pid-write", daemon=True).start()

    def _poll_hardware_result(self):
        try:
            success, result = self._hardware_results.get_nowait()
        except Empty:
            return
        self._hardware_request_running = False
        self._hardware_ready = False  # force a fresh Linker status check
        self._update_hardware_button()
        if not success:
            report = result.get("report", {})
            self.hardware_status.setText(
                f"DSP 写入未完成：{result['error']}；已写 {len(report.get('written', []))}/12 项；"
                f"回退结果 {report.get('rollback', {})}；"
                f"{report.get('rollback_error', '')}。请人工核对全部 PID。"
            )
            self._check_hardware_status()
            return
        readback = result.get("readback", {})
        if result.get("status") != "verified" or len(readback) != 12:
            self.hardware_status.setText("Linker 未返回完整 12 项独立回读；请人工核对 DSP。")
            self._check_hardware_status()
            return
        self._device_pid = {
            axis.upper(): tuple(readback[f"pid_k{term}_{axis}"] for term in TERMS)
            for axis in AXES
        }
        self.refresh_pid()
        self.hardware_status.setText("四轴 12 项已由 Linker 写入 DSP，并逐项独立回读一致。")
        self.compare_label.setText(
            "；".join(f"{axis.upper()}: " +
                     str(tuple(result["before"][f"pid_k{term}_{axis}"] for term in TERMS)) +
                     " → " + str(self._device_pid[axis.upper()]) for axis in AXES)
        )
        self._check_hardware_status()

    def simulate_all_pid_write(self):
        """Apply all 12 table values atomically to the local simulator only."""
        try:
            proposed = {}
            for row, axis in enumerate(AXES):
                cells = [self.proposal_table.item(row, column)
                         for column in range(len(TERMS))]
                if any(cell is None for cell in cells):
                    raise ValueError(f"{axis.upper()} 建议值不完整")
                proposed[axis.upper()] = self.pid.validate(
                    [cell.text() for cell in cells]
                )
            before = {axis: self.pid.read(axis) for axis in proposed}
            results = {axis: self.pid.simulate_write(axis, values)
                       for axis, values in proposed.items()}
        except (TypeError, ValueError, OverflowError) as error:
            self.pid_status.setText(f"四轴离线模拟未执行：{error}")
            return
        consistent = all(item["consistent"] for item in results.values())
        self.pid_status.setText(
            "四轴 12 项仅在本机模拟修改并回读一致；DSP 参数未改变。"
            if consistent else "四轴本机模拟回读不一致；DSP 参数未改变。"
        )
        self.compare_label.setText(
            "；".join(f"{axis}: {before[axis]} → {results[axis]['readback']}"
                     for axis in (name.upper() for name in AXES))
        )
        self.refresh_pid()

    def observe_verified_enable(self, enabled, *, source, counter,
                                dsp_event_at=None):
        """Future local, verified feedback adapter may call this; UI never guesses."""
        event = self.session.observe_feedback(
            enabled, verified=True, source=source, counter=counter,
            dsp_event_at=dsp_event_at,
        )
        if event and event["kind"] == "started":
            self.scope.set_capture_polling(True)
        elif event and event["kind"] == "stopped":
            self.scope.set_capture_polling(False)
        self.refresh_status()
        return event

    def on_scope_snapshot(self, parsed):
        if self.session.capture.status == "capturing":
            self.session.ingest(parsed["columns"],
                                host_received_at=parsed["received_at"])
            if self.session.capture.status != "capturing":
                self.scope.set_capture_polling(False)
        self.refresh_status()

    def on_scope_error(self, reason):
        self.session.feedback_unavailable(reason)
        self.scope.set_capture_polling(False)
        if self.session.capture.status == "capturing":
            self.session.capture.stop(reason)
        self.refresh_status()

    def refresh_status(self):
        timer = self.session.timer
        self.enable_label.setText(
            {"unknown": "实际使能状态：未验证（当前 UDP 包无反馈字段）",
             "disabled": "实际使能状态：已失能（经可信反馈）",
             "enabled": "实际使能状态：已使能（经可信反馈）"}[timer.state]
        )
        elapsed = timer.elapsed_seconds()
        self.elapsed_label.setText(
            "运行时间：--（未检测到可信使能转换）" if elapsed is None
            else f"运行时间：{elapsed:.3f} 秒；主机检测起点 {timer.started_host_at}"
        )
        if timer.events:
            event = timer.events[-1]
            self.event_label.setText(
                f"最近事件：{event['kind']}；主机检测 {event['host_detected_at']}；"
                f"DSP 事件时间 {event['dsp_event_at'] or '不可用'}"
            )
        capture = self.session.capture
        self.capture_label.setText(
            f"{capture.duration_seconds:g} 秒采集：{capture.status}；"
            f"{len(capture.rows)}/{capture.sample_count_target} 点；"
            f"缺失 {capture.gap_count} 点；原因 {capture.reason or '无'}。"
            f"时间轴使用 pwm_cnt / 标称 {capture.sample_rate_hz:g} Hz，位移单位待确认。"
        )
        self.save_button.setEnabled(bool(capture.rows))
        self.review_button.setEnabled(bool(capture.rows))

    def save_capture(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "保存使能后采集", "bearing_capture.csv", "CSV (*.csv)"
        )
        if path:
            try:
                self.session.capture.export_csv(path)
            except (OSError, ValueError) as error:
                QMessageBox.warning(self, "保存失败", str(error))

    def review_capture(self):
        capture = self.session.capture
        if not capture.rows:
            return
        self.review_widget.clear()
        self.review_plots.clear()
        times = [row[1] for row in capture.rows]
        for index, channel in enumerate(CHANNELS):
            plot = self.review_widget.addPlot(row=index, col=0)
            if self.review_plots:
                plot.setXLink(self.review_plots[0])
            plot.setLabel("left", channel)
            if index == len(CHANNELS) - 1:
                plot.setLabel("bottom", "采样相对时间 (s)")
            plot.plot(times, [row[index + 2] for row in capture.rows],
                      pen=pg.intColor(index))
            self.review_plots.append(plot)
        self.review_widget.setVisible(True)
