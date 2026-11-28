# 四轴位置环起始响应采集链路（参考工程补丁，待现场验证）

> 2026-11-15 更新：此文记录早期开发状态。当前源码已恢复 `enet_init()`，本地 RAM/FLASH 镜像版本不同，且 MCP 改从 Linker 本地发布流取数。现场启动和无输出排查请优先看 [最新诊断文档](./ethernet_v2_enable_debug.md)。

## 状态与工程位置

- **静态代码确认**：工作区参考 CCS 工程为 `../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/`，位置控制在 `cpu1_basic.c` 的 `INT_myEPWM1_ISR`；现已在这个工作区副本中加入 `bearing_capture_v2/` 并接入主程序。另发现桌面 `C:/Users/asus/Desktop/dsp-mcp-service2026.10.12/test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/cpu1_basic.c` 副本，原 SHA-256 为 `675C2BD93F5C80A2B90ED1F297B524DFE17CB75DA29958E4D46BBF50A75D6BF5`；它与工作区原 CPU1 文件唯一的代码行差异是保留了 `enet_init()` 调用。**旧的单文件补丁以该桌面副本为基线，现在仅作历史参考，不应叠加到新模块化工程。** Linker 可见副本为 `../source 1027.7z/Linker/recv/`，Scope 为 `../source 1027.7z/Scope/show/`。桌面还存在独立的 `source1027_ethernet_receiver/configs/amb_ethernet/cpu1_15ch.formats.c`，匹配旧的 60 字节前缀。
- **尚未确认**：本机所检索工作区、桌面、文档、下载目录及 D 盘常见下载目录，未找到可识别为“261106 异步 Linker”的源码；现有可见 Linker 使用 `Thread_socket`/`Thread_publisher` 和 ZeroMQ。也无法从源码证明台架当前烧录的 CPU1/CPU2/CM 二进制版本。没有修改实际 Linker、Scope、MCP 服务；没有烧录或操作硬件。
- **离线完成**：桌面 CPU1 基线快照 `../integration/bearing_capture/cpu1_basic_network_baseline.c`、早期独立开发文件 `../integration/bearing_capture/cpu1_basic_capture_dev.c` 与旧补丁 `../integration/bearing_capture/dual_cpu1_capture.patch`；现将同一采集功能封装为 `../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/bearing_capture_v2/amb_capture.c/.h`，并在工作区参考 `cpu1_basic.c` 接入。**不要在该模块化版本上再次应用旧补丁。** Linker 格式 `../integration/bearing_capture/cpu1_capture_v2.formats.c`；采集、指标、导出与本地 ZeroMQ 入口位于 `../integration/bearing_capture/`。这些文件不发控制命令，不绑定 UDP 5530。CCS 工程使用 `COM_TI_C2000WARE_INSTALL_DIR` 宏，没有在工程文件中固定具体 C2000Ware 版本。模块文件经本机 TI 编译器单独编译通过，完整 CCS 工程尚未构建；参考主程序仍注释 `enet_init()`，不能据此认为已产生可用的网络固件。

## 控制与触发时序

`control_flag.bit.xy1` 决定 x1/y1 是否运行位置 PID，`control_flag.bit.xy2` 决定 x2/y2 是否运行位置 PID；`z` 保持原逻辑。0 是手动电流参考分支，**不是断电反馈**。补丁在同一 ISR 开始时读取两个位，`amb_enable_mask` 的 bit0=xy1、bit1=xy2，两个位全为 1 的 0→1 边沿触发联合窗口。分别锁存 `xy1_enable_tick`、`xy2_enable_tick`：两者相等为同 ISR 同时启动，否则 `capture_phase=1`，报告“分阶段使能”。后者的窗口从第二组使能的 ISR 开始，不宣称四轴同时启动，也不提供第一组起点前波形。若需第一组完整响应，应事先另建上位机预触发缓存，当前链路不伪造。

参考 ISR 顺序是：采样位置 → `pwm_cnt++` → 更新采集状态 → 打包记录 → 将 12 个 PID 全局增益装入控制器 → 位置 PID 计算 → 电流 PI。故 `t=0` 样本是首次应用新位置控制**之前**的位移；同条记录的增益是随后本次 ISR 装入控制器的值。补丁把原先处于网络就绪分支内的 `pwm_cnt++` 移到 ISR 无条件路径，断线时也继续计数。默认编译配置 `AMB_CAPTURE_SECONDS=2.0f`、`EPWM_FREQUENCY=20000.0f`，窗口 40000 个 ISR 点，`capture_active=1` 对应偏移 0～39999。下一个 ISR 变为 0、`capture_status=2`；位置环继续运行。采集中任一组关闭时 `capture_status=3`，本轮中断；再进入双组全使能时 `capture_id` 加一。每次开关动作至少要保持到一个 ISR 采样才能被识别。

参考 `RAM/syscfg/board.c` 中 EPWM1 周期设为 10000、向上计数、零点每次触发中断；源码使用 20 kHz 控制周期。实际时基仍需现场只读核对计数与墙钟，且验证新增打包的 ISR 执行时间未超过 50 µs。`PID.h` 的积分累计、微分滤波历史在失能分支没有清零；补丁不清零、不改保护，也不保证各轮初始状态相同。人工更新 12 个增益后，应按原 Linker 流程逐个读回并确认全部完成，再由操作者按现有流程使能。若保持使能时直接改 PID，此链路只会标为“采集中参数变化”，不当作新使能轮次。

## 协议 v2（小端，每条 180 字节）

| 偏移 | 长度 | 字段 | 类型与含义 |
|---:|---:|---|---|
| 0 | 4 | pwm_cnt | uint32，无条件 ISR 计数 |
| 4 | 56 | 原有 14 个字段 | float32；转速、4 个辅助值/电流与 x1,y1,x2,y2,z 位移，顺序不变 |
| 60 | 4 | capture_id | uint32，本次启动编号，完成后保留 |
| 64 | 4 | capture_start_tick | uint32，首个有效窗口样本计数 |
| 68 | 2 | capture_active | uint16，窗口电平，非单 ISR 脉冲 |
| 70 | 2 | amb_enable_mask | uint16，bit0=xy1，bit1=xy2 |
| 72 | 8 | xy1_enable_tick, xy2_enable_tick | uint32×2，分组开启计数 |
| 80 | 4 | capture_status, capture_phase | uint16×2；状态 0空闲/1采中/2完成/3提前失能；阶段 0同周期/1分阶段 |
| 84 | 4 | capture_window_samples | uint32，编译配置的 ISR 点数 |
| 88 | 48 | 4 轴 P/I/D | float32×12，x1,y1,x2,y2 各 P,I,D，实际本 ISR 控制输入 |
| 136 | 2 | capture_protocol_version | uint16，固定 2 |
| 138 | 42 | 保留 | 不解析 |

每包仍为 8×180=1440 字节高速区加 32 字节应答区。追加字段调用原 `dump_u16/u32/f32_into_buffer`，因此进入原校验和；CM 复制长度及参数命令协议未改。归档 CM 源码 `../Enet_Linker_pack_251128.7z/Enet_Linker_pack/source/cm/enet_lwip.7z` 内 `enet_lwip/cm_main.c` 定义 `SYNC_BUFFER_LEN=360`、`LAZY_BUFFER_LEN=8`，以 32 位字复制，分别对应 1440/32 字节；现场仍需核对真正烧录的 CM 版本。位移计算源码注明传感器倍率 `390 um/V`，公式位于参考 `cpu1_basic.c:781-788`，导出按 1 DSP 位移单位=1 µm，记录换算依据；**台架传感器标定尚未复验**。协议原有位置与电流曲线字段、Scope 标签不改，标记不参与位移滤波或平均。协议升级前必须让固件与 Linker 格式文件配对；旧固件填充区可能含旧数据，采集器会拒绝非 v2 记录。

`volatile` 使新增 Debug 状态不被编译器缓存，但 C2000 的 32 位全局变量不保证外部异步读操作原子。上位机以 ISR 内按顺序打包的每条记录为准，不把慢速 Debug/Linker 单变量轮询组合成同一时刻的采集事件。

## 上位机处理

`CaptureCollector.ingest(decoded_samples)` 接受每条已解包记录；`ingest_packet(bytes)` 可直接解 1440+32 字节协议。原始缓存独立于 Scope 5000 点滚动窗，40000 点测试通过。`capture_id`、`capture_start_tick`、逐样本活动位及 `pwm_cnt` 确定窗口；32 位回绕用模差处理。首点缺失、内部缺口、重复、乱序、提前失能、重启或断流均显式记录，不能补零或插值为实测。首次收到本轮已晚于起点时，不给出可信的全窗峰值或调节时间。仅凭 `capture_id`/计数无法保证区分所有“控制板重启”和“旧包乱序”情况；主机另设 `host_epoch` 隔离接收会话，疑似重启即终止旧轮次，现场如需绝对唯一识别应增加可靠的板端启动编号。

`evaluate_capture` 在原始接收点上计算各轴最大绝对位移、初始偏置、反向超调、±5 µm 默认误差带内持续至窗口结束的最早调节时刻、尾窗（默认最后 1/4）的最大绝对误差/有符号均值/RMS/峰峰值，以及最差轴。零参考不计算百分比超调；未达调节或不完整时调节时间为 `null` 且给原因。缺测时只保留“已观测最大值”，全窗口峰值为 `null`。指标结论只限窗口，未平滑数据。随后 `build_llm_feedback` 使用四轴分箱极值保留并补充均匀点，默认最多 501 点，保留 t=0 与末点；反馈峰值仍来自原始指标。这里只**生成反馈 JSON**，不调用 LLM 自动调参。

`save_capture` 生成逐点原始 CSV、指标 JSON、反馈 JSON 和四轴叠加 SVG 预览。CSV 包括计数、秒、使能标记、分组时刻、实际每点 PID、转速、采样率及单位来源。导出由后台 `ExportWorker` 执行，不进入 DSP ISR 或 Linker 收包回调。

采集终端启动后先显示等待 v2 数据；收到首批有效记录后显示 `valid protocol-v2 samples received`，采集中约每 0.5 秒显示轮次、计数进度、收到的样本数和已观测区间内缺失的样本数。此数字不是 UDP 丢包数。导出如遇同名轮次，自动添加 `_run2`、`_run3` 后缀，避免重启进程或控制板后覆盖旧实验文件。

采集进程没有读取 Linker 人工调参操作的完成状态，因此指标中明确写入 `pid_readback_confirmed_by_capture_process=false` 与 `pid_update_atomicity_verified=false`。逐点 PID 快照可证明收到的每一 ISR 使用了哪些全局系数；人工逐一读回是另一个独立的现场步骤。若在 12 个增益只写入一部分时触发，第一条快照会如实保存混合系数，但不能称为已确认的统一调参组。检测到采集中系数变化会将该轮判为不完整。

接收器另写 `capture_events.jsonl`，用主机 UTC 检测时间记录漏掉整轮、乱序或疑似重启等事件；它不是 DSP 事件时间。异常数据或 1.5 秒无发布数据时，活动轮次立即以原因码结束并导出。

## 操作与接入

1. 采用已接入 `bearing_capture_v2/` 的工作区 CPU1 开发副本；参考 `../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/bearing_capture_v2/README.md`。先确认实际烧录工程、CPU1/CPU2/CM 配套版本及是否需要恢复该副本中注释的 `enet_init()`，再由现场负责人在 CCS 中 Clean/Build、检查新编译对象和 map，最后人工决定烧录。当前仓库 `FLASH`/`RAM` 中的旧生成式 Makefile 指向本机不存在的旧工具链，不能直接复用；也不能将旧单文件补丁叠加到新模块。
2. 现场确认实际固件、CM 固定包长、20 kHz 采样、传感器标定及 ISR 余量。人工在现有 Linker 加载 `../integration/bearing_capture/cpu1_capture_v2.formats.c`。不能把 v2 格式用于未升级固件。
3. 保持 Linker 单独占有 UDP 5530。Scope 沿用原 Linker 发布通道；采集进程只连接已有的本机 ZeroMQ `broadcast_port`（可见副本默认 11037）。示例：`python -m integration.bearing_capture.run_linker_capture --port 11037 --output captures --sample-rate-hz 20000 --window-seconds 2`。先运行采集器，再由操作者人工读回 PID、按现场流程执行位置环使能。采集器没有发送命令的路径。
4. 对真正的 261106 异步 Linker，可在**其现有解包后**调用 `collector.ingest(decode_linker_rows(tags, rows))`，完成后把记录交后台 `save_capture`；需取得该源码再核对线程与缓冲策略。当前本地入口无需改旧 Linker，但 ZeroMQ PUB/SUB 无重传，订阅进程须在实验前启动，任何丢失均按不完整轮次处理。

## 离线验证与现场清单

- `test/test_bearing_capture_pipeline.py` 覆盖包中间触发、持续使能不重触发、再次触发、分阶段与中断、首段缺失、内部丢点、重复/乱序、32 位回绕与重启、PID 变化、40000 点独立缓存、已知指标、格式解析与 CSV/JSON/SVG 导出。测试数据均为本机模拟。
- 新链路含打包顺序测试 12 项、全仓库 Python 回归 89 项通过；新 `amb_capture.c` 用本机 TI C2000 编译器单独编译通过。旧补丁在桌面有网络初始化的基线上通过 `git apply --check --unidiff-zero`，但不用于新模块。**未运行完整 CCS 构建、未进行硬件只读验证、未执行真实 PID 写入或真实使能同步测试。**
- 现场人工验收依次记录：实际工程/烧录版本及源码哈希；CPU1/CM 协议一致性与包校验；实际计数频率、回绕和丢包率；ISR 最大执行时间与保护状态；四轴传感器 µm 标定；原 Linker 参数读写与 Scope 显示；人工写入 12 增益并逐一回读、确认状态允许后再手动使能；对比同周期及分阶段启动标记和实际波形；提前失能的不完整导出；在未达所有条件前不把反馈用于自动台架操作。
