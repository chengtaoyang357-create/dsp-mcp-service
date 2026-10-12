

def get_dsp_status():
    """获取模拟 DSP 设备状态。"""
    return {
        "device": "DSP_SIMULATOR",
        "connected": True,
        "status": "normal",
    }



def get_displacement_data():
    """获取模拟位移采样数据。"""
    return {
        "values": [0.10, 0.12, 0.11, 0.15, 0.13],
        "unit": "um",
        "timestamp": "SIMULATED_TIME",
        "simulated": True,
        "status": "success",
    }


def get_recent_logs():
    """获取模拟运行日志。"""
    return [
        "服务启动",
        "模拟设备连接",
        "读取数据成功",
    ]
def read_simulated_temperature(connected):
     try:
        if not connected:
            raise ConnectionError("DSP 设备未连接")

        return {
            "value": 32.5,
            "unit": "°C",
            "status": "success",
            "simulated": True,
        }

     except ConnectionError as error:
        return {
            "value": None,
            "unit": "°C",
            "status": "error",
            "error": str(error),
            "simulated": True,
        }


def main():
    status = get_dsp_status()
    data = get_displacement_data()
    logs = get_recent_logs()

    print("===== DSP 状态 =====")
    print(status)

    print("\n===== 位移数据 =====")
    print(data)
    print("采样单位：", data["unit"])
    print("采样时间：", data["timestamp"])
    print("是否为模拟数据：", data["simulated"])

    print("\n===== 运行日志 =====")
    for log in logs:
        print(log)

    print(read_simulated_temperature(True))
    print(read_simulated_temperature(False))

if __name__ == "__main__":
    main()



