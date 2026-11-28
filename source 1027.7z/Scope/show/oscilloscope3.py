import numpy as np
import numexpr as ne
import pyqtgraph as pg
import sys
import json
import math
import urllib.error
import urllib.parse
import urllib.request
from PySide6.QtWidgets import QWidget, QApplication, QFrame, QGridLayout, QLabel, \
                        QPushButton, QVBoxLayout, QLineEdit, QInputDialog, QFileDialog
from PySide6.QtCore import Qt, QTimer, QThread
from PySide6.QtCore import Signal as QtSignal
from PySide6.QtGui import QIntValidator
import threading
import time
import datetime
import collections
import zmq
import qdarktheme
import csv

import argparse


def parse_mcp_scope_response(payload, x_tags, y_tags):
    """Extract only real, fresh UDP sample columns returned by MCP."""
    if not isinstance(payload, dict):
        raise ValueError("MCP scope response is not a JSON object")
    if payload.get("transport_error"):
        raise RuntimeError(payload["transport_error"])
    if payload.get("ok") is not True:
        raise RuntimeError(payload.get("error") or "MCP status request failed")

    result = payload.get("result")
    if not isinstance(result, dict):
        raise ValueError("MCP response is missing its result object")
    data = result.get("data")
    if not isinstance(data, dict):
        raise RuntimeError(result.get("error") or "No fresh DSP telemetry is available")
    if result.get("scope_window_error"):
        raise RuntimeError(result["scope_window_error"])
    source = result.get("source", data.get("source"))
    simulated = result.get("simulated", data.get("simulated"))
    connected = result.get("connected", data.get("connected"))
    if source != "dsp_udp" or simulated is not False:
        raise RuntimeError("Scope requires real UDP data (source=dsp_udp, simulated=false)")
    if connected is not True or result.get("status") != "success":
        raise RuntimeError(result.get("error") or "DSP telemetry is not fresh")
    if data.get("scope_window_error"):
        raise RuntimeError(data["scope_window_error"])

    window = data.get("scope_window")
    if isinstance(window, dict):
        columns = window.get("columns")
        received_at = data.get("telemetry", {}).get("received_at")
        legacy_window = False
    else:
        telemetry = data.get("telemetry")
        samples = telemetry.get("samples") if isinstance(telemetry, dict) else None
        if not isinstance(samples, list) or not samples:
            raise RuntimeError("MCP response contains no telemetry samples")
        if not all(isinstance(sample, dict) for sample in samples):
            raise ValueError("Telemetry samples must be JSON objects")
        fields = set().union(*(sample.keys() for sample in samples))
        columns = {
            field: [sample.get(field) for sample in samples]
            for field in fields
        }
        received_at = telemetry.get("received_at")
        legacy_window = True

    if not isinstance(columns, dict):
        raise ValueError("Telemetry sample columns are missing")
    required = set(x_tags) | set(y_tags)
    missing = required - set(columns)
    if missing:
        raise ValueError(f"DSP telemetry is missing field(s): {', '.join(sorted(missing))}")

    converted = {}
    lengths = set()
    for field in columns:
        values = columns[field]
        if not isinstance(values, list):
            raise ValueError(f"DSP field {field} is not an array")
        numeric = []
        for value in values:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"DSP field {field} contains a non-numeric value")
            if not math.isfinite(float(value)):
                raise ValueError(f"DSP field {field} contains a non-finite value")
            numeric.append(value)
        converted[field] = numeric
        lengths.add(len(numeric))

    if len(lengths) != 1 or not lengths or next(iter(lengths)) == 0:
        raise ValueError("DSP x/y sample arrays are empty or have different lengths")
    return {
        "columns": converted,
        "received_at": received_at,
        "device": data.get("device"),
        "sample_count": next(iter(lengths)),
        "legacy_window": legacy_window,
    }


class MCPPollingWorker(QThread):
    """Poll the local MCP web bridge without blocking the Qt event loop."""

    snapshot_received = QtSignal(object)

    def __init__(self, api_url, fields, max_samples, interval_ms=100, parent=None):
        super().__init__(parent)
        self.api_url = api_url.rstrip("/")
        self.interval_ms = max(20, int(interval_ms))
        self._request_lock = threading.Lock()
        self._fields = list(fields)
        self._max_samples = int(max_samples)
        self._stop_event = threading.Event()
        self._legacy_api = False

    def update_request(self, fields, max_samples):
        with self._request_lock:
            self._fields = list(fields)
            self._max_samples = int(max_samples)

    def stop(self):
        self._stop_event.set()

    @staticmethod
    def _read_json(request):
        with urllib.request.urlopen(request, timeout=3) as response:
            return json.loads(response.read().decode("utf-8"))

    def _read_snapshot(self):
        if not self._legacy_api:
            with self._request_lock:
                fields = list(self._fields)
                max_samples = self._max_samples
            query = urllib.parse.urlencode({
                "fields": ",".join(fields),
                "max_samples": str(max_samples),
            })
            request = urllib.request.Request(
                f"{self.api_url}/api/scope-snapshot?{query}",
                headers={"Accept": "application/json"},
            )
            try:
                return self._read_json(request)
            except urllib.error.HTTPError as error:
                if error.code != 404:
                    raise
                self._legacy_api = True

        # Older web_client versions have /api/call but not the no-history scope endpoint.
        request = urllib.request.Request(
            f"{self.api_url}/api/call",
            data=json.dumps({"name": "get_dsp_status", "arguments": {}}).encode("utf-8"),
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        payload = self._read_json(request)
        payload["legacy_api"] = True
        return payload

    def run(self):
        while not self._stop_event.is_set():
            try:
                payload = self._read_snapshot()
            except Exception as error:
                payload = {"transport_error": f"{type(error).__name__}: {error}"}
            self.snapshot_received.emit(payload)
            interval = max(self.interval_ms / 1000, 0.5) if self._legacy_api else self.interval_ms / 1000
            self._stop_event.wait(interval)


class Oscilloscope(QWidget):
    update_curve_signal = QtSignal(name ='update_curve')
    snapshot_accepted = QtSignal(object)
    snapshot_failed = QtSignal(str)

    def __init__(self, input_config = dict()):
        super(Oscilloscope, self).__init__()

        source = str(input_config.get('source', 'mcp')).strip().lower()
        if source not in ('mcp', 'linker'):
            raise ValueError("source must be 'mcp' or 'linker'")
        default_tags = (
            'pwm_cnt~disp_x1;pwm_cnt~disp_y1;pwm_cnt~disp_x2;pwm_cnt~disp_y2;pwm_cnt~disp_z'
            if source == 'mcp' else ''
        )
        self.default_config = {
            'source': source,
            'api_url': 'http://127.0.0.1:8765',
            'refresh_ms': '200',
            'tags' : default_tags,
            'len' : '1000',
            'port': '11037',
            'time_name' : 'pwm_cnt' if source == 'mcp' else 'time',
            'refresh_count' : '40',
            'opengl' : 'False',
            'xrange': '',
            'yrange': ''
        }

        self.default_config.update(input_config)
        self.source = source
        self._last_mcp_packet_at = None
        self._mcp_columns = {}
        self._legacy_api = False
        self.capture_polling = False
        self._reader_stop = threading.Event()
        self.mcp_worker = None
        self.thread_test_auto_data = None

        # pyqtgraph全局设置
        opengl_value = self.default_config.get('opengl', False)
        self.is_opengl = (
            opengl_value if isinstance(opengl_value, bool)
            else str(opengl_value).strip().lower() in ('1', 'true', 'yes', 'on')
        )
        self.plot_theme = self.default_config.get('plot_theme', '')
        if self.plot_theme == '':
            self.plot_theme = self.default_config.get('theme', '')
            if self.plot_theme == '':
                self.plot_theme = 'dark'

        if self.plot_theme == 'light':
            pg.setConfigOptions(useOpenGL = self.is_opengl, background = '#f8f9fa', foreground = '#4d5157')
        else:
            pg.setConfigOptions(useOpenGL = self.is_opengl)
        
        # Linker source is retained as an explicit compatibility mode. The default
        # Scope path reads through the existing local MCP web client.
        self.context = None
        self.socket = None
        if self.source == 'linker':
            self.context = zmq.Context()
            self.socket = self.context.socket(zmq.SUB)
            self.socket.connect(f'tcp://localhost:{self.default_config["port"]}')
            self.socket.setsockopt(zmq.SUBSCRIBE, b'')

        #订阅标签初始化，默认无标签
        self.target_tags_y = [] # y轴的标签，可重复，用于生成对应的曲线，但实际数据存储仍不重复
        self.target_tags_x = set() # x轴的标签，不重复

        self.dict_tags_y_to_x = dict() # y轴所对应的x轴标签查询表

        self.tags_x_expr: list[str] = []
        self.tags_y_expr: list[str] = []

        #线程锁，避免重新设置标签或点数时的数据竞争
        self.lock_deque = threading.Lock()
        self.lock_curve = threading.Lock()

        #曲线颜色组
        self.colors = ['r', 'g', 'b', 'c', 'm', 'y', 'w']

        #最大存储点数
        self.max_points = int(self.default_config['len'])

        #时间偏移量
        self.time_bias = dict()

        #不同数据是否更新时间的标志位，避免数据一直向右滚动
        self.is_update_time = dict()

        #波形暂停标志位
        self.is_pause = False

        # 波形记录标志位
        # 避免写文件时关闭文件
        self.lock_log_file = threading.Lock()
        self.log_dir_path = "./"
        self.is_log = False
        self.log_file = None
        self.csv_writer = None
        self.log_tags_order = []
        self.log_tags_unique = []

        #数据队列的字典
        self.dict_time_deques = dict()
        self.dict_data_deques = dict()

        #曲线列表
        self.curves = []

        #丢失数据判断
        self.last_time_data = None


        # 默认值
        self.default_gui_refresh_cnt = int(self.default_config['refresh_count'])
        self.time_tag_name = self.default_config['time_name']

        self.tags_input_text = self.default_config['tags']

        self.refresh_gui_cnt = self.default_gui_refresh_cnt

        #初始化界面
        self.init_gui()

        self.btn_apply_setting_click()

        #绑定更新曲线数据的信号
        self.update_curve_signal.connect(self.update_curves_data)

        if self.source == 'mcp':
            fields = sorted(self.target_tags_x | set(self.target_tags_y))
            self.mcp_worker = MCPPollingWorker(
                self.default_config['api_url'], fields, min(self.max_points, 5000),
                interval_ms=int(self.default_config['refresh_ms']), parent=self,
            )
            self.mcp_worker.snapshot_received.connect(self.handle_mcp_snapshot)
            self.mcp_worker.start()
            self.status_label.setText(
                f"等待 MCP/UDP 数据：{self.default_config['api_url']}"
            )
        else:
            # 兼容原有 Linker ZeroMQ 发布端。
            self.thread_test_auto_data = threading.Thread(target=self.loop_read_data_from_server)
            self.thread_test_auto_data.daemon = True
            self.thread_test_auto_data.start()

    def set_capture_polling(self, capturing):
        """Widen the existing read-only poll only during a verified capture."""
        self.capture_polling = bool(capturing)
        if self.mcp_worker is None:
            return
        fields = self.target_tags_x | set(self.target_tags_y)
        if self.capture_polling:
            fields = fields | {'pwm_cnt', 'disp_x1', 'disp_y1',
                               'disp_x2', 'disp_y2', 'disp_z'}
        self.mcp_worker.update_request(sorted(fields),
                                       5000 if self.capture_polling else
                                       min(self.max_points, 5000))

    def _clear_mcp_display(self, message):
        self._mcp_columns = {}
        self._last_mcp_packet_at = None
        for curve in self.curves:
            curve.setData([], [])
        self.status_label.setText(message)
        self.snapshot_failed.emit(message)

    def handle_mcp_snapshot(self, payload):
        """Receive a worker result on the GUI thread and update only real UDP samples."""
        try:
            parsed = parse_mcp_scope_response(
                payload,
                sorted(self.target_tags_x),
                list(self.target_tags_y),
            )
        except (TypeError, ValueError, RuntimeError) as error:
            if payload.get('transport_error'):
                self._clear_mcp_display(
                    f"MCP 数据读取失败：{payload['transport_error']}。请先启动 web_client.py。"
                )
            else:
                self._clear_mcp_display(f"等待有效 DSP 数据：{error}")
            return

        received_at = parsed['received_at']
        if not received_at:
            self._clear_mcp_display("MCP 返回数据缺少接收时间戳，已停止绘图")
            return
        if received_at == self._last_mcp_packet_at:
            return

        self._last_mcp_packet_at = received_at
        self._mcp_columns = parsed['columns']
        self.snapshot_accepted.emit(parsed)
        self._legacy_api = bool(payload.get('legacy_api'))
        source_label = "兼容 API（最新 UDP 包）" if self._legacy_api else "MCP UDP 窗口"
        status = (
            f"实时数据：{parsed['device'] or 'DSP'} · source=dsp_udp · "
            f"simulated=false · {parsed['sample_count']} 点 · {source_label} · "
            f"接收时间 {received_at} · 位移单位未确认"
        )
        selected_values = [
            value
            for tag in self.target_tags_y
            for value in self._mcp_columns.get(tag, [])
        ]
        if selected_values and all(value == 0 for value in selected_values):
            status += " · 当前采样值全为零（按原值显示）"
        self.status_label.setText(status)
        if not self.is_pause:
            self.update_curve_signal.emit()

    def stop_data_source(self):
        """Stop the selected reader and release its local transport resources."""
        if self.mcp_worker is not None:
            self.mcp_worker.stop()
            self.mcp_worker.wait(3500)
            self.mcp_worker = None
        self._reader_stop.set()
        if self.thread_test_auto_data is not None:
            self.thread_test_auto_data.join(timeout=2.0)
            self.thread_test_auto_data = None
        if self.socket is not None:
            self.socket.close(linger=0)
            self.socket = None
        if self.context is not None:
            self.context.term()
            self.context = None
        if self.log_file is not None:
            with self.lock_log_file:
                self.log_file.flush()
                self.log_file.close()
                self.log_file = None
                self.csv_writer = None

    def closeEvent(self, event):
        self.stop_data_source()
        event.accept()
            
    def update_curves_data(self):
        '在主线程中更新曲线数据'
        if self.source == 'mcp':
            self._update_mcp_curves()
            return
        tmp_cnt = 0
        update_info = dict()
        for tag in self.target_tags_y:
            if self.lock_deque.acquire(blocking = False):
                if (len(self.dict_time_deques[self.dict_tags_y_to_x[tag]]) == len(self.dict_data_deques[tag])):
                    # 判断数据长度和时间长度是否相同，相同才更新
                    tmp_len = len(self.dict_data_deques[tag])
                    list_x_data = list(self.dict_time_deques[self.dict_tags_y_to_x[tag]])
                    list_y_data = list(self.dict_data_deques[tag])

                    # 表格记录类型的数据
                    if '!' in self.dict_tags_y_to_x[tag] or '！' in self.dict_tags_y_to_x[tag]:
                        tmp_table_d = dict(zip(list_x_data, list_y_data))
                        list_x_data = list(tmp_table_d.keys())
                        list_y_data = list(tmp_table_d.values())

                        # 此时将数据压回, 减少存储数据量
                        self.dict_time_deques[self.dict_tags_y_to_x[tag]] = \
                                collections.deque(list_x_data, maxlen = self.max_points)
                        self.dict_data_deques[tag] = \
                                collections.deque(list_y_data, maxlen = self.max_points)

                    self.lock_deque.release()

                    # if self.lock_curve.acquire(blocking = False):
                    cut_cnt = 0
                    this_tag_x_arrays = []
                    this_tag_y_arrays = []
                    #np.ndarray最大维度为64，因此分段
                    #deque不支持切片，因此转换为列表
                    while tmp_len > 64:
                        this_tag_x_arrays.append(np.asarray(\
                            list_x_data[64*cut_cnt:64*(cut_cnt+1)]))
                        this_tag_y_arrays.append(np.asarray(\
                            list_y_data[64*cut_cnt:64*(cut_cnt+1)]))
                        
                        tmp_len -= 64
                        cut_cnt += 1

                    if tmp_len != 0:
                        this_tag_x_arrays.append(np.asarray(\
                            list_x_data[64*cut_cnt:]))
                        
                        this_tag_y_arrays.append(np.asarray(\
                            list_y_data[64*cut_cnt:]))
                        
                    show_x_deque = collections.deque(maxlen = self.max_points)
                    show_y_deque = collections.deque(maxlen = self.max_points)
                    
                    for this_tag_x_array in this_tag_x_arrays:
                        if self.time_bias[self.dict_tags_y_to_x[tag]] > 0:
                            this_tag_x_array -= self.time_bias[self.dict_tags_y_to_x[tag]]
                        this_tag_x_array = ne.evaluate(self.tags_x_expr[tmp_cnt], 
                                                    local_dict={'this_tag_x_array':this_tag_x_array})
                        show_x_deque.extend(this_tag_x_array)

                    for this_tag_y_array in this_tag_y_arrays:
                        this_tag_y_array = ne.evaluate(self.tags_y_expr[tmp_cnt],
                                                    local_dict={'this_tag_y_array':this_tag_y_array})
                        show_y_deque.extend(this_tag_y_array)

                    # self.curves[tmp_cnt].setData(show_x_deque, show_y_deque)
                    #将解析完的数据存储起来, 后续集中更新曲线
                    update_info[tmp_cnt] = [show_x_deque, show_y_deque]
                        # self.lock_curve.release()

                else:
                    self.lock_deque.release()
            
            tmp_cnt += 1

        if self.lock_curve.acquire(blocking = False):
            # 集中更新, 可以尽可能避免信号显示的相位偏差 (但仍无法100%保证)
            for i in update_info.keys():
                self.curves[i].setData(update_info[i][0], update_info[i][1])
            self.lock_curve.release()

    def _update_mcp_curves(self):
        if not self._mcp_columns or not self.curves:
            return
        plot_x_values = []
        for curve_index, tag in enumerate(self.target_tags_y):
            x_tag = self.dict_tags_y_to_x.get(tag)
            x_values = self._mcp_columns.get(x_tag)
            y_values = self._mcp_columns.get(tag)
            if x_values is None or y_values is None or len(x_values) != len(y_values):
                self._clear_mcp_display(f"遥测字段不匹配：{x_tag}~{tag}")
                return
            # Capture consumes the full requested snapshot; the live display
            # keeps its existing user-selected point limit.
            x_values = x_values[-self.max_points:]
            y_values = y_values[-self.max_points:]

            raw_x_array = np.asarray(x_values, dtype=np.float64)
            x_array = np.asarray(x_values, dtype=np.float64)
            y_array = np.asarray(y_values, dtype=np.float64)
            try:
                x_array = ne.evaluate(
                    self.tags_x_expr[curve_index],
                    local_dict={'this_tag_x_array': x_array},
                )
                y_array = ne.evaluate(
                    self.tags_y_expr[curve_index],
                    local_dict={'this_tag_y_array': y_array},
                )
            except Exception as error:
                self._clear_mcp_display(f"波形表达式错误：{error}")
                return

            # Break the line across missing PWM counters instead of drawing an
            # invented interpolation through dropped UDP samples.
            if x_tag == 'pwm_cnt' and len(raw_x_array) > 1:
                gaps = np.where(np.diff(raw_x_array) != 1)[0]
                if len(gaps):
                    gap_indices = set(gaps.tolist())
                    x_out = []
                    y_out = []
                    for point in range(len(x_array)):
                        x_out.append(x_array[point])
                        y_out.append(y_array[point])
                        if point in gap_indices:
                            x_out.append(x_array[point + 1])
                            y_out.append(np.nan)
                    x_array = np.asarray(x_out, dtype=np.float64)
                    y_array = np.asarray(y_out, dtype=np.float64)

            self.curves[curve_index].setData(x_array, y_array, connect='finite')
            if curve_index == 0:
                plot_x_values = x_array[np.isfinite(x_array)]

        if len(plot_x_values) > 1 and plot_x_values[-1] > plot_x_values[0]:
            self.plots.setXRange(float(plot_x_values[0]), float(plot_x_values[-1]), padding=0.02)
        for plot in self.mcp_plots:
            plot.enableAutoRange(axis=pg.ViewBox.YAxis, enable=True)

    def init_gui(self):
        '主界面初始化'
        self.setGeometry(200, 200, 500, 400)
        self.setWindowTitle("示波器")
        self.gridLayout = QGridLayout(self)
        self.frame = QFrame(self)
        self.frame.setFrameShape(QFrame.Panel)
        self.frame.setFrameShadow(QFrame.Plain)
        self.frame.setLineWidth(2)

        #订阅标签的输入框
        self.tags_box = QLineEdit(self.tags_input_text)

        #设置过滤器，点数只能输入正数
        points_len_validator = QIntValidator()
        points_len_validator.setRange(1, 50000)
        self.points_len_box = QLineEdit(str(int(self.max_points)))
        self.points_len_box.setValidator(points_len_validator)

        # 重新设置订阅、曲线和点数
        self.btn_apply_setting = QPushButton(self)
        self.btn_apply_setting.setText("应用更改")
        self.btn_apply_setting.clicked.connect(self.btn_apply_setting_click)

        # 标签多行输入对话框
        self.btn_expand_tags_box = QPushButton(self)
        self.btn_expand_tags_box.setText("展开")
        self.btn_expand_tags_box.clicked.connect(self.btn_expand_click)

        #暂停/继续的按钮，默认状态是运行
        self.pause_btn = QPushButton(self)
        self.pause_btn.setText("暂停")
        self.pause_btn.clicked.connect(self.pause_btn_click)

        self.log_btn = QPushButton(self)
        self.log_btn.setText("记录")
        self.log_btn.setCheckable(True)
        self.log_btn.setChecked(False)
        self.log_btn.toggled.connect(self.log_btn_click)

        #布局
        self.gridLayout.addWidget(self.frame,0,0,1,6)
        self.gridLayout.addWidget(self.tags_box,1,0,1,1)
        self.gridLayout.addWidget(self.btn_expand_tags_box,1,1,1,1)

        self.gridLayout.addWidget(self.points_len_box,1,2,1,1)
        self.gridLayout.addWidget(self.btn_apply_setting,1,3,1,1)

        self.gridLayout.addWidget(self.pause_btn,1,4,1,1)
        self.gridLayout.addWidget(self.log_btn,1,5,1,1)

        self.setLayout(self.gridLayout)

        #在frame中添加graph的示波器窗口
        verticalLayout = QVBoxLayout(self.frame)

        self.status_label = QLabel("等待 MCP 数据…" if self.source == 'mcp' else "等待 Linker 数据…", self.frame)
        self.status_label.setWordWrap(True)
        verticalLayout.addWidget(self.status_label)

        scope_widget = pg.GraphicsLayoutWidget(self.frame)
        self.scope_widget = scope_widget
        self.mcp_plots = []

        verticalLayout.addWidget(scope_widget)
        self.plots = scope_widget.addPlot()
        try:
            x_range_text = self.default_config.get('xrange', '')
            y_range_text = self.default_config.get('yrange', '')
            x_ranges = [float(x) for x in x_range_text.split('~')] if x_range_text else []
            y_ranges = [float(x) for x in y_range_text.split('~')] if y_range_text else []
            if len(x_ranges) == 2 and x_ranges[0] < x_ranges[1]:
                self.plots.setXRange(x_ranges[0], x_ranges[1], padding=0)
            if len(y_ranges) == 2 and y_ranges[0] < y_ranges[1]:
                self.plots.setYRange(y_ranges[0], y_ranges[1], padding = 0)
        except BaseException:
            pass
        if self.source == 'mcp':
            self.plots.setLabel('bottom', 'DSP sample counter (pwm_cnt)')
            self.plots.setLabel('left', 'Displacement value (unit unconfirmed)')
            self.plots.enableAutoRange()
        self.plots.showGrid(x = True, y = True)
        self.plots.addLegend()

    def pause_btn_click(self):
        self.set_pause_state(not self.is_pause)
        # self.is_pause = not self.is_pause
        if self.is_pause:
            self.pause_btn.setText('运行')
        else:
            self.pause_btn.setText('暂停')

    def log_btn_click(self):
        tmp_is_log = self.log_btn.isChecked()
        if self.log_file is not None:
            # 关闭文件
            self.lock_log_file.acquire()
            self.log_file.close()
            self.log_file = None
            self.csv_writer = None
            self.log_tags_unique.clear()
            self.lock_log_file.release()
        if tmp_is_log:
            tmp_log_folder_path = QFileDialog.getExistingDirectory(
                                self,
                                '请选择记录文件的存储位置',  # 对话框标题
                                self.log_dir_path,  # 默认打开路径（可根据需要修改）
                                QFileDialog.ShowDirsOnly  # 选项：只显示目录
                            )

            if tmp_log_folder_path == '':
                # 未按请求选择文件夹
                tmp_is_log = False
                self.log_btn.setChecked(False)
            else:
                self.log_dir_path = tmp_log_folder_path
            
                if len(self.target_tags_x) > 0 and len(self.target_tags_y) > 0:
                    t_time = datetime.datetime.now()
                    t_time_str = t_time.strftime('%Y%m%d%H%M%S')
                    # 创建log文件
                    self.log_file = \
                        open(f'./{"-".join(self.target_tags_x)}-{"-".join(self.target_tags_y)}-{t_time_str}.csv',\
                            'w', encoding='utf-8', newline='')
                    self.log_tags_order = list(set(list(self.target_tags_x) + self.target_tags_y))
                    for _ in self.log_tags_order:
                        # self.log_tags_unique[tt] = []
                        # 创建对应的空位
                        self.log_tags_unique.append([])

                    # 写入标题行
                    self.csv_writer = csv.writer(self.log_file, delimiter=',')
                    self.csv_writer.writerow(self.log_tags_order)

                else:
                    tmp_is_log = False
                    self.log_btn.setChecked(False)
        # 完成所有需要的初始化后再置标志位
        self.is_log = tmp_is_log

    def re_gen_curves(self):
        '重新生成曲线'
        if self.source == 'mcp':
            # Each channel needs its own Y scale: the raw displacement baselines
            # differ far more than the variations that Scope is meant to show.
            self.scope_widget.clear()
            self.curves.clear()
            self.mcp_plots.clear()
            for index, tag in enumerate(self.target_tags_y):
                plot = self.scope_widget.addPlot(row=index, col=0)
                if self.mcp_plots:
                    plot.setXLink(self.mcp_plots[0])
                plot.setLabel('left', tag)
                if index == len(self.target_tags_y) - 1:
                    plot.setLabel('bottom', 'DSP sample counter (pwm_cnt)')
                plot.showGrid(x=True, y=True)
                plot.enableAutoRange()
                curve = plot.plot(pen=self.colors[index % len(self.colors)], name=tag)
                curve.setClipToView(True)
                curve.setDownsampling(auto=True, method='peak')
                self.mcp_plots.append(plot)
                self.curves.append(curve)
            if self.mcp_plots:
                self.plots = self.mcp_plots[0]
            return

        origin_curves_num = len(self.curves)

        #此处加锁，避免这时更新曲线
        for _ in range(origin_curves_num):
            tmp_curve = self.curves.pop()
            self.plots.removeItem(tmp_curve)

        tmp_cnt = 0
        for tag in self.target_tags_y:
            curve = self.plots.plot(pen=self.colors[tmp_cnt], name=tag)
            curve.setClipToView(True)
            curve.setDownsampling(auto=True, method='peak')
            self.curves.append(curve)
            # self.curves.append(self.plots.scatterPlot(pen = self.colors[tmp_cnt], symbol = 'o', name = tag))
            tmp_cnt = (tmp_cnt + 1) % 7

    def update_deques(self):
        '重新生成存储数据的双端序列'

        #此处加锁，避免此时存储数据
        self.dict_time_deques.clear()
        self.dict_data_deques.clear()

        for tag in set(self.target_tags_y):
            self.dict_data_deques[tag] = collections.deque(maxlen = self.max_points)

        for tag in self.target_tags_x:
            self.dict_time_deques[tag] = collections.deque(maxlen = self.max_points)

        #重新生成双端序列后需要重新存储足够长的点数再取消滚动
        self.is_update_time.clear()
        self.time_bias.clear()
        for tag in self.target_tags_x:
            self.is_update_time[tag] = True
            self.time_bias[tag] = -1

    def decode_tags_text(self, tags_text):
        #需要在外部加锁
        tmp_tags = tags_text.split(';')
        self.target_tags_y.clear()
        self.target_tags_x.clear()
        self.dict_tags_y_to_x.clear()

        self.tags_x_expr.clear()
        self.tags_y_expr.clear()

        #避免空标签
        for tag in tmp_tags:
            tag = tag.strip(' \n')
            if '~' in tag:
                tag2 = tag.split('~')

                tmp_tag_x_config = tag2[0].strip(' ').replace('：', ':')
                tmp_tag_y_config = tag2[1].strip(' ').replace('：', ':')

                tmp_tag_x_configs = [x.strip(' ') for x in tmp_tag_x_config.split(':')]
                tmp_tag_x = tmp_tag_x_configs[0]
                tmp_tag_x_expr = tmp_tag_x_configs[1].replace(tmp_tag_x, '(this_tag_x_array)') \
                                if len(tmp_tag_x_configs) > 1 else '(this_tag_x_array)'

                tmp_tag_y_configs = [x.strip(' ') for x in tmp_tag_y_config.split(':')]
                tmp_tag_y = tmp_tag_y_configs[0]
                tmp_tag_y_expr = tmp_tag_y_configs[1].replace(tmp_tag_y, '(this_tag_y_array)') \
                                if len(tmp_tag_y_configs) > 1 else '(this_tag_y_array)'

                self.target_tags_y.append(tmp_tag_y)
                self.target_tags_x.add(tmp_tag_x)
                self.dict_tags_y_to_x[tmp_tag_y] = tmp_tag_x

                self.tags_x_expr.append(tmp_tag_x_expr)
                self.tags_y_expr.append(tmp_tag_y_expr)


    def btn_apply_setting_click(self):
        #更新数据点长度
        tmp_text = self.points_len_box.text().strip(' ')
        if tmp_text.isnumeric():
            points_num = int(tmp_text)
            if points_num > 0:
                with self.lock_deque, self.lock_curve:
                    self.max_points = points_num

        self.points_len_box.setText(str(self.max_points))

        #更新曲线与数据存储空间
        with self.lock_deque, self.lock_curve:
            tmp_pause_state = self.is_pause
            self.set_pause_state(True)
            # self.is_pause = True

            #获取用户输入的标签
            tmp_text = self.tags_box.text().strip(' \n')
            self.tags_input_text = tmp_text

            self.target_tags_y.clear()
            self.target_tags_x.clear()
            self.dict_tags_y_to_x.clear()

            self.tags_x_expr.clear()
            self.tags_y_expr.clear()

            self.decode_tags_text(tmp_text)
            
            #订阅可能改变了，所以重新生成曲线和序列
            self.re_gen_curves()
            self.update_deques()

            self.set_pause_state(tmp_pause_state)
            # self.is_pause = tmp_pause_state
            if self.mcp_worker is not None:
                self.set_capture_polling(self.capture_polling)


    def btn_expand_click(self):
        value, ok = QInputDialog.getMultiLineText(self, '设置标签', '请输入标签及表达式:', \
                                                    text='\n'.join(self.tags_input_text.split(';')))
        if ok:
            tmp_input_text = ';'.join([x.strip(';') for x in value.split('\n')])
            self.tags_input_text = tmp_input_text.strip(';')
            self.tags_box.setText(self.tags_input_text)
        

    def read_data_from_server(self):
        '从发布端获取信息'
        if self.socket is None:
            return
        try:
            #不阻塞读取，便于其它任务的执行
            tmp_datas = collections.deque(maxlen = 10000)
            for _ in range(100):
                # 单次读取多组来自发布端的消息, 减少数据延迟
                try:
                    tmp_data: dict[str, np.array] = self.socket.recv_pyobj(flags = zmq.NOBLOCK)
                    tmp_datas.append(tmp_data)
                except zmq.error.Again:
                    break

            # print(tmp_data['test_bit_int_p_n'])
        except zmq.error.Again:
            pass
        except BaseException as e:
            print(type(e))
            pass
        else:
            #获取锁，避免此时正好在更新标签或点数，但不阻塞
            for _ in range(100):
                try:
                    # is_log_file_accessable = True
                    tmp_data = tmp_datas.popleft()
                    if self.lock_deque.acquire(blocking = False):
                        recv_data_len = -1

                        for tag in set(self.target_tags_y):
                            # # 去除特殊标记符号!与！
                            # tag = tag.replace('!', '')
                            # tag = tag.replace('！', '')
                            this_data = tmp_data.get(tag, None)
                            if this_data is not None:
                                self.dict_data_deques[tag].extend(this_data)

                                if recv_data_len < 0:
                                    recv_data_len = len(this_data)

                                if self.is_log:
                                    if tag in self.log_tags_order:
                                        self.log_tags_unique[self.log_tags_order.index(tag)] = this_data

                            time.sleep(0)

                        for tag in self.target_tags_x:
                            # 去除特殊标记符号!与！
                            data_tag = tag.replace('!', '')
                            data_tag = data_tag.replace('！', '')
                            if self.is_update_time[tag]:
                                this_data = tmp_data.get(data_tag, None)
                                if this_data is not None:
                                    self.dict_time_deques[tag].extend(this_data)

                                    if tag == self.time_tag_name:
                                        # 丢失数据判断
                                        if self.last_time_data is not None:
                                            if this_data[0] - self.last_time_data[-1] > 1:
                                                print(f'Timeout! Lose {this_data[0] - self.last_time_data[-1] - 1} points.')
                                        self.last_time_data = this_data

                                        # 时间数据固定不移位
                                        if len(self.dict_time_deques[tag]) >= self.max_points:
                                            self.is_update_time[tag] = False
                                            self.time_bias[tag] = self.dict_time_deques[tag][0]  
                            if self.is_log:
                                # 时间是惰性更新的，因此需要记录时需要手动重新获取
                                this_data = tmp_data.get(data_tag, None)

                                if (this_data is not None) and (tag in self.log_tags_order):
                                    self.log_tags_unique[self.log_tags_order.index(tag)] = this_data

                            time.sleep(0)

                        # log文件写入
                        if self.lock_log_file.acquire(blocking = False):
                            if (self.is_log) and (self.log_file is not None):
                                write_data = zip(*self.log_tags_unique)
                                self.csv_writer.writerows(write_data)

                            self.lock_log_file.release()

                            time.sleep(0)

                        # 界面更新信号
                        self.refresh_gui_cnt -= 1
                        if self.refresh_gui_cnt < 1:
                            if not self.is_pause:
                                self.update_curve_signal.emit()

                            if recv_data_len > 0:
                                if self.max_points > recv_data_len * self.default_gui_refresh_cnt:
                                    self.refresh_gui_cnt = self.default_gui_refresh_cnt
                                elif self.max_points < recv_data_len:
                                    self.refresh_gui_cnt = 1
                                else:
                                    self.refresh_gui_cnt = int(self.max_points / recv_data_len)

                        self.lock_deque.release()

                except IndexError:
                    break
            

    def loop_read_data_from_server(self):
        while not self._reader_stop.is_set():
            # if self.is_pause:
            #     time.sleep(1)
            # else:
            #     self.read_data_from_server()
            #     # 接收服务端广播的时间相对较长，延时降低CPU负载
            #     time.sleep(0.00001)
            # 暂停时仅不刷新界面，仍处理数据
            self.read_data_from_server()
            # 接收服务端广播的时间相对较长，延时降低CPU负载
            self._reader_stop.wait(0.01)

    def set_pause_state(self, is_pause: bool):
        #清空last_time_data避免超时丢失数据误判断
        self.last_time_data = None
        self.is_pause = is_pause


if __name__ == '__main__':

    arg_parser = argparse.ArgumentParser()
    arg_parser.add_argument('-t', '--tags', required = False, default='time~ia1')
    arg_parser.add_argument('-l', '--len', required = False)
    arg_parser.add_argument('-p', '--port', required = False)
    arg_parser.add_argument('--time_name', required = False)
    arg_parser.add_argument('--refresh_count', required = False)

    args = vars(arg_parser.parse_args())
    init_config = {x: args[x] for x in args.keys() if args[x] is not None}

    app = QApplication(sys.argv)
    ex = Oscilloscope(init_config)
    ex.show()
    sys.exit(app.exec())
