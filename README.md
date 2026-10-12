# DSP MCP Service

## 1. 项目简介

本项目用于挑战杯磁轴承相关项目的软件调试与数据读取功能开发。

当前阶段主要开发 DSP 数据适配层，为后续封装 MCP 工具、接入 DeepSeek Harness 做准备。

**注意：目前使用模拟数据，不代表已经连接真实 DSP 硬件。**

## 2. 当前功能

- 查询模拟 DSP 状态
- 读取模拟温度
- 获取模拟位移采样数据
- 查询模拟运行日志
- 处理模拟设备断连
- 使用 pytest 验证适配层功能
- 使用 logging 记录程序运行日志

## 3. 环境要求

- Python
- uv
- VS Code（推荐）

## 4. 安装依赖

在项目根目录运行：

```powershell
uv sync --dev
```

## 5. 运行模拟数据测试

```powershell
uv run python src/dsp_mcp_service/practice_day5.py
```

请根据文件的实际位置调整命令。

## 6. 运行日志练习

```powershell
uv run python practice_logging.py
```

日志文件默认保存在 `logs/dsp_service.log`，具体以代码配置为准。

## 7. 运行自动化测试

```powershell
uv run pytest -v
```

## 8. 当前限制

- 当前 DSP 数据为模拟数据。
- 尚未验证真实 DSP 通信接口。
- 尚未完成 MCP Server 和 DeepSeek Harness 集成。
- 参数修改与控制操作暂不开放。

## 9. 后续计划

1. 完善适配层与异常处理。
2. 将只读数据函数封装为 MCP 工具。
3. 验证 MCP 客户端调用。
4. 接入 DeepSeek Harness。
5. 在确认硬件通信方式和安全边界后，接入真实 DSP 数据。
