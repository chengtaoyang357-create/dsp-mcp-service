from PySide6.QtWidgets import QWidget, QApplication, QGridLayout, QTabWidget, QPlainTextEdit
from PySide6.QtGui import QIcon
from PySide6.QtCore import QTimer

import os
import sys
import datetime
import collections

from oscilloscope3 import Oscilloscope
from bearing_panel import BearingPanel

class Log_widget(QWidget):
    def __init__(self):
        super(Log_widget, self).__init__()

        self.logs_edit = QPlainTextEdit(self)
        self.logs_edit.setReadOnly(True)

        self.logs_layout = QGridLayout(self)
        self.logs_layout.addWidget(self.logs_edit, 0, 0, 1, 1)

        self.buffer = collections.deque(maxlen = 2000)

        # 定时刷新页面, 避免大量写入时直接崩溃
        self.flush_timer = QTimer()
        self.flush_timer.setInterval(100)
        self.flush_timer.timeout.connect(self.real_flush)
        self.flush_timer.start()

    def write(self, txt: str):
        txt = txt.strip(' \n')
        if txt:
            self.buffer.append(f'[{datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] {txt}')
            # self.logs_edit.appendPlainText(f'[{datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] {txt}')

    def flush(self, *args):
        return 
    
    def real_flush(self):
        for _ in range(100):
            try:
                tmp_txt = self.buffer.popleft()
                self.logs_edit.appendPlainText(tmp_txt)
            except BaseException:
                break

class Log_scope(QWidget):
    def __init__(self, scope_config = dict()):
        super(Log_scope, self).__init__()

        if os.path.exists('./ico/Scope.ico'):
            self.setWindowIcon(QIcon('./ico/Scope.ico'))
        elif os.path.exists('./bin/ico/Scope.ico'):
            self.setWindowIcon(QIcon('./bin/ico/Scope.ico'))

        mcp_mode = scope_config.get('source', 'mcp') == 'mcp'
        tmp_config = {'window_x': 100 if mcp_mode else 200,
                      'window_y': 50 if mcp_mode else 200,
                      'window_width': 800 if mcp_mode else 500,
                      'window_height': 650 if mcp_mode else 420,
                      'title': '示波器'}
        
        tmp_config.update(scope_config)

        self.setGeometry(tmp_config['window_x'], tmp_config['window_y'], 
                         tmp_config['window_width'], tmp_config['window_height'])

        self.setWindowTitle(tmp_config.get('title', '示波器'))

        self.grid_layout = QGridLayout(self)
        self.tabs = QTabWidget(self)

        #日志标签页
        self._previous_stdout = sys.stdout
        self._previous_stderr = sys.stderr
        self.logs_widget = Log_widget()
        sys.stdout = self.logs_widget
        sys.stderr = self.logs_widget

        self.tabs.addTab(self.logs_widget, '日志')

        self.grid_layout.addWidget(self.tabs, 0, 0, 1, 1)

        #实际程序页
        try:
            self.scope = Oscilloscope(scope_config)
            self.tabs.insertTab(0, self.scope, 'Scope')
            if scope_config.get('source', 'mcp') == 'mcp':
                self.bearing_panel = BearingPanel(
                    self.scope,
                    duration_seconds=float(scope_config.get('capture_seconds', 2.0)),
                    sample_rate_hz=float(scope_config.get('sample_rate_hz', 20000)),
                    parent=self,
                )
                self.tabs.insertTab(1, self.bearing_panel, '轴承状态 / PID / 采集')
            self.switch_tab(0)
        except BaseException as e:
            print(e)

    def closeEvent(self, event):
        scope = getattr(self, 'scope', None)
        if scope is not None:
            scope.stop_data_source()
        sys.stdout = self._previous_stdout
        sys.stderr = self._previous_stderr
        super().closeEvent(event)

    def switch_tab(self, index: int):
        try:
            self.tabs.setCurrentIndex(index)
        except BaseException:
            pass


if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = Log_scope()
    ex.show()
    sys.exit(app.exec())

