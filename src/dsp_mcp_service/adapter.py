
import json
from datetime import datetime, timezone
from pathlib import Path


def load_config():
    """从项目根目录读取配置文件。"""
    project_dir = Path(__file__).resolve().parents[2]
    config_path = project_dir / "config.json"

    try:
        with config_path.open("r", encoding="utf-8") as file:
            config = json.load(file)

    except FileNotFoundError:
        raise RuntimeError("配置读取失败：找不到 config.json")

    except json.JSONDecodeError as error:
        raise RuntimeError(
            f"配置读取失败：JSON 格式不正确，{error}"
        ) from error

    required_keys = [
        "device_name",
        "sampling_rate_hz",
        "simulation_mode",
        "temperature_c",
    ]

    for key in required_keys:
        if key not in config:
            raise RuntimeError(f"配置读取失败：缺少字段 {key}")

    return config


def get_dsp_status():
    """获取模拟 DSP 设备状态。"""
    config = load_config()

    return {
        "device": config["device_name"],
        "connected": True,
        "status": "normal",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "simulated": config["simulation_mode"],
    }


def get_simulated_temperature(connected=True):
    """获取模拟温度；connected=False 时模拟断连。"""
    config = load_config()

    if not connected:
        return {
            "device": config["device_name"],
            "value": None,
            "unit": "°C",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "status": "error",
            "error": "DSP 设备未连接",
            "simulated": config["simulation_mode"],
        }

    return {
        "device": config["device_name"],
        "value": config["temperature_c"],
        "unit": "°C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "success",
        "simulated": config["simulation_mode"],
    }


def get_displacement_data():
    """获取模拟位移采样数据。"""
    return {
        "values": [0.10, 0.12, 0.11, 0.15, 0.13],
        "unit": "um",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "success",
        "simulated": True,
    }


def get_recent_logs():
    """获取模拟运行日志。"""
    return [
        "服务启动",
        "模拟设备连接",
        "读取数据成功",
    ]
