import numpy as np
import numexpr as ne
import pyqtgraph as pg
import sys
from PySide6.QtWidgets import QWidget, QApplication, QFrame, QGridLayout, QLabel, \
                        QPushButton, QVBoxLayout, QLineEdit, QInputDialog, QFileDialog
from PySide6.QtCore import Qt, QTimer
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

class Oscilloscope(QWidget):
    update_curve_signal = QtSignal(name ='update_curve')

    def __init__(self, input_config = dict()):
        super(Oscilloscope, self).__init__()

        self.default_config = {
            'tags' : '',
            'len' : '5000',
            'port': '11037',
            'time_name' : 'time',
            'refresh_count' : '40',
            'opengl' : 'True',
            'xrange': '10~0',
            'yrange': '10~0'
        }

        self.default_config.update(input_config)

        # pyqtgraph全局设置
        self.is_opengl = bool(self.default_config.get('opengl', 'True'))
        self.plot_theme = self.default_config.get('plot_theme', '')
        if self.plot_theme == '':
            self.plot_theme = self.default_config.get('theme', '')
            if self.plot_theme == '':
                self.plot_theme = 'dark'

        if self.plot_theme == 'light':
            pg.setConfigOptions(useOpenGL = self.is_opengl, background = '#f8f9fa', foreground = '#4d5157')
        else:
            pg.setConfigOptions(useOpenGL = self.is_opengl)
        
        #客户端订阅初始化
        self.context = zmq.Context()
        self.socket = self.context.socket(zmq.SUB)
        self.socket.connect(f'tcp://localhost:{self.default_config["port"]}')

        #订阅标签初始化，默认无标签
        self.target_tags_y = [] # y轴的标签，可重复，用于生成对应的曲线，但实际数据存储仍不重复
        self.target_tags_x = set() # x轴的标签，不重复

        self.dict_tags_y_to_x = dict() # y轴所对应的x轴标签查询表

        self.tags_x_expr: list[str] = []
        self.tags_y_expr: list[str] = []

        self.socket.setsockopt(zmq.SUBSCRIBE, b'')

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

        #多线程定时从服务端接受订阅
        self.thread_test_auto_data = threading.Thread(target = self.loop_read_data_from_server)
        self.thread_test_auto_data.daemon = True
        self.thread_test_auto_data.start()
            
    def update_curves_data(self):
        '在主线程中更新曲线数据'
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
        points_len_validator.setRange(0, 1000000)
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

        scope_widget = pg.GraphicsLayoutWidget(self.frame)

        verticalLayout.addWidget(scope_widget)
        self.plots = scope_widget.addPlot()
        try:
            x_ranges = [float(x) for x in self.default_config.get('xrange', '10~0').split('~')]
            y_ranges = [float(x) for x in self.default_config.get('yrange', '10~0').split('~')]
            if x_ranges[0] < x_ranges[1]:
                self.plots.setYRange(x_ranges[0], x_ranges[1], padding = 0)
            if y_ranges[0] < y_ranges[1]:
                self.plots.setYRange(y_ranges[0], y_ranges[1], padding = 0)
        except BaseException:
            pass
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
        origin_curves_num = len(self.curves)

        #此处加锁，避免这时更新曲线
        for _ in range(origin_curves_num):
            tmp_curve = self.curves.pop()
            self.plots.removeItem(tmp_curve)

        tmp_cnt = 0
        for tag in self.target_tags_y:
            self.curves.append(self.plots.plot(pen = self.colors[tmp_cnt], name = tag))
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
            with self.lock_curve and self.lock_deque:
                self.max_points = points_num

        self.points_len_box.setText(str(self.max_points))

        #更新曲线与数据存储空间
        with self.lock_curve and self.lock_deque:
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


    def btn_expand_click(self):
        value, ok = QInputDialog.getMultiLineText(self, '设置标签', '请输入标签及表达式:', \
                                                    text='\n'.join(self.tags_input_text.split(';')))
        if ok:
            tmp_input_text = ';'.join([x.strip(';') for x in value.split('\n')])
            self.tags_input_text = tmp_input_text.strip(';')
            self.tags_box.setText(self.tags_input_text)
        

    def read_data_from_server(self):
        '从发布端获取信息'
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
        while True:
            # if self.is_pause:
            #     time.sleep(1)
            # else:
            #     self.read_data_from_server()
            #     # 接收服务端广播的时间相对较长，延时降低CPU负载
            #     time.sleep(0.00001)
            # 暂停时仅不刷新界面，仍处理数据
            self.read_data_from_server()
            # 接收服务端广播的时间相对较长，延时降低CPU负载
            time.sleep(0.00001)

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