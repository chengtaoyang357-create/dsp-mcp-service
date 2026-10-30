# DSP MCP Service 依赖与运行环境审计

审计日期：2026-10-30。审计范围包括根目录 MCP 服务、示例与测试、`source 1027.7z` 中的 Scope/Linker Python 源码、随项目保存的 Linker/Scope 可执行包，以及当前 Windows 环境。没有读取或输出 API Key、密码等密钥值。

> 当日晚间复核：本文件下方表格保留早期审计快照。后续 `uv pip check --python .venv/Scripts/python.exe` 发现 PyQtDarkTheme 2.1.0 的元数据要求 Python `<3.12`，当前为 3.12.15，故“版本冲突 0 项”已失效。现在已在 `C:\ti\ccs2101` 找到 CCS 21.0.1，在 `C:\ti\c2000\C2000Ware_26_02_00_00` 找到 C2000Ware；XDS110 探针及数据口在 PnP 中状态为 `OK`，实际 CCS 调试连接仍待验证。以 `docs/final_audit_2026-10-30.md` 的晚间复核结论为准。

## 总结

- 共审计 **38 项**：当前可用/已安装 24 项、审计中补装 2 项、确认版本冲突 0 项、需人工确认 6 项、当前不需要 6 项。
- Python 环境由项目根目录 `.venv` 和 uv 管理。`uv sync --locked --dry-run` 显示无需变更，实际 `uv sync --locked` 成功；锁文件解析 64 个项目/传递包，检查 63 个已安装包。
- 项目依赖新增 `psutil==7.1.3`、`tomlkit==0.13.3`，用于让归档 Linker 源码的全部第三方 import 在该环境中可加载。其他先前已声明的依赖均已存在。
- MCP SDK/CLI、Scope/Linker 模块导入和 37 项测试通过。MCP Inspector 通过 npm 临时执行可运行，版本 2.13.0；没有添加 `package.json` 或项目级 Node 依赖。
- 仍缺 TI Code Composer Studio/C2000Ware/XDS110 环境和硬件身份确认。UDP 收到有效帧，但配置名称是 `DSP_SIMULATOR`；不能据此认定真实 DSP 已联通。

分类说明：A=已安装/可用；B=扫描时缺失、已在本次审计中自动安装；C=已确认不兼容；D=需要人工确认；E=当前项目不需要。B 表示安装前的发现和本次处理结果。

## Python 与项目依赖

| # | 依赖/项目 | 当前状态与版本 | 推荐/约束版本 | 必需 | 冲突 | 可自动安装及方式 | 结果 |
|---:|---|---|---|---|---|---|---|
| 1 | 项目 Python 环境 | A：`.venv`，Python 3.12.15 | `>=3.12` | 是 | 未发现 | uv 创建/维护 | `uv sync` 正常 |
| 2 | uv | A：0.13.0 | 项目锁文件 | 是 | 无 | 已安装 | 可解析、同步并运行项目 |
| 3 | pip | E：项目 venv 未安装 pip 模块 | 不要求 | 否，uv 已管理安装 | 无 | 不安装；避免绕过 uv | `python -m pip` 不可用是当前环境状态，不阻塞项目 |
| 4 | MCP Python SDK | A：mcp 2.3.0 | `mcp[cli]>=2.3.0` | 是 | 无 | `uv add` | Server/Client 集成测试通过 |
| 5 | MCP CLI | A：随 `mcp[cli]` 安装 | 锁定 mcp 2.3.0 | 是 | 无 | `uv add 'mcp[cli]'` | MCP stdio 子进程可启动 |
| 6 | HTTPX | A：0.28.1 | `>=0.28.1` | 是（DeepSeek 示例及 SDK） | 无 | `uv add` | 已安装 |
| 7 | OpenAI SDK | A：3.35.1 | `>=3.35.1` | 是（DeepSeek 兼容 API 示例） | 无 | `uv add` | 模块可用；未发送真实 API 请求 |
| 8 | PySide6 | A：6.12.0 | `>=6.12.0`；归档 bundle 自带 6.10.0 | 是（Scope/Linker GUI） | 未发现；bundle 有独立运行库 | `uv add` | Qt import 与 Scope/Linker 源码 import 通过 |
| 9 | PyQtDarkTheme (`qdarktheme`) | A：2.1.0 | `>=2.1.0` | 是（GUI） | 无 | `uv add pyqtdarktheme` | import 通过 |
| 10 | NumPy | A：2.5.4；bundle 清单为 2.2.6 | `>=2.5.4`；bundle 版本仅供对照 | 是（绘图/解析） | 无已确认冲突 | `uv add` | 源码 import 与测试通过 |
| 11 | numexpr | A：2.14.2；bundle 清单为 2.14.1 | `>=2.14.2` | 是（Scope/Linker 表达式解析） | 无已确认冲突 | `uv add` | import 通过 |
| 12 | pyqtgraph | A：0.14.0；bundle 清单为 0.13.7 | `>=0.14.0` | 是（示波器绘图） | 无已确认冲突 | `uv add` | import 通过 |
| 13 | pyzmq (`zmq`) | A：27.2.0；bundle 清单为 27.1.0 | `>=27.2.0` | 是（Linker/Scope 本地 TCP 消息通道） | 无已确认冲突 | `uv add` | import 通过 |
| 14 | psutil | B→A：审计时缺失；现为 7.1.3 | 7.1.3（随包清单） | 是（归档 Linker 源码） | 无 | `uv add psutil==7.1.3` | 本次安装，import 通过 |
| 15 | tomlkit | B→A：审计时缺失；现为 0.13.3 | 0.13.3（随包清单） | 是（归档 Linker 配置解析） | 无 | `uv add tomlkit==0.13.3` | 本次安装，import 通过 |
| 16 | pytest | A：9.1.1 | `>=9.1.1`（dev） | 是（开发验证） | 无 | `uv sync --dev` | 37 项通过 |
| 17 | uv_build | A：构建隔离环境按 `>=0.13.0,<0.14.0` 解析 | pyproject 约束 | 是（构建后端） | 无 | uv 构建隔离自动提供 | `uv sync --locked` 成功；不要求常驻 venv |
| 18 | 根目录 requirements.txt | E：不存在；项目声明为 pyproject/uv | 不适用 | 否 | 无 | 不需要 | uv.lock 为权威锁文件 |
| 19 | pyserial | E：未安装 | 不推荐添加 | 否；当前通信代码不使用串口 | 无 | 不安装 | 服务接收 UDP；CH340 也未被代码调用 |
| 20 | PyVISA | E：未安装 | 不推荐添加 | 否 | 无 | 不安装 | 未发现仪器 VISA 接口 |
| 21 | PyUSB | E：未安装 | 不推荐添加 | 否 | 无 | 不安装 | USB 调试器使用 TI 驱动，不是 Python USB 控制 |

## 系统工具与上位机软件

| # | 依赖/项目 | 当前状态与版本 | 推荐/约束版本 | 必需 | 冲突 | 可自动安装及方式 | 结果 |
|---:|---|---|---|---|---|---|---|
| 22 | Node.js | A：24.19.0 x64 | 无项目约束 | Inspector 可选 | 无 | 已安装 | 正常返回版本 |
| 23 | npm | A：11.17.0 | 随 Node | Inspector 可选 | 全局 npm 目录 `%APPDATA%\npm` 不存在 | 已安装 | `npm --version` 与 npm exec 正常；`npm list -g` 因缺全局目录失败 |
| 24 | package.json / 本地 Node 依赖 | E：无 package.json | 不适用 | 否 | 无 | 不创建 | 项目没有前端 Node 构建步骤 |
| 25 | MCP Inspector | A：npm 临时执行 2.13.0；未全局/项目安装 | 当前执行到的 2.13.0 | 仅诊断可选 | 无 | `npm exec --yes --package=@modelcontextprotocol/inspector -- mcp-inspector` | `--help`、`--version` 均通过；未持久化依赖 |
| 26 | Git | A：2.55.0.windows.3 | 无项目约束 | 开发必需 | 无 | 已安装 | 命令可运行 |
| 27 | VS Code | A：1.103.1 x64 | 无项目约束 | 开发可选 | 无 | 已安装 | CLI 可返回版本；沙箱禁止其写用户日志目录，不影响扩展枚举 |
| 28 | VS Code Python 扩展 | A：Python、Python Envs、debugpy 已安装 | 与当前 VS Code 兼容 | Python 开发可选 | 无 | 已安装 | 扩展枚举成功 |
| 29 | Linker.exe | A：项目 bundle 内，Product/FileVersion 1.0.0.0 | bundle 自带 | 上位机可选 | 未确认真实硬件配套 | 不需安装 | 位于 `Enet_Linker_pack_251128.7z/Enet_Linker_pack/Enet_Linker/`；未启动 GUI |
| 30 | Scope.exe | A：项目 bundle 内，Product/FileVersion 1.0.0.0 | bundle 自带 | 上位机可选 | 未确认真实硬件配套 | 不需安装 | 同上；另有可导入的 Python 源码 |

## DSP 硬件、驱动与外部配置

| # | 依赖/项目 | 当前状态与版本 | 推荐/约束版本 | 必需 | 冲突 | 可自动安装及方式 | 结果 |
|---:|---|---|---|---|---|---|---|
| 31 | TI Code Composer Studio | D：未在安装程序注册表、`C:\ti` 或命令路径中发现 | 必须与实际 C2000 工程/调试器匹配；版本待确认 | 若编译/调试固件则必需；MCP 运行不需要 | 未判定 | 不自动安装；官方安装涉及许可/系统配置 | 需用户确认版本与安装需求 |
| 32 | TI C2000Ware / 编译器工具链 | D：未发现独立安装 | 应按 F28388D 工程版本选择 | 固件构建/调试需要 | 未判定 | 不自动安装 | 需用户提供工程和工具链版本 |
| 33 | TI target config (.ccxml) | D：存在 TMS320F28388D + XDS110 配置 | 按实际硬件校准 | 硬件调试需要 | 配置值需复核 | 不自动改配置 | 文件标注 TCLK 范围 100 kHz–2.5 MHz，但 Value 为 4 MHz；需在 CCS 中确认，不在本次修改 |
| 34 | XDS110 USB Debug Probe/驱动 | D：配置需要 XDS110；PnP/驱动清单未发现 XDS110 | TI 官方 CCS/XDS110 驱动，具体版本待确认 | 固件调试需要；UDP 遥测接收不需要 | 未判定 | 需管理员权限，不自动安装 | 当前未枚举到探针；待插入实物后核实 |
| 35 | CH340 USB-Serial / COM3 | A：设备列为 USB-SERIAL CH340 (COM3)，状态 Disconnected；WCH 驱动 3.9.2024.9 / `oem59.inf` | 保留现有驱动 | 仅当实际接线使用时需要 | 与 XDS110 不是同一设备 | 已有，不替换 | 尚不能确认 COM3 是否属于本 DSP 台架 |
| 36 | Ethernet NIC | A：Realtek PCIe GbE 设备为 Started；另有 Realtek Wi-Fi 设备 | 现有 OEM 驱动 | UDP 数据通路需要网络适配器 | 无已确认冲突 | 已安装 | 网卡存在不代表 DSP 可达 |
| 37 | DSP UDP 源/硬件身份 | D：配置为 `192.168.2.22:6600` → `0.0.0.0:5530`；运行中收到了有效帧 | 需现场核对发送设备和数据含义 | MCP 遥测需要数据源 | `device_name` 是 `DSP_SIMULATOR`，不能确认帧来自真实板卡 | 不自动替换/伪造 | MCP 状态曾报告 fresh UDP、`simulated=false`；这是 UDP 收帧证明，不是硬件身份认证。温度字段未映射 |
| 38 | DeepSeek API Key 配置 | D：`DEEPSEEK_API_KEY` 未配置，根目录无 `.env`/`.env.example` | 由用户本地安全配置 | 仅真实 API 调用需要 | 未进行外网调用 | 不自动创建/写入密钥 | SDK 可导入；未伪造 API 连接 |

## 代码 import 与兼容性结论

- 扫描了根目录 MCP Client/Server、`src/dsp_mcp_service`、`examples`、`test`、Scope 源码和 Linker 源码中的 Python import；标准库无需安装。Scope/Linker 当前源代码所需第三方模块均可导入。
- 归档 Linker requirements.txt 的 PySide6、NumPy、numexpr、pyqtgraph、pyzmq 版本与 `.venv` 不完全相同；这是独立打包运行库的参考清单。本机源代码 import 成功，没有证据表明版本冲突，未为了对齐旧版本降级。
- Linker 源码 import 时报告若干 `SyntaxWarning: invalid escape sequence`；它们是归档源码字符串告警，不是缺失依赖。本次遵照要求未改业务源码。
- 未发现当前项目必须使用串口、PyVISA 或 PyUSB 的代码。MCP DSP 数据通路使用标准库 UDP socket；Linker/Scope 还使用 pyzmq 建立本机 TCP 通道。
- C 类（确认版本不兼容）为 **0**。D 类需人工确认的安装/硬件项目不会因 Python 测试通过而视为已解决。

## 验证记录

| 检查 | 结果 |
|---|---|
| `uv sync --locked --dry-run` | 项目环境为 `.venv`，Would make no changes |
| `uv sync --locked` | 成功，检查 63 个包 |
| Scope/绘图模块 import | 成功 |
| Linker 模块 import | 成功；有上述 SyntaxWarning |
| `uv run --locked python -m pytest -q -p no:cacheprovider` | 37 passed |
| `uv run --locked python mcp_client.py` | exit code 0；发现并调用 4 个 MCP 工具 |
| 模拟适配器/设备断开/日志 | 测试套件通过；无真实设备数据时工具按错误处理 |
| DeepSeek API | Key 未配置，未发起网络请求 |
| MCP Inspector | npm exec 的 CLI help/version 成功，版本 2.13.0 |
| DSP 硬件 | 有 UDP 帧，但 `DSP_SIMULATOR` 名称使真实硬件身份仍未验证 |
| MCP 进程快照 | 发现一个运行中的 `web_client.py` 及其 `mcp.exe run mcp_server.py` 子进程；本次审计没有启动网页主进程，因此将其视为现有用户会话并保留。 |

## 需要用户提供/确认

1. 确认 UDP `192.168.2.22:6600` 的发送方是实体 DSP 还是模拟器，并提供实体板卡型号、固件版本和已知非零测试量。
2. 确认是否需要在本机编译/调试固件；如需要，请提供 CCS/C2000Ware 的目标版本或原工程目录，以及 XDS110 探针是否在手边。
3. 确认 COM3 的 CH340 设备是否属于该台架。不要在确认前更换该驱动。
4. 若需要真实 DeepSeek API 测试，请在本机安全设置 `DEEPSEEK_API_KEY`；不要把 Key 写入代码或提交到 Git。
