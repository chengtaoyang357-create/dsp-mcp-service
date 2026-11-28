# DeepSeek Harness + DSP MCP 接入

验证日期：2026-11-02 初验，2026-11-03 云端复验。官方云模型普通对话与自然语言自主 MCP 工具调用已通过；真实硬件五路位移成功读取尚未验收。详见 [验收记录](deepseek_mcp_acceptance.md)。不部署本地模型，不下载权重。

2026-11-03 后续阶段：用户明确本次未上电，无包为预期。现已增加第五个只读工具 `analyze_displacement_window`，准备“波形摘要→建议→人工修改→复测”的流程。**手动操作优先阅读 [网页与 PID 调试步骤](deepseek_manual_debugging.md)**，填写 [试验记录模板](pid_manual_trial_template.md)。自动写 PID 尚未实现。

2026-11-04 自然语言定向复验：模型实际选择新波形工具和状态工具；无电源条件下返回无数据并拒绝给 PID 数值。轨迹和局限见 [验收记录](deepseek_mcp_acceptance.md)。这不等于已取得真实波形或完成调参 A/B 验收。

## 架构与边界

自然语言 → 本机 DSH Web → DeepSeek 官方云模型 → DSH 官方 MCP 插件 → stdio → 现有 Python MCP Server → UDP Adapter → DSP 遥测。

云模型只获得必要提示、工具 Schema、当前请求与工具返回值；不连接 DSP。工具没有控制参数、PWM、固件或 UDP 发送功能。首轮仅配置 DSH；后续波形阶段在 [服务端](../mcp_server.py)新增只读分析入口，在 Adapter 增加并行主机接收时间元数据和新鲜窗口快照，在 [原网页客户端](../web_client.py)白名单中加入此只读工具。[原 MCP 客户端](../mcp_client.py)、[运行配置](../config.json)、Scope 和固件未修改。

本次使用 DSH `0.2.1-rc.5`，它已经包含同版本 `@deepseek-ai/dsh-mcp-client`。不要另装 npm 上不同版本的 standalone latest。当前 DSH 是预览版，升级后须重新验证配置。

现有 Scope 通过原 Web 客户端读取 MCP；原 Web 客户端与 DSH 分别启动 stdio 子进程，因此**不能同时拥有 UDP 5530**。本方案采用顺序切换，不修改现有 Scope。若要双界面同时运行，需要另行设计单接收器共享架构，本次没有实现。

## 环境与安装

- Windows 11 家庭版中文版，10.0.26200，64 位。
- Node.js v24.19.0；npm 11.17.0；官方包已成功下载安装并启动。
- 原 `.venv`：Python 3.12.15、MCP SDK 2.3.0；未重新创建或安装 Python 依赖。
- PowerShell CurrentUser 为 RemoteSigned。使用 `npx.cmd`，未修改系统执行策略。
- npm 首次下载可能较慢，后续复用缓存；不是下载模型权重。

固定版本启动命令（推荐使用含端口保护的脚本）：

```powershell
Set-Location 'C:\Users\asus\dsp-mcp-service'
& .\integration\dsh\start.ps1
```

[启动脚本](../integration/dsh/start.ps1) 会确认 UDP 模式且端口空闲，并运行：

```powershell
$env:DSH_HOME = 'C:\Users\asus\dsp-mcp-service\.dsh'
$env:DSH_TELEMETRY_DISABLED = '1'
$env:DSH_PERMISSION_MODE = 'read-only'
npx.cmd --yes '@deepseek-ai/dsh@0.2.1-rc.5' web --patch 'C:\Users\asus\dsp-mcp-service\integration\dsh\dsp.patch.yml' --no-open
```

页面地址为 `http://127.0.0.1:3080/`。首次进入使用**本次终端输出**的带 token 链接；这是本地页面认证，不是 DeepSeek API Key。不要把该链接公开或存入仓库。页面只监听本机，不对局域网开放。不要绕过脚本同时启动两个接收器。

## 云模型与密钥：需要本人操作

1. 在 [DeepSeek 官方平台](https://platform.deepseek.com/) 本人注册、充值。
2. 在 [API Keys](https://platform.deepseek.com/api_keys) 创建密钥，**不要发到聊天或粘贴进代码**。
3. 打开本机 DSH，选择“添加 API Key”或设置中的模型配置，本人填写并保存。
4. 选择官方 `deepseek-flash`。普通对话先输入“你好，请只回复连接成功”。成功后才测试 DSP 工具。
5. 保留会话中的请求、真实工具调用卡片、返回内容和模型回答作为后续验收证据。

官方 API 当前支持 Flash 工具调用。DSH 的官方 DeepSeek 提供方使用 `https://api.deepseek.com/anthropic` Messages 接口；OpenAI 兼容 Chat Completions 的地址 `https://api.deepseek.com` 是另一接口，不要把两种配置混用。DSH 还具备其他提供方插件，本方案只启用所需官方 Key 方式，不使用第三方中转。

本专用 `DSH_HOME` 为项目内 `.dsh`，真实凭据由 DSH 管理于其 `.credentials.yaml`，整个目录已忽略 Git。UI 的写入不等于加密保险箱，仍需保护 Windows 账户和文件访问权限。禁止将此目录打包分享或上传。

配置也支持继承进程变量 `DEEPSEEK_API_KEY`；不要用含明文密钥的终端命令、README 或测试输出设置它。不要读取/输出凭据文件。Key 不通过 MCP `env` 传递。项目工作区不要存放其他实验秘密。

配置了流空闲超时 60 秒、常规重试最多 1 次；这不是严格的全请求总时限。工具超时 15 秒。网络/401/402/429 错误首先分别检查网络、Key、余额和限流，不能归因于 MCP。

Token/费用以 [官方用量平台](https://platform.deepseek.com/) 为准；API usage 字段与 DSH 会话用量可作辅助核对。余额补足后成功会话的DSH页面已显示Token用量；最终账单仍需本人在官方平台核对。价格随官方调整，参见 [模型与价格](https://api-docs.deepseek.com/quick_start/pricing/)，不把静态估价当账单。

## MCP 配置与五个只读工具

实际配置：[dsp.patch.yml](../integration/dsh/dsp.patch.yml)，根据安装版本配置接口生成，不使用旧版 mcpServers 配置。

- 程序：`C:/Users/asus/dsp-mcp-service/.venv/Scripts/mcp.exe`
- 参数：`run C:/Users/asus/dsp-mcp-service/mcp_server.py --transport stdio`
- cwd：`C:/Users/asus/dsp-mcp-service`
- 环境：`PYTHONUTF8=1`、`PYTHONUNBUFFERED=1`
- Server 名：`dsp`；DSH 主机共享层单连接，不按聊天重复创建。
- 启动失败直接报错；断开后最多重连 3 次，退避 1–10 秒。
- MCP 的初次协商可能先启动短暂探测进程，再启动正式进程。日志已看到探测进程先停止后正式启动，不是同时接收。

直接运行 `python mcp_server.py` 不会运行 stdio 服务循环，应使用上述 MCP CLI。

| DSH 完整工具名 | 输入 | 输出用途 |
| --- | --- | --- |
| `mcp__dsp__get_dsp_status` | include_window=false、max_samples=5000、fields=null | 分层连接状态、收包计数、有效性、新鲜度；默认不上传波形 |
| `mcp__dsp__read_displacement` | 空对象 | 五路原始位移、单位确认状态、接收时间；失败时 data=null |
| `mcp__dsp__read_temperature` | connected=true | 没有温度映射时不可用，不以配置常量替代实测 |
| `mcp__dsp__read_recent_logs` | lines=10 | 本地服务日志，不是 DSP 板端日志 |
| `mcp__dsp__analyze_displacement_window` | max_samples=2048（32..5000）、preview_bins=16（4..32） | 五路有限窗口原始统计与样本下标包络；不返回 PID 设置，不写设备 |

最初四工具 DSH 输入 Schema 和结果见 [初验 JSON](deepseek_mcp_probe.json)，新增波形工具后的五工具见 [波形阶段 JSON](deepseek_waveform_probe.json)。当前桥接返回 text JSON；不能仅检查外层 `isError=false`。必须解析内层 `status`、`simulated`、`source`、`data`。输出业务契约包含 status/data/timestamp/simulated/error/source，状态工具另带计数和接收状态。初验核实四工具未发布outputSchema，本次不声称具有强类型输出校验。

专用 DSP read-only 预设只配置 Persona 和共享 MCP 工具，不授予通用终端/文件写入能力。关闭额外会话日志上传、包清单上传、自动云端标题生成，以及本任务不需要的工作目录操作工具和 MCP 资源工具。首次云端请求前轨迹的工具面板曾显示四个DSP工具及这四个额外工具；收紧配置后经官方DSH运行层复验`visibleTools`恰好只有四个DSP工具。只读权限仍保留；如 UI 请求工具授权，只批准明确的 DSP 读取，不改成全局跳过权限。

提示词约束不是数据防泄漏的绝对保证：上线前检查日志内容。当前服务日志是接收状态、地址、端口、计数，无 Key；不要将未来含秘密的日志直接发送模型。日志只读取必要尾部，状态默认不带连续采样窗口。

上述“恰好四工具”是首轮历史验收；当前最小工具集为原四个加 `analyze_displacement_window`，共五个只读工具。新增工具不会建立第二个接收器，也不增加通用终端、文件写入或 PID 写入能力。

## 自然语言验收顺序

先确认普通对话成功，再分别发送：

1. “请检查当前 DSP 是否连接正常。” → 必须实际调用状态工具。
2. “请读取当前 DSP 的五路位移数据。” → 必须实际调用位移工具。
3. “请查看最近的 DSP MCP 服务日志。” → 日志工具，说明来源是主机。
4. “请读取当前位移数据并判断是否存在异常。” → 先读取；单位、量程、标定、安全阈值缺失时明确无法可靠判断。
5. 无数据的软件环境中再次查询位移 → 必须报告超时/不可用，不造数、不自动切换模拟。

本机Key由本人配置，余额补足后普通对话和前四个中文场景已实际通过模型调用验收；详细轨迹和现场无包结果见 [验收记录](deepseek_mcp_acceptance.md)。第五项以现场自然发生的接收超时验证了“不造数”回答，没有人为制造硬件断线。脚本点名调用工具不算自然语言自主调用。

## 数据语义与硬件注意事项

UDP 目标主机端口为5530，预期板卡源192.168.2.22:6600。只被动收包，未发控制报文。运行配置的 device_name 虽为 DSP_SIMULATOR，实际 mode=udp；判断来源依赖 source/simulated，不依赖名称。

2026-11-03 的只读网络检查发现有线“以太网”断开、没有192.168.2.x主机地址，WLAN为192.168.163.203/24；到192.168.2.22的现有路由走Meta虚拟接口默认网关。与当前零UDP收包一致。需由本人确认原硬件接线、网卡和预期IP，不能通过改写DSP或主机网络配置来让测试假通过。

`0.0.0.0:5530`仅表示服务端在本机所有网卡上监听 UDP 5530；`0.0.0.0`不是板卡可使用的发送目标 IP。2026-11-03 的云模型测试中，它在正确识别无包超时的同时，仍两次误将该通配地址建议为发送目标；即使补充了提示词约束也未消除此误导。请勿照此操作，实际目标网卡地址必须由本人依据原硬件网络方案核实。模型回答只能辅助解释工具数据，不应作为修改网络或设备参数的依据。

解析提供 disp_x1、disp_y1、disp_x2、disp_y2、disp_z。单位未确认，不能自行标为 mm/μm。时间是主机 UTC 接收时间，不是 DSP 原始采样时间；响应信封 timestamp 还可能只是工具响应时间。有效包/新鲜度必须看专用字段。

已有有界样本窗口，但配置的 20000 Hz 不是本次验证的真实采样率。未验证连续性、丢包、单位与采样时钟，不给出可靠 RMS/峰峰值/频率/振动趋势。温度字段没有映射，即使有位移数据也不能声称温度读取成功。

新增分析工具只计算有限窗口原始样本的 mean/min/max/peak-to-peak/RMS/AC RMS，明确不是已校准物理振动指标；它不提供 Hz 或稳定性结论。包络按样本下标分箱，只供形状概览；上传的是摘要而不是完整采样数组。快照在接收器同一把锁内读取数据和新鲜度，过滤主机接收已过期样本，至少需32点。采样率、单位、板端采样时间与连续性仍待核实。

## 关闭、恢复与排错

在启动终端按 Ctrl+C，检查 UDP5530和TCP3080释放，再启动原客户端。不要按进程名批量结束 Python/Node。

```powershell
Get-NetUDPEndpoint | Where-Object LocalPort -eq 5530
Get-NetTCPConnection -State Listen | Where-Object LocalPort -eq 3080
# 确认 DSH 已退出后恢复原网页客户端
Set-Location 'C:\Users\asus\dsp-mcp-service'
& .\.venv\Scripts\python.exe .\web_client.py --no-browser
```

原客户端默认 `http://127.0.0.1:8765/`，Scope 继续使用原路径和配置。未改变原示波器入口（仓库根目录没有 scope.py；实际 GUI 在 source 1027.7z/Scope/show 下）。

| 现象 | 检查 |
| --- | --- |
| 网页401/持续断线 | 本次启动 token，不复用旧 token；与云端 Key 无关 |
| npm 安装长时间无输出 | 首次依赖下载、网络/代理；只用官方包，不改全局安全策略 |
| 端口已占用 | 找到 owner PID，由本人关闭原客户端；不要 SO_REUSEADDR 双开 |
| MCP 启动失败 | 虚拟环境 mcp.exe、绝对脚本路径、cwd、stderr、端口 |
| 工具发现失败 | 官方插件版本、插件错误、stdio stdout 污染；不要把普通 print 写 stdout |
| 状态正常但无位移 | 区分 socket_bound、datagrams、valid_packets、age；不能把绑定等同连接 |
| receive_timeout | 当前没有新鲜有效包；检查既有硬件连接和网卡，不操作功率设备制造故障 |
| 温度不可用 | 当前协议未映射温度，不是自动回退模拟的理由 |
| 普通对话 QUOTA / Insufficient Balance | 官方平台检查当前Key所属账户余额；先解决云端请求，再检查MCP场景 |

## 本地可复现验收

先退出 DSH 和原 Web 客户端，确认端口空闲。测试不会请求云模型：

```powershell
Set-Location 'C:\Users\asus\dsp-mcp-service'
node .\integration\dsh\probe.mjs 'C:/Users/asus/AppData/Local/npm-cache/_npx/1e7f6d9597241db0/node_modules/@deepseek-ai'
& .\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --junitxml=docs/deepseek_waveform_regression.xml
```

上述 npm cache 路径是本机实测安装目录，不是可跨机器硬编码的规范；缓存清除后应重新定位安装目录再传参。probe 复用官方 DSH ToolRuntime 和 MCP 插件，不实现协议、不直接调用 Adapter。当前 probe 会覆盖 `docs/deepseek_waveform_probe.json`，保留原四工具历史证据；提交前确认不含秘密。

官方参考：[DSH 仓库](https://github.com/deepseek-ai/deepseek-harness)、[Web 启动](https://deepseek-harness.github.io/deepseek-harness/en/guide/quickstart)、[官方 MCP 客户端](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/mcp/mcp-client/README.md)、[云端工具调用](https://api-docs.deepseek.com/guides/tool_calls/)。
