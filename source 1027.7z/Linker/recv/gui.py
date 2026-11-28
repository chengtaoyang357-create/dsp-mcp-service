import numpy as np
import pyqtgraph as pg
import sys
from PySide6.QtWidgets import QWidget, QApplication, QFrame, QGridLayout, QLabel, QPushButton, \
            QVBoxLayout, QLineEdit, QFileDialog, QScrollArea, QInputDialog, QMessageBox
from PySide6.QtCore import Qt, QTimer
from PySide6.QtCore import Signal as QtSignal
from PySide6.QtGui import QIntValidator, QRegularExpressionValidator
import threading
import time
import collections
import zmq
import pickle
import struct
import re
import ast
import os
import tomlkit

from udp_client import Thread_socket, Thread_publisher
from data_format_parser import Data_format_parser
from variable_parser import Variable_parser, Variable_info
from map_parser import Map_parser
from auto_ip_detect import Thread_local_ip_detector
from pid_bridge import LinkerPidBridge

class VarPushButton(QPushButton):
    def __init__(self, parent, info: Variable_info):
        self.info = info

        super(VarPushButton, self).__init__(parent, text = '点击修改数值')

class Control_panel(QWidget):
    socket_create_signal = QtSignal(int)

    def __init__(self):
        super(Control_panel, self).__init__()
        self.pid_transaction_active = threading.Event()

        self.is_com_reload = True

        self.setting_file_path = './settings.toml'
        if os.path.exists('./bin'):
            self.setting_file_path = './bin/settings.toml'

        if not os.path.exists(self.setting_file_path):
            f = open(self.setting_file_path, 'w', encoding = 'utf-8')
            f.close()

        with open(self.setting_file_path, 'r', encoding = 'utf-8') as f:
            self.settings = tomlkit.parse(f.read())

        self.config_file_path = self.settings.get('config_path', '')

        # 初始化变量
        self.local_ip = '192.168.2.160'
        self.local_port = 5530
        self.remote_ip = '255.255.255.255'
        self.remote_port = 6600
        self.broadcast_port = 11037
        self.lazy_bytes_num = 32
        self.pub_pack_cnt = 20
        self.format_file_path = ''
        self.var_file_path = ''
        self.map_file_path = ''

        self.orig_local_ip = self.local_ip

        self.this_config = tomlkit.TOMLDocument()

        # 初始化界面
        self.init_gui()

        self.parser = Data_format_parser()
        self.map_parser = Map_parser()
        self.variable_parser = Variable_parser()

        self.is_var_btns_interactable = False
        self.init_frame_gui()

        self.timer_auto_refresh = QTimer(self)
        self.timer_auto_refresh.setInterval(1000)
        self.timer_auto_refresh.timeout.connect(self.refresh_all_vars)

        # 发送数据
        # self.this_clicked_var_btn此变量实际上已不承担交互功能，仅作为发送是否完全完成的检查位
        self.this_clicked_var_btn = collections.deque(maxlen = 1024)


        self.thread_local_ip_detect = Thread_local_ip_detector('0.0.0.0', 5530)
        self.thread_local_ip_detect.start()

        self.detect_cnt = 0
        self.last_detect_cnt = 0

        time.sleep(0.2)

        self.timer_thread_create = QTimer(self)
        self.timer_thread_create.setSingleShot(True)
        self.timer_thread_create.timeout.connect(self.restart_thread)
        self.pid_bridge = LinkerPidBridge(self)
        QApplication.instance().aboutToQuit.connect(self.pid_bridge.close)

        
        # self.reload_all()


    def reload_all(self):
        if self.pid_transaction_active.is_set():
            print('PID transaction in progress; Linker reload blocked')
            return
        # 停止自动刷新
        self.btn_auto_refresh_toggled(False)
        self.btn_auto_refresh.setChecked(False)

        for _ in range(50):
            if len(self.this_clicked_var_btn) == 0:
                break
            time.sleep(0.02)
        else:
            # print('仍有数据没有发完, 请等待!')
            # return 
            self.this_clicked_var_btn.clear()

        if self.config_file_path == '' or (not os.path.exists(self.config_file_path)):
            # 没有曾选中的配置文件，不初始化
            return
        
        with open(self.config_file_path, 'r', encoding = 'utf-8') as f:
            self.this_config = tomlkit.parse(f.read())
        self.local_ip = self.this_config.get('local_ip', '0.0.0.0')
        self.local_port = int(self.this_config.get('local_port', 5530))
        self.remote_ip = self.this_config.get('remote_ip', '255.255.255.255')
        self.remote_port = int(self.this_config.get('remote_port', 6600))
        self.broadcast_port = int(self.this_config.get('broadcast_port', 11037))

        self.orig_local_ip = self.local_ip

        self.lazy_bytes_num = int(self.this_config.get('lazy_bytes_num', 32))
        self.pub_pack_cnt = int(self.this_config.get('pub_pack_cnt', 20))

        self.format_file_path = self.this_config.get('format_file_path', './unpack.formats.c')
        self.var_file_path = self.this_config.get('var_file_path', './variables.var.toml')
        self.map_file_path = self.this_config.get('map_file_path', './map.map')

        self.edit_ip.setText(self.local_ip)
        self.edit_port.setText(str(self.local_port))
        self.edit_format_file_path.setText(self.format_file_path)
        self.edit_map_file_path.setText(self.map_file_path)
        self.edit_var_file_path.setText(self.var_file_path)
        self.edit_config_file_path.setText(self.config_file_path)

        is_all_file_loaded_successful = True
        is_all_file_loaded_successful &= self.parser.load(self.format_file_path)
        is_all_file_loaded_successful &= self.map_parser.set_map_path(self.map_file_path)
        is_all_file_loaded_successful &= self.variable_parser.reload(self.var_file_path)

        if not is_all_file_loaded_successful:
            print('配置文件加载出错, 请检查文件是否存在')
            return
        
        self.regen_frame_gui()

        self.timer_thread_create.start(500)


    def restart_thread(self):
        if self.pid_transaction_active.is_set():
            self.timer_thread_create.start(500)
            return
        self.is_com_reload = True
        print('正在尝试建立通讯, 请稍候……')
        self.socket_create_signal.emit(1)

        try:
            is_new_socket_needed = True

            if self.local_ip == '0.0.0.0':
                print('自动检测本机IP地址中……')
                if self.detect_cnt != self.last_detect_cnt:
                    self.last_detect_cnt = self.detect_cnt
                    # 只有点击按钮的那一次才重新检测本地ip
                    if self.thread_local_ip_detect.check_sleep():
                        self.thread_local_ip_detect.go_wake()
                if self.thread_local_ip_detect.check_ready():
                    self.local_ip = self.thread_local_ip_detect.local_ip
                    self.edit_ip.setText(self.local_ip)
                    print(f'获取成功! IP:{self.local_ip}')
                    self.thread_local_ip_detect.go_sleep()
                else:
                    # 初次查询本来就要等一段时间，不显示
                    if self.thread_local_ip_detect.ref > 1:
                        print('未检测到来自远端的数据, 请检查网线连接或设备运行状态, 或是已设置静态IP地址? 约2s后重试……')
                        tmp_wait_time = 2000
                    else:
                        tmp_wait_time = 1000
                    raise FloatingPointError
            else:
                self.thread_local_ip_detect.go_sleep()

            if hasattr(self, 'thread_socket') and self.thread_socket != None:
                if self.local_ip == self.thread_socket.local_ip and \
                    self.local_port == self.thread_socket.local_port and \
                    self.remote_ip == self.thread_socket.remote_ip and \
                    self.remote_port == self.thread_socket.remote_port:
                    is_new_socket_needed = False
                else:
                    if not self.thread_socket.stop():
                        # 仅阻塞0.5s等待关闭
                        tmp_wait_time = 1000
                        raise FloatingPointError
                    del self.thread_socket
            if hasattr(self, 'thread_publisher') and self.thread_publisher != None:
                if not self.thread_publisher.stop():
                    # 仅阻塞0.5s等待关闭
                    tmp_wait_time = 1000
                    raise FloatingPointError
                del self.thread_publisher

            tmp_wait_time = 5000
        
            if is_new_socket_needed:
                self.thread_socket = Thread_socket(self.local_ip, self.local_port, self.remote_ip, self.remote_port,
                                                        self.parser.pack_byte_num, self.parser.pack_cut_bytes,
                                                        self.lazy_bytes_num)

                self.thread_socket.thread_signal.send_finish_signal.connect(self.send_finish)
                self.thread_socket.thread_signal.feedback_signal.connect(self.received_feedback_msg)
                self.thread_socket.thread_signal.transport_signal.connect(self.update_transport_status)
            else:
                # 重置接收数据长度等
                if hasattr(self, 'thread_socket') and self.thread_socket != None:
                    self.thread_socket.part_reset(self.parser.pack_byte_num, self.parser.pack_cut_bytes,
                                                        self.lazy_bytes_num)

            self.thread_publisher = Thread_publisher(self.thread_socket, self.broadcast_port, 
                                                     self.parser.tags, 
                                                     self.parser.str_formats, self.parser.repeat_time,
                                                     self.pub_pack_cnt)
        except FloatingPointError:
            # 还未检测到ip地址
            self.timer_thread_create.start(tmp_wait_time)
        except BaseException as e:
            self.socket_create_signal.emit(1)
            print(e)
            if '通常每个套接字地址' in e.__str__():
                print('操作系统暂未释放套接字地址, 5s后重试。')
            if hasattr(self, 'thread_socket'):
                self.thread_socket.release()
                del self.thread_socket
            if hasattr(self, 'thread_publisher'):
                self.thread_publisher.release()
                del self.thread_publisher

            self.timer_thread_create.start(tmp_wait_time)
        else:
            self.thread_publisher.start()
            if is_new_socket_needed:
                self.thread_socket.start()
            self.is_com_reload = False
            self.socket_create_signal.emit(0)

    def init_gui(self):
        '主界面初始化'
        self.setGeometry(200, 200, 500, 700)
        self.setWindowTitle("Linker")
        self.gridLayout = QGridLayout(self)
        self.transport_status = QLabel(self, text='UDP: waiting for data')

        
        self.top_frame = QFrame(self)
        self.top_frame.setFrameShape(QFrame.Panel)
        self.top_frame.setFrameShadow(QFrame.Plain)
        self.top_frame.setLineWidth(1)

        # 用于绑定创建变量标签的布局
        self.sub_btns_widget = QWidget(self)

        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidget(self.sub_btns_widget)
        self.scroll_area.setWidgetResizable(True)

        tmp_frame_layout = QVBoxLayout(self.top_frame)
        tmp_frame_layout.addWidget(self.scroll_area)


        self.btn_reload = QPushButton(self, text = '重新加载')
        self.btn_reload.clicked.connect(self.click_btn_reload)


        self.btn_manual_refresh = QPushButton(self, text = '刷新')
        self.btn_manual_refresh.clicked.connect(self.refresh_all_vars)

        self.btn_auto_refresh = QPushButton(self, text = '自动刷新')
        self.btn_auto_refresh.setCheckable(True)
        self.btn_auto_refresh.toggled.connect(self.btn_auto_refresh_toggled)

        ip_validator = QRegularExpressionValidator()
        ip_validator.setRegularExpression('^((25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\\.){3}(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$')
        self.edit_ip = QLineEdit(self)
        self.edit_ip.setValidator(ip_validator)

        port_validator = QIntValidator()
        port_validator.setRange(0, 65535)
        self.edit_port = QLineEdit(self, text = str(self.local_port))
        self.edit_port.setValidator(port_validator)

        self.btn_reset_ip = QPushButton(self, text = '设置IP及端口')
        self.btn_reset_ip.clicked.connect(self.click_btn_reset_ip)

        #格式文件的路径显示窗口
        self.edit_format_file_path = QLineEdit(self)
        self.edit_format_file_path.setReadOnly(True)

        #选择格式文件的路径
        self.btn_sel_format_file = QPushButton(self)
        self.btn_sel_format_file.setText('选择格式文件')
        self.btn_sel_format_file.clicked.connect(self.click_btn_sel_format_file)

        #变量文件的路径显示窗口
        self.edit_var_file_path = QLineEdit(self)
        self.edit_var_file_path.setReadOnly(True)

        #选择变量文件的路径
        self.btn_sel_var_file = QPushButton(self)
        self.btn_sel_var_file.setText('选择变量文件')
        self.btn_sel_var_file.clicked.connect(self.click_btn_sel_var_file)

        #变量地址的路径显示窗口
        self.edit_map_file_path = QLineEdit(self)
        self.edit_map_file_path.setReadOnly(True)

        #选择地址文件的路径
        self.btn_sel_map_file = QPushButton(self)
        self.btn_sel_map_file.setText('选择地址文件')
        self.btn_sel_map_file.clicked.connect(self.click_btn_sel_map_file)

        #配置文件的路径显示窗口
        self.edit_config_file_path = QLineEdit(self)
        self.edit_config_file_path.setReadOnly(True)

        #选择配置文件的路径
        self.btn_save_config_file = QPushButton(self)
        self.btn_save_config_file.setText('另存为')
        self.btn_save_config_file.clicked.connect(self.click_btn_save_config_file)

        #选择配置文件的路径
        self.btn_sel_config_file = QPushButton(self)
        self.btn_sel_config_file.setText('选择配置文件')
        self.btn_sel_config_file.clicked.connect(self.click_btn_sel_config_file)



        #布局
        self.gridLayout.addWidget(self.top_frame,0,0,1,3)

        self.gridLayout.addWidget(self.btn_reload,1,0,1,1)
        self.gridLayout.addWidget(self.btn_manual_refresh,1,1,1,1)
        self.gridLayout.addWidget(self.btn_auto_refresh,1,2,1,1)

        self.gridLayout.addWidget(self.edit_ip,2,0,1,1)
        self.gridLayout.addWidget(self.edit_port,2,1,1,1)
        self.gridLayout.addWidget(self.btn_reset_ip,2,2,1,1)

        self.gridLayout.addWidget(self.edit_format_file_path,3,0,1,2)
        self.gridLayout.addWidget(self.btn_sel_format_file,3,2,1,1)

        self.gridLayout.addWidget(self.edit_var_file_path,4,0,1,2)
        self.gridLayout.addWidget(self.btn_sel_var_file,4,2,1,1)

        self.gridLayout.addWidget(self.edit_map_file_path,5,0,1,2)
        self.gridLayout.addWidget(self.btn_sel_map_file,5,2,1,1)

        self.gridLayout.addWidget(self.edit_config_file_path,6,0,1,1)
        self.gridLayout.addWidget(self.btn_save_config_file,6,1,1,1)
        self.gridLayout.addWidget(self.btn_sel_config_file,6,2,1,1)
        self.gridLayout.addWidget(self.transport_status,7,0,1,3)
        
        self.setLayout(self.gridLayout)

    def update_transport_status(self, message):
        self.transport_status.setText(message)
        print(message)

    def init_frame_gui(self):
        self.sub_btns_layout = QGridLayout(self.sub_btns_widget)
        self.list_frame_btns: list[VarPushButton] = []
        self.list_frame_labels: list[QLabel] = []

    def regen_frame_gui(self):
        for btn in self.list_frame_btns:
            btn.deleteLater()

        for label in self.list_frame_labels:
            label.deleteLater()

        self.list_frame_labels.clear()
        self.list_frame_btns.clear()
        for var in self.variable_parser.get_variables():
            if var.address == '':
                check_exist_adress = self.map_parser.get_adress(var.map_name)
                if check_exist_adress < 0:
                    print(f'变量{var.map_name}很可能不存在, 已忽略, 请检查拼写。')
                    continue

            self.list_frame_labels.append(QLabel(self.sub_btns_widget, text = var.show_name, alignment = Qt.AlignmentFlag.AlignRight))

            tmp_btn = VarPushButton(self.sub_btns_widget, var)
            tmp_btn.clicked.connect(self.click_btn_edit_var)
            self.list_frame_btns.append(tmp_btn)

        for i in range(len(self.list_frame_btns)):
            self.sub_btns_layout.addWidget(self.list_frame_labels[i], i, 0, 1, 1)
            self.sub_btns_layout.addWidget(self.list_frame_btns[i], i, 1, 1, 1)

        self.is_var_btns_interactable = True

    def click_btn_reload(self):
        self.settings['config_path'] = self.config_file_path
        with open(self.setting_file_path, 'w', encoding = 'utf-8') as f:
            f.write(tomlkit.dumps(self.settings))

        self.detect_cnt += 1
        self.reload_all()

    def click_btn_sel_format_file(self):
        file_path, _ = QFileDialog.getOpenFileNames(self, '选择格式文件', os.path.dirname(self.format_file_path), '*.formats.c')
        if file_path:
            format_file_path = file_path[0]
            self.edit_format_file_path.setText(format_file_path)
            self.parser.load(format_file_path)
            self.format_file_path = format_file_path

    def click_btn_sel_var_file(self):
        file_path, _ = QFileDialog.getOpenFileNames(self, '选择变量文件', os.path.dirname(self.var_file_path), '*.var.toml')
        if file_path:
            var_file_path = file_path[0]
            self.edit_var_file_path.setText(var_file_path)
            self.var_file_path = var_file_path

    def click_btn_sel_map_file(self):
        file_path, _ = QFileDialog.getOpenFileNames(self, '选择地址文件', os.path.dirname(self.map_file_path), '*.map')
        if file_path:
            map_file_path = file_path[0]
            self.edit_map_file_path.setText(map_file_path)
            self.map_file_path = map_file_path

    def click_btn_sel_config_file(self):
        file_path, _ = QFileDialog.getOpenFileNames(self, '选择配置文件', os.path.dirname(self.config_file_path), '*.config.toml')
        if file_path:
            config_file_path = file_path[0]
            self.edit_config_file_path.setText(config_file_path)
            self.config_file_path = config_file_path

    def click_btn_save_config_file(self):
        file_path, _ = QFileDialog.getSaveFileName(self, '另存为', os.path.dirname(self.config_file_path), '*.config.toml')
        if file_path:

            self.write_config_to_file(file_path)

            self.config_file_path = file_path
            self.edit_config_file_path.setText(self.config_file_path)

    def write_config_to_file(self, file_path):
        self.this_config['format_file_path'] = self.format_file_path
        self.this_config['var_file_path'] = self.var_file_path
        self.this_config['map_file_path'] = self.map_file_path

        self.this_config['local_ip'] = self.local_ip
        self.this_config['local_port'] = self.local_port

        self.this_config['remote_ip'] = self.remote_ip
        self.this_config['remote_port'] = self.remote_port

        self.this_config['broadcast_port'] = self.broadcast_port
        self.this_config['lazy_bytes_num'] = self.lazy_bytes_num
        self.this_config['pub_pack_cnt'] = self.pub_pack_cnt

        with open(file_path, 'w', encoding = 'utf-8') as f:
            f.write(tomlkit.dumps(self.this_config))


    def click_btn_reset_ip(self):
        reply = QMessageBox.warning(self, '修改IP地址', 
                            '修改本机IP地址需要配合远端程序一并修改, 仅当你理解这是什么意思的时候才该继续',
                            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                            QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            tmp_ip_txt = self.edit_ip.text()
            # 检测原本是否是自动配置IP的配置
            if re.match('^(169\.254\.)((25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\\.)(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$',
                                tmp_ip_txt) and self.orig_local_ip == '0.0.0.0':
                self.local_ip = self.orig_local_ip
            else:
                self.local_ip = tmp_ip_txt
                self.orig_local_ip = self.local_ip
            self.local_port = int(self.edit_port.text())

            if os.path.exists(self.config_file_path):
                self.write_config_to_file(self.config_file_path)
                self.click_btn_reload()

        else:
            self.edit_ip.setText(self.local_ip)
            self.edit_port.setText(str(self.local_port))


    def click_btn_edit_var(self):
        if self.pid_transaction_active.is_set():
            print('PID transaction in progress; manual variable write blocked')
            return
        if self.is_com_reload:
            print('正在重建通讯, 请稍候……')
            return

        if not self.is_var_btns_interactable:
            print('仍有未发送的指令, 请检查以太网连接或远程程序。')
            return
        
        sender: VarPushButton = self.sender()

        var_info = sender.info
        tmp_lower_pack_type = var_info.pack_type.lower()

        current_value_text = sender.text()
        if current_value_text == '点击修改数值':
            current_value_text = ''

        tmp_value, ok = QInputDialog.getText(self, f'修改{var_info.show_name}的数值', f'{var_info.show_name}=', text = current_value_text)
        try:
            tmp_value = ast.literal_eval(tmp_value)
        except BaseException:
            ok = False
        else:
            if tmp_lower_pack_type in ['h', 'i', 'q']:
                if not re.fullmatch('\d+', str(tmp_value)):
                    ok = False
                else:
                    tmp_value = self.offset_masked_value(tmp_value, var_info.mask)
        
        if ok:
            self.set_all_var_btns_interactable(False)

            tmp_base_address = self.get_var_address(var_info.map_name, var_info.address)

            if tmp_base_address >= 0:

                tmp_address = tmp_base_address + var_info.offset
                tmp_real_msg = struct.pack(f'<IH{var_info.mask_type}{var_info.pack_type}I', tmp_address, var_info.size_bit, var_info.mask, tmp_value, tmp_address)

                msg_info = dict(msg = tmp_real_msg,
                                send_obj = sender)

                self.send_msg(msg_info)
                # self.send_msg(tmp_real_msg)
                self.this_clicked_var_btn.append(sender)
            else:
                print(f'变量{var_info.map_name}很可能不存在!')


    def find_first_nonzero_bit(self, mask: int) -> int:
        if mask == 0:
            return -1
        else:
            return (mask & -mask).bit_length() - 1

    def un_offset_masked_value(self, value: int, mask: int) -> int:
        tmp_bit_offset = self.find_first_nonzero_bit(mask)
        if tmp_bit_offset >=0:
            return (value >> tmp_bit_offset)
        return value

    def offset_masked_value(self, value: int, mask: int) -> int:
        tmp_bit_offset = self.find_first_nonzero_bit(mask)
        if tmp_bit_offset >=0:
            return (value << tmp_bit_offset)
        return value

    def send_msg(self, msg: dict[str, bytes|VarPushButton]):
        if hasattr(self, 'thread_socket') and self.thread_socket != None:
            # self.set_all_var_btns_interactable(False)
            self.thread_socket.send_bytes.append(msg)

            self.thread_socket.send_step = 1
        else:
            print('socket未正确创建!')

    def send_msgs(self, msgs: list[bytes]):
        if hasattr(self, 'thread_socket') and self.thread_socket != None:
            if self.thread_socket.send_step != 1:
                for msg in msgs:
                    self.thread_socket.send_bytes.append(msg)

                self.thread_socket.send_step = 1
        else:
            print('socket未正确创建!')

    def received_feedback_msg(self, feedback_info: dict):
        try:
            tmp_btn = self.this_clicked_var_btn.popleft()
        except BaseException:
            return
        
        tmp_btn = feedback_info.get('btn_obj', None)
        if tmp_btn is None:
            return 
        feedback_msg = feedback_info.get('lazy', None)
        if feedback_msg is None:
            return 

        tmp_info: Variable_info = tmp_btn.info
        tmp_unpack_format = f'<hIH{tmp_info.mask_type}{tmp_info.pack_type}I'
        tmp_value = struct.unpack(tmp_unpack_format, feedback_msg[0:struct.calcsize(tmp_unpack_format)])[4]

        # tmp_is_hex = (tmp_info.show_format == 'hex')

        if tmp_info.pack_type in ['H', 'h', 'I', 'i', 'Q', 'q']:
            #整数
            if tmp_info.show_format == 'hex':
                tmp_show_txt = '0x' + format(self.un_offset_masked_value(tmp_value, tmp_info.mask),
                                      f'0{int(tmp_info.size_bit/4)}x')
            elif tmp_info.show_format == 'bin':
                tmp_show_txt = '0b' + format(self.un_offset_masked_value(tmp_value, tmp_info.mask),
                                      f'0{tmp_info.size_bit}b')
            else:
                tmp_show_txt = f'{self.un_offset_masked_value(tmp_value, tmp_info.mask)}'
            tmp_btn.setText(tmp_show_txt)
        elif tmp_info.pack_type in ['f', 'd']:
            #小数
            tmp_btn.setText(f'{tmp_value:.6f}')

    def btn_auto_refresh_toggled(self, checked: bool):
        if checked:
            if self.is_com_reload:
                print('正在重建通讯, 请稍候……')
                self.btn_auto_refresh.setChecked(False)
                return
            self.timer_auto_refresh.start()
        else:
            self.timer_auto_refresh.stop()

    def refresh_all_vars(self):
        if self.pid_transaction_active.is_set():
            return
        if self.is_com_reload:
            print('正在重建通讯, 请稍候……')
            return
        
        if len(self.this_clicked_var_btn) != 0:
            return

        list_msgs = []
        for btn in self.list_frame_btns:
            self.this_clicked_var_btn.append(btn)
            tmp_info = btn.info

            # 检测是否是固定内存地址
            # if tmp_info.address == '':
            #     tmp_base_adress = self.map_parser.get_adress(tmp_info.map_name)
            # else:
            #     try:
            #         tmp_base_adress = int(tmp_info.address, base = 16)
            #     except BaseException:
            #         tmp_base_adress = -1

            tmp_base_address = self.get_var_address(tmp_info.map_name, tmp_info.address)

            if tmp_base_address >= 0:
                tmp_address = tmp_base_address + tmp_info.offset
                tmp_real_msg = struct.pack(f'<IH{tmp_info.mask_type}{tmp_info.pack_type}I', 
                                        tmp_address, tmp_info.size_bit | 0xAA00, tmp_info.mask, 0, tmp_address)
                tmp_msg_info = dict(msg = tmp_real_msg,
                                send_obj = btn)
                list_msgs.append(tmp_msg_info)
                # list_msgs.append(tmp_real_msg)
            else:
                continue
        self.send_msgs(list_msgs)

    def get_var_address(self, var_name, pre_address) -> int:
        if pre_address == '':
            tmp_base_adress = self.map_parser.get_adress(var_name)
        else:
            try:
                tmp_base_adress = int(pre_address, base = 16)
            except BaseException:
                tmp_base_adress = -1

        return tmp_base_adress


    def set_all_var_btns_interactable(self, state: bool):
        self.is_var_btns_interactable = state

    def send_finish(self):
        self.set_all_var_btns_interactable(True)
        if not self.thread_socket.send_bytes and not self.thread_socket.feedback_state:
            self.thread_socket.send_step = 0
        # self.btn_manual_refresh.setDisabled(False)


if __name__ == '__main__':

    app = QApplication(sys.argv)
    ex = Control_panel()
    ex.show()
    sys.exit(app.exec())
