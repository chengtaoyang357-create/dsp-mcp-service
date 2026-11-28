# 磁轴承使能变量静态映射

## 证据范围与结论

静态检查范围：本仓库 CPU1、CPU2、共享工程、生成的 PWM/ADC 初始化代码；压缩包中的 CM `cm_main.c` 和历史 `epwm_ex3_synchronization.c`；Linker 源码、示例变量表、CPU1 RAM/FLASH map、现有 MCP UDP 解析。没有读取真实 DSP 内存，也没有验证现场实际加载的 ELF/固件版本。

**准确的控制变量是 CPU1 全局 `control_flag`，类型为 `control_flag_AMB` 联合体，含 `uint16_t all` 和 `bit.xy1`、`bit.xy2`、`bit.z` 三个位。它是位置闭环选择/命令状态，不是功率驱动的实际使能反馈。当前 UDP 波形中没有该字段，因此上位机目前不能可靠判定“实际已使能”。**

源码：[cpu1_basic.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/cpu1_basic.c) 153–164 行；CPU1 FLASH [cpu1.map](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/FLASH/cpu1.map) 949 行包含全局符号。RAM map 中的地址可能不同，且现场 ELF 未确认，不能把 map 地址当成固定协议地址。

| 候选 | 类型/取值 | 写入者 | 读取者与作用 | 分类、PWM 影响、覆盖风险 | CCS / 现有上位机读取 |
| --- | --- | --- | --- | --- | --- |
| `control_flag.all` | `uint16_t`，初始化为 0；低 3 位分别为 XY1、XY2、Z。0 表示三个位置 PID 分支都关闭；1/2/4 分别选择单组；7 选择全部。其余位未定义 | CPU1 `main` 初始化（472 行）；通用 ENET 变量写入协议有能力按地址写，示例 Linker 将它列入变量表；未发现其他显式赋值 | ISR 读取 `bit.xy1` (973)、`bit.xy2` (1002)、`bit.z` (1031)；主循环读取 Z 位 (527、536) | **位置环分支命令**。改变电流参考，再经电流 PI 改变 PWM 比较值；并非直接关断 PWM、功率驱动或故障反馈。启动初始化会清零；主循环会根据 Z 位覆盖 `pid_kP_z`/`pid_kD_z`，ISR 持续读取。未声明 `volatile`，现场并发可见性需确认 | 匹配 ELF 下的全局符号可加 CCS Expressions/Watch；FLASH map 示例地址 0xBB80。当前 5530 周期数据和只读 MCP 无此字段；Linker 示例支持按 map 读变量，但其实际部署、安全性与是否和当前接收器争用端口未验证 |
| `control_flag.bit.xy1` | `uint16_t` 位域，0/1 | 同 `all` 的低位 | ISR 选择 X1/Y1 位置 PID 输出或直接使用 `ia1_ref` 等电流参考 | 命令/选择位；不证明磁轴承悬浮或驱动真的工作 | 同上；示例 mask `0b01` |
| `control_flag.bit.xy2` | `uint16_t` 位域，0/1 | 同上 | ISR 选择 X2/Y2 PID 或直接电流参考 | 同上 | 同上；示例 mask `0b10` |
| `control_flag.bit.z` | `uint16_t` 位域，0/1 | 同上 | ISR 选择 Z PID；主循环按该位延时切换 Z P/D 参数 | 命令/选择位；不能当作实际反馈 | 同上；示例 mask `0b100` |
| `zcm_flag` | `uint16_t`，初值 0 | 源码无后续显式写入；可能由调试/通用变量协议修改 | ISR 1058 行选择普通 PI PWM 路径或 ZCM PWM 路径 | PWM 调制模式选择，**不是轴承使能** | 全局符号可观察；周期 UDP 未包含 |
| `epwm_overflow` | `uint16_t`，初值 0，超时置 1 | CPU1 ISR 1338–1341 行 | 未找到读取/关断路径 | 超时诊断标志，不是保护动作或实际使能反馈 | 全局符号可观察；周期 UDP 未包含 |
| `start_auto_centering` | `uint16_t`，初值 0 | 主循环完成后清零；外部可能设置 | CPU1 主循环 553–560 行 | 自动对中任务命令，不是使能状态 | 全局符号可观察；周期 UDP 未包含 |
| `inj_x1_enable` 等 | `float32_t`，初值 0 | 未见固件显式后续写入 | ISR 759–763 行产生附加注入电流 | 试验注入幅值，不是使能 | 全局符号可观察；周期 UDP 未包含 |
| `rotor_mode_remote.mode` | 结构字段，初始化 0 | 远程电机模式路径待现场确认 | CPU1 主循环/CPU2 电机控制路径 | 转子电机控制，不能替代磁轴承实际状态 | 需匹配符号；当前 UDP 未包含 |
| `ad2s1210_err_flag` | CPU2 `uint16_t`，初值 0 | CPU2 传感器初始化函数 | CPU2 初始化/诊断 | 传感器错误候选，不是使能反馈 | CPU2 CCS 可观察；当前 UDP 未包含 |

## 实际控制调用链

```mermaid
flowchart LR
  L[Linker 示例变量按钮 / CCS 调试写入能力] --> C[CPU1 control_flag 位]
  C --> I[CPU1 EPWM1 ISR 条件分支]
  I --> P[位置 PID 或直接电流参考]
  P --> R[pi_a1..pi_c5 电流参考]
  R --> Q[电流 PI 计算]
  Q --> W[EPWM 比较寄存器]
  C --> Z[主循环 Z 参数阶跃切换]
  Z --> P
  W -.无已确认反馈字段.-> U[5530 UDP 周期包]
```

证据：CPU1 [cpu1_basic.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/cpu1_basic.c) 963–1053 行显示 PID 更新、三组条件分支和电流 PI；1063 行以后及 1102–1159 行等写 EPWM 比较寄存器。`control_flag=0` 时位置 PID 未参与，但直接电流参考仍会送入 PI 和 PWM，不能称为“驱动失能”。CPU1 [enet_lib.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/enet/enet_lib.c) 31–77 行处理通用变量协议，[enet_parser.h](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/enet/enet_parser.h) 的宏包含按掩码写内存；CPU1 主循环 633 行调用解析。Linker 示例 [example.var.toml](../Enet_Linker_pack_251128.7z/Enet_Linker_pack/Enet_Linker/example_configs/example.var.toml) 28–41 行列出三个控制位；这只证明软件具备能力，**不证明现场使用该示例配置或写入安全**。

CPU2 [cpu2_basic.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu2_719_28388/cpu2_basic.c) 206 行以后执行自己的电机 PI/PWM ISR，未找到读取 `control_flag` 的路径。CM 位于 [enet_lwip.7z](../Enet_Linker_pack_251128.7z/Enet_Linker_pack/source/cm/enet_lwip.7z) 内；只读查看其 `cm_main.c`，CM 的 UDP 回调将网络数据复制至 CPU1 共享接收缓冲区，未找到磁轴承实际使能反馈逻辑。历史固件在 [grid_tuning_crrc_28388.7z](../Enet_Linker_pack_251128.7z/Enet_Linker_pack/source/F28388_example/grid_tuning_crrc_28388.7z) 内，同样存在 `control_flag`，但 PID 默认值与本工程不同，不能作为当前参数依据。

## 上位机可见性与待确认

当前周期包按 [cpu1_basic.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/cpu1_basic.c) 941–960 行发送 `pwm_cnt`、转速、信号及五个位置通道；[config.json](../config.json) 的 `<I14f` 与之对应。没有 `control_flag`、驱动反馈、PWM trip、功率级接触器状态或有效悬浮判据。当前 [adapter.py](../src/dsp_mcp_service/adapter.py) 只读监听 5530；再开 Linker 可能争用同一端口。

现场需人工确认：实际加载的 CPU1/CPU2/CM ELF 与 map；供电/驱动硬件反馈或独立已验证的运行状态变量；故障关断路径；Linker 只读变量查询在现场网络上的行为和端口占用。在此之前，计时入口保持“未验证”。
