
def main() -> None:
    # 1. 用字典保存模拟 DSP 状态
    dsp_status = {
        "device": "DSP_SIMULATOR",
        "connected": True,
        "sampling_rate_hz": 20000,
        "temperature_c": 32.5,
        "timestamp": "SIMULATED_TIME",
        "status": "normal",
        "rotor_speed_rpm":0.0,
    }

    # 2. 用列表保存模拟采样值
    displacement_values = [0.10, 0.12, 0.11, 0.15, 0.13,0.18]

    # 3. 用列表保存模拟日志
    logs = [
        "SIMULATOR_STARTED",
        "SIMULATED_DATA_READY",
    ]

    # 4. 输出设备基本信息
    print("===== DSP 状态查询 =====")
    print("设备名称：", dsp_status["device"])
    print("连接状态：", dsp_status["connected"])
    print("采样率：", dsp_status["sampling_rate_hz"], "Hz")
    print("温度：", dsp_status["temperature_c"], "°C")
    print("数据时间：", dsp_status["timestamp"])
    print("电动机转速：",dsp_status["rotor_speed_rpm"],"km/h")

    # 5. 根据连接状态判断
    if dsp_status["connected"]:
        print("设备状态：", dsp_status["status"])
    else:
        print("读取失败：DSP 未连接")

    # 6. 遍历模拟采样数据
    print("\n===== 模拟位移采样值 =====")
    for value in displacement_values:
        print(value, "um")

    # 7. 遍历模拟日志
    print("\n===== 模拟运行日志 =====")
    for log in logs:
        print(log)


if __name__ == "__main__":
    main()
