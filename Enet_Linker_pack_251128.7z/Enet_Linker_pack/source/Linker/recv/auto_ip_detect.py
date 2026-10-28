
import threading
import time
import psutil
import re

class Thread_local_ip_detector(threading.Thread):

    def __init__(self, local_ip: str, local_port: int):
        super().__init__()
        self.daemon = True

        self.init_ip = local_ip
        self.local_ip = local_ip
        self.local_port = local_port

        self.is_stop = False

        self.is_ready = False

        self.is_in_sleep = False

        self.ref = 0


    def run(self):
        if self.local_ip == '0.0.0.0':
            local_auto_ipv4 = []
            # tmp_net_if_addrs = psutil.net_if_addrs()
            while not self.is_stop:
                if self.is_in_sleep:
                    time.sleep(1)
                    continue

                local_auto_ipv4.clear()
                initial_counters = psutil.net_io_counters(pernic = True)
                time.sleep(0.2)
                later_counters = psutil.net_io_counters(pernic = True)
                recved_es = []
                for e in later_counters.keys():
                    if e in initial_counters.keys():
                        orig_recv = initial_counters[e].bytes_recv
                        if later_counters[e].bytes_recv - orig_recv > 0:
                            recved_es.append(e)
                for e in recved_es:
                    tmp_net_if_addrs = psutil.net_if_addrs()
                    tmp_ips = [x.address for x in tmp_net_if_addrs[e]]
                    for tmp_ip in tmp_ips:
                        if re.match('^(169\.254\.)((25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\\.)(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$',
                                tmp_ip):
                            local_auto_ipv4.append(tmp_ip)
                if len(local_auto_ipv4) == 1:
                    self.local_ip = local_auto_ipv4[0]
                    self.is_ready = True
                    self.go_sleep()
                    # break

        self.is_stop = True

    def stop(self):
        self.is_stop = True

    def go_sleep(self):
        self.is_in_sleep = True
    
    def go_wake(self):
        self.ref = 0
        self.is_ready = False
        self.is_in_sleep = False

    def check_sleep(self):
        return self.is_in_sleep

    def check_ready(self):
        self.ref += 1
        return self.is_ready










