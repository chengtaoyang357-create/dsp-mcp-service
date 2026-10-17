
import asyncio
from pathlib import Path

from mcp import ClientSession
from mcp.client.stdio import stdio_client, StdioServerParameters

from dsp_mcp_service.client_result import parse_tool_result
from dsp_mcp_service.context_builder import (
    build_dsp_context,
    render_context,
)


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
    async with stdio_client(server_params) as (
        read_stream,
        write_stream,
    ):
        # 创建 MCP 会话
        async with ClientSession(
            read_stream,
            write_stream,
        ) as session:

            # 初始化会话
            await session.initialize()
            print("MCP 连接成功！")

            # 获取服务端注册的工具
            tools_result = await session.list_tools()

            print("\n当前可用工具：")
            for tool in tools_result.tools:
                print(f"- {tool.name}: {tool.description}")

            # 1. 查询 DSP 设备状态
            print("\n正在调用 get_dsp_status……")

            status_result = await session.call_tool(
                "get_dsp_status",
                arguments={},
            )

            parsed_status = parse_tool_result(status_result)

            print("状态工具解析完成：", parsed_status["status"])

            # 2. 读取 DSP 温度
            print("\n正在调用 read_temperature……")

            temperature_result = await session.call_tool(
                "read_temperature",
                arguments={},
            )

            parsed_temperature = parse_tool_result(
                temperature_result
            )

            print("温度工具解析完成：", parsed_temperature["status"])

            # 3. 生成统一的 DSP 上下文
            context = build_dsp_context(
                parsed_status,
                parsed_temperature,
            )

            # 4. 显示结构化上下文
            print("\n===== 结构化 DSP 上下文 =====")
            print(context)

            # 5. 显示模型可读的上下文文本
            print("\n===== 模型可读上下文预览 =====")
            print(render_context(context))

            # 6. 保留温度工具的详细结果，便于调试
            print("\n===== 温度查询详细结果 =====")

            if parsed_temperature["status"] == "success":
                temperature_data = parsed_temperature["data"]
                data = temperature_data.get("data", {})

                print(f"设备：{data.get('device', '未知')}")
                print(
                    f"温度：{data.get('value', '未知')} "
                    f"{data.get('unit', '')}"
                )
                print(
                    "时间："
                    f"{temperature_data.get('timestamp', '未知')}"
                )
                print(
                    "是否模拟数据："
                    f"{temperature_data.get('simulated', '未知')}"
                )
            else:
                print(
                    "温度读取失败："
                    f"{parsed_temperature.get('error', '未知错误')}"
                )


if __name__ == "__main__":
    asyncio.run(main())