
import json

from mcp.types import TextContent


def parse_tool_result(result) -> dict:
    """把 MCP 工具调用结果转换成统一的 Python 字典。"""

    # 第一层：检查 MCP 是否报告工具执行错误
    if result.is_error:
        messages = []

        for block in result.content:
            if isinstance(block, TextContent):
                messages.append(block.text)

        return {
            "status": "error",
            "data": None,
            "error": "\n".join(messages) or "MCP 工具执行失败",
        }

    # 第二层：优先使用结构化结果
    data = getattr(result, "structured_content", None)

    # 第三层：如果没有结构化结果，再尝试解析文本 JSON
    if data is None:
        text_parts = []

        for block in result.content:
            if isinstance(block, TextContent):
                text_parts.append(block.text)

        if not text_parts:
            return {
                "status": "error",
                "data": None,
                "error": "工具没有返回可解析的文本或结构化数据",
            }

        try:
            data = json.loads("\n".join(text_parts))
        except json.JSONDecodeError:
            return {
                "status": "error",
                "data": None,
                "error": "工具返回内容不是有效的 JSON",
            }

    # 第四层：检查数据类型
    if not isinstance(data, dict):
        return {
            "status": "error",
            "data": None,
            "error": "工具返回的数据不是 JSON 对象",
        }

    # 新版工具使用统一包络；显式缺少 data 的成功包不能继续当成功处理。
    if data.get("status") == "success" and "data" in data and data["data"] is None:
        return {
            "status": "error",
            "data": data,
            "error": "工具成功响应缺少 data 数据",
        }

    # 第五层：检查业务状态
    if data.get("status") != "success":
        return {
            "status": "error",
            "data": data,
            "error": data.get("error", "工具业务执行失败"),
        }

    return {
        "status": "success",
        "data": data,
        "error": None,
    }
