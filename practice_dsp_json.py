
import json
from datetime import datetime, timezone
from pathlib import Path


def load_config():
    """读取项目配置。"""
    project_dir = Path(__file__).resolve().parent
    config_path = project_dir / "config.json"

    with config_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def get_simulated_temperature(config):
    """根据配置返回模拟温度。"""
    return {
        "device": config["device_name"],
        "value": config["temperature_c"],
        "unit": "°C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "success",
        "simulated": config["simulation_mode"],
    }


def main():
    try:
        config = load_config()
        result = get_simulated_temperature(config)

        print("===== DSP 查询结果 =====")
        print(json.dumps(result, ensure_ascii=False, indent=2))

    except FileNotFoundError:
        print("错误：找不到 config.json")

    except json.JSONDecodeError:
        print("错误：config.json 格式不正确")

    except KeyError as error:
        print("错误：配置缺少字段", error)


if __name__ == "__main__":
    main()
