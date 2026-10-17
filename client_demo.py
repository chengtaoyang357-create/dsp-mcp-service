
import asyncio
from pathlib import Path
from dsp_mcp_service.client_result import parse_tool_result
from mcp import ClientSession
from mcp.client.stdio import stdio_client, StdioServerParameters


# 项目根目录：client_demo.py 所在的文件夹
PROJECT_ROOT = Path(__file__).resolve().parent


async def main():
    # 配置客户端要启动的 MCP 服务
    server_params = StdioServerParameters(
        command="uv",
        args=[
            "run",
            "mcp",
            "run",
            "mcp_demo.py",
            "--transport",
            "stdio",
        ],
        cwd=str(PROJECT_ROOT),
    )

    print("正在启动 MCP 服务并建立连接……")

    # 建立标准输入输出连接
    async with stdio_client(server_params) as (read_stream, write_stream):

        # 创建 MCP 会话
        async with ClientSession(read_stream, write_stream) as session:

            # 初始化会话
            await session.initialize()
            print("MCP 连接成功！")

            # 获取服务端注册的工具
            tools_result = await session.list_tools()

            print("\n当前可用工具：")
            for tool in tools_result.tools:
                print(f"- {tool.name}: {tool.description}")

            # 调用 DSP 状态工具
            print("\n正在调用 get_dsp_status……")
            status_result = await session.call_tool(
                "get_dsp_status",
                arguments={},
            )
            print("状态工具返回：")
            print(status_result)

            # 调用温度读取工具
            print("\n正在调用 read_temperature……")
            
import asyncio
from pathlib import Path

from mcp import ClientSession
from mcp.client.stdio import stdio_client, StdioServerParameters


# 项目根目录：client_demo.py 所在的文件夹
PROJECT_ROOT = Path(__file__).resolve().parent


async def main():
    # 配置客户端要启动的 MCP 服务
    server_params = StdioServerParameters(
        command="uv",
        args=[
            "run",
            "mcp",
            "run",
            "mcp_demo.py",
            "--transport",
            "stdio",
        ],
        cwd=str(PROJECT_ROOT),
    )

    print("正在启动 MCP 服务并建立连接……")

    # 建立标准输入输出连接
    async with stdio_client(server_params) as (read_stream, write_stream):

        # 创建 MCP 会话
        async with ClientSession(read_stream, write_stream) as session:

            # 初始化会话
            await session.initialize()
            print("MCP 连接成功！")

            # 获取服务端注册的工具
            tools_result = await session.list_tools()

            print("\n当前可用工具：")
            for tool in tools_result.tools:
                print(f"- {tool.name}: {tool.description}")

            # 调用 DSP 状态工具
            print("\n正在调用 get_dsp_status……")
            status_result = await session.call_tool(
                "get_dsp_status",
                arguments={},
            )
            print("状态工具返回：")
            print(status_result)

            # 调用温度读取工具
            print("\n正在调用 read_temperature……")
            temperature_result = await session.call_tool("read_temperature",arguments={})
            parsed = parse_tool_result(temperature_result)

            print("\n温度查询结果：")
            print(f"调用状态：{parsed['status']}")

            if parsed["status"] == "success":
               data = parsed["data"].get("data", {})

               print(f"设备：{data.get('device', '未知')}")
               print(f"温度：{data.get('value', '未知')} " f"{data.get('unit', '')}")

               print(f"时间：{parsed['data'].get('timestamp', '未知')}")
               print(f"是否模拟数据：{parsed['data'].get('simulated', '未知')}")
            else:
             print(f"错误原因：{parsed['error']}")

if __name__ == "__main__":
    asyncio.run(main())