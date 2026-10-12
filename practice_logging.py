
import logging
from pathlib import Path

# 在项目根目录创建 logs 文件夹
project_dir = Path(__file__).resolve().parent
log_dir = project_dir / "logs"
log_dir.mkdir(exist_ok=True)

log_file = log_dir / "dsp_service.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(log_file, encoding="utf-8"),
    ],
    force=True,
)

logger = logging.getLogger("dsp_mcp_service")


def main():
    logger.info("DSP MCP 模拟服务启动")
    logger.info("模拟设备连接成功")
    logger.info("温度读取成功：32.5 °C")
    logger.warning("当前使用的是模拟数据")
    logger.error("模拟错误：DSP 设备未连接")

    print("日志文件位置：", log_file)


if __name__ == "__main__":
    main()
