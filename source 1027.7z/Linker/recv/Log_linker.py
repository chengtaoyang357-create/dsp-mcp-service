from PySide6.QtWidgets import QWidget, QApplication, QGridLayout, QTabWidget, QPlainTextEdit
from PySide6.QtGui import QFont, QIcon
from PySide6.QtCore import QTimer
from PySide6.QtCore import Signal as QtSignal

import os
import sys
import datetime

import collections

from gui import Control_panel

import qdarktheme

class Log_widget(QWidget):
    log_updated = QtSignal()
    def __init__(self):
        super(Log_widget, self).__init__()

        self.logs_edit = QPlainTextEdit(self)
        self.logs_edit.setReadOnly(True)

        self.logs_layout = QGridLayout(self)
        self.logs_layout.addWidget(self.logs_edit, 0, 0, 1, 1)

        self.buffer = collections.deque(maxlen = 2000)

        self.is_update_signal_send = False

        # 定时刷新页面, 避免大量写入时直接崩溃
        self.flush_timer = QTimer()
        self.flush_timer.setInterval(100)
        self.flush_timer.timeout.connect(self.real_flush)
        self.flush_timer.start()

    def write(self, txt: str):
        txt = txt.strip(' \n')
        if txt:
            self.buffer.append(f'[{datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] {txt}')
            if not self.is_update_signal_send:
                self.log_updated.emit()
                self.is_update_signal_send = True
            # self.logs_edit.appendPlainText(f'[{datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] {txt}')

    def flush(self, *args):
        return 
    
    def real_flush(self):
        # is_updated = False
        for _ in range(100):
            try:
                tmp_txt = self.buffer.popleft()
                self.logs_edit.appendPlainText(tmp_txt)
                # is_updated = True
            except BaseException:
                break
        # if is_updated:
        #     self.log_updated.emit()

class Log_linker(QWidget):
    def __init__(self, linker_config = dict()):
        super(Log_linker, self).__init__()

        if os.path.exists('./ico/Linker.ico'):
            self.setWindowIcon(QIcon('./ico/Linker.ico'))
        elif os.path.exists('./bin/ico/Linker.ico'):
            self.setWindowIcon(QIcon('./bin/ico/Linker.ico'))

        tmp_config = {'window_x': 200,
                      'window_y': 200,
                      'window_width': 500,
                      'window_height': 700}
        
        tmp_config.update(linker_config)

        self.setGeometry(tmp_config['window_x'], tmp_config['window_y'], 
                         tmp_config['window_width'], tmp_config['window_height'])
        self.setWindowTitle("连接器")

        self.grid_layout = QGridLayout(self)
        self.tabs = QTabWidget(self)

        self.tabs.currentChanged.connect(self.checked_new_log)
        self.tabs.tabBarClicked.connect(self.manual_click_tab)

        #日志标签页
        self.logs_widget = Log_widget()
        sys.stdout = self.logs_widget
        sys.stderr = self.logs_widget

        self.logs_widget.log_updated.connect(self.updated_new_log)

        self.tabs.addTab(self.logs_widget, '日志')

        self.grid_layout.addWidget(self.tabs, 0, 0, 1, 1)

        # 用户点击标签页后会有约20s不自动切换到日志页
        # 便于用户修改设置
        self.not_auto_switch_true = False

        self.tab_pin_timer = QTimer()
        self.tab_pin_timer.setInterval(20000)
        self.tab_pin_timer.setSingleShot(True)
        self.tab_pin_timer.timeout.connect(self.release_auto_switch_lock)


        #实际程序页
        try:
            self.linker = Control_panel()
            self.tabs.insertTab(0, self.linker, 'Linker')
            self.linker.socket_create_signal.connect(self.switch_tab)
            self.switch_tab(0)
            self.linker.reload_all()
        except BaseException as e:
            print('创建Linker失败!')
            print(e)

    def switch_tab(self, index: int):
        try:
            if index == 1:
                if self.not_auto_switch_true:
                    return
            self.tabs.setCurrentIndex(index)
        except BaseException:
            pass

    def manual_click_tab(self):
        self.not_auto_switch_true = True
        self.tab_pin_timer.start(20000)

    def release_auto_switch_lock(self):
        self.not_auto_switch_true = False

    def checked_new_log(self):
        self.logs_widget.is_update_signal_send = False
        try:
            self.tabs.setTabText(1, '日志')
        except BaseException:
            pass

    def updated_new_log(self):
        try:
            self.tabs.setTabText(1, '新消息!')
        except BaseException:
            pass



if __name__ == '__main__':
    app = QApplication(sys.argv)

    qdarktheme.setup_theme()
    font = QFont()
    font.setBold(True)
    app.setFont(font)

    ex = Log_linker()
    ex.show()
    sys.exit(app.exec())

