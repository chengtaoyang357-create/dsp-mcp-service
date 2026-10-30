
from collections import deque
from pathlib import Path


# 获取项目根目录：
# 当前文件位于 src/dsp_mcp_service/log_tools.py
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# 固定日志目录，避免读取任意路径
LOG_DIR = (PROJECT_ROOT / "logs").resolve()

# 默认日志文件
DEFAULT_LOG_FILE = LOG_DIR / "dsp_service.log"

# 最多允许返回 100 行日志
MAX_LINES = 100


def get_recent_logs(lines: int = 10) -> dict:
    """读取 DSP MCP 服务最近的日志，只读，不修改原文件。"""

    # 检查查询行数
    if isinstance(lines, bool) or not isinstance(lines, int):
        return {
            "status": "error",
            "logs": [],
            "count": 0,
            "error": "lines 必须是整数",
        }

    if lines < 1 or lines > MAX_LINES:
        return {
            "status": "error",
            "logs": [],
            "count": 0,
            "error": f"lines 必须在 1 到 {MAX_LINES} 之间",
        }

    # 确保日志文件位于允许访问的日志目录内
    log_file = DEFAULT_LOG_FILE.resolve()

    if not log_file.is_relative_to(LOG_DIR):
        return {
            "status": "error",
            "logs": [],
            "count": 0,
            "error": "日志文件路径不安全",
        }

    # 检查日志文件是否存在
    if not log_file.exists():
        return {
            "status": "error",
            "logs": [],
            "count": 0,
            "error": "日志文件不存在",
        }

    if not log_file.is_file():
        return {
            "status": "error",
            "logs": [],
            "count": 0,
            "error": "日志路径不是一个文件",
        }

    # 读取最近的日志
    try:
        with log_file.open("r", encoding="utf-8") as stream:
            recent = [line.rstrip("\r\n") for line in deque(stream, maxlen=lines)]

        return {
            "status": "success",
            "logs": recent,
            "count": len(recent),
        }

    except (OSError, UnicodeError):
        return {
            "status": "error",
            "logs": [],
            "count": 0,
            "error": "读取日志失败，请检查文件权限和编码",
        }
