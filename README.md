# DSP MCP Service

## 当前整定与采集版本（2026-12-09）

运行方法、六项联调修复、文件清单及现场验收见[四轴整定交付报告](docs/bench_tuning_fixes_20261209.md)。`read_displacement`现在返回上位机已保存的完整轮次指标、501点预览及本轮实际PID；温度工具已移除。Scope保留有效2秒四轴原始静态图，实时曲线继续在原Scope页显示。下文早期UDP验证记录是历史记录，不代表本轮实机验证结果。

用户说“开始整定”或“继续整定”时，模型读取`get_dsp_status`和`read_displacement`。全零首轮按[策略](integration/dsh/pid_proposal_policy.json)的`initial_bounds`，后续按`bounds`；有效反馈未达到人工停止条件时应给出完整12项`suggested_pid`和理由，人工确认后写入并回读。首轮24个边界值仍待确认，不能借用后续范围。

## 项目介绍

本项目为磁轴承实验平台提供只读 MCP 数据接入层。支持 MCP 的模型或客户端可以查询 DSP 状态、读取已映射的遥测字段，并查看 MCP 服务本地日志。MCP Server 使用 stdio；它不是可由第二个终端直接连接的 HTTP 服务。

## 运行 Scope

在项目根目录运行：

```powershell
& .\.venv\Scripts\python.exe "source 1027.7z\Scope\show\Scope.py"
```

[Scope.py](<source 1027.7z/Scope/show/Scope.py>) 在默认 MCP 模式下会使用现有的本地网页客户端；若 8765 端口没有客户端，它会自动启动只读 MCP 服务，并在窗口关闭时清理自己启动的服务。五路位移值分别绘图、共用采样计数横轴，每路独立缩放纵轴。界面只显示收到的有效 UDP 样本，不会补造波形。若仍无数据，请查看窗口中的状态文字及 `logs/dsp_service.log`，确认 UDP 数据持续到达且未被过滤。

当前 `config.json` 为 `udp` 模式。最近一次真实接收尝试中，MCP 子进程成功绑定 UDP 接收端口，但在约 3 秒观察时间内收到 0 个数据报，状态为 `receive_timeout`。这不构成真实硬件联通证明。

## 功能和验证状态

### 已实现

- MCP Server 注册四个只读工具：`get_dsp_status`、`read_displacement`、`analyze_displacement_window`、`read_recent_logs`。
- 模拟模式和只读 UDP 模式由 `config.json` 的 `mode` 切换；UDP 失败不会回退到模拟值。
- UDP 接收器检查来源 IP/端口、报文长度、字段映射和浮点有限性，并缓存最近一次有效报文、报告超时/过期状态。
- 响应包含适用的 `status`、`data`、`timestamp`、`simulated`、`source` 和 `error` 字段。
- MCP Client 以独立子进程和 stdio 启动 Server，发现工具并按顺序调用四个只读工具。

### 离线验证

- UDP 解析器和 MCP 工具相关测试最近一次整理前为 30 项通过。本轮文件整理后的测试结果见交付说明；测试报文是本机构造数据，不是硬件数据。
- 测试覆盖 1472 字节帧、180 字节样本步长、非零填充与尾区、错误长度、非有限浮点数、来源过滤、超时和过期数据。

### 历史真实 UDP 联调（早期版本）

- 独立 stdio 会话成功启动 MCP Server 子进程，发现并调用了四个工具。
- UDP socket 成功绑定 `0.0.0.0:5530`；等待后仍为 `datagrams_received=0`、`valid_packets=0`、`invalid_packets=0`。状态是 `receive_timeout`，没有真实位移数据。
- `read_temperature` 因没有有效遥测而返回超时；只有有效遥测到达后才能判断温度字段不受支持。
- Server 退出时日志记录 `stopped bound=False`。以上验证了 MCP 子进程和接收器生命周期，**未验证 DSP 硬件通信**。

### 暂不支持 / 待确认

- 当前帧映射没有温度字段；温度工具已从MCP服务移除。
- 位移量纲和换算依据尚未确认，真实响应中单位为 `null`，`unit_confirmed=false`。
- 固件数据包没有已确认的设备采样时间戳，响应时间戳表示主机接收时间。
- 未验证当前实际固件是否启用 Ethernet 发送，也未取得师兄实际运行的 Linker 格式配置。
- 不支持设备控制、参数写入、变量写入或启动/停止设备。

## 工程目录

```text
.
├── mcp_client.py                         # 唯一推荐的独立 stdio MCP 客户端入口
├── mcp_server.py                         # MCP Server 实例和四个工具注册
├── config.json                           # 运行模式、UDP 参数和字段映射
├── config.json.backup-20261028-simulated # 切换 UDP 前保存的模拟配置备份
├── pyproject.toml                        # Python 项目和依赖定义
├── uv.lock                               # uv 锁定依赖版本
├── .python-version                       # 项目 Python 版本选择
├── .gitignore                            # Python 构建和虚拟环境忽略规则
├── src/dsp_mcp_service/
│   ├── __init__.py                       # Python 包标记
│   ├── adapter.py                        # 配置加载、模拟数据、UDP 接收/解析和 DSP 状态
│   ├── client_result.py                  # MCP 工具结果校验与统一解析
│   ├── context_builder.py                # 状态和温度结果的上下文整理/文本渲染
│   ├── log_tools.py                      # 只读 MCP 服务本地日志
│   └── response.py                       # 统一 MCP 响应结构
├── test/
│   ├── test_adapter.py                   # 模拟适配器、UDP 帧和接收器诊断测试
│   ├── test_mcp_tools.py                  # 四个 MCP 工具和结果校验测试
│   └── test_deepseek_api.py               # API 错误诊断脱敏单元测试；脚本入口是可选联网示例
├── examples/
│   ├── __init__.py                       # 示例包标记
│   ├── deepseek_client.py                # 可选 DeepSeek API 请求示例，不参与 MCP 服务启动
│   └── deepseek_api_diagnostics.py        # 示例使用的 API 错误脱敏辅助函数
├── logs/
│   ├── dsp_service.log                    # MCP 服务和 UDP 接收器运行日志
│   └── practice.log                       # 保留的历史日志资料
├── source 1027.7z/                       # Linker/Scope 参考源码，未并入运行包
├── Enet_Linker_pack_251128.7z/           # Linker/Scope 参考源码和示例配置，未并入运行包
└── test_dual_double_ADC/                  # ADC/控制板参考工程；本项目不构建或烧录它
```

项目包内主要依赖关系：`mcp_client.py` 通过 MCP stdio 子进程连接 `mcp_server.py`；Server 工具调用 `adapter.py`、`log_tools.py` 和 `response.py`；`adapter.py` 读取根目录配置并使用 Python 标准库 `socket`、`struct` 接收/解析 UDP。`client_result.py` 用于 Client 解析 MCP 返回，`context_builder.py` 将状态和温度结果整理成可读上下文。

已移除不再参与运行、且功能已由正式适配器和日志工具覆盖的历史练习脚本。DeepSeek 客户端和错误诊断有独立示例价值，已移入 `examples/`；相关测试已移入 `test/`。实验源码归档和日志资料保留。

## 调用流程

```mermaid
flowchart LR
    C[mcp_client.py] -->|stdio 子进程| S[mcp_server.py]
    S --> T[四个只读 MCP 工具]
    T --> A[adapter.py]
    A --> M[模拟配置数据]
    A --> U[UDP socket 接收器与有效数据缓存]
    T --> L[log_tools.py 本地服务日志]
    T --> R[response.py 统一响应]
    R --> C
    C --> X[可选上下文整理]
```

## MCP 工具

| 工具 | 参数 | 功能和数据来源 | 常见错误 |
|---|---|---|---|
| `get_dsp_status` | 无 | 返回连接状态、接收器状态、绑定地址、报文计数、最近有效数据时间和错误原因。UDP 下只有新鲜有效帧才会报告 `connected=true`。 | 未启动、绑定失败、等待数据、超时、全包无效、数据过期。 |
| `read_displacement` | 无 | 返回已保存四轴轮次：原始指标、最多501点波形、轮次和有效性、本轮实际PID、当前独立回读、历史摘要及分阶段范围。来源为`host_capture_export`，保存的轮次不是实时在线证明。 | 没有采集时标明无有效轮次；回读失败另报错，不能冒充全零；不完整轮次不得用于完整起始响应结论。 |
| `analyze_displacement_window` | `max_samples`、`preview_bins` | 保留旧实时滚动窗分析，供实时排查；不代替2秒采集反馈。 | 超时、过期、字段缺失。 |
| `read_recent_logs` | `lines: int = 10`，范围 1–100 | 读取 `logs/dsp_service.log` 中 MCP 服务本地日志，来源标记为 `local_service_logs`。 | 参数无效、日志不存在或读取失败。 |

模拟数据标记为 `simulated=true`、`source=simulated_config`；UDP 结果标记为 `simulated=false`、`source=dsp_udp`。本地日志不代表 DSP/控制板内部日志。

## UDP 帧和字段

当前配置和 ADC `cpu1_basic.c` 的写入顺序对应以下预期帧：总长 1472 字节，前 1440 字节为 8 行采样区，最后 32 字节为尾区。每行步长 180 字节；解析器每行只读取前 60 字节，其余 120 字节不解释为测量数据。尾区反馈 ID 不作为位移字段。

每行格式为小端 `<I14f`：`pwm_cnt` 是无符号 32 位整数，随后 14 个字段为 32 位浮点数。

| 行内偏移（字节） | 字段 | 类型 |
|---:|---|---|
| 0 | `pwm_cnt` | uint32 |
| 4, 8, 12, 16 | `rotor_speed_hz`, `fake_sine`, `fake_out`, `psgi_out` | float32 |
| 20, 24, 28, 32, 36 | `i_c_x1`, `i_c_y1`, `i_c_x2`, `i_c_y2`, `i_c_z` | float32 |
| 40, 44, 48, 52, 56 | `disp_x1`, `disp_y1`, `disp_x2`, `disp_y2`, `disp_z` | float32 |
| 60–179 | 未解释的行内区域 | 不解析 |

以上字段映射依据项目中的 ADC dump 顺序和当前 `config.json`，不等于师兄 Linker 运行配置已经核实。位移值不由 MCP 额外换算；物理单位未确认。没有设备时间戳时，响应使用主机 UDP 接收时间，不称为采样时间。

## 配置

`config.json` 当前结构：

- `device_name`：响应中的 DSP 设备标识。
- `sampling_rate_hz`：项目采样率元数据。
- `mode`：`simulated` 或 `udp`。失败时不会跨模式回退。
- `temperature_c`：仅模拟模式使用的演示温度。
- `dsp_udp.device_ip`、`device_port`：来源过滤所期望的板端 IP/源端口。
- `bind_ip`、`bind_port`：主机 UDP 接收 socket 绑定地址；`0.0.0.0` 表示监听本机 IPv4 接口。
- `sync_bytes`、`tail_bytes`：采样区和尾区字节数。
- `sample_count`、`sample_bytes`：样本行数和每行步长。
- `sample_data_format`、`sample_fields`：行内小端二进制格式及其字段顺序。
- `stale_after_seconds`：有效数据新鲜度阈值。

当前工程参数为来源 `192.168.2.22:6600`、主机绑定 `0.0.0.0:5530`、1472 字节报文和 1 秒新鲜度阈值。配置值不证明设备当前正在发送，也不代表已验证网卡或防火墙。

切换模式时只编辑 `config.json` 中 `mode` 的值。切换为 `udp` 并启动客户端会绑定 UDP 接收端口；切回 `simulated` 后再运行客户端不会启动 UDP 接收器。

## 安装、启动和测试

在 PowerShell 中执行：

```powershell
Set-Location C:\Users\asus\dsp-mcp-service
uv sync --dev
```

推荐的唯一独立 MCP Client 命令：

```powershell
.venv\Scripts\python.exe mcp_client.py
```

该 Client 启动 `mcp_server.py` 子进程并通过 stdio 初始化会话、发现工具、调用四个工具。**当 `mode` 为 `udp` 时，该命令会启动 UDP 接收器并绑定配置端口；不会发送 UDP 数据。**当前配置就是 UDP 模式。

如 MCP 宿主需要自行启动 Server，可使用 stdio MCP CLI 入口：

```powershell
.venv\Scripts\mcp.exe run mcp_server.py --transport stdio
```

这会等待 MCP 宿主通过 stdin/stdout 协议连接；它不是可在另一个终端用 TCP/HTTP 连接的常驻 Web 服务。通常由宿主配置该命令，不要同时重复绑定 UDP 接收端口。

查看服务日志：

```powershell
Get-Content logs\dsp_service.log -Tail 50
Get-Content logs\dsp_service.log -Wait
```

运行适配层和 MCP 工具相关测试：

```powershell
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider test\test_adapter.py test\test_mcp_tools.py
```

运行整个项目测试：

```powershell
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider test
```

切回模拟模式时，在编辑器中将 `config.json` 的 `mode` 从 `udp` 改为 `simulated`，保存后再运行上述推荐 Client 命令。不要在 MCP Server 运行期间修改模式；先正常退出客户端和服务进程。

可选的 DeepSeek API 示例 `examples/deepseek_client.py` 会发起外部 API 请求，需要 `DEEPSEEK_API_KEY` 和相应网络/代理环境；它不是 MCP Client，也不参与服务启动。不要在没有配置密钥和网络条件时运行。

## 安全和已知限制

- MCP 工具仅查询状态、读取只读遥测和本地服务日志；没有变量写入、参数修改或设备控制接口。
- UDP 模式不会在接收失败后回退到模拟数据；socket 绑定成功也不等于 DSP 已连接。
- 不应把离线构造报文或模拟数据称为真实硬件数据。
- 当前没有真实 UDP 报文样本；接收数据包、来源地址和字段映射仍需在实验平台运行时验证。
- 运行 UDP 模式前由操作者核实网卡地址、板端发送状态和配置；本程序不修改网卡、防火墙或固件。
