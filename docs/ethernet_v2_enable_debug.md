# 使能后无输出：协议核对与现场定位

## 静态结论（2026-11-15）

1. [CPU1 配置](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/enet/enet_config.h) 仍是每包 8 条、每条 90 个 16 位字，即 1440 字节快速区；[采集打包](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/bearing_capture_v2/amb_capture.c) 在原 60 字节后写入字节 60～137，剩余 42 字节保留。[CM 参考源码副本](../integration/bearing_capture/cm_protocol_v2/enet_lwip/cm_main.c) 仍复制 360 个 32 位字及 8 个 32 位字，即 1440+32 字节。CM 不解析各轴或采集字段，因此新增字段**不要求扩大 CM 发送长度**。副本加入了编译时长度约束，未改变传输行为；原始 CM 工程只在压缩包中，尚未确认现场加载的 CM 镜像。

   CM 副本只是待合入实际 CM CCS 工程的源文件，不是独立可烧录工程。若现场 CM 原代码已经保持 360/8 个 32 位字，就不需要为本次字段追加重新烧录 CM；若实际 CM 工程不同，先按实际源码核对再修改。
2. 使能前和使能后的周期记录长度相同。原有位移在每条记录的前 60 字节，所以单纯增加字段不应让旧位移读数消失。[Linker v2 格式](../source%201027.7z/Linker/recv/cpu1_capture_v2.formats.c) 增加解码字段，仍按 180 字节步进、1440+32 字节收包。仅当 CPU1 实际输出 v2 时选择它。
3. [MCP 配置](../config.json) 原先和 Linker 同时绑定 UDP 5530。这会造成端口争用，且不能保证两个进程都收到广播。现改为从 Linker 本地 ZeroMQ 11037 订阅；[MCP 适配器](../src/dsp_mcp_service/adapter.py) 保持原只读接口，不再因该配置另开 UDP 5530。启动顺序是 Linker 先拥有 UDP 5530，MCP 服务/Scope 及采集器再订阅 Linker。配置改变后需重启 MCP 服务。
4. [CPU1 主程序](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/cpu1_basic.c) 当前在控制初始化和 ISR 使能之前调用 `enet_init()`；[enet_lib.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/enet/enet_lib.c) 会等待 `cm_init_state >= 20`。若 CM 未正确启动，CPU1 会停在这里，`pwm_cnt`、位移更新及 Scope 均不会产生。此处是静态确认的**可能断点**，现场是否卡在这里尚未验证。
5. 本地 [RAM/cpu1.map](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/RAM/cpu1.map) 含 `amb_capture`，对应旧 RAM 镜像时间为 2026-11-10；[FLASH/cpu1.map](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/FLASH/cpu1.map) 不含采集模块，旧 FLASH 镜像时间为 2026-07-31。两者均早于本次联合使能请求修改；**实际烧录文件尚未确认**，不可把源码变化当作板上已生效。

## 新的联合位置环请求

[amb_capture.h](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/bearing_capture_v2/amb_capture.h) 暴露 `volatile uint16_t amb_pair_toggle_request` 与只读核对用 `amb_pair_toggle_applied`。主程序初始化时让两者相等，避免上电自动使能。操作者在批准的台架步骤中每改变一次 request 值，ISR 只执行一次：若 `xy1`、`xy2` 原本都为 1，则都置 0；其余组合都置 1。随后同一 ISR 采样两个实际位置环选择位，再更新采集事件和执行原位置 PID。`z` 不变。它**仅改变位置环分支选择，不切断功率**；没有自动操作台架或写 PID。若需要现有 Linker 改写这个变量，必须使用本次重新构建 CPU1 的 map 并人工核对读回，不得沿用旧地址。未批准使用新请求时，继续原有人工流程即可。

## 上位机可观察的诊断

- [Linker GUI](../source%201027.7z/Linker/recv/gui.py) 底部显示 UDP 等待、1472 字节整包、格式解码或版本不符；[接收线程](../source%201027.7z/Linker/recv/udp_client.py) 丢弃长度异常包并继续运行，不会因解包异常退出。
- [采集命令](../integration/bearing_capture/run_linker_capture.py) 每约 5 秒报告“无 Linker 广播”、“格式不匹配”或“v2 流正常但等待两个径向环使能”，采集中打印点数和缺失数。它只订阅 11037，不占 UDP 5530。输出目录及四类文件的说明见 [采集链路文档](./bearing_startup_capture_pipeline.md)。
- [Scope 启动脚本](../source%201027.7z/Scope/show/Scope.py) 默认读取 MCP Web Client；要看 Linker 原始发布流需明确选择 `--source linker`。MCP 模式须先启动已按新配置重启的 MCP 服务，并确认 Linker 正在发布。

## 人工只读排查顺序

在改变位置环状态之前完成以下观察，无法通过时停止使能验证：

1. 在 CCS 确认 CPU1、CPU2、CM 各自**实际加载**的 `.out` 路径及构建时间；只看本地 `RAM`/`FLASH` 文件不能证明板上镜像。核对本次构建 map 中有 `amb_pair_toggle_request`、`amb_capture_on_isr`、`amb_capture_pack_sample`。
2. CCS Expressions 只读观察 `cm_init_state`、`enet_no`、`pwm_cnt`、`test_epwm_cnt`、`enet_over_time_cnt`、`epwm_cnt_error`。若 `cm_init_state < 20` 且 `pwm_cnt` 不增加，优先定位 CPU1 等待 CM；不要通过改 Debug 变量绕过等待。若 `pwm_cnt` 增加而 Linker 无 UDP，查 CM 发送、网卡、IP、UDP 5530 独占和防火墙。若 `enet_over_time_cnt` 上涨，检查 CM 是否跟不上发送。
3. 在 Linker 界面选本次 [v2 格式](../source%201027.7z/Linker/recv/cpu1_capture_v2.formats.c)，确认“UDP and capture protocol v2 decoded”，再启动采集器并等到 `valid protocol-v2 samples received`。若仅显示 UDP 收到但版本不是 2，核对 CPU1 镜像和格式；不要直接进入使能步骤。若 Linker 无 UDP 而 MCP 曾运行，先结束旧 MCP 进程，再按新配置重启，确认只剩 Linker 绑定 5530。
4. 原有位移读数及 Scope 在**未使能时**必须先正常。此时观察 `amb_enable_mask=0` 和 `pwm_cnt` 持续增加。随后由操作者按台架流程使能；只读比较 `control_flag.bit.xy1/xy2`、`amb_enable_mask`、`capture_id`、`capture_active`。联合使能时 mask 应为 3，id 增加一次；2 秒后 active 回 0，status 为 2。若 mask 不是 3，则没有发生四轴联合触发。
5. 若使能瞬间 `pwm_cnt` 停止或 Linker UDP 消失，检查 `epwm_cnt_error`、ADC/CPU2 故障和保护状态，以及控制 ISR 执行时间。当前静态分析不能判定是控制过载、保护动作、CM 中断还是网络问题；保留 CCS 只读快照、Linker 状态文字和采集控制台输出。

未进行板上读取、烧录或实际位置环切换。本次离线验证与尚待现场确认的事项应在现场记录中分别标注。
