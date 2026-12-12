# 四轴采集与人工确认整定：联调修改交付

更新日期：2026-12-09。本轮依据实际源码完成六项修改；验证为静态检查、离线模拟、TI 编译与离线链接。没有使能台架、写真实 PID、复位或烧录 DSP，也没有调用云模型做实机试验。

## 1. 六项问题的处理结果

| 项目 | 原因 / 现象 | 现在的实现 |
|---|---|---|
| MCP 位移工具 | 原来只取实时瞬时位移，无法直接分析已保存的完整轮次 | 原 `read_displacement` 改为读取主机轮次反馈：原始指标、最多501点公共时间轴波形、轮次/有效性、本轮逐样本实际PID；另返回当前独立回读、阶段和最近三个有效历史摘要。原始CSV不进入工具响应。温度工具从服务注册和Web工具列表移除。 |
| Scope 静态波形 | 实时缓存不是完整2秒轮次，滚动刷新可能覆盖查看结果 | “轴承状态 / PID / 采集”页后台读原始CSV，核对轮次、计数、时间和点数后显示四轴全部原始点。完成下一轮有效2秒采集才换图；不完整轮次只提示原因并保留旧图。原Scope页继续实时显示。 |
| DSP 封装 | 请求翻转和采集结束复位分散在主ISR | 类型/变量、请求握手、边沿、窗口、结束复位、全部高速打包集中在现有采集模块。主ISR保留入口锁存、更新窗口、打包三个调用。 |
| 全零首轮 | 模型入口一律要求已有波形 | Linker独立读两遍12项并核对一致；全部为零才判为`initialization`。首轮无需波形，使用独立`initial_bounds`；后续使用`bounds`。Scope预填与写入前、Linker实际写入前均按当前阶段校验。 |
| 模型漏给下一组值 | 旧提示强调证据不足拒绝，未强制每轮完整候选；输出长度也偏紧 | MCP服务初始化说明、工具说明、DSH网页预设与Scope headless提示统一整定流程。有效反馈未达到停止条件时要求简评、历史对比、下一组12项、理由、观察指标和`suggested_pid`。Scope对遗漏JSON可补问一次；再次无效则报错，保留原表，不自行造参数。DSH网页输出上限由2048改4096。 |
| 写入结果消失 | 周期就绪提示和写入结果共用标签；旧的预填提示未更新 | 连接/就绪、当前回读、当前预填建议、最近写入结果分开。最近结果保留12项、尝试/已写/回读匹配/回退及错误；Linker保存本机报告，Scope重启可恢复。丢样消息改为“波形缺 N 个采样点”。 |

### 已确认与待确认的范围

[策略文件](../integration/dsh/pid_proposal_policy.json)中 `bounds.y2.Kp` 已按操作者确认修正为 `min=-10, max=10`。其他已填写后续范围保留。

`initial_bounds` 已给出 X1/Y1/X2/Y2 各 Kp、Ki、Kd 的 `min/max`，共24个边界值，目前为 `null`，等待实验负责人确定，未把后续±10范围当作首轮范围。首轮范围未填写时，实际全零初始化候选和写入会被拒绝；离线模拟用测试专用范围验证功能。后续Kd保持原有“未配置范围”行为；仍要求有限float32数值及独立回读，可通过在`bounds`添加Kd范围收紧。

## 2. 数据链与接口

```mermaid
flowchart LR
  DSP[DSP固定周期ISR] --> Linker[Linker 唯一UDP 5530接收者]
  Linker --> PUB[本机ZeroMQ 11037]
  PUB --> Live[原Scope实时曲线]
  PUB --> Collector[独立原始采集缓存]
  PUB --> MCPState[MCP实时连接状态]
  Collector --> Raw[原始CSV]
  Collector --> Feedback[原始指标及501点反馈JSON]
  Raw --> Static[Scope静态四轴图]
  Feedback --> MCP[read_displacement]
  MCP --> LLM[模型分析及完整建议JSON]
  LLM --> Prefill[Scope预填与阶段校验]
  Prefill --> Human[人工按按钮确认]
  Human --> Bridge[Linker逐项写入和回读]
```

- 采集仍在[采集器](../integration/bearing_capture/run_linker_capture.py)解包后按每条记录的使能、ID和计数分轮。GUI文件读取和指标计算不在收包回调执行。
- 默认输出统一为[本机轮次目录](../integration/bearing_capture/live_runs/)，与Scope和MCP一致。若使用`--output`，应放在该目录下的子目录。若选择其他根目录，应在启动Scope、Web Client和DSH之前为它们设置相同的`BEARING_CAPTURE_ROOT`环境变量。
- 每轮继续输出`*_raw.csv`、`*_metrics.json`、`*_feedback.json`、`*_preview.svg`。反馈使用临时文件原子替换，避免读到半个JSON。状态文件`capture_progress.json`只用于显示进度，不作为触发源或原始采样时间轴。
- MCP的`data.capture.pid`是**这一轮逐样本实际增益快照**，`data.current_pid_readback.pid`是**现在独立回读值**，两者不能混用。参数在采集中变化会标为无效轮次。
- `data.capture.valid_for_tuning`要求完整、无issues、同时使能、正常结束、点数一致、时间窗2秒、四轴数据存在。最新轮次无效时不会把更老的有效数据冒充最新轮次。
- `data.history`最多保留三个先前有效轮次的PID、指标、工况及文件标识，不重复上传历史原始波形。不同工况不能直接作因果结论。
- 默认40000原始点生成501个公共时间索引，保留各分段四轴极值并补均匀点，保留首尾；指标先用原始接收点计算。短的不完整波形可少于501点，不补造数据。旧导出若超过501预览点，MCP只缩减保存的预览，原始指标不改。
- `status=success`表示成功取得主机上下文，不代表当前DSP在线或本轮有效。分别看`get_dsp_status`、`valid_for_tuning`和`current_pid_readback.verified`。

## 3. DSP 调用和窗口时序

工程为[CPU1工程](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/)。[主文件](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/cpu1_basic.c)包含[模块头文件](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/bearing_capture_v2/amb_capture.h)，调用已集成，不需再套旧补丁。

```c
/* main：中断开启前，原control_flag初始化之后。 */
amb_capture_init((uint32_t)(EPWM_FREQUENCY * AMB_CAPTURE_SECONDS));

/* ISR入口：消费一次人工请求，锁存本周期两个径向使能位。 */
uint16_t sampled_radial_mask = amb_capture_begin_isr();

/* 原ADC/位移采样之后；原pwm_cnt增加位置不变。 */
pwm_cnt += 1;
sampled_radial_mask = amb_capture_update_isr(pwm_cnt, sampled_radial_mask);
amb_capture_pack_fast_sample();

/* 后面仍是原增益装载、位置PID、电流PI和PWM逻辑。 */
```

20kHz是源码标称设置，默认N=40000。两组同时生效的ISR中锁存`capture_start_tick=T`，样本T为首次施加位置控制**之前**的位移。窗口包含T到T+39999；T+40000置`capture_active=0, capture_status=2`。随后按本工程已经采用的约定清零xy1、xy2、`amb_pair_toggle_request`及`amb_pair_toggle_applied`；不清z，不清PID积分/滤波历史，不等价于切断功率。下一次人工把request从0改为1会开始新轮次。

分阶段使能保留两个组的起点，联合窗口从第二组生效边沿开始，标为`staged`；它不被当作四轴同时启动的有效整定轮次。中途失能标为中断，原始数据保留。

打包集中在[模块实现](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/bearing_capture_v2/amb_capture.c)，线协议仍为v2：

| 字节偏移 | 字段 |
|---|---|
| 0～59 | 原计数、转速/测试量、电流差、五路位移，位置不变 |
| 60～67 | capture_id、capture_start_tick，各uint32 |
| 68～71 | capture_active、amb_enable_mask，各uint16；mask bit0=xy1，bit1=xy2 |
| 72～79 | xy1_enable_tick、xy2_enable_tick，各uint32 |
| 80～87 | status/phase各uint16、window_samples uint32 |
| 88～135 | X1/Y1/X2/Y2各P/I/D，12个float32 |
| 136～137 | protocol_version uint16，值2 |
| 138～179 | 原预留区 |

每包仍8条、1440字节快速区、32字节应答尾区；继续使用原打包函数及校验和。格式文件保持[当前v2格式](../integration/bearing_capture/cpu1_capture_v2.formats.c)。本轮没有扩大记录，也没有修改CM复制长度。

使能变量定义迁入模块，重新链接会影响符号地址；**Linker必须加载与操作者实际烧录镜像配套的新map**，不能继续用旧地址。离线链接不是烧录证明。

## 4. 下一次启动和查看方法

以下为操作者执行的步骤，本轮没有自动执行这些台架操作。每个长驻程序使用单独PowerShell窗口。

### A. 加载新代码

1. 按现场原流程在CCS选择实际使用的RAM/FLASH构建，完整重建CPU1，确认采集模块进入链接；核对CPU2/CM版本及新map。由操作者按原流程加载/烧录，不使用本轮离线检查临时输出替代正式工程构建。
2. 关闭旧版Linker、采集器、Scope、Web Client及DSH进程，正常退出各自窗口；使用更新源码启动。不要运行两份Linker来争用5530。

```powershell
Set-Location 'C:\Users\asus\dsp-mcp-service'
& .\.venv\Scripts\python.exe '.\source 1027.7z\Linker\recv\gui.py'
```

Linker中选择配套新map和v2格式，确认原位移数据持续到达，PUB=11037。

### B. 启动原始采集器

```powershell
Set-Location 'C:\Users\asus\dsp-mcp-service'
& .\.venv\Scripts\python.exe -m integration.bearing_capture.run_linker_capture --sample-rate-hz 20000 --window-seconds 2 --feedback-points 501
```

等待`valid protocol-v2 samples received`，在人工使能前保持运行。原始缓存独立于Scope默认5000点滚动队列。

### C. 打开Scope和静态图

```powershell
Set-Location 'C:\Users\asus\dsp-mcp-service'
& .\.venv\Scripts\python.exe '.\source 1027.7z\Scope\show\Scope.py' --source mcp --api_url http://127.0.0.1:8765
```

“Scope”页保留实时曲线；“轴承状态 / PID / 采集”页底部自动显示最近有效轮次的四轴原始静态图。后台约3秒检查新导出；图上游断线或下一轮中断时保持上一有效图，提示文字指出最新失败轮次与保留轮次。保存按钮复制当前显示轮次的原始CSV。Linker直连模式也提供此标签页。

独立打开最新SVG预览：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\integration\bearing_capture\open_latest_preview.ps1
```

SVG是预览，原始峰值、调节时间以同名指标JSON和CSV为准。该脚本打开最新轮次，可能是不完整轮次；不能仅凭图判断有效。

### D. 开始/继续整定

```powershell
Set-Location 'C:\Users\asus\dsp-mcp-service'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\integration\dsh\start.ps1
```

使用启动窗口给出的DSH网页链接，新建对话并选择更新后的DSP预设，说“开始整定”或“继续整定”。模型会读取主机反馈，不需手工粘贴40000点原始数据。

最直接的自动预填入口是Scope页的“让 DSH 开始 / 继续整定并自动预填”：使用相同DSH账号后台分析并把校验通过的完整建议填入表格。DSH**网页聊天回复本身没有新增向Scope推送的写接口**；从网页取得JSON时，复制完整`suggested_pid`回复可触发已有剪贴板自动预填，也可用JSON文件导入。这两条入口均不自动写DSP。

全零首轮：操作者按现场流程把12项置零，保持径向位置环失能；Scope/Linker双次独立回读确认后，按已确认的`initial_bounds`生成候选。范围仍为null时会列明待填项。非零参数但尚无对应有效响应时，应先采集该参数的基线，不把旧波形归给新参数。

每轮人工确认参数后按“一键写入四轴 PID 并逐项回读”；核对12项结果，再由操作者按现场流程使能。采集完成后说“继续整定”。不得把建议已生成、已预填、已写入、已回读、已完成新实验混为同一步。

## 5. 写入结果与错误定位

- [Linker事务](<../source 1027.7z/Linker/recv/pid_transaction.py>)使用现有变量读写协议。12项顺序写入，逐项独立回读，非原子同步更新；每项前检查两个径向位置环失能。
- 失败即停后续写入；状态允许才尝试回退所有已尝试项。应答丢失可能代表已写但未确认，界面会保留“已尝试、实际值未确认”，不能当作未写入。
- [本机桥接](<../source 1027.7z/Linker/recv/pid_bridge.py>)把最近报告存入`integration/dsh/last_pid_write.json`，含记录时间、map、before/requested/checks/readback/rollback/error。该运行文件不进Git；没有由此增加MCP写工具。
- 11038的`/pid/status`只返回当前就绪状态及最近报告；`/pid/readback`只走现有读取命令，读两遍12项确认一致，前后检查失能。读取失败不会伪装成全零。
- Scope连接提示每3秒刷新，但不覆盖“最近一次写入”文本。新建议的“未发送”只指当前预填表，不否定上次成功记录。
- Linker/Scope的“波形缺8个采样点”是计数连续性事件，不是PID命令超时。采集器仍保留缺口、重复、乱序、重启或中断原因，不补零。

## 6. 验证记录与现场验收

### 已完成

- 2026-12-09最终全套离线回归：**114项通过，1项未选中**。未选中的是依赖现有运行配置的MCP子进程集成测试；本轮没有把它算作实机验证。命令：`.venv/Scripts/python.exe -m pytest test -m "not integration" -q --basetemp=.pytest_tmp_dec09_final`。编辑器检查所改核心Python模块无错误，定向`git diff --check`通过。
- 合成40000原始点导出、501点反馈、四轴原始静态图及原指标一致性。
- 最新无效轮次如实返回、历史单独列出、静态图不被实时刷新/错误/无效下一轮覆盖。
- 全零识别、首轮独立三项范围、后续范围、Kd首轮越界拒绝、模型遗漏JSON补问、预填不发命令。
- 模拟DSP上的12项写入、独立回读、部分失败/回退、结果保留及本机报告保存；原接收、Scope显示、采集、MCP相关回归。
- TI C2000编译器25.11.1.LTS，使用工程现有RAM编译选项及C2000Ware 26_02_00_00：当前主文件与采集模块编译通过；两项新对象与工程其余现存对象离线链接通过，无重复符号或段配置错误。入口`code_start`的既有警告保留。这不是全工程干净重建或ISR时序实测。

### 仍由操作者现场验收

1. 确认正式镜像、新map与当前芯片匹配，核对CM/CPU2；测量ISR余量和实际20kHz采样率。
2. 确认位移换算。当前保存依据为源码390µm/V链路，尚未新增物理标定证明。保留标定限制与PID历史不复位事实。
3. 确认24个首轮边界值及实验停止条件；首轮范围null不能直接进入全零初始化真实试验。
4. 在未使能状态检查Scope当前独立回读；手动置零后核对12项全零。生成首组候选、人工审核后写入，检查12项独立回读一致和状态栏保留。
5. 人工使能，核对新ID、起点、同周期xy1/xy2、capture_active持续40000个有效采样、正常结束；确认两个径向位和请求握手归零。清零不代表功率断开。
6. 确认同轮四类输出，CSV 40000点、相对时间0～1.99995s、501点反馈；Scope静态图保留且原Scope实时图仍更新；MCP读取同轮实际PID和指标。
7. 在现场允许的条件下人工中断一次，确认本轮不完整、旧有效静态图保留；再采新有效轮次替换。丢包、重复、乱序、回绕/重启已离线覆盖，现场按原诊断流程观察，不人为改控制保护。
8. 新有效轮次后“继续整定”，检查逐轴评价、历史比较、下一组12项、理由及完整JSON。尚无现场云模型/真实写入/使能同步的本轮实测结论。

## 7. 本轮源码与测试文件

| 范围 | 文件 |
|---|---|
| MCP/客户端 | [mcp_server.py](../mcp_server.py)、[mcp_client.py](../mcp_client.py)、[web_client.py](../web_client.py) |
| 采集/反馈 | [analysis.py](../integration/bearing_capture/analysis.py)、[run_linker_capture.py](../integration/bearing_capture/run_linker_capture.py)、[host_feedback.py](../integration/bearing_capture/host_feedback.py)（新增） |
| 共享限幅/流程 | [pid_policy.py](../integration/bearing_capture/pid_policy.py)（新增）、[tuning_workflow.py](../integration/bearing_capture/tuning_workflow.py)（新增） |
| 策略/模型说明 | [pid_proposal_policy.json](../integration/dsh/pid_proposal_policy.json)、[dsp.patch.yml](../integration/dsh/dsp.patch.yml)、[pid_headless.patch.yml](../integration/dsh/pid_headless.patch.yml) |
| Scope | [bearing_panel.py](<../source 1027.7z/Scope/show/bearing_panel.py>)、[pid_model.py](<../source 1027.7z/Scope/show/pid_model.py>)、[pid_bridge_client.py](<../source 1027.7z/Scope/show/pid_bridge_client.py>)、[Log_scope.py](<../source 1027.7z/Scope/show/Log_scope.py>)、[oscilloscope3.py](<../source 1027.7z/Scope/show/oscilloscope3.py>) |
| Linker | [pid_bridge.py](<../source 1027.7z/Linker/recv/pid_bridge.py>)、[pid_transaction.py](<../source 1027.7z/Linker/recv/pid_transaction.py>)、[udp_client.py](<../source 1027.7z/Linker/recv/udp_client.py>) |
| DSP | [cpu1_basic.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/cpu1_basic.c)、[amb_capture.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/bearing_capture_v2/amb_capture.c)、[amb_capture.h](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/bearing_capture_v2/amb_capture.h) |
| 测试 | [test_tuning_integration.py](../test/test_tuning_integration.py)（新增）、[conftest.py](../test/conftest.py)（新增）、[test_pid_model.py](../test/test_pid_model.py)、[test_pid_transaction.py](../test/test_pid_transaction.py)、[test_pid_bridge.py](../test/test_pid_bridge.py)、[test_pid_suggestion.py](../test/test_pid_suggestion.py)、[test_bearing_panel.py](../test/test_bearing_panel.py)、[test_scope_data.py](../test/test_scope_data.py)、[test_mcp_tools.py](../test/test_mcp_tools.py)、[test_web_client.py](../test/test_web_client.py) |

另更新相关说明及[忽略规则](../.gitignore)。开始时已经存在的CCS生成文件、构建产物和主文件逐行注释改动没有恢复或清空，未把它们全部算作本轮新增修改。
