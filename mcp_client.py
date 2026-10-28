"""Day 21: connect to the local MCP server and call read-only tools."""

import asyncio
import json
import os
import re
import shutil
import sys
import uuid
from pathlib import Path

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from dsp_mcp_service.client_result import parse_tool_result
from dsp_mcp_service.context_builder import build_dsp_context, render_context


PROJECT_ROOT = Path(__file__).resolve().parent


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def print_tool_result(tool_name: str, result) -> dict:
    """Show the MCP result, then explain whether it is usable."""
    print(f"\n===== 工具调用：{tool_name} =====")

    structured = getattr(result, "structured_content", None)
    if structured is not None:
        print("服务端结构化返回：")
        print(json.dumps(structured, ensure_ascii=False, indent=2, default=str))
    else:
        print("服务端文本返回：")
        for block in getattr(result, "content", []):
            text = getattr(block, "text", None)
            if text is not None:
                print(text)

    # 复用第 20 天写好的解析器，不在练习里重写业务解析逻辑。
    parsed = parse_tool_result(result)
    envelope = parsed.get("data")

    if getattr(result, "is_error", False):
        print("结果类别：MCP 工具调用错误（is_error=True）")
        print("错误：", parsed.get("error"))
        return parsed

    if parsed.get("status") == "error":
        if isinstance(envelope, dict) and envelope.get("status") == "error":
            print("结果类别：工具业务错误（MCP 调用完成，但业务 status=error）")
            print("业务错误：", parsed.get("error"))
            print("可用性：不可用")
            print("模拟数据：", envelope.get("simulated", "未提供"))
        else:
            print("结果类别：返回内容解析错误")
            print("解析错误：", parsed.get("error"))
        return parsed

    business_status = envelope.get("status") if isinstance(envelope, dict) else None
    simulated = envelope.get("simulated") if isinstance(envelope, dict) else None
    print("结果类别：正常结果")
    print("解析器判断：", parsed.get("status"))
    print("业务状态：", business_status or "未提供")
    print("模拟数据：", simulated if simulated is not None else "未提供")
    print("可用性：可用")

    if tool_name == "read_temperature":
        temperature = envelope.get("data", {})
        print("温度值：", temperature.get("value", "未提供"))
        print("温度单位：", temperature.get("unit", "未提供"))
        print("时间戳：", envelope.get("timestamp", "未提供"))
    elif tool_name == "read_recent_logs":
        log_data = envelope.get("data", {})
        logs = log_data.get("logs", [])
        print("日志条数：", log_data.get("count", len(logs)))
        print("日志内容：")
        for line in logs:
            print(f"- {line}")

    return parsed


def route_request(user_request: str, tool_names) -> dict:
    """用本地规则把中文请求映射为已注册工具和参数。"""
    text = user_request.strip()

    if not text:
        return {"ok": False, "error": "请求为空，请说明要查询状态、温度或日志。"}

    # 只拒绝明确的不支持操作，不把它改路由成其他查询。
    if "重启" in text:
        return {"ok": False, "error": "目前不支持重启设备，也不会调用其他工具代替。"}

    # 组合任务必须放在单工具规则之前，避免只识别成状态查询。
    if "状态" in text and "温度" in text:
        required_tools = {"get_dsp_status", "read_temperature"}
        missing_tools = required_tools - set(tool_names)
        if missing_tools:
            return {
                "ok": False,
                "error": f"服务端未注册所需工具：{', '.join(sorted(missing_tools))}",
            }
        return {
            "ok": True,
            "kind": "device_task",
            "intent": "查询设备状态和温度",
        }

    if "日志" in text:
        # 没写数量时使用工具要求的示例默认值 10；写了数量则先校验范围。
        count_match = re.search(r"(\d+)\s*条?\s*日志", text)
        lines = int(count_match.group(1)) if count_match else 10
        if not 1 <= lines <= 100:
            return {
                "ok": False,
                "error": f"日志条数 {lines} 超出范围，必须是 1 到 100。",
            }
        if "read_recent_logs" not in tool_names:
            return {"ok": False, "error": "服务端未注册 read_recent_logs。"}
        tool_request = {
            "tool": "read_recent_logs",
            "arguments": {"lines": lines},
        }
        return {
            "ok": True,
            "kind": "single_tool",
            "intent": "查看最近日志",
            "request": tool_request,
            "tool_name": "read_recent_logs",
            "arguments": {"lines": lines},
        }

    if "displacement" in text.lower() or chr(0x4F4D) + chr(0x79FB) in text:
        if "read_displacement" not in tool_names:
            return {"ok": False, "error": "read_displacement is not registered"}
        return {
            "ok": True,
            "kind": "single_tool",
            "intent": "read displacement telemetry",
            "request": {"tool": "read_displacement", "arguments": {}},
            "tool_name": "read_displacement",
            "arguments": {},
        }

    if "temperature" in text.lower() or chr(0x6E29) + chr(0x5EA6) in text:
        if "read_temperature" not in tool_names:
            return {"ok": False, "error": "read_temperature is not registered"}
        tool_request = {
            "tool": "read_temperature",
            "arguments": {},
        }
        return {
            "ok": True,
            "kind": "single_tool",
            "intent": "read temperature",
            "request": tool_request,
            "tool_name": "read_temperature",
            "arguments": {},
        }

    if "状态" in text:
        if "get_dsp_status" not in tool_names:
            return {"ok": False, "error": "服务端未注册 get_dsp_status。"}
        tool_request = {
            "tool": "get_dsp_status",
            "arguments": {},
        }
        return {
            "ok": True,
            "kind": "single_tool",
            "intent": "查询设备状态",
            "request": tool_request,
            "tool_name": "get_dsp_status",
            "arguments": {},
        }

    return {
        "ok": False,
        "error": "无法判断请求意图，请明确说明是查询状态、温度，还是查看日志。",
    }


def validate_tool_request(
    tool_request: dict,
    tool_names,
    tool_schemas: dict | None = None,
) -> str | None:
    """校验统一工具请求；返回 None 表示可以调用。"""
    if not isinstance(tool_request, dict):
        return "请求必须是字典。"

    if "tool" not in tool_request:
        return "请求缺少 tool 字段。"
    if not isinstance(tool_request["tool"], str) or not tool_request["tool"]:
        return "tool 必须是非空字符串。"

    tool_name = tool_request["tool"]
    if tool_name not in set(tool_names):
        return f"工具 {tool_name} 未在服务端注册，拒绝调用。"

    if "arguments" not in tool_request:
        return "请求缺少 arguments 字段。"
    arguments = tool_request["arguments"]
    if not isinstance(arguments, dict):
        return "arguments 必须是字典。"

    schema = (tool_schemas or {}).get(tool_name)
    if isinstance(schema, dict):
        properties = schema.get("properties", {})
        if not isinstance(properties, dict):
            properties = {}

        unknown_arguments = set(arguments) - set(properties)
        if unknown_arguments:
            return (
                f"工具 {tool_name} 不接受参数："
                f"{', '.join(sorted(unknown_arguments))}。"
            )

        required_arguments = schema.get("required", [])
        if not isinstance(required_arguments, (list, tuple, set)):
            required_arguments = []
        missing_arguments = set(required_arguments) - set(arguments)
        if missing_arguments:
            return (
                f"工具 {tool_name} 缺少参数："
                f"{', '.join(sorted(missing_arguments))}。"
            )

        for argument_name, value in arguments.items():
            definition = properties.get(argument_name, {})
            expected_type = (
                definition.get("type")
                if isinstance(definition, dict)
                else None
            )
            if expected_type == "integer" and type(value) is not int:
                return f"参数 {argument_name} 必须是整数，不能是布尔值或其他类型。"
            if expected_type == "boolean" and type(value) is not bool:
                return f"参数 {argument_name} 必须是布尔值。"
    else:
        # schema 不可用时，只对当前三个已知工具做最小安全校验。
        allowed_arguments = {
            "get_dsp_status": set(),
            "read_temperature": {"connected"},
            "read_displacement": set(),
            "read_recent_logs": {"lines"},
        }.get(tool_name)
        if allowed_arguments is None:
            return f"未取得工具 {tool_name} 的参数 schema，拒绝调用。"
        unknown_arguments = set(arguments) - allowed_arguments
        if unknown_arguments:
            return (
                f"工具 {tool_name} 不接受参数："
                f"{', '.join(sorted(unknown_arguments))}。"
            )
        if tool_name == "read_temperature" and "connected" in arguments:
            if type(arguments["connected"]) is not bool:
                return "参数 connected 必须是布尔值。"

    # schema 说明了类型，但 1 到 100 是日志工具的业务范围。
    if tool_name == "read_recent_logs":
        lines = arguments.get("lines", 10)
        if type(lines) is not int:
            return "参数 lines 必须是整数，不能是布尔值。"
        if not 1 <= lines <= 100:
            return "参数 lines 必须在 1 到 100 之间。"

    return None


async def execute_tool_request(
    session,
    tool_request: dict,
    tool_names,
    tool_schemas: dict | None = None,
) -> dict:
    """统一校验并执行一个工具请求。"""
    validation_error = validate_tool_request(
        tool_request,
        tool_names,
        tool_schemas,
    )
    if validation_error:
        print("请求校验拒绝：", validation_error)
        return {
            "ok": False,
            "status": "rejected",
            "error": validation_error,
            "request": tool_request,
        }

    tool_name = tool_request["tool"]
    arguments = tool_request["arguments"]
    print("统一请求：", tool_request)

    try:
        result = await session.call_tool(tool_name, arguments=arguments)
    except Exception as error:
        error_message = f"MCP 调用异常：{type(error).__name__}: {error}"
        print(error_message)
        return {
            "ok": False,
            "status": "failed",
            "error": error_message,
            "request": tool_request,
        }

    parsed = print_tool_result(tool_name, result)
    if parsed.get("status") != "success":
        print("工具请求结果：失败。")
        return {
            "ok": False,
            "status": "failed",
            "error": parsed.get("error"),
            "parsed": parsed,
            "raw_result": result,
            "request": tool_request,
        }

    print("工具请求结果：成功。")
    return {
        "ok": True,
        "status": "success",
        "parsed": parsed,
        "raw_result": result,
        "request": tool_request,
    }


def adapt_model_tool_call(model_tool_call) -> tuple[dict | None, str | None]:
    """将单个模型函数调用转换为统一工具请求，不执行工具。"""
    if not isinstance(model_tool_call, dict):
        return None, "模型工具调用必须是字典。"

    call_id = model_tool_call.get("id")
    if not isinstance(call_id, str) or not call_id:
        return None, "模型工具调用缺少有效的 id。"

    if model_tool_call.get("type") != "function":
        return None, "模型工具调用的 type 必须是 function。"

    function_call = model_tool_call.get("function")
    if not isinstance(function_call, dict):
        return None, "模型工具调用缺少有效的 function 对象。"

    tool_name = function_call.get("name")
    if not isinstance(tool_name, str) or not tool_name:
        return None, "模型工具调用缺少有效的工具名称。"

    arguments_text = function_call.get("arguments")
    if not isinstance(arguments_text, str):
        return None, "function.arguments 必须是 JSON 字符串。"

    try:
        arguments = json.loads(arguments_text)
    except json.JSONDecodeError as error:
        return None, f"function.arguments 不是合法 JSON：{error.msg}。"

    if not isinstance(arguments, dict):
        return None, "function.arguments 解析结果必须是字典。"

    return {
        "tool": tool_name,
        "arguments": arguments,
    }, None


async def execute_model_tool_call(
    session,
    model_tool_call,
    tool_names,
    tool_schemas: dict | None = None,
) -> dict:
    """适配并执行单个模型工具调用，复用统一校验和 MCP 执行链路。"""
    tool_request, adaptation_error = adapt_model_tool_call(model_tool_call)
    if adaptation_error:
        print("模型工具调用拒绝：", adaptation_error)
        return {
            "ok": False,
            "status": "rejected",
            "error": adaptation_error,
            "model_tool_call": model_tool_call,
        }

    execution = await execute_tool_request(
        session,
        tool_request,
        tool_names,
        tool_schemas,
    )
    execution["model_tool_call"] = model_tool_call
    return execution


async def run_model_tool_loop(
    session,
    model_responses,
    tool_names,
    tool_schemas: dict | None = None,
    max_rounds: int = 3,
    messages: list[dict] | None = None,
) -> dict:
    """运行本地模型响应序列，并受控地执行单个工具调用。"""
    if type(max_rounds) is not int or max_rounds < 1:
        return {
            "ok": False,
            "status": "rejected",
            "error": "max_rounds 必须是大于 0 的整数。",
            "messages": list(messages or []),
            "tool_calls": [],
            "rounds": 0,
        }

    conversation = list(messages or [])
    responses = list(model_responses)
    tool_traces = []

    for round_number in range(1, max_rounds + 1):
        if round_number > len(responses):
            return {
                "ok": False,
                "status": "model_response_exhausted",
                "error": "模拟模型响应序列已耗尽，未得到最终文本回答。",
                "messages": conversation,
                "tool_calls": tool_traces,
                "rounds": round_number - 1,
            }

        response = responses[round_number - 1]
        if not isinstance(response, dict):
            return {
                "ok": False,
                "status": "invalid_model_response",
                "error": "模拟模型响应必须是字典。",
                "messages": conversation,
                "tool_calls": tool_traces,
                "rounds": round_number,
            }

        model_message = response.get("message", response)
        if not isinstance(model_message, dict):
            return {
                "ok": False,
                "status": "invalid_model_response",
                "error": "模拟模型响应的 message 必须是字典。",
                "messages": conversation,
                "tool_calls": tool_traces,
                "rounds": round_number,
            }

        assistant_message = dict(model_message)
        assistant_message.setdefault("role", "assistant")
        conversation.append(assistant_message)

        tool_calls = assistant_message.get("tool_calls")
        if tool_calls is None or tool_calls == []:
            final_text = assistant_message.get("content")
            if isinstance(final_text, str):
                return {
                    "ok": True,
                    "status": "completed",
                    "final_text": final_text,
                    "messages": conversation,
                    "tool_calls": tool_traces,
                    "rounds": round_number,
                }
            return {
                "ok": False,
                "status": "invalid_model_response",
                "error": "模型响应既没有 tool_calls，也没有最终文本 content。",
                "messages": conversation,
                "tool_calls": tool_traces,
                "rounds": round_number,
            }

        if not isinstance(tool_calls, list) or len(tool_calls) != 1:
            return {
                "ok": False,
                "status": "invalid_model_response",
                "error": "每轮最多且必须处理一个工具调用。",
                "messages": conversation,
                "tool_calls": tool_traces,
                "rounds": round_number,
            }

        model_tool_call = tool_calls[0]
        function_call = (
            model_tool_call.get("function", {})
            if isinstance(model_tool_call, dict)
            else {}
        )
        call_id = (
            model_tool_call.get("id")
            if isinstance(model_tool_call, dict)
            else None
        )
        tool_name = (
            function_call.get("name") if isinstance(function_call, dict) else None
        )

        execution = await execute_model_tool_call(
            session,
            model_tool_call,
            tool_names,
            tool_schemas,
        )
        parsed = execution.get("parsed")
        result_summary = {
            "status": execution.get("status"),
            "ok": execution.get("ok"),
            "error": execution.get("error"),
        }
        if isinstance(parsed, dict):
            result_summary["result_status"] = parsed.get("status")
            result_summary["data"] = parsed.get("data")

        tool_traces.append(
            {
                "id": call_id,
                "tool_name": tool_name,
                "status": execution.get("status"),
                "result_summary": result_summary,
            }
        )

        tool_message = {
            "role": "tool",
            "tool_call_id": call_id,
            "name": tool_name,
            "content": json.dumps(
                {
                    "status": execution.get("status"),
                    "ok": execution.get("ok"),
                    "result": parsed,
                    "error": execution.get("error"),
                },
                ensure_ascii=False,
                default=str,
            ),
        }
        conversation.append(tool_message)

        if not execution.get("ok"):
            return {
                "ok": False,
                "status": "tool_failed",
                "error": execution.get("error") or "工具执行失败。",
                "messages": conversation,
                "tool_calls": tool_traces,
                "rounds": round_number,
            }

        if round_number == max_rounds:
            return {
                "ok": False,
                "status": "max_rounds_reached",
                "error": f"已达到最大模型决策轮数 {max_rounds}，安全终止。",
                "messages": conversation,
                "tool_calls": tool_traces,
                "rounds": round_number,
            }

    return {
        "ok": False,
        "status": "max_rounds_reached",
        "error": f"已达到最大模型决策轮数 {max_rounds}，安全终止。",
        "messages": conversation,
        "tool_calls": tool_traces,
        "rounds": max_rounds,
    }


async def execute_routed_request(
    session,
    tool_names,
    user_request: str,
    tool_schemas: dict | None = None,
) -> bool:
    """执行本地规则路由结果，不执行任意用户输入。"""
    print("\n===== 本地规则路由 =====")
    print("用户请求：", user_request)
    print("识别方式：本地规则路由（不是 DeepSeek 模型推理）")

    route = route_request(user_request, tool_names)
    if not route["ok"]:
        print("路由拒绝：", route["error"])
        return False

    print("识别意图：", route["intent"])

    if route["kind"] == "device_task":
        # 复用第 22 天的顺序任务，不重复实现状态和温度的判断逻辑。
        task_outcome = await run_device_task(
            session,
            tool_names,
            task_description=user_request,
        )
        return task_outcome["completed"]

    execution = await execute_tool_request(
        session,
        route["request"],
        tool_names,
        tool_schemas,
    )
    return execution["ok"]


async def run_device_task(
    session,
    tool_names,
    task_description: str = "查询设备状态和温度",
) -> dict:
    """按顺序查询状态，再根据状态决定是否读取温度，并记录执行追踪。"""
    task_trace = {
        "task_id": uuid.uuid4().hex[:12],
        "description": task_description,
        "steps": [
            {
                "tool_name": "get_dsp_status",
                "status": "pending",
                "result": None,
                "error": None,
                "reason": None,
            },
            {
                "tool_name": "read_temperature",
                "status": "pending",
                "result": None,
                "error": None,
                "reason": None,
            },
        ],
        "final_status": "failed",
    }
    status_step, temperature_step = task_trace["steps"]

    # 分别保存两个工具的原始返回对象，汇总时不覆盖任何一个结果。
    status_result = None
    temperature_result = None
    status_parsed = None
    temperature_parsed = None
    status_state = "failed"
    temperature_state = "skipped"
    skip_reason = ""

    if "get_dsp_status" not in tool_names:
        reason = "服务端没有注册 get_dsp_status"
        status_step["status"] = "failed"
        status_step["error"] = reason
        temperature_step["status"] = "skipped"
        temperature_step["reason"] = "状态工具不可用，无法检查设备连接状态"
        skip_reason = temperature_step["reason"]
        print(f"\n任务无法开始：{reason}")
    else:
        status_step["status"] = "running"
        try:
            status_result = await session.call_tool(
                "get_dsp_status",
                arguments={},
            )
            status_parsed = print_tool_result("get_dsp_status", status_result)
        except Exception as error:
            # 这里是 MCP 调用/协议层异常，不是工具返回的业务错误。
            reason = f"状态查询发生 MCP 调用异常：{type(error).__name__}: {error}"
            status_step["status"] = "failed"
            status_step["error"] = reason
            temperature_step["status"] = "skipped"
            temperature_step["reason"] = "状态查询失败，不能安全读取温度"
            skip_reason = temperature_step["reason"]
            print(reason)
        else:
            if status_parsed.get("status") == "success":
                status_envelope = status_parsed.get("data")
                connected = (
                    status_envelope.get("connected")
                    if isinstance(status_envelope, dict)
                    else None
                )

                if not isinstance(connected, bool):
                    status_state = "failed"
                    reason = "状态结果缺少有效的 connected 布尔值"
                    status_step["status"] = "failed"
                    status_step["result"] = status_parsed
                    status_step["error"] = reason
                    temperature_step["status"] = "skipped"
                    temperature_step["reason"] = "状态结果无效，不能安全读取温度"
                    skip_reason = temperature_step["reason"]
                    print(f"跳过温度查询：{skip_reason}")
                else:
                    status_state = "success"
                    status_step["status"] = "success"
                    status_step["result"] = status_parsed

                    if not connected:
                        skip_reason = "设备未连接，温度步骤不执行"
                        temperature_step["status"] = "skipped"
                        temperature_step["reason"] = skip_reason
                        print(f"跳过温度查询：{skip_reason}")
                    elif "read_temperature" not in tool_names:
                        temperature_state = "failed"
                        reason = "服务端没有注册 read_temperature"
                        temperature_step["status"] = "failed"
                        temperature_step["error"] = reason
                        print(f"温度步骤失败：{reason}")
                    else:
                        temperature_step["status"] = "running"
                        try:
                            temperature_result = await session.call_tool(
                                "read_temperature",
                                arguments={},
                            )
                            temperature_parsed = print_tool_result(
                                "read_temperature", temperature_result
                            )
                        except Exception as error:
                            temperature_state = "failed"
                            reason = (
                                "温度查询发生 MCP 调用异常："
                                f"{type(error).__name__}: {error}"
                            )
                            temperature_step["status"] = "failed"
                            temperature_step["error"] = reason
                            print(reason)
                        else:
                            if temperature_parsed.get("status") == "success":
                                temperature_state = "success"
                                temperature_step["status"] = "success"
                                temperature_step["result"] = temperature_parsed
                            else:
                                temperature_state = "failed"
                                reason = temperature_parsed.get("error") or (
                                    "温度工具返回不可用结果"
                                )
                                temperature_step["status"] = "failed"
                                temperature_step["result"] = temperature_parsed
                                temperature_step["error"] = reason
                                print("温度查询返回业务或解析错误：", reason)
            else:
                # 这里涵盖工具业务错误和返回内容解析错误；两者都不能继续。
                reason = status_parsed.get("error") or "状态结果不可用"
                status_step["status"] = "failed"
                status_step["result"] = status_parsed
                status_step["error"] = reason
                temperature_step["status"] = "skipped"
                temperature_step["reason"] = "状态查询失败，不能安全读取温度"
                skip_reason = temperature_step["reason"]
                print(f"跳过温度查询：{skip_reason}")

    if status_state == "success" and temperature_state == "success":
        final_status = "success"
    elif status_state == "success":
        final_status = "partial_success"
    else:
        final_status = "failed"

    simulated_flags = []
    for parsed in (status_parsed, temperature_parsed):
        envelope = parsed.get("data") if isinstance(parsed, dict) else None
        if isinstance(envelope, dict) and isinstance(envelope.get("simulated"), bool):
            simulated_flags.append(envelope["simulated"])

    if simulated_flags and all(simulated_flags):
        data_source = "模拟 DSP（simulated=True；当前未连接真实硬件）"
    elif simulated_flags and not any(simulated_flags):
        data_source = "响应标记为非模拟数据，请核查数据来源"
    else:
        data_source = "项目模拟 DSP；本次响应未提供完整 simulated 标记"

    task_trace["final_status"] = final_status
    task_completed = final_status == "success"
    print("\n===== 任务执行摘要 =====")
    print("task_id：", task_trace["task_id"])
    print("任务描述：", task_trace["description"])
    print("步骤追踪：")
    for step in task_trace["steps"]:
        print(f"- {step['tool_name']}：{step['status']}")
        if step["status"] == "success":
            print("  成功结果：已保留（上方已显示解析结果）")
        elif step["status"] == "failed":
            print("  失败原因：", step["error"])
        elif step["status"] == "skipped":
            print("  跳过原因：", step["reason"])
    print("最终任务状态：", final_status)
    if temperature_state == "skipped" and skip_reason:
        print("依赖判断：", skip_reason)
    print("数据来源：", data_source)
    print("整体结论：", "任务完成" if task_completed else "任务未完成")

    # 返回追踪和独立结果，便于后续调度器继续使用原始信息。
    task_results = {
        "get_dsp_status": status_result,
        "read_temperature": temperature_result,
    }
    return {
        "completed": task_completed,
        "status": final_status,
        "trace": task_trace,
        "results": task_results,
    }


async def run_demo(user_request: str | None = None) -> bool:
    """Start an independent MCP server subprocess and call its read-only tools."""
    try:
        cli_name = "mcp.exe" if os.name == "nt" else "mcp"
        cli_path = Path(sys.executable).resolve().with_name(cli_name)
        cli_command = str(cli_path) if cli_path.is_file() else shutil.which("mcp")
        if not cli_command:
            raise RuntimeError("MCP CLI executable was not found in the active Python environment")

        server_params = StdioServerParameters(
            command=cli_command,
            args=["run", "mcp_server.py", "--transport", "stdio"],
            cwd=str(PROJECT_ROOT),
        )
        print("Connecting to an independent MCP server subprocess over stdio.")
        async with stdio_client(server_params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                tools_result = await session.list_tools()
                tool_names = {tool.name for tool in tools_result.tools}
                tool_schemas = {
                    tool.name: getattr(tool, "input_schema", None)
                    for tool in tools_result.tools
                }
                print("\nRegistered tools:")
                for tool in tools_result.tools:
                    print(f"- {tool.name}: {tool.description or ''}")

                if user_request is not None:
                    return await execute_routed_request(
                        session, tool_names, user_request, tool_schemas
                    )

                required_tools = (
                    "get_dsp_status",
                    "read_displacement",
                    "read_temperature",
                    "read_recent_logs",
                )
                missing = set(required_tools) - tool_names
                if missing:
                    print("Server is missing required tools:", ", ".join(sorted(missing)))
                    return False

                results = {}
                arguments_by_tool = {
                    "get_dsp_status": {},
                    "read_displacement": {},
                    "read_temperature": {},
                    "read_recent_logs": {"lines": 10},
                }
                for tool_name in required_tools:
                    result = await session.call_tool(
                        tool_name, arguments=arguments_by_tool[tool_name]
                    )
                    results[tool_name] = print_tool_result(tool_name, result)

                context = build_dsp_context(
                    results["get_dsp_status"], results["read_temperature"]
                )
                print("\n===== DSP context =====")
                print(json.dumps(context, ensure_ascii=False, indent=2))
                print(render_context(context))
                return True
    except Exception as error:
        print("MCP stdio session failed:", type(error).__name__, str(error))
        return False

if __name__ == "__main__":
    request = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else None
    raise SystemExit(0 if asyncio.run(run_demo(request)) else 1)

