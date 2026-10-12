
import json

from adapter import (
    get_dsp_status,
    get_simulated_temperature,
    get_displacement_data,
    get_recent_logs,
)


def main():
    print("===== 1. DSP 状态 =====")
    print(json.dumps(
        get_dsp_status(),
        ensure_ascii=False,
        indent=2,
    ))

    print("\n===== 2. 正常温度读取 =====")
    print(json.dumps(
        get_simulated_temperature(True),
        ensure_ascii=False,
        indent=2,
    ))

    print("\n===== 3. 模拟设备断连 =====")
    print(json.dumps(
        get_simulated_temperature(False),
        ensure_ascii=False,
        indent=2,
    ))

    print("\n===== 4. 位移采样数据 =====")
    print(json.dumps(
        get_displacement_data(),
        ensure_ascii=False,
        indent=2,
    ))

    print("\n===== 5. 运行日志 =====")
    for log in get_recent_logs():
        print(log)


if __name__ == "__main__":
    main()
