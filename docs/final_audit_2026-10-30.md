# DSP MCP Service 最终审计与实验状态（2026-10-30）

记录时间：2026-10-30 19:27（Asia/Shanghai）。本报告记录一次只读软件检查和当日观察结果，不代表已验证 DSP 控制算法、固件版本、功率驱动或所有物理传感器精度。本轮没有发送 UDP 控制报文、烧录固件、重置板卡或改变网络配置。

## 结论与证据等级

**B：当前项目基本可用，但仍有待解决的兼容性和现场配置问题。** 独立 MCP stdio 子进程、四工具发现、真实 UDP 状态与位移读取、示波器曲线数据更新和进程退出均有当日证据。温度在已确认 UDP 字段中不存在，工具正确返回错误。PyQtDarkTheme 的 Python 版本声明与当前环境冲突；以太网地址、端口复用、位移物理单位和运行固件身份仍需现场确认。

| 等级 | 已证实内容 | 边界 |
|---|---|---|
| 代码检查 | UDP 解析、MCP 工具、客户端、Scope、网页端、配置与依赖的关键路径已审阅；正式及归档 Python 文件可编译 | 归档 Linker 的若干字符串有 `SyntaxWarning`，没有改其协议和控制逻辑 |
| 自动化测试 | 48 个非集成测试通过，1 个独立 MCP 子进程集成测试通过；`uv sync --locked` 成功 | 测试用构造包只验证软件边界，不证明传感器精度 |
| 当日现场只读观察 | MCP `get_dsp_status` 返回 `connected=true`、`valid_data_fresh`、`source=dsp_udp`、`simulated=false`；`read_displacement` 返回非零 float 值；Scope 窗口显示实时 UDP 状态，独立程序检查捕获到两次不同时间戳和不同曲线值 | 源 IP 与字段映射一致，但设备名称仍为 `DSP_SIMULATOR`；没有板上固件哈希或标准仪器标定证据 |
| 尚未验证 | 温度真实读取（协议不支持）、位移物理单位/精度、实际采样周期、DeepSeek 真实 API、当前浏览器完整手动交互、Linker 与 MCP 同时占用 5530 的行为、调试器与 CCS 的实际调试会话 | 不将“工具调用成功”解读为以上项目均通过 |

## 当前运行配置和环境

| 项目 | 实测/源码值 |
|---|---|
| 项目根目录 | `C:\Users\asus\dsp-mcp-service` |
| Python | `.venv\Scripts\python.exe`，3.12.15；uv 管理，`uv sync --locked` 检查 63 个已安装包 |
| MCP SDK | `mcp` 2.3.0，`mcp[cli]` 提供 `mcp.exe` |
| GUI 依赖 | PySide6 6.12.0、pyqtgraph 0.14.0、NumPy 2.5.4、pyzmq 27.2.0；PyQtDarkTheme 2.1.0 可导入但声明 Python `<3.12`，`uv pip check` 报 1 处不兼容 |
| 配置 | [config.json](../config.json)：`mode=udp`、`device_name=DSP_SIMULATOR`、`sampling_rate_hz=20000`（配置值，未测量） |
| UDP | 监听 `0.0.0.0:5530`；只接受 `192.168.2.22:6600` 的数据报；预期 1472 字节；失鲜阈值 1.0 秒 |
| 数据格式 | 8 行 × 180 字节 = 1440 字节采样区，尾部 32 字节；每行小端 `<I14f` 为 60 字节有效字段，其余 120 字节跳过；`float32` 非有限值被拒绝 |
| UDP 有效性 | 来源 IP/端口、包长、行布局和有限浮点值全部通过后，才增加 `valid_packets` 并更新最新缓存；新鲜度用单调时钟计算 |
| 时间戳 | `timestamp` 为主机 UDP 接收 UTC 时间；已确认格式没有板卡时间戳。Scope 横轴使用原始 `pwm_cnt` 采样计数，不推断秒数 |
| 位移字段 | `disp_x1`、`disp_y1`、`disp_x2`、`disp_y2`、`disp_z`，与 [cpu1_basic.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/cpu1_basic.c) 的发送顺序相符；返回原始值，`unit=None`、`unit_confirmed=false` |
| 软件入口 | [mcp_server.py](../mcp_server.py)、[mcp_client.py](../mcp_client.py)、[web_client.py](../web_client.py)、[Scope.py](<../source 1027.7z/Scope/show/Scope.py>) |
| 浏览器服务 | 默认 `http://127.0.0.1:8765/`，只监听本机回环地址；一个网页客户端持有一个独立 MCP Server 子进程和串行化的 MCP 会话 |
| 上位机工具 | 已发现 CCS 21.0.1：`C:\ti\ccs2101\ccs\theia\ccstudio.exe`；C2000Ware 26.02：`C:\ti\c2000\C2000Ware_26_02_00_00`；XDS110 调试探针、数据口及 COM4/COM5 在 PnP 中为 `OK`。未实际连接 CCS 调试会话 |
| 本机网络观察 | 以太网 `Up`、100 Mbps，但 IPv4 为 `169.254.115.90/16`；WLAN 为 `192.168.110.203/24`。未发现本机 `192.168.2.x` 地址。广播 UDP 仍被读到，但双向路由尚未证实 |

## 数据链路与当日实验结果

1. [adapter.py](../src/dsp_mcp_service/adapter.py) 的 `UdpTelemetryReceiver._receive_loop` 绑定 5530，仅接收数据；`_handle_datagram` 做来源、长度、字节序与有限值校验，更新最近有效包和有界采样窗口。无效包不会使 `connected=true`。
2. [mcp_server.py](../mcp_server.py) 注册且只注册四个只读工具。`get_dsp_status` 基于最新包新鲜度返回状态；可选 `scope_window` 供 Scope 使用。`read_displacement` 读取最新有效包末尾样本，不使用旧缓存报告成功。
3. [web_client.py](../web_client.py) 通过 `mcp.exe run mcp_server.py --transport stdio` 启动独立 Server，发现工具并串行调用。网页端把 MCP 连接和 DSP 设备状态分开显示；Scope 专用窗口读取不写入手动调用历史。
4. [oscilloscope3.py](<../source 1027.7z/Scope/show/oscilloscope3.py>) 从本机 MCP 网页客户端取已校验的 UDP 数组，Qt 工作线程读数据，GUI 线程用 pyqtgraph 绘制有界窗口。无新鲜数据时清空曲线并提示等待/错误，不生成模拟波形。旧 Linker ZeroMQ 入口仍可通过 `--source linker` 显式选择。

当日只读 MCP 探测（2026-10-30 11:19:40 UTC）：四工具全部发现；状态工具 `valid_packets=105`、`connected=true`、`status=success`；位移末样本约为 `277.7001, 31.6292, 255.2353, 7.9445, 244.5385`（字段顺序见上，**单位未确认**），UTC 主机接收时间 `11:19:40.444046`；温度返回 `Temperature is not present in the confirmed UDP telemetry field map`；最近日志返回 10 行，来源 `local_service_logs`，不是 DSP 板上日志。终端 [mcp_client.py](../mcp_client.py) 随后独立运行并退出码为 0，状态工具仍显示新鲜 UDP 包；其退出码表示演示流程完成，不代表温度可读取。

此前同日 Scope 窗口可打开并显示 `source=dsp_udp`、`simulated=false`、1000 点；离屏 Qt/pyqtgraph 实时检查捕获到两个不同接收时间戳（`10:49:45.435038` 与 `10:49:45.648509` UTC），两次曲线各 1000 点，`disp_x1` 原始值变化。窗口关闭与离屏检查均确认读取线程退出。完整曲线外观和位移标定仍需现场人员观察。当前 `Get-NetUDPEndpoint -LocalPort 5530` 与 `Get-NetTCPConnection` 均未发现本次测试遗留监听。

## 本轮修复和验证

| 问题 | 原因及最小修改 | 验证 |
|---|---|---|
| Scope 可选窗口错误未按约定传递 | [mcp_server.py](../mcp_server.py) 将 `scope_window_error` 放回 `data`；不改变设备连接和 UDP 有效性判断 | MCP 工具单元测试通过 |
| 读本地日志时内存随文件大小增长 | [log_tools.py](../src/dsp_mcp_service/log_tools.py) 逐行读取并仅保留所请求的最多 100 行；原日志不改动 | 250 行日志尾部读取测试通过 |
| 网页状态栏把 MCP 连通与 DSP 状态混为一谈 | [web_client.py](../web_client.py) 增加独立设备状态项及通过 MCP `get_dsp_status` 的只读状态接口，模拟模式显示警示 | HTTP 接口测试通过；浏览器视觉验收待现场确认 |
| 运行日志有误提交风险 | [.gitignore](../.gitignore) 忽略日志、本机 `settings.toml` 与 pytest 缓存；已跟踪的运行日志仅从 Git 索引移除，工作树文件仍在 | `Test-Path logs\dsp_service.log=True`；Git 暂存删除只影响版本控制 |

此外，保留了此前的 Scope 接入修复和有界采样窗口；本轮为 UDP 断线后新包到达的恢复状态补了自动化断言。未改 [config.json](../config.json)、UDP 协议、DSP C 代码、PWM 或设备控制行为。

## 未解决问题与优先级

- **严重：无已确认会阻断当前只读演示的软件缺陷。** 若下次启动后 `connected=false`，应先检查实际链路和端口占用，不应放宽有效性或失鲜判断。
- **一般 1：GUI 依赖版本声明冲突。** `uv pip check` 报 PyQtDarkTheme 2.1.0 要求 Python `<3.12`。当前导入和 Scope 启动有实测成功，但版本不受该包元数据支持。暂不升级或替换已工作的 GUI 栈；下次在隔离环境中验证兼容替代方案。
- **一般 2：UDP 5530 同端口复用。** MCP 接收器使用 `SO_REUSEADDR`，归档 Linker 也可能占用同一端口。Windows 下并行接收分配不可作为稳定保证。下次按单接收器方案运行，先用 `Get-NetUDPEndpoint` 核对；本轮未改已工作的 Socket 选项。
- **一般 3：本机以太网不在 `192.168.2.0/24`。** 当前为 APIPA 地址，UDP 广播仍到达；向 DSP 发包的路由及 Linker 双向通信尚未验证。网络地址调整属于现场操作，本轮未执行。
- **一般 4：物理量与设备身份尚未闭环。** `device_name=DSP_SIMULATOR` 只是配置标签；UDP 来源与固件源码字段顺序匹配，不足以证明当前烧录固件或位移传感器标定。没有确认位移单位和每采样秒数，显示与 MCP 返回均保持原始数值。
- **低 1：日志文件长期增长。** 已限制读取时的内存占用，写入端 `FileHandler` 仍无自动保留期限。为保护实验记录，本轮没有轮转删除；下次先制定归档/保留策略。

待验证而非软件错误：当前网页浏览器的完整手动 UI 操作、DeepSeek 的真实 API 调用、温度硬件字段（需协议证据）、CCS/XDS110 的实际调试会话。归档 Linker 包含发送路径，本轮未启动它，也未运行任何控制功能。

## 下次进入实验室的恢复步骤（PowerShell）

1. **确认项目与环境。**

   ```powershell
   Set-Location C:\Users\asus\dsp-mcp-service
   uv sync --locked
   .\.venv\Scripts\python.exe -c "import sys,mcp; print(sys.version.split()[0]); print(mcp.__file__)"
   git status --short
   ```

2. **只读检查网卡与 DSP 连接。** 预期以太网网卡为 `Up`，核对实验室批准的地址方案；当前 APIPA 地址不应直接假设可双向通信。Ping 失败也可能只是设备禁用 ICMP。

   ```powershell
   Get-NetAdapter | Where-Object Status -eq 'Up' | Select-Object Name,Status,LinkSpeed
   Get-NetIPAddress -AddressFamily IPv4 | Select-Object InterfaceAlias,IPAddress,PrefixLength
   Test-Connection 192.168.2.22 -Count 2
   Get-NetUDPEndpoint -LocalPort 5530 -ErrorAction SilentlyContinue
   ```

3. **确认现场 DSP 与上位机状态。** 按实验室既有操作规程确认板卡供电、固件与物理连接；本报告不提供自动上电/复位/烧录命令。若使用原 Linker 上位机，请先确认 5530 未由 MCP 占用，并由现场人员按原流程启动；它包含 UDP 发送功能，不与下述只读接收器盲目并行。

4. **启动 MCP 网页客户端（终端 A）。** 此命令自动建立一个独立 MCP Server stdio 子进程并绑定 UDP 5530，不需另开同端口 Server。

   ```powershell
   Set-Location C:\Users\asus\dsp-mcp-service
   uv run --locked python web_client.py
   ```

5. **打开网页并核实状态。** 浏览器访问 `http://127.0.0.1:8765/`；确认 MCP、Server 和 DSP 三个状态分别显示。手动依次选择 `get_dsp_status`、`read_displacement`、`read_temperature`、`read_recent_logs` 并点击“调用工具”。预期前三者为 `source=dsp_udp`、`simulated=false`；其中温度应明确报不支持，日志应为 `local_service_logs`。检查状态时间戳连续更新和位移原始值变化。

6. **启动示波器（终端 B）。** Scope 默认从已运行的网页客户端读取 MCP 数据，不另绑定 5530。横轴 `pwm_cnt`，纵轴原始位移值，单位尚未确认。

   ```powershell
   Set-Location C:\Users\asus\dsp-mcp-service
   uv run --locked python "source 1027.7z\Scope\show\Scope.py" --source mcp
   ```

7. **终端客户端单独复核（可选）。** 先关闭 Scope，再在终端 A 按 `Ctrl+C` 停止网页客户端并等待其 Server 子进程退出；随后运行下列命令，避免两个独立接收器争用 5530。

   ```powershell
   uv run --locked python mcp_client.py
   Get-NetUDPEndpoint -LocalPort 5530 -ErrorAction SilentlyContinue
   Get-Content .\logs\dsp_service.log -Tail 20
   ```

8. **常见错误。** `socket_bind_failed`：查 5530 所有者并停止重复的软件接收器；`valid_data_stale`：检查广播包是否持续到达、发送源是否仍为 `192.168.2.22:6600`；`simulated=true`：核对当前配置是否被人为切到模拟模式；`Temperature is not present...`：当前协议的预期错误，不要伪造温度；网页连接失败：确认 8765 只监听 `127.0.0.1` 并查看终端 A 报错。所有诊断均不得发送控制报文。

## Git 与后续大模型接入

审计开始时 HEAD 为 `d95a4a2`，`origin` 指向项目 GitHub 仓库；工作区存在用户/此前任务留下的源码、依赖、文档和本地数据改动，本轮没有重置或清理。扫描正式源码、配置和测试未发现硬编码的真实 API Key/Token/私钥模式；测试中的 `sk-test-secret-value` 是占位样例。项目原本跟踪了运行日志及大量已提交的打包 EXE/DLL（最大约 35.2 MiB），本轮未删除本机文件，也未修改已有二进制包。**推送前应人工检查 `git diff --cached --stat`、`git diff --cached --check` 与本地日志/隐私边界，使用普通 `git push origin <branch>`；不需要强推。**

接入 DeepSeek 前：先确认 `DEEPSEEK_API_KEY` 只经本机安全环境变量提供，单独验证 API 可用性与模型名称，再把四工具 MCP 结果传入模型；必须保留 `source`、`simulated`、`connected`、UTC 接收时间和业务错误，不允许把 MCP 会话成功或模拟结果写成真实硬件验证。
