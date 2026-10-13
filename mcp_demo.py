
from mcp.server import MCPServer
from dsp_mcp_service.adapter import get_simulated_temperature

server = MCPServer("DSP MCP Demo")



@server.tool()
def read_temperature() -> dict:
    """读取模拟 DSP 温度。"""
    return get_simulated_temperature(True)