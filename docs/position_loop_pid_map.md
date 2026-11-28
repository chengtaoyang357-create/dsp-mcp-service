# 位置环 PID 参数映射（静态代码确认）

## 固件控制结构

CPU1 [cpu1_basic.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/cpu1_basic.c) 170–189 行定义五个 `PID_controller` 和全局参数。428–444 行使用这些参数初始化控制器；963–969 行在 EPWM1 ISR 中每周期执行 `SET_PID_CONTROLLER`，随后 982–1039 行按 `control_flag` 分支计算位置 PID 并形成电流参考。因此全局 `pid_k*_*` 是运行时有效参数来源，而 `pid_*.para.k*` 是每周期复制后的实际计算成员。修改后者会被下一次 ISR 覆盖。真实参数仍未从设备回读确认。

[PID.h](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/control_lib/PID.h) 中控制律为 `err = ref - displacement`；积分 `sigma += Ki * err * Ts`，有基于输出限幅/误差方向的条件积分；P 项 `Kp * err`；D 项为 `Kd * Fs * (低通后误差本次值 - 上次值)`；输出通过 `__fsat` 限制在初始化的 -10 至 +10。`Ts=1/20000 s`，`Fs=1/Ts`；X/Y 误差低通截止频率 700 Hz，Z 为 2600 Hz。积分状态 `sigma_n`/`sigma_n_1` 不另设显式数值限幅，输出饱和会限制积分更新条件。`PID.c` 初始化 ref、积分和输出状态。位移输入的物理单位、与电流参考的最终单位和标定关系尚未实测确认，表中仅列原始固件系数。

| 通道 | Kp | Ki | Kd | 数据类型 | 单位/缩放 | 定义位置 | 使用位置 | 上位机对应字段 | 是否支持设备回读 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| X1 | `pid_kP_x1` = 0.034 | `pid_kI_x1` = 0.04 | `pid_kD_x1` = 2.4e-5 | `float32_t` | 原始系数；单位待确认；Ki 在计算中乘 Ts，Kd 乘 Fs | CPU1 171、176–177 行 | CPU1 433–434、963、982、995–996 行 | 离线页 X1；Linker 示例仅列 P/D | Linker 通用读能力存在，现场未验证；当前 MCP/Scope 不支持 |
| Y1 | `pid_kP_y1` = 0.032 | `pid_kI_y1` = 0.04 | `pid_kD_y1` = 2.4e-5 | 同上 | 同上 | CPU1 172、178–179 行 | 435–436、964、983、997–998 行 | 离线页 Y1；Linker 示例仅列 P/D | 同上 |
| X2 | `pid_kP_x2` = 0.037 | `pid_kI_x2` = 0.04 | `pid_kD_x2` = 3.3e-5 | 同上 | 同上 | CPU1 173、180–181 行 | 438–439、966、1012、1025–1026 行 | 离线页 X2；Linker 示例仅列 P/D | 同上 |
| Y2 | `pid_kP_y2` = 0.035 | `pid_kI_y2` = 0.04 | `pid_kD_y2` = 3.3e-5 | 同上 | 同上 | CPU1 174、182–183 行 | 440–441、967、1013、1027–1028 行 | 离线页 Y2；Linker 示例仅列 P/D | 同上 |
| Z | `pid_kP_z` = 0.024 初值 | `pid_kI_z` = 0.06 | `pid_kD_z` = 4.2e-5 初值 | 同上 | 同上；P/D 会自动阶跃 | CPU1 185–189 行 | 443–444、527–550、969、1038–1040 行 | 离线页 Z 显示源码初值，**不是实时值**；Linker 示例仅列 P/D | 同上 |

Z 通道有额外的 `pid_kP_z_step_1` = 0.024、`pid_kD_z_step_1` = 4.2e-5，以及 `pid_kP_z_step_2` = 0.028、`pid_kD_z_step_2` = 8e-5。CPU1 主循环在 `control_flag.bit.z` 变为 1 后按约 1000 ms 条件把运行时 P/D 从第 1 组切至第 2 组；位变 0 时切回第 1 组。该逻辑会覆盖人工修改的 `pid_kP_z`/`pid_kD_z`，具体时序和设备状态须现场确认。Ki 不在此处自动切换。

## 与电流环、通信层的区分

CPU1 的 `pi_kP_radial`、`pi_kI_radial`、`pi_kP_axial`、`pi_kI_axial`（[cpu1_basic.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/cpu1_basic.c) 117–141 行）用于五组线圈电流 PI，不是位置环。CPU2 [cpu2_basic.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu2_719_28388/cpu2_basic.c) 44–47、118–128、239–240 行的 `pi_kP_radial` 等用于电机电流环。名称重合但位于不同 CPU 工程，不能混用。

旧 Linker 示例 [example.var.toml](../Enet_Linker_pack_251128.7z/Enet_Linker_pack/Enet_Linker/example_configs/example.var.toml) 1–10 行仅配置十个位置环 P/D 全局符号，没有 Ki。其 [gui.py](../source%201027.7z/Linker/recv/gui.py) 491–536 行的变量按钮可输入数值并按 map 地址构造命令；622–656 行构造读取命令，578–610 行展示反馈。示例 [example.config.toml](../Enet_Linker_pack_251128.7z/Enet_Linker_pack/Enet_Linker/example_configs/example.config.toml) 指向 `F:/test_28388/...` 的旧 map，不能用作当前地址。当前 CPU1 FLASH/RAM [cpu1.map](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/FLASH/cpu1.map) 中存在参数符号，但现场构建/加载版本未核对。现行 MCP 周期包没有任何 PID 系数，所以新增界面只提供**源码默认值显示、离线模拟写入与离线回读**；真实写入禁用。

## 待现场确认

1. 现场加载固件、构建配置、map 和 Linker 变量表是否完全匹配；真实设备只读回读值是否与源码默认值一致。
2. 五通道位移单位、标定、系数单位与可调范围，尤其 Z 自动阶跃时的参数归属。
3. 可允许修改参数的运行状态、最大单步变化、故障处理、失败回滚及实验负责人签字范围。
4. Linker 读取/写入反馈是否能证明目标变量实际更新，以及是否与现行 5530 接收器冲突。
