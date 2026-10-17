
from mcp.server import MCPServer
from dsp_mcp_service.adapter import get_simulated_temperature
from dsp_mcp_service.response import make_response
from dsp_mcp_service.log_tools import get_recent_logs
server = MCPServer("DSP MCP Demo")

@server.tool()
def get_dsp_status() -> dict:
    """查询模拟 DSP 设备状态。"""
    return {
        "device": "DSP_SIMULATOR",
        "connected": True,
        "status": "success",
        "simulated": True,
    }




@server.tool()
def read_temperature() -> dict:
    """读取 DSP 温度，返回统一格式的数据。"""

    result = get_simulated_temperature(True)

    if result.get("status") != "success":
        return make_response(
            status="error",
            simulated=bool(result.get("simulated", True)),
            error=result.get("error", "温度读取失败"),
        )

    return make_response(
        status="success",
        data={
            "device": result.get("device"),
            "value": result.get("value"),
            "unit": result.get("unit", "°C"),
        },
        simulated=bool(result.get("simulated", True)),
    )
    
@server.tool()
def read_recent_logs(lines: int = 10) -> dict:
    """读取 DSP MCP 服务最近的日志。lines 必须在 1 到 100 之间。"""
    return get_recent_logs(lines)