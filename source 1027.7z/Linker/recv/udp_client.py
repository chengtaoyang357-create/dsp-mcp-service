import socket
import struct
import numpy as np

import threading
import collections
import time

import zmq
import psutil

import re

from PySide6.QtCore import Signal as QtSignal, QThread, QObject

class Thread_signal(QObject):
    send_finish_signal = QtSignal()
    feedback_signal = QtSignal(dict)

class Thread_socket(threading.Thread):

    def __init__(self, local_ip: str, local_port: int, remote_ip: str, remote_port:int, 
                    bytes_size: int, cut_bytes_size: int, lazy_bytes_size: int):
        super().__init__()

        self.daemon = True
        self.thread_signal = Thread_signal()

        self.local_ip = local_ip
        self.local_port = local_port

        self.remote_ip = remote_ip
        self.remote_port = remote_port

        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1*1024*1024)
        self.socket.bind((self.local_ip, self.local_port))
        self.socket.settimeout(1)

        self.buffer = collections.deque(maxlen = 65536)

        self.run_flag = True
        self.is_stopped = False

        #接收到的字节长度
        self.bytes_size = bytes_size
        self.cut_bytes_size = cut_bytes_size
        self.lazy_bytes_size = lazy_bytes_size

        self.shadow_bytes_size = self.bytes_size
        self.shadow_cut_bytes_size = self.cut_bytes_size
        self.shadow_lazy_bytes_size = self.lazy_bytes_size

        self.lazy_data = None

        #要发送的字节长度
        self.send_bytes = collections.deque(maxlen = 1024)
        self.send_step = 0

        self.this_msg_id = -1
        self.last_send_msg_id = -1
        self.this_rec_msg_id = -1

        self.feedback_state = 0

        self.stored_send_bytes = None
        self.stored_send_btn = None

        self.resend_cnt = 1000

        self.send_msg_id = 10

        self.is_soft_reset = False

        self.wait_re_connect = False

    def part_reset(self, bytes_size: int, cut_bytes_size: int, lazy_bytes_size: int):
        
        self.shadow_bytes_size = bytes_size
        self.shadow_cut_bytes_size = cut_bytes_size
        self.shadow_lazy_bytes_size = lazy_bytes_size

        self.is_soft_reset = True




    def run(self):
        while self.run_flag:
            if self.is_soft_reset:
                self.bytes_size = self.shadow_bytes_size
                self.cut_bytes_size = self.shadow_cut_bytes_size
                self.lazy_bytes_size = self.shadow_lazy_bytes_size

                self.is_soft_reset = False
                time.sleep(0.0001)
                continue

            if self.wait_re_connect:
                tmp_net_if_addrs = psutil.net_if_addrs().values()
                tmp_ips = [y.address for x in tmp_net_if_addrs for y in x]
                if self.local_ip in tmp_ips:
                    try:
                        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1*1024*1024)
                        self.socket.bind((self.local_ip, self.local_port))
                        self.socket.settimeout(1)
                        self.wait_re_connect = False
                    except BaseException:
                        pass
                time.sleep(0.0001)
                continue

            try:
                tmp_data, _ = self.socket.recvfrom(self.bytes_size + self.lazy_bytes_size)
                # print(len(tmp_data))
            except socket.timeout:
                tmp_net_if_addrs = psutil.net_if_addrs().values()
                tmp_ips = [y.address for x in tmp_net_if_addrs for y in x]
                if self.local_ip not in tmp_ips:
                    self.wait_re_connect = True
                    self.release()
                    
                time.sleep(0)
                continue

            except BaseException as e:
                print(e)
                pass
            else:
                self.resend_cnt -= 1
                # lazy区域放在尾部
                self.buffer.append(tmp_data[0:self.bytes_size])
                self.lazy_data = tmp_data[self.bytes_size:]

                # lazy区域放在头部
                # self.buffer.append(tmp_data[self.lazy_bytes_size:])
                # self.lazy_data = tmp_data[0:self.lazy_bytes_size]
                self.this_rec_msg_id = struct.unpack('<h30x', self.lazy_data)[0]

            time.sleep(0)

            if self.lazy_data != None and self.last_send_msg_id != self.this_msg_id:
                #判断上次发送的信息id和本次发送的信息id是否一致
                if self.this_msg_id == self.this_rec_msg_id:
                    # 判断本次发送的信息id和本次收到的信息id是否一致
                    # 收到消息后才更新上一次发送消息的id，
                    # 否则第一次收到消息后便会回滚self.this_msg_id为self.last_send_msg_id，
                    # 导致收不到消息
                    self.last_send_msg_id = self.this_msg_id
                    tmp_feedback_info = dict(lazy = self.lazy_data, btn_obj = self.stored_send_btn)

                    self.thread_signal.feedback_signal.emit(tmp_feedback_info)
                    self.lazy_data = None
                    # 更新标志位使下一段消息可以被发送
                    self.feedback_state = 0
            time.sleep(0)

            if self.send_step > 0 and self.feedback_state != 1:
                try:
                    while True:
                        tmp_msg_info: dict = self.send_bytes.popleft()
                        if 'send_obj' in tmp_msg_info.keys() and 'msg' in tmp_msg_info.keys():
                            self.stored_send_bytes = tmp_msg_info['msg']
                            self.stored_send_btn = tmp_msg_info['send_obj']
                            break
                except IndexError:
                    # 没有更多的发送指令了，因此发送全部结束
                    # self.send_step = 0 #有竞争冒险，待调整
                    self.thread_signal.send_finish_signal.emit()
                else:
                    self.feedback_state = 1
                    self.this_msg_id = self.send_msg_id
                    self.socket.sendto(struct.pack('<h', self.send_msg_id) + self.stored_send_bytes, 
                                        (self.remote_ip, self.remote_port))
                    self.send_msg_id = (self.send_msg_id + 1) % 1000
            elif self.last_send_msg_id != self.this_msg_id and self.resend_cnt < 1:
                # 避免意外发生的丢包导致丢失查询指令，重新发送
                self.resend_cnt = 1000
                self.this_msg_id = self.send_msg_id
                self.socket.sendto(struct.pack('<h', self.send_msg_id) + self.stored_send_bytes, 
                                        (self.remote_ip, self.remote_port))
                self.send_msg_id = (self.send_msg_id + 1) % 1000
            
            time.sleep(0)

        self.release()
        self.is_stopped = True

    def stop(self):
        self.run_flag = False
        for _ in range(50):
            if self.is_stopped:
                return True
            time.sleep(0.01)
        return False

    def release(self):
        try:
            self.socket.close()
            for _ in range(100):
                if self.socket._closed:
                    break
                time.sleep(0.01)
            # print('close')
        except BaseException:
            pass

class Thread_publisher(threading.Thread):
    def __init__(self, thread_socket: Thread_socket, port: int, tags: list[str], \
                 unpack_format: str, repeat_time: int, pub_pack_cnt: int):
        super().__init__()

        self.daemon = True

        self.thread_socket = thread_socket

        self.context = zmq.Context()
        self.socket = self.context.socket(zmq.PUB)
        self.socket.bind(f'tcp://localhost:{port}')

        self.pack_sample_num = repeat_time

        self.tags = tags
        self.column_num = len(self.tags)

        self.unpack_format = unpack_format

        self.pub_buffer: dict[str, collections.deque] = dict()
        for tag in self.tags:
            self.pub_buffer[tag] = collections.deque()

        self.run_flag = True
        self.is_stopped = False

        self.pub_pack_cnt = pub_pack_cnt

        self.rest_data_time = self.pub_pack_cnt

        self.tmp_last_time = -1

        self.stored_np_array = None

    def run(self):
        while self.run_flag:
            try:
                tmp_bytes = self.thread_socket.buffer.popleft()
            except IndexError:
                pass
            else:
                unpack_data = struct.unpack(self.unpack_format, tmp_bytes)
                if self.column_num < 1:
                    # 设置不处理任何快速内存区域的数据
                    time.sleep(0)
                    continue

                np_data = np.array(unpack_data).reshape(self.pack_sample_num, self.column_num)

                tmp_time_list = []
                tmp_num = 0
                for i in range(self.pack_sample_num):
                    if i == 0:
                        if self.tmp_last_time < 0:
                            continue

                        tmp_num = (int(np_data[i,0] - self.tmp_last_time))
                    else:
                        tmp_num = (int(np_data[i,0] - np_data[(i-1),0]))
                    tmp_time_list.append(tmp_num)

                self.tmp_last_time = np_data[i,0]
                # time_threshold = 1

                if (max(tmp_time_list) > 1):
                    print(f'Timeout! Lose {max(tmp_time_list) - 1} points.')
                    # print(tmp_time_list)
                    # print('over Time!')


                self.rest_data_time -= 1

                if self.stored_np_array is None:
                    self.stored_np_array = np_data
                else:
                    self.stored_np_array = np.vstack((self.stored_np_array, np_data))

                if self.rest_data_time < 1:
                    self.rest_data_time = self.pub_pack_cnt

                    tmp_dict = dict(zip(self.tags, self.stored_np_array.transpose()))
                    self.socket.send_pyobj(tmp_dict)

                    # 自动保存数据测试, 目前1小时约7.5G的数据, 暂不启用
                    # with open('./data.csv', 'a', encoding = 'utf-8') as f:
                    #     np.savetxt(f, self.stored_np_array, fmt = '%f', delimiter = ',')

                    self.stored_np_array = None

            time.sleep(0)

        self.release()
        self.is_stopped = True

    def stop(self):
        self.run_flag = False
        for _ in range(50):
            if self.is_stopped:
                return True
            time.sleep(0.01)
        return False

    def release(self):
        try:
            self.socket.close()
            for _ in range(100):
                if self.socket._closed:
                    break
                time.sleep(0.01)
            self.context.term()
            # print('close')
        except BaseException:
            pass



if __name__ == '__main__':
    

    pass
