# DSP MCP Service 环境安装与启动指南

本项目使用根目录 `.venv` 和 `uv` 管理 Python 依赖。不要对项目使用系统全局 pip。当前已审计并通过 `uv sync --locked`。

## 同步 Python 环境

在 PowerShell 中：

```powershell
Set-Location C:\Users\asus\dsp-mcp-service
uv sync --locked
```

新增依赖需要更新声明和锁文件时使用 `uv add <package>`。当前根目录没有 `requirements.txt` 或 `package.json`；uv.lock 是项目 Python 环境的锁文件。项目 venv 未安装 pip，但 uv 可直接解析、同步、运行，不需要再装 pip。

主要 MCP/DeepSeek 依赖：`mcp[cli]`、`httpx`、`openai`。Scope/Linker 源码依赖：PySide6、PyQtDarkTheme、NumPy、numexpr、pyqtgraph、pyzmq、psutil、tomlkit。

## 启动 MCP 服务

推荐用终端客户端启动并验证 Server 子进程：

```powershell
uv run --locked python mcp_client.py
```

该客户端会以 MCP stdio 启动独立 `mcp_server.py`，发现并调用四个只读工具。单独启动 Server 可使用：

```powershell
uv run --locked mcp run mcp_server.py --transport stdio
```

Server 的 stdio 模式等待 MCP 客户端协议输入，通常应由客户端启动。正常结束终端进程会清理子进程和 UDP 接收器。

## 启动网页工具客户端

```powershell
uv run --locked python web_client.py
```

默认浏览器地址为 `http://127.0.0.1:8765/`，停止时按 `Ctrl+C`。Web 客户端通过 MCP stdio 子进程与 Server 通信，不直接调用 Adapter。

## 启动 Scope 与 Linker

先启动上文的 `web_client.py`，确认网页工具客户端连接 MCP Server。Scope 默认读取该客户端的本地 MCP 接口，不另起 UDP 接收器。安装更新后的网页客户端和 MCP Server 代码后，请重启已有的网页客户端进程，使示波器使用最近 1000 个有效 UDP 采样的有界窗口；尚未重启时可兼容读取最新 UDP 包。可通过 `--len` 调整显示点数，上限为 50000。

运行 Scope Python 源码时，使用项目 venv，并保留源码目录以便解析同目录模块：

```powershell
Set-Location C:\Users\asus\dsp-mcp-service
uv run --locked python "source 1027.7z\Scope\show\Scope.py"
```

Scope 的 `--source mcp` 为默认值。需要保留原来的 Linker ZeroMQ 发布端接入时，显式指定 `--source linker`；该模式依赖 Linker 已在本机发布数据。Scope 默认横轴为真实数据字段 `pwm_cnt`，纵轴为 `disp_x1`、`disp_y1`、`disp_x2`、`disp_y2`、`disp_z` 的原始值。当前工程未确认位移单位，界面不会猜测单位。关闭窗口会停止读取线程；网页客户端继续独立运行，可在其终端按 `Ctrl+C` 关闭并清理 MCP Server 子进程。

项目还含有编译后的 Linker/Scope 包：

```powershell
& ".\Enet_Linker_pack_251128.7z\Enet_Linker_pack\Enet_Linker\Linker.exe"
& ".\Enet_Linker_pack_251128.7z\Enet_Linker_pack\Enet_Linker\Scope.exe"
```

这些可执行文件元数据版本为 1.0.0.0；本次审计没有启动图形界面，也没有确认其与当前实体 DSP 的兼容性。归档源码若直接运行，全部 Python 导入已在项目 venv 中验证。

## MCP Inspector（可选）

没有项目级 Node 依赖。已验证 npm 临时执行可用，CLI 版本 2.13.0：

```powershell
npm exec --yes --package=@modelcontextprotocol/inspector -- mcp-inspector
```

这会使用 npm 缓存执行工具，不会修改项目 `package.json`。Inspector 只用于调试 MCP，不是 DSP 运行依赖。

## DeepSeek API

DeepSeek 示例从环境变量 `DEEPSEEK_API_KEY` 读取凭据。当前未设置 Key，因此没有进行真实 API 请求。需要联网验证时，在本机使用组织批准的密钥管理方式设置环境变量；不要在源代码、配置文件或 Git 中保存真实 Key。

## 硬件与通信边界

- MCP DSP 适配器按 `config.json` 只接收 UDP，当前目标 `192.168.2.22:6600`，本机监听 `0.0.0.0:5530`；代码不发送 UDP 控制报文。
- Scope/Linker 桌面上位机可通过 UDP/TCP 与现有平台交互；Linker 源码的本地 TCP 通道由 pyzmq 提供。MCP 服务没有串口、PyVISA 或 PyUSB 读写实现。
- `.ccxml` 指向 TI TMS320F28388D 和 XDS110；晚间复核已发现 CCS 21.0.1、C2000Ware 26.02 安装路径，XDS110 探针及端口在 PnP 中为 `OK`。实际 CCS 调试会话尚未验证；不要为了本项目检查而更换驱动或修改板卡配置。
- `config.json` 当前将设备命名为 `DSP_SIMULATOR`。即使收到 `source=dsp_udp` 且 `simulated=false` 的有效 UDP 帧，也必须核对物理发送端和现场数据，才能确认真实硬件通信。
