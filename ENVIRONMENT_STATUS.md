# 当前电脑环境状态

审计时间：2026-10-30（Asia/Shanghai）。

> 晚间复核补充：下方统计为早期快照。当前 `uv pip check` 报告 PyQtDarkTheme 2.1.0 与 Python 3.12.15 的声明版本范围不兼容；已发现 CCS 21.0.1 和 C2000Ware 26.02 安装路径，XDS110 端口/探针在 PnP 中为 `OK`。以 `docs/final_audit_2026-10-30.md` 为最新状态记录。

## 操作系统与开发工具

| 项目 | 当前状态 |
|---|---|
| Windows | 注册表标识 `Windows 10 Home China`，DisplayVersion `25H2`，OS 版本 `10.0.26200.9711`；产品名和版本字段存在不一致，报告保留系统实际返回值，不另行推断 |
| 架构 | AMD64 / x64 |
| PowerShell | 5.1 |
| Python | 项目 `.venv`：`C:\Users\asus\dsp-mcp-service\.venv\Scripts\python.exe`，Python 3.12.15 |
| 系统 Python 命令 | `python` 解析到 WindowsApps 执行别名；`py` 启动器未找到。项目运行使用明确的 `.venv` |
| pip | 项目 venv 没有 pip 模块；uv 管理工作不依赖它 |
| uv | 0.13.0，`C:\Users\asus\.local\bin\uv.exe` |
| Node.js / npm | Node 24.19.0 x64 / npm 11.17.0 |
| npm 全局目录 | `%APPDATA%\npm` 不存在，故 `npm list -g` 报 ENOENT；`npm exec` 可用 |
| Git | 2.55.0.windows.3 |
| VS Code | 1.103.1 x64；Python、Python Envs、debugpy 扩展已安装。CLI 受沙箱用户日志目录权限影响出现告警，但版本和扩展列表可读 |

## Python/uv 项目环境

- `pyproject.toml` 和 `uv.lock` 存在；uv.lock 与当前项目声明一致。
- `uv sync --locked --dry-run` 显示使用 `.venv` 且 `Would make no changes`；实际同步成功，检查 63 个已安装包。
- 根目录没有 `requirements.txt`；上位机 bundle 内含自己的 requirements 清单，属于独立打包运行环境。
- 没有 `package.json`；Node.js 不参与 MCP 服务本身的构建。
- 当前直接/开发依赖：mcp 2.3.0、httpx 0.28.1、openai 3.35.1、PySide6 6.12.0、PyQtDarkTheme 2.1.0、numpy 2.5.4、numexpr 2.14.2、pyqtgraph 0.14.0、pyzmq 27.2.0、psutil 7.1.3、tomlkit 0.13.3、pytest 9.1.1。构建后端 `uv_build` 按隔离构建约束提供。
- 本次审计新增到 `pyproject.toml`/`uv.lock` 的持久 Python 依赖为 **2 项**：psutil 7.1.3、tomlkit 0.13.3。它们用于完整加载 Linker 源码；其余 GUI/MCP 依赖在本次审计开始前已声明并安装。

## MCP、DeepSeek 与应用检查

| 项目 | 结果 |
|---|---|
| MCP SDK/CLI | mcp 2.3.0；stdio Server 子进程启动成功 |
| MCP 工具发现/调用 | 发现并调用 4 个只读工具：状态、位移、温度、服务日志；终端客户端退出码 0 |
| MCP Inspector | npm 临时执行版本 2.13.0；help 和 version 成功。没有全局/项目级安装 |
| Scope/Linker 导入 | Scope、绘图和 Linker Python 源码模块均导入成功；Linker 归档代码有若干无效转义 SyntaxWarning |
| 自动化测试 | `uv run --locked python -m pytest -q -p no:cacheprovider`：37 passed |
| DeepSeek API | openai/httpx 模块正常；`DEEPSEEK_API_KEY` 未配置，未发送请求 |
| 日志 | MCP 工具成功读取服务本地日志 |

## 上位机与 DSP

- 项目含有 `Linker.exe`、`Scope.exe`，文件元数据版本均为 1.0.0.0；它们位于项目的 Enet_Linker_pack 目录，不在 Windows 已安装程序列表中。没有启动 GUI。
- TI target config 明确指向 TMS320F28388D 和 XDS110 USB Debug Probe；未发现 Code Composer Studio、C2000Ware 或 XDS110 驱动/设备。现有 `.ccxml` 将 TCLK 值写为 4 MHz，同时注释允许范围是 100 kHz–2.5 MHz，需 TI 工程人员确认。
- Windows 枚举到 Realtek PCIe GbE 网卡（Started）和 USB-SERIAL CH340 (COM3，Disconnected)，其 WCH 驱动版本 3.9.2024.9。不能确认 COM3 与 DSP 有关；未发现 XDS110。
- `config.json` 是 UDP 模式，设备名 `DSP_SIMULATOR`，期望发送方 `192.168.2.22:6600`，本机绑定 `0.0.0.0:5530`。MCP 实测收到符合配置源地址/报文格式的有效帧并返回 `source=dsp_udp`、`simulated=false`；设备名及 `fake_sine`/`fake_out` 遥测字段使数据来源仍需现场确认。温度字段未映射，温度工具正确返回不可用错误。
- 最终进程快照看到一个运行中的 `web_client.py` 和它管理的 MCP Server 子进程；本次审计未启动网页主进程，因此没有终止该现有会话。若这是用户正在使用的网页客户端，可继续使用；结束时按其终端 `Ctrl+C`。
- **真实 DSP 硬件通信测试：未完成。** 当前只证明 UDP 收帧与 MCP 通路工作，不证明物理板卡身份、信号校准、真实传感器位移或温度。

## 依赖盘点数字

- 审计条目：38。
- 已安装/当前可用：24。
- 本次自动补装：2 个项目 Python 依赖（psutil、tomlkit）。
- 已确认版本冲突：0。
- 需要人工确认：6 项（CCS、C2000Ware/编译器、XDS110/驱动、`.ccxml` TCLK 值、UDP 数据真实来源、DeepSeek Key）。
- 当前不需要：6 项（pip、根 requirements.txt、pyserial、PyVISA、PyUSB、package.json/项目 Node 依赖）。

Code Composer Studio、C2000Ware、XDS110 驱动和真实硬件身份需由用户确认后再处理；其中驱动安装涉及管理员权限。本次未修改系统驱动、固件、`config.json` 或 API 密钥。
