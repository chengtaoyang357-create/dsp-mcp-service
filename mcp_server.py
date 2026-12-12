from mcp.server import MCPServer

from dsp_mcp_service.adapter import (
    get_dsp_status as get_adapter_dsp_status,
    get_udp_scope_window,
    get_udp_analysis_window,
    start_udp_receiver_if_configured,
)
from dsp_mcp_service.log_tools import get_recent_logs
from dsp_mcp_service.response import make_response
from dsp_mcp_service.waveform_analysis import summarize_window
from integration.bearing_capture.tuning_workflow import TUNING_INSTRUCTIONS


server = MCPServer("DSP MCP Demo", instructions=TUNING_INSTRUCTIONS)
start_udp_receiver_if_configured()


@server.tool()
def get_dsp_status(
    include_window: bool = False,
    max_samples: int = 5000,
    fields: list[str] | None = None,
) -> dict:
    """Return DSP status and optionally a bounded window of accepted UDP samples."""
    try:
        result = get_adapter_dsp_status()
    except Exception as error:
        return make_response(
            status="error", simulated=False,
            error=f"DSP status lookup failed: {error}", source="dsp_adapter",
        ) | {"device": None, "connected": False}

    if not isinstance(result, dict):
        return make_response(
            status="error", simulated=False,
            error="DSP adapter returned an invalid status object",
            source="dsp_adapter",
        ) | {"device": None, "connected": False}

    connected = result.get("connected")
    simulated = result.get("simulated")
    source = result.get("source", "dsp_adapter")
    missing = [
        key for key in ("device", "status", "timestamp")
        if result.get(key) is None or (isinstance(result.get(key), str) and not result[key])
    ]
    if type(connected) is not bool or type(simulated) is not bool:
        return make_response(
            status="error", simulated=bool(simulated),
            error="DSP status is missing valid connected/simulated flags",
            source=source,
        ) | {"device": result.get("device"), "connected": False}
    if missing and (connected or any(key != "timestamp" for key in missing)):
        return make_response(
            status="error", simulated=simulated,
            error=f"DSP status is incomplete: {', '.join(missing)}",
            source=source,
        ) | {"device": result.get("device"), "connected": connected}

    ok = connected and result.get("status") == "normal"
    response_data = result
    window_error = None
    if include_window and ok:
        try:
            window = get_udp_scope_window(
                fields or ["pwm_cnt", "disp_x1", "disp_y1", "disp_x2", "disp_y2", "disp_z"],
                max_samples,
            )
            response_data = {**result, "scope_window": window}
        except (TypeError, ValueError, RuntimeError) as error:
            window_error = str(error)
            response_data = {**result, "scope_window_error": window_error}
    response = make_response(
        status="success" if ok else "error",
        data=response_data if ok else None,
        simulated=simulated,
        error=None if ok else result.get("error", "DSP 设备未连接"),
        source=source,
    )
    response.update({
        "device": result.get("device"),
        "connected": connected,
        "state": result.get("status"),
        "receiver_state": result.get("receiver_state", result.get("status")),
        "timestamp_semantics": result.get("timestamp_semantics"),
        "age_seconds": result.get("age_seconds"),
        "receiver_started": result.get("receiver_started"),
        "socket_bound": result.get("socket_bound"),
        "bind_ip": result.get("bind_ip"),
        "bind_port": result.get("bind_port"),
        "bind_address_semantics": "local listening address only; 0.0.0.0 is NOT a device send destination",
        "datagrams_received": result.get("datagrams_received"),
        "valid_packets": result.get("valid_packets"),
        "invalid_packets": result.get("invalid_packets"),
        "last_valid_data_at": result.get("last_valid_data_at"),
        "last_error_reason": result.get("last_error_reason"),
    })
    return response


@server.tool()
def analyze_displacement_window(max_samples: int = 2048, preview_bins: int = 16) -> dict:
    """Read and summarize a fresh five-channel UDP waveform for manual PID review.

    Returns raw finite-window statistics and index-based min/max/mean envelopes,
    not calibrated vibration metrics, frequency, stability diagnosis or PID gains.
    No hardware writes. max_samples: 32..5000; preview_bins: 4..32.
    """
    try:
        if type(preview_bins) is not int or not 4 <= preview_bins <= 32:
            raise ValueError("preview_bins must be an integer between 4 and 32")
        window = get_udp_analysis_window(max_samples)
        if window.get("status") != "success":
            return make_response(
                status="error", simulated=False, source="dsp_udp",
                error=window.get("error", "No fresh waveform available"),
            ) | {"state": window.get("state"), "automatic_pid_write_supported": False}
        return make_response(status="success", data=summarize_window(window, preview_bins),
                             simulated=False, source="dsp_udp")
    except Exception as error:
        return make_response(status="error", simulated=False, source="dsp_udp",
                             error=f"Waveform analysis unavailable: {error}")


@server.tool()
def read_displacement() -> dict:
    """读取上位机完成的四轴2秒指标、501点波形、轮次有效性与本轮实际PID。

    开始整定/继续整定：先检查全零独立回读与初始限幅；有有效波形时比较历史，
    输出下一组完整12项suggested_pid、理由和观察指标，由人工确认写入。
    不完整数据需要补采，历史采集不是实时状态；本工具不写DSP。
    """
    from integration.bearing_capture.host_feedback import tuning_context
    from integration.bearing_capture.pid_policy import phase_from_readback, phase_bounds
    from urllib.request import urlopen
    import json
    try:
        data = tuning_context()
        try:
            with urlopen("http://127.0.0.1:11038/pid/readback", timeout=12) as response:
                data["current_pid_readback"] = json.load(response)
        except Exception as exc:
            data["current_pid_readback"] = {"verified": False, "error": str(exc)}
        snapshot = data["current_pid_readback"]
        if snapshot.get("verified") is True:
            data["proposal_phase"] = phase_from_readback(snapshot.get("pid"))
            try:
                phase_bounds(data["pid_policy"], data["proposal_phase"])
                data["phase_bounds_ready"] = True
            except ValueError as exc:
                data["phase_bounds_ready"] = False
                data["phase_bounds_error"] = str(exc)
        else:
            data["proposal_phase"] = "unknown"
            data["phase_bounds_ready"] = False
        return make_response(status="success", data=data, simulated=False,
                             source="host_capture_export")
    except Exception as exc:
        return make_response(status="error", simulated=False, source="host_capture_export",
                             error=f"采集反馈不可用: {exc}")


@server.tool()
def read_recent_logs(lines: int = 10) -> dict:
    """Read recent local DSP MCP service logs (not controller logs)."""
    try:
        result = get_recent_logs(lines)
    except Exception as error:
        return make_response(
            status="error", simulated=False,
            error=f"Local service log read failed: {error}",
            source="local_service_logs",
        ) | {"logs": [], "count": 0}

    if not isinstance(result, dict):
        return make_response(
            status="error", simulated=False,
            error="Local log reader returned an invalid result",
            source="local_service_logs",
        ) | {"logs": [], "count": 0}

    if result.get("status") != "success":
        return make_response(
            status="error", simulated=False,
            error=result.get("error", "Local service log read failed"),
            source="local_service_logs",
        ) | {"logs": result.get("logs", []), "count": result.get("count", 0)}

    logs = result.get("logs")
    count = result.get("count")
    if not isinstance(logs, list) or type(count) is not int or count != len(logs):
        return make_response(
            status="error", simulated=False,
            error="Local log data is incomplete", source="local_service_logs",
        ) | {"logs": [], "count": 0}

    return make_response(
        status="success",
        data={"logs": logs, "count": count},
        simulated=False,
        source="local_service_logs",
    ) | {"logs": logs, "count": count}
