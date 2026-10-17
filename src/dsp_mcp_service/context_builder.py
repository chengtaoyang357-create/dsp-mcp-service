
from datetime import datetime, timezone


def build_dsp_context(
    status_result: dict,
    temperature_result: dict,
) -> dict:
    """将已解析的 MCP 工具结果整理为 DSP 上下文。"""

    # status_result 和 temperature_result
    # 都是 parse_tool_result() 的返回值。
    context = {
        "context_type": "dsp_snapshot",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "device": None,
        "connected": None,
        "temperature": None,
        "errors": [],
    }

    # 处理设备状态
    if status_result.get("status") == "success":
        status_data = status_result.get("data", {})

        context["device"] = status_data.get("device")
        context["connected"] = status_data.get("connected")

        if status_data.get("status") != "success":
            context["errors"].append("设备状态查询未成功")
    else:
        context["errors"].append(
            "设备状态查询失败："
            + str(status_result.get("error", "未知错误"))
        )

    # 处理温度结果
    if temperature_result.get("status") == "success":
        temperature_data = temperature_result.get("data", {})
        data = temperature_data.get("data", {})

        context["temperature"] = {
            "value": data.get("value"),
            "unit": data.get("unit"),
            "timestamp": temperature_data.get("timestamp"),
            "simulated": temperature_data.get("simulated"),
        }

        if data.get("device") and context["device"] is None:
            context["device"] = data["device"]

    else:
        context["errors"].append(
            "温度读取失败："
            + str(temperature_result.get("error", "未知错误"))
        )

    return context


def render_context(context: dict) -> str:
    """把结构化 DSP 上下文转换成模型容易理解的文本。"""

    lines = [
        "DSP 设备信息",
        f"设备：{context.get('device') or '未知'}",
        f"连接状态：{context.get('connected')}",
    ]

    temperature = context.get("temperature")

    if temperature is not None:
        value = temperature.get("value")
        unit = temperature.get("unit") or ""

        if value is None:
            lines.append("温度：没有可用读数")
        else:
            lines.append(f"温度：{value} {unit}".strip())

        lines.append(
            f"读取时间：{temperature.get('timestamp') or '未知'}"
        )

        simulated = temperature.get("simulated")

        if simulated is True:
            lines.append("数据来源：模拟数据，不代表真实硬件测量")
        elif simulated is False:
            lines.append("数据来源：非模拟数据；仍需确认硬件链路和测量有效性")
        else:
            lines.append("数据来源：未知，不能确认是否为模拟数据")

    else:
        lines.append("温度：没有可用读数")

    if context.get("errors"):
        lines.append("需要注意的问题：")
        for error in context["errors"]:
            lines.append(f"- {error}")

    return "\n".join(lines)