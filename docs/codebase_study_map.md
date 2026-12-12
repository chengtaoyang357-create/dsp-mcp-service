# 磁轴承项目代码学习地图

> 依据 2026-11-29 工作区源码整理。当前分支为 `archive/bearing-capture-pid-20261128`。本文描述代码行为，不证明芯片当前烧录镜像、实际采样率、传感器标定或现场 PID 写入已经验证。仓库中已有 CCS 自动生成文件的未提交变化，学习时先读源码，勿把 `RAM/`、`FLASH/` 下的旧 `.out` 当作当前固件。

## 1. 先建立整体模型

这不是一个 Python 程序，而是几个进程和三个处理器组成的系统：

```mermaid
flowchart LR
  S[位移/电流传感器] --> A[外部 ADC 与 CLA]
  A --> C1[CPU1 EPWM1 ISR: 位置 PID、电流 PI、PWM]
  C1 --> P[CPU1 ENET 打包/共享 RAM]
  P --> CM[CM lwIP 发送]
  CM -->|UDP 5530| L[Linker: 唯一 UDP 接收者]
  L -->|本机 ZeroMQ 11037| R[2 秒原始采集器]
  L -->|本机 ZeroMQ 11037| M[MCP 只读适配器]
  M --> W[Web Client 8765]
  W --> V[Scope 实时显示与 PID 页]
  M --> D[DSH 网页只读工具]
  R --> F[CSV / 指标 JSON / 反馈 JSON / SVG]
  F --> Q[Scope 后台 DSH 建议]
  Q --> V
  V -->|操作者确认| B[Linker 本机 PID 接口 11038]
  B -->|原 Linker UDP 变量协议| C1
  C2[CPU2: 电机转速/逆变器] <-->|IPC/共享变量| C1
```

注意四个不同时间尺度：CPU1 标称控制周期为 20 kHz，即 50 µs；每 8 个 ISR 采样形成一个 1472 字节 UDP 包；Scope 默认约 200 ms 刷新；一轮 2 秒采集标称为 40,000 个采样。Scope 的显示队列、MCP 的有限查询窗口和采集器的整轮原始缓存承担不同任务。

## 2. 工程与副本怎么辨认

| 位置 | 性质 | 学习重点 |
| --- | --- | --- |
| [CPU1 CCS 工程](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/) | 位置环、电流环、采集和以太网打包的当前工作区源码 | 从 `cpu1_basic.c` 的 `main` 与 EPWM1 ISR 开始 |
| [CPU2 CCS 工程](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu2_719_28388/) | 电机旋转、测速、逆变器控制 | 不要把 CPU2 转速环当作轴承位置环 |
| [共享工程](../test_dual_double_ADC/test_dual_double_ADC/dual_SH_28388/) 与 [dual_sharing/](../test_dual_double_ADC/test_dual_double_ADC/dual_sharing/) | CCS 共享配置、IPC、共享变量声明 | 追踪 CPU1/CPU2 的数据交接 |
| [CM 协议开发副本](../integration/bearing_capture/cm_protocol_v2/enet_lwip/cm_main.c) | CM 发送长度的参考代码；不是独立可烧录工程 | 原 CM 工程在 [enet_lwip.7z](../Enet_Linker_pack_251128.7z/Enet_Linker_pack/source/cm/enet_lwip.7z) 中，现场镜像需单独核对 |
| [Linker/](<../source 1027.7z/Linker/recv/>) | 目前修改后的电脑端接收、解包、变量读写 | 以源码启动时核对加载的配置、格式和 map |
| [Scope/](<../source 1027.7z/Scope/show/>) | 当前示波器、轴承状态/PID/采集界面 | 默认 `--source mcp`；`--source linker` 是另一显示路径 |
| [bearing_capture/](../integration/bearing_capture/) | 独立 2 秒原始采集、处理、导出及早期补丁 | `cpu1_basic_capture_dev.c`、`dual_cpu1_capture.patch` 是历史开发材料，别重复叠加到已集成模块 |
| [Enet_Linker_pack_251128.7z/](../Enet_Linker_pack_251128.7z/) | 旧 Linker/Scope 源码、示例配置和压缩包 | 用来比较协议演进；其旧 map 路径不等于当前芯片地址 |

`.cproject` / `.ccsproject` 决定 CCS 构建配置；`*.syscfg` 是板级外设配置源；`RAM/` / `FLASH/` 下很多文件是构建产物或生成代码。分析功能先读手写源文件，再看所选构建的 map，最后核对现场实际加载的 `.out`。源码存在、构建成功、芯片已加载是三个不同结论。

## 3. DSP 固件按“从输入到输出”拆解

| 层 | 主要文件 | 具体内容与应回答的问题 |
| --- | --- | --- |
| 入口与初始化 | [cpu1_basic.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/cpu1_basic.c) `main`（约 283 行） | `Device_init`、`Board_init`、`enet_init`、外部 ADC/MRAM、PI/PID、自动对中、采集初始化、IPC 与中断启用按什么顺序运行？`enet_init` 等待 CM 时为何可能阻止后续 ISR？ |
| 采样 | [cla1_cpu1.cla](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/cla1_cpu1.cla)、[cm2249_cpu.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/communicate_driver_lib/cm2249_cpu.c) | 外部 ADC 如何触发、CLA 如何读数、CPU1 ISR 如何复制 ADC 阴影数组？ |
| 位移换算 | [cpu1_basic.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/cpu1_basic.c) 约 799–807 行、[auto_centering.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/centering/auto_centering.c) | 原始 ADC 值怎样变成 `disp_x1/y1/x2/y2`，偏置如何处理？代码系数不能代替现场传感器标定。 |
| 位置环 | [cpu1_basic.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/cpu1_basic.c) 约 994–1069 行、[PID.h](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/control_lib/PID.h) | `control_flag.bit.xy1/xy2/z` 选择位置 PID 或手动电流参考；全局 `pid_k*_*` 每 ISR 复制到控制器。PID 含条件积分、误差低通后的微分、输出限幅。 |
| 电流环与 PWM | [PI.h](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/control_lib/PI.h)、[cpu1_basic.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/cpu1_basic.c) 约 1070 行以后、[expand_pwm_lib/](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/expand_pwm_lib/)、[zcm/](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/zcm/) | 位置 PID 输出如何成为线圈电流参考，电流 PI 如何更新 EPWM 比较值？位置环位清 0 不等于功率断电。`zcm_flag` 是调制路径选择，不是轴承使能。 |
| 辅助控制 | [psgi.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/control_lib/psgi.c)、[IQ.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/control_lib/IQ.c)、[adrc.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/control_lib/adrc.c)、[sin_gen.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/tools/sin_gen.c) | 辅助扰动/信号与主 PID 的关系；区分实际调用和注释掉的实验代码。 |
| 非易失与外设 | [mram.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/communicate_driver_lib/mram.c)、[remote_i2c.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/communicate_driver_lib/remote_i2c.c)、[runtime_timer.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/runtime_timer_lib/runtime_timer.c) | 位移偏置如何读写 MRAM、偏置电压如何设置、运行计时如何使用。 |
| CPU2 | [cpu2_basic.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu2_719_28388/cpu2_basic.c)、[ad2s1210_lib.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu2_719_28388/communicate_driver_lib/ad2s1210_lib.c) | CPU2 先等 IPC29；其 EPWM11 ISR 读取旋变角度/转速，计算电机 PI 与 SPWM。它不是四轴位置环。 |

**一个具体追踪练习：**沿 X1 走完 `CM2249_I3A → disp_x1 → CAL_PID_CONTROLLER(pid_x1, disp_x1) → pi_a1/pi_c1.data.ref → CAL_PI_CONTROLLER → EPWM 比较值`。在每一步写下变量单位、更新周期、是否可能被其他任务改写；没有证据的单位标“待确认”。

### 使能与采集状态

[cpu1_basic.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/cpu1_basic.c) 约 153–165 行定义 `control_flag`，`xy1` 控制 X1/Y1，`xy2` 控制 X2/Y2，`z` 控制轴向；它们是位置闭环选择位。ISR 入口约 680 行消耗 `amb_pair_toggle_request` 并读取两组位。`amb_capture_on_isr` 只在两组都进入 1 的边沿开始新 `capture_id`；`xy1_enable_tick` 和 `xy2_enable_tick` 用于区分同时或分阶段使能。参考 [amb_capture.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/bearing_capture_v2/amb_capture.c) 与 [amb_capture.h](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/bearing_capture_v2/amb_capture.h)。

当前 [cpu1_basic.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/cpu1_basic.c) 约 957–971 行在 2 秒窗口完成后把 `xy1/xy2` 与请求握手一起清 0；Z 位不动。控制器的积分与微分历史也未因此清零。提前失能则标为中断。第一条 `capture_active=1` 的位移在本次 ISR 首次执行新位置 PID **之前**采集/打包。`capture_active` 是窗口电平，不是单次脉冲。更完整的静态证据见 [使能变量映射](./bearing_enable_variable_map.md) 与 [PID 参数映射](./position_loop_pid_map.md)，但旧文档行号和状态描述可能早于后续修改，以当前源码为准。

## 4. 以太网协议与 Linker

从 [enet_config.h](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/enet/enet_config.h) 开始：8 条/包，每条 180 字节，快速区 1440 字节，后面是 32 字节变量应答区。记录前 60 字节是计数、转速、测试信号、电流和五路位移；[amb_capture.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/bearing_capture_v2/amb_capture.c) 将采集编号/状态、两组时刻、窗口长度、四轴 12 个增益和协议版本追加到字节 60–137；剩余 42 字节跳过。[enet_pack.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/enet/enet_pack.c) 写入原发送缓冲；[CM 开发副本](../integration/bearing_capture/cm_protocol_v2/enet_lwip/cm_main.c) 按 1440+32 字节搬运并发送，CM 不需要逐字段理解位置数据。

[cpu1_capture_v2.formats.c](<../source 1027.7z/Linker/recv/cpu1_capture_v2.formats.c>) 是上位机对同一字节布局的声明。[Data_format_parser](<../source 1027.7z/Linker/recv/data_format_parser.py>) 将声明变成 `struct` 格式和标签；[Thread_socket](<../source 1027.7z/Linker/recv/udp_client.py>) 独占 UDP 5530、收包并处理变量应答；[Thread_publisher](<../source 1027.7z/Linker/recv/udp_client.py>) 解码并通过本机 ZeroMQ 11037 发布列数据。[gui.py](<../source 1027.7z/Linker/recv/gui.py>) 负责加载 TOML 配置、格式、变量表和 map，创建两个线程。不要把 UDP 的 5530、Linker 发布的 11037、本机 PID 接口的 11038、MCP Web Client 的 8765 混为一谈。

变量读写走另一条路径：[variable_parser.py](<../source 1027.7z/Linker/recv/variable_parser.py>) 解释变量表，[map_parser.py](<../source 1027.7z/Linker/recv/map_parser.py>) 查当前构建的符号地址，[enet_lib.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/enet/enet_lib.c) 在 CPU1 解析来自 CM 的慢速变量命令。这条通道与高速波形包共用原 Linker socket；[pid_bridge.py](<../source 1027.7z/Linker/recv/pid_bridge.py>) 的 11038 接口在 Linker 进程内，[pid_transaction.py](<../source 1027.7z/Linker/recv/pid_transaction.py>) 逐项读取、写入、独立回读并在失败时尝试回退。12 项是顺序操作，并非原子同时写入。现场 map 与加载镜像必须对应。

## 5. 四轴采集、分析与文件

| 文件 | 职责 | 学习时检查 |
| --- | --- | --- |
| [run_linker_capture.py](../integration/bearing_capture/run_linker_capture.py) | 订阅 Linker 11037，轻量收包，显示进度，把完成轮次交 `ExportWorker` | 它不另绑 UDP 5530，也不控制 DSP |
| [capture.py](../integration/bearing_capture/capture.py) | 严格解码 v2、按 `capture_id/start_tick/active` 分轮、保留完整原始行并记录缺失、乱序、回绕、重启 | `CaptureCollector.ingest`、`_finish`、`host_epoch`；缺失不补点 |
| [analysis.py](../integration/bearing_capture/analysis.py) | 在原始点上算四轴峰值、反向超调、调节时间、尾窗均值/RMS/峰峰值；之后做保留极值的减采样，输出文件 | 指标和反馈波形是两层数据；调节时间只限窗口内 |
| [verify_capture_files.py](../integration/bearing_capture/verify_capture_files.py) | 检查一次导出的 CSV/JSON/预览组合 | 用于离线复核，不是采样器 |
| [open_latest_preview.ps1](../integration/bearing_capture/open_latest_preview.ps1) | 打开最近预览 | 只是查看文件，不处理原始采样 |

典型文件名为 `capture_e<host_epoch>_id<capture_id>_raw.csv`、`_metrics.json`、`_feedback.json`、`_preview.svg`，另有 `capture_events.jsonl`。`host_epoch` 用于区分进程观察到的重启/重连；`pwm_cnt` 差和标称采样率构成相对时间，电脑收包时间不是 DSP 起始时刻。模型预填代码默认查找 `integration/bearing_capture/live_runs/` 中最新的 `_feedback.json`；采集命令默认输出却是当前目录下的 `captures/`，实际运行时须让两者指向同一轮次，否则模型页找不到反馈。采样率和位移 µm 换算依据仍需现场核对。

## 6. Scope、MCP 与 DSH

| 子系统 | 入口与关键文件 | 实际功能 |
| --- | --- | --- |
| Scope 程序 | [Scope.py](<../source 1027.7z/Scope/show/Scope.py>) → [Log_scope.py](<../source 1027.7z/Scope/show/Log_scope.py>) → [oscilloscope3.py](<../source 1027.7z/Scope/show/oscilloscope3.py>) | 解析启动参数、创建标签页、轮询/显示曲线。默认 MCP 模式才创建“轴承状态 / PID / 采集”页。 |
| Scope 状态/PID 页 | [bearing_panel.py](<../source 1027.7z/Scope/show/bearing_panel.py>)、[bearing_session.py](<../source 1027.7z/Scope/show/bearing_session.py>) | 状态、计时、离线采集/回看、四轴 PID 表格、模拟写入、模型建议预填和人工确认入口。页内基于可信反馈的计时，与 DSP v2 原始采集器是两套职责；不要把界面滚动波形当成整轮原始文件。 |
| 模型建议 | [pid_model.py](<../source 1027.7z/Scope/show/pid_model.py>)、[pid_suggestion.py](<../source 1027.7z/Scope/show/pid_suggestion.py>)、[pid_proposal_policy.json](../integration/dsh/pid_proposal_policy.json) | 读取最近完整反馈，后台调用 DSH headless，校验轮次和 12 项建议，再预填；模型可以因证据不足不给数值。预填本身不写 DSP。 |
| 人工 PID 写入 | [pid_bridge_client.py](<../source 1027.7z/Scope/show/pid_bridge_client.py>) → [pid_bridge.py](<../source 1027.7z/Linker/recv/pid_bridge.py>) → [pid_transaction.py](<../source 1027.7z/Linker/recv/pid_transaction.py>) | 用户按按钮并确认后，经 Linker 的原变量协议写入和回读；MCP/DSH 网页没有写工具。 |
| MCP 只读服务 | [mcp_server.py](../mcp_server.py)、[adapter.py](../src/dsp_mcp_service/adapter.py)、[waveform_analysis.py](../src/dsp_mcp_service/waveform_analysis.py)、[config.json](../config.json) | 从 Linker ZeroMQ 订阅；提供状态、位移、有限窗口分析、温度占位/不支持判断和本地日志工具。MCP 的 `sample_data_format=<I14f` 只映射旧前缀，不是完整 v2 采集记录。 |
| MCP 本地网页/示例 | [web_client.py](../web_client.py)、[mcp_client.py](../mcp_client.py)、[response.py](../src/dsp_mcp_service/response.py)、[client_result.py](../src/dsp_mcp_service/client_result.py)、[context_builder.py](../src/dsp_mcp_service/context_builder.py) | Web Bridge、CLI 工具调用、统一结果结构和文本上下文。Scope 的 [scope_backend.py](<../source 1027.7z/Scope/show/scope_backend.py>) 可复用/启动本机 Web Bridge。 |
| DSH | [start.ps1](../integration/dsh/start.ps1)、[dsp.patch.yml](../integration/dsh/dsp.patch.yml)、[pid_headless.patch.yml](../integration/dsh/pid_headless.patch.yml) | 网页模式使用只读 MCP 工具；Scope 的一次性建议使用独立 headless 配置。两者不是同一个“网页回复自动推送”接口。 |

## 7. 推荐学习顺序：八个可完成的阶段

| 阶段 | 读什么 | 自己完成的验证题 |
| --- | --- | --- |
| 1. 工程边界 | 本文第 1–2 节、[归档说明](./github_archive_20261128.md)、三个 CCS 工程目录 | 画出 CPU1、CPU2、CM、Linker、Scope 的职责与四个端口。指出哪些是历史副本。 |
| 2. CPU1 初始化 | `cpu1_basic.c` 的全局变量和 `main`，`cpu1_basic.syscfg` | 复述启动顺序；解释 CM 未初始化为何可能使 `pwm_cnt` 不增长。 |
| 3. 一个 ISR | `INT_myEPWM1_ISR`、`PID.h`、`PI.h` | 手画 X1 输入到 PWM 的数据流，标出 ISR 中“先打包、后 PID”的时序。 |
| 4. 多核与通信 | `cpu2_basic.c`、CLA、共享变量、`enet_config.h`、`enet_pack.c`、CM 副本 | 解释 IPC29/30/31 分别用在哪里；按字节算 8×180+32。 |
| 5. Linker | `gui.py`、`data_format_parser.py`、`udp_client.py`、v2 格式、变量/map 解析器 | 从一个 1472 字节包说明如何得到 `disp_x1` 和 `capture_id`；区分高速波形与慢速变量应答。 |
| 6. 采集与分析 | `capture.py`、`analysis.py`、`run_linker_capture.py` | 用纸面 8 样本包模拟中间触发、丢点、32 位回绕；说明完整轮次怎样判定。 |
| 7. 界面与只读服务 | `Scope.py`、`Log_scope.py`、`oscilloscope3.py`、`adapter.py`、`mcp_server.py` | 解释为什么 5530 只能有一个主人；比较 Scope 显示点数和 40,000 点原始文件。 |
| 8. 建议与人工写入 | `pid_model.py`、`bearing_panel.py`、`pid_transaction.py`、DSH 配置 | 逐项说清“模型建议”“界面预填”“操作者确认”“写应答”“独立回读”的差别。 |

每阶段先画 5–10 个变量/函数的调用图，再用 `rg -n` 查定义和调用，最后运行对应的**离线**测试。不要从 782 个文件逐个顺读；生成文件、对象文件和早期补丁只在定位特定问题时查。

### 离线测试与文档索引

- 采集窗口、缺包和指标：[test_bearing_capture_pipeline.py](../test/test_bearing_capture_pipeline.py)、[test_capture_event_queue.py](../test/test_capture_event_queue.py)。
- Scope 状态、PID 建议与写入接口：[test_bearing_session.py](../test/test_bearing_session.py)、[test_bearing_panel.py](../test/test_bearing_panel.py)、[test_pid_model.py](../test/test_pid_model.py)、[test_pid_transaction.py](../test/test_pid_transaction.py)。
- 接收与只读服务：[test_adapter.py](../test/test_adapter.py)、[test_mcp_tools.py](../test/test_mcp_tools.py)、[test_web_client.py](../test/test_web_client.py)、[test_scope_data.py](../test/test_scope_data.py)。
- 历史设计/现场排查：[采集链路](./bearing_startup_capture_pipeline.md)、[以太网与使能排查](./ethernet_v2_enable_debug.md)、[Scope 一键写入](./pid_one_click_write.md)、[DSH 自动预填](./dsh_scope_auto_pid.md)。这些文档写于不同阶段；例如有些仍说 PID 范围为 `null` 或写入按钮恒禁用，当前源文件和实际运行配置优先。

学习检验标准：能独立回答“一次 X1 ADC 数值如何变成 PWM 与 UDP 字段”“一次 `xy1/xy2` 边沿如何形成 `capture_id` 和 CSV”“一次模型建议为何还不等于 DSP 实际参数”这三个问题，就掌握了主干。之后再进入保护、标定、异常恢复和现场构建版本的深入学习。
