# DSP + DeepSeek 验收记录

日期：2026-11-02 初验，2026-11-03 云端复验；结论：**DeepSeek 官方云模型→DSH→官方 MCP→Python Server 的自然语言工具调用已通过；现场没有 UDP 遥测包，真实 DSP 位移成功读取仍未通过，尚不满足完整硬件数据 MVP。**

## 当前阶段补充：波形辅助人工 PID 调试（2026-11-03）

用户已明确本次 DSP 未上电；此前零收包不能据此诊断为硬件或网络故障。以下旧记录保留当时观测，硬件验收仍待上电。

- 新增只读 `mcp__dsp__analyze_displacement_window`，五路有限窗口原始统计及样本下标包络；复用原接收器，不发 UDP，不切模拟，不新增参数写入。
- 原四工具继续存在；当前五工具经官方 DSH MCP 真实 stdio 发现和调用均通过，shutdown返回、探针退出码0。新证据：[五工具探针](deepseek_waveform_probe.json)。无包时分析工具返回 error/null，状态 receive_timeout；这是软件实际调用，不是硬件成功数据。
- [新回归结果](deepseek_waveform_regression.xml)：66 passed，包含原49项及17项新增测试。新测试使用内存人工样本验证统计、包络、非法值、过期/不足样本、模拟模式拒绝及旧 Scope 窗口兼容；没有向设备发送测试包。这属于软件测试，不算硬件数据。
- 运行中曾因沙箱临时目录和子进程权限导致测试失败，已在获准环境复验；另修正原网页白名单以允许新只读工具，最终66项通过。
- 更新 Persona 为“基线→候选建议→等待人工实际修改→同条件新窗口复测”，缺数据或 PID 上下文时不给具体增益。状态响应添加监听地址语义。提示词并不保证所有模型回答正确，保留此前错误建议记录。
- 2026-11-03 23:12 的首个“未上电、分析波形、给 PID 建议”云端会话只实际调用了 `get_dsp_status`、`read_displacement`、`read_recent_logs`；虽正确拒绝编造波形与数值增益，**没有调用新波形工具**，不计为该工具自主选择成功。
- 2026-11-04 23:15–23:16 的独立复验用自然语言请求“读取一段五路位移的窗口波形摘要”，模型自主调用 `mcp__dsp__analyze_displacement_window({"max_samples":2048,"preview_bins":16})`，再调用 `mcp__dsp__get_dsp_status({"include_window":false})`。网页轨迹记录波形工具业务响应 `status=error`、`data=null`、`state=receive_timeout`、`source=dsp_udp`、`simulated=false`、`automatic_pid_write_supported=false`；状态工具为 `datagrams_received=0`、`valid_packets=0`。模型明确无样本、无 PID 数值建议，说明未上电无包属于预期，正确区分 `0.0.0.0` 是本机监听地址。此项为**云模型自主调用与无数据处理通过**，不是硬件波形分析成功；UI约4.5K tok。
- 该次回答将响应时间戳称为“日志中”的时间，但轨迹仅有波形和状态两项调用，没有调用日志工具。时间确实来自主机侧工具响应，不是 DSP 采样时间；其来源措辞仍需人工核对，不应把模型说明等同于原始工具记录。
- 当前 PID 值、控制周期/方向/实现、单位/标定、允许范围、输出饱和信息与手动修改界面尚待用户确认；不能宣称已具备可验证的数值整定效果。
- 已交付 [手动网站与调试步骤](deepseek_manual_debugging.md) 和 [人工试验记录模板](pid_manual_trial_template.md)。自动 PID 写入/回读、真实波形成功读取及真实 A/B 效果仍未验收。
- 本阶段修改服务端（仅新增只读入口）、Adapter（并行时间元数据与快照）、原网页白名单、DSH提示词/探针与测试文档。未改 DSP 固件、控制算法、原运行配置或 Scope。

以下为首轮四工具及云端对话的历史验收记录，并非当前五工具数量说明。

## 证据与分类

- [DSH 真实工具调用及 Schema](deepseek_mcp_probe.json)：最终复验2026-11-02T14:07:28.451Z（北京时间22:07），visibleTools恰好4个DSP工具，4调用、shutdownReturned=true，进程退出码0。首次验收21:41也通过。
- [回归测试 JUnit](deepseek_regression.xml)：49 passed，0失败/0错误，终端7.61秒。
- [复现命令与配置](deepseek_harness_integration.md)。本地 `logs/dsp_service.log` 为滚动运行证据，不把历史硬件记录作为本次成功证据。
- probe 属于**软件真实调用**：官方 DSH运行层→官方 MCP客户端→真实Python子进程→实际UDP监听；没有造包，没有云模型。
- pytest 属于**软件测试**，包含模拟/注入数据、HTTP与stdio测试，不能算真实DSP硬件验收。
- 21:48通过已安装Python MCP SDK的server.list_tools核实原始Schema：四工具均发布inputSchema，均没有outputSchema；当前输出是text JSON而非强类型结构化输出。
- DSH 本机会话“你好，请只回复：连接成功。”的轨迹：2026-11-02 22:02:33.092，第1轮请求 provider=`deepseek-official`、model=`deepseek-flash`、maxTokens=2048、reasoningEffort=`off`，耗时3421毫秒，工具调用数0。错误为 `Insufficient Balance`，request_id=`d0c914e9-6ac8-4114-8941-1a9427bcf069`，页面显示 `QUOTA`；用量未报告。轨迹保留在本机被Git忽略的DSH会话中，未保存密钥。
- 同轮“初始系统提示词→工具”面板列出了4个`mcp__dsp__*`工具，说明本次实际Agent可见它们；但模型请求因余额失败，未证明自主选择。
- 同轮工具面板还显示`working_directory`及3个MCP资源工具，虽非写入DSP，但并非本任务所需。因此已在配置补丁禁用对应插件；22:07通过官方DSH运行层复验`visibleTools`恰好四个DSP工具，并于11-03正式网页新会话复核。

### 2026-11-03 云端复验（软件真实调用，非硬件数据成功）

本人补足余额后，DSH 官方 `deepseek-official/deepseek-flash` 会话轨迹和界面记录如下。各场景均为独立会话，原始会话轨迹保存在本机、被 Git 忽略的 `.dsh/sessions/` 中；下列摘要不含 API Key。状态、位移和日志读取均由模型选择工具，不是脚本点名调用。

| 场景 | 实际调用及模型结果 | 结论 |
| --- | --- | --- |
| 普通对话 | 22:31，回复“连接成功。”；UI显示866 tok | 云模型回复通过；Token显示可见 |
| 1 连接状态 | 22:32–22:33，调用 `mcp__dsp__get_dsp_status`；报告 `receive_timeout`、`socket_bound=true` 但 `datagrams_received=0`、`valid_packets=0`、`connected=false`；约2.5K tok | 自主选择与分层解释通过；不是硬件连接成功 |
| 2 五路位移 | 22:33–22:34，调用 `mcp__dsp__read_displacement`；`status=error`、`data=null`、`source=dsp_udp`、`simulated=false`，明确不能给出五路数值；约2K tok | 自主选择、超时不造数通过；实测数值未通过 |
| 3 本地日志 | 22:35，调用 `mcp__dsp__read_recent_logs({"lines":10})`；明确“本地 DSP MCP 服务日志（非板端日志）”，摘要与预先检查的最后10行一致；约3.7K tok | 自主选择与日志来源解释通过 |
| 4 位移异常判断 | 22:36，先调用 `mcp__dsp__read_displacement`，同轮补充 `mcp__dsp__get_dsp_status`；两者超时，回答缺少数值、单位、量程、标定和安全阈值，不能判断异常或计算 RMS/峰峰值/频率；约2.6K tok | 自主选择与谨慎分析通过 |
| 5 UDP 断线/超时 | 22:41–22:44，独立会话及两次复验均调用状态和位移工具；`receive_timeout`、`datagrams_received=0`、`data=null`，没有用零或历史值补齐；最后一次约2.8K tok | 无包超时、不造数通过；未人为制造板端断线。但首次回答误提“波特率”，后两次复验仍误把监听通配地址`0.0.0.0:5530`写成发送目标。排查建议准确性**未通过**；已加提示词仍不能保证该细节正确，严禁照此发包。 |

场景4实际网页会话“初始系统提示词→工具”面板再次核对：**只有** `mcp__dsp__get_dsp_status`、`mcp__dsp__read_displacement`、`mcp__dsp__read_recent_logs`、`mcp__dsp__read_temperature`。轨迹中可见本轮两个工具调用及其顺序。UI 显示的是约数 Token，最终费用仍以官方平台账单为准。

云模型发送前已检查本地日志最后10行，仅为接收器状态、地址、端口、计数及时间，没有密钥或其他实验资料。状态请求未带采样窗口。没有将完整配置或密钥提交给模型。

## 验收矩阵

| 项目 | 状态 | 证据/限制 |
| --- | --- | --- |
| Windows/Node/npm | 通过 | Win11 10.0.26200 x64，Node24.19.0，npm11.17.0 |
| DSH安装 | 通过 | 0.2.1-rc.5官方npm包及同版MCP插件 |
| Web启动与浏览器 | 通过 | localhost3080可进入DSP read-only预设和API Key输入框 |
| Python环境保留 | 通过 | 原Python3.12.15/MCP2.3.0；未重建或升级；49测试通过 |
| DeepSeek模型目录加载 | 通过 | DSH从官方API加载2个模型；实际会话选中DeepSeek-V4.1-Flash 1017 |
| DeepSeek普通对话 | 通过（2026-11-03） | 余额补足后官方Flash返回“连接成功。”；11-02余额不足失败作为历史记录保留 |
| DSH启动MCP Server | 通过 | stdio handshake和4工具发现成功 |
| 工具最小暴露 | 通过 | DSH运行层和11-03实际网页Agent工具面板均只有4个DSP工具 |
| 4工具调用传输 | 通过 | probe中4次isError=false；注意业务结果仍可失败 |
| get_dsp_status真实状态 | 通过（无数据状态） | socket_bound=true，connected=false，receive_timeout，datagrams=0，valid=0 |
| read_displacement实测成功 | 未通过/待硬件 | status=error，data=null，source=dsp_udp，simulated=false |
| read_temperature实测成功 | 未通过 | 本次接收超时；且协议无温度映射，不能假报成功 |
| read_recent_logs | 通过 | source=local_service_logs，读取3条本地服务日志 |
| 无包超时不造数 | 通过（软件真实调用） | 三个硬件查询返回错误/null，不切换模拟 |
| 无包超时的模型解释 | 通过（自然无包现场） | 模型读到 `receive_timeout`/`data=null`，明确无可用位移；没有人为断线或伪造值 |
| 超时排查建议准确性 | 未通过 | 模型曾误提波特率，并在提示词修订后仍建议向`0.0.0.0:5530`发送；这是监听通配地址，不是 DSP 可用发送目标。不能将模型排查建议作为操作指令 |
| 正常退出清理 | 通过 | probe退出码0，shutdown返回，日志stopped/bound=False；端口查询无5530占用 |
| 重启后端口独占 | 通过 | 22:08检查UDP5530一个监听者、TCP3080一个监听者；未与原网页客户端双开 |
| 本次结束后释放端口 | 通过 | DSH临时进程已关闭；再次查询UDP5530监听数0、Web3080监听数0，原Scope可按旧流程启动 |
| stdout协议 | 通过本次调用 | 4次RPC成功；未发现服务端stdout调试输出污染 |
| 自主自然语言工具选择 | 通过 | 四个中文场景的轨迹显示模型自主选择状态、位移、日志工具；温度工具可见且软件调用过，但不属于四个场景 |
| 真实DSP新鲜有效位移 | 待验证 | 无有效包，不能用历史Scope显示替代 |
| 本机DSP网段连通性 | 未通过/待本人处理 | 11-03“以太网”Disconnected且仅有169.254.115.90暂定地址；WLAN为192.168.163.203/24，无192.168.2.x。到192.168.2.22走Meta虚拟接口的默认路由；邻居缓存无目标记录。未主动探测板卡 |
| 单位/标定/阈值可追溯 | 未完成 | unit未确认，无安全阈值，不能判断正常/异常 |
| RMS/频率/趋势 | 不验收 | 连续性、真实采样率和单位未验证 |
| 原功能回归 | 通过软件测试 | 49项；真实硬件Scope同步运行未验收，当前必须顺序切换 |
| 启动失败/异常退出重连 | 配置完成，故障注入待验证 | failOnStartupError、15秒调用超时、3次重连；未杀进程/断硬件制造故障 |
| Token使用量与账单 | 部分通过 | 成功会话的DSH UI可见用量约866/2K–3.7K tok；官方平台最终计费未由本任务核对 |

## 现场输出摘要

状态工具：`No valid UDP telemetry arrived within 1.000s`；`receiver_state=receive_timeout`；`receiver_started=true`；`socket_bound=true`；`datagrams_received=0`；`valid_packets=0`；`last_valid_data_at=null`。

位移/温度：`status=error`、`data=null`、`simulated=false`、`source=dsp_udp`。日志：`status=success`、`count=3`。

2026-11-02 21:41:29,359 主机日志：UDP receiver state=stopped bound=False，计数均为0。未更改设备控制状态，没有向DSP发送故障报文。

2026-11-03 22:30:27 主机日志仍为 `receive_timeout bound=True datagrams=0 valid=0 invalid=0`。本机路由和网卡检查为只读，没有修改主机 IP、网卡设置、DSP 参数或功率设备。网卡断开和子网不匹配是当前最直接的排查线索，但不能仅凭它们断定 DSP 板端本身故障。

## Git与变更边界

初始工作区干净，master领先origin 1个提交（HEAD f0b9a27），未重置、覆盖或提交用户代码。

新增集成目录（patch、启动脚本、验收脚本）、本说明/集成说明、JSON/XML验收证据；修改.gitignore忽略本地DSH状态与.env。未改服务端、客户端、Adapter、config.json、Scope或Python依赖。

## 待人工完成及续验

1. 云端余额与普通会话已恢复，不需重新填写Key。请本人按现有硬件安全流程确认板卡是否已上电并发送遥测、有线连接/目标网卡、主机与板卡所在网段、板卡源192.168.2.22:6600和主机接收5530是否仍正确；不要在聊天发送Key。本任务不启动功率、PWM或修改固件。
2. 确保只有一个5530接收器。网络就绪后再用DSH验证 `datagrams_received>0`、`valid_packets>0`、时间新鲜、`source=dsp_udp`、`simulated=false`，然后读取五路值。当前零包时不能标记硬件成功。
3. 补充位移单位、传感器量程、标定和安全阈值；未补齐前仅可报告原始值，不能作可靠异常判断。
4. 如需独立故障注入，应在隔离的软件测试环境做断线/陈旧数据场景；不人为操作真实设备制造故障。实际自然无包场景的模型响应已通过。
5. 只有新鲜真实DSP数据、MCP返回、模型依据结果回答均留有证据后，才将完整硬件数据MVP标记通过。
