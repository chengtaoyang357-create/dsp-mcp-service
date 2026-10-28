
from datetime import datetime, timezone
from typing import Any


def make_response(
    status: str,
    data: Any = None,
    simulated: bool = True,
    error: str | None = None,
    source: str | None = None,
) -> dict:
    """生成统一的 DSP 工具响应。"""

    if status not in ("success", "error"):
        raise ValueError("status 只能是 success 或 error")

    if status == "success" and error is not None:
        raise ValueError("成功响应不能包含 error")

    if status == "error" and not error:
        raise ValueError("失败响应必须提供 error")

    if status == "error":
        data = None

    response = {
        "status": status,
        "data": data,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "simulated": simulated,
        "error": error,
    }
    if source is not None:
        response["source"] = source
    return response
