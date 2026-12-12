# 磁轴承控制与示波器集成报告

> 2026-12-09更新：最新六项联调修改、启动方法和验收步骤见[交付报告](./bench_tuning_fixes_20261209.md)。下方保留早期静态分析记录。

日期：2026-11-10。结论范围：静态代码确认、离线测试和只读软件链路回归；未操作真实磁轴承。

## 1. 工程位置、版本保护

本仓库在任务开始时 `master` 比 `origin/master` 超前 1 个提交，且已有未提交改动，涉及 MCP、Web Client、Scope、测试及 DeepSeek 文档。本轮保留这些现有改动，仅在现有 Scope 中增补界面和模块，没有重置、覆盖或清理实验数据。

| 内容 | 实际位置 | 状态 |
| --- | --- | --- |
| CPU1 固件与 CCS | [dual_cpu1_719_28388](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/)；主程序 [cpu1_basic.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/cpu1_basic.c) | 已静态检查 |
| CPU2 固件与 CCS | [dual_cpu2_719_28388](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu2_719_28388/)；主程序 [cpu2_basic.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu2_719_28388/cpu2_basic.c) | 已静态检查 |
| 共享 CCS 工程 | [dual_SH_28388](../test_dual_double_ADC/test_dual_double_ADC/dual_SH_28388/) | 已检查项目配置 |
| CM Ethernet 固件 | [enet_lwip.7z](../Enet_Linker_pack_251128.7z/Enet_Linker_pack/source/cm/enet_lwip.7z) 内 `enet_lwip/cm_main.c` | 只读解包查看，未写回 |
| 历史 CPU1 工程 | [grid_tuning_crrc_28388.7z](../Enet_Linker_pack_251128.7z/Enet_Linker_pack/source/F28388_example/grid_tuning_crrc_28388.7z) | 只读查看，参数与当前固件不同 |
| 当前虚拟示波器 | [Scope.py](../source%201027.7z/Scope/show/Scope.py)、[oscilloscope3.py](../source%201027.7z/Scope/show/oscilloscope3.py)、[Log_scope.py](../source%201027.7z/Scope/show/Log_scope.py) | 现有 MCP 实时波形可用的工作树上做小范围增补；没有名为小写 `scope.py` 的文件 |
| 旧版示波器与 Linker | [Scope](../Enet_Linker_pack_251128.7z/Enet_Linker_pack/source/Scope/show/)、[Linker](../source%201027.7z/Linker/recv/) | 旧 PID 变量按钮在 Linker `gui.py`，不是 Scope 独立页 |
| 只读 MCP 服务与 UDP 适配器 | [mcp_server.py](../mcp_server.py)、[adapter.py](../src/dsp_mcp_service/adapter.py)、[web_client.py](../web_client.py) | 本轮未修改其工具接口或 UDP 协议 |

CCS 项目配置存在版本混用：CPU1 [`.cproject`](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/.cproject) 包含 C2000Ware 6.0.1.00 与 5.5.0.00 两套配置；CPU2 与共享工程要求 5.5.0.00；`.ccsproject` 的 origin 指向 5.05.00.00。旧构建 linkInfo 另含 6.00.01.00。当前 `C:/ti` 可见 `C2000Ware_26_02_00_00`，但未执行 CCS 构建，现场应核对真实安装目录、构建配置和实际加载的 ELF。

## 2. 使能变量与控制路径

完整证据、候选排除、CCS/协议可见性见 [bearing_enable_variable_map.md](./bearing_enable_variable_map.md)。CPU1 全局 `control_flag` 的 `xy1`、`xy2`、`z` 三个位控制位置 PID 是否进入电流参考计算；三位为 0 时仍使用直接电流参考，PWM/功率级不会因该变量自动关闭。该变量属于**闭环选择命令状态**，不是实际使能反馈。`zcm_flag` 为 PWM 调制方式选择，`epwm_overflow` 仅见置位未见保护关断。CPU2/CM 中未发现可替代的实际轴承使能反馈。不能依据波形不为零、`pwm_cnt` 增长或发送命令判定轴承已使能。

当前 UDP 5530 周期数据不含 `control_flag` 或功率驱动反馈；它仅含 8 个连续采样行/包，每行 180 字节，包尾 32 字节，合计 1472 字节。CPU1 [cpu1_basic.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/cpu1_basic.c) 941–960 行与 [config.json](../config.json) 的 `<I14f` 定义对应。可用位置通道是 `disp_x1`、`disp_y1`、`disp_x2`、`disp_y2`、`disp_z`，另有 `rotor_speed_hz`、`i_c_*`、`fake_*`、`psgi_out`；这些值的物理单位尚未确认。当前 2 秒截取默认只保存五个位置通道。

## 3. PID 映射及旧功能来源

完整五通道表、控制律和 Z 自动阶跃见 [position_loop_pid_map.md](./position_loop_pid_map.md)。位置环是带误差低通微分和条件积分的 PID，输出限幅 ±10，标称计算率 20 kHz。CPU1 的 `pid_kP_x1` 等全局变量每周期复制到控制器结构；Z 的 P/D 还会在 `control_flag.bit.z` 改变后由主循环阶跃覆盖。电流环 `pi_k*` 与此不同。

旧 [gui.py](../source%201027.7z/Linker/recv/gui.py) 491–536 行含编辑按钮与命令构造，622–656 行含只读刷新，578–610 行显示反馈；[example.var.toml](../Enet_Linker_pack_251128.7z/Enet_Linker_pack/Enet_Linker/example_configs/example.var.toml) 仅列位置环 P/D 和 `control_flag`，没有 Ki。旧 [example.config.toml](../Enet_Linker_pack_251128.7z/Enet_Linker_pack/Enet_Linker/example_configs/example.config.toml) 指向另一台计算机的旧 map。Git 历史中的 Scope 没有独立 PID 控件；目前消失的实质原因是默认上位机路径切到只读 MCP 示波器，旧 Linker 变量按钮不在其中。通用固件内存读写协议在 [enet_lib.c](../test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/enet/enet_lib.c) 中存在，但当前部署的地址、读写回执、安全范围与运行状态未验证。没有新造写入协议或将写入暴露给 MCP。

新增 PID 页提供通道选择、源码默认值、参数输入、有限 `float32` 校验、修改前后比较、**离线模拟写入与回读**及失败提示。它把当前值明确标为“非设备回读”，真实设备写入控件始终禁用。数值校验只验证数据格式，**不是实验安全范围校验**。

## 4. 计时、2 秒采集和界面

[bearing_session.py](../source%201027.7z/Scope/show/bearing_session.py) 使用单调时钟维护 `unknown → disabled → enabled` 状态；只有带来源的可信实际反馈发生 `disabled → enabled` 转换，才建立会话、记录主机检测时间并启动采集。初次读到 `enabled` 只记“起点未知”，重复读数不重置；失能、反馈丢失分别停止会话并记录原因；再次使能建立新会话。DSP 内部事件时间单独存储，现行协议没有该字段，故不能填写。当前没有可信使能反馈适配器，页面实际状态保持“未验证”，自动计时和自动截取不会对真实硬件启动。

采集模块以反馈被主机检测时最后已知 `pwm_cnt` 的下一计数为窗口零点，默认 `2.0 s × 标称 20,000 Hz = 40,000` 个采样位置。时长可通过 `Scope.py --capture_seconds` 配置，标称频率可通过 `--sample_rate_hz` 配置；最大 50,000 点受现有 [adapter.py](../src/dsp_mcp_service/adapter.py) 缓存容量限制。`pwm_cnt` 是 CPU1 ISR 递增的采样计数，不是 DSP 绝对事件时间；`received_at` 是主机收到 UDP 的时间，不是每点独立时间戳。事件检测延迟、网络延迟及计数率与现场固件不符会影响绝对起点精度。示波器横轴仍使用自己的显示窗口，采集窗口由计数差控制，两者独立。

现有 [oscilloscope3.py](../source%201027.7z/Scope/show/oscilloscope3.py) 的 MCP 轮询器在普通显示时沿用用户选定的点数；仅在已验证采集会话中请求 5,000 点并把样本发给 [bearing_panel.py](../source%201027.7z/Scope/show/bearing_panel.py)，采集结束后恢复普通轮询。没有新建 UDP 接收器，实时曲线仍按用户选定的点数显示。默认 200 ms 刷新时理论新增约 4,000 点；网络或轮询延迟超过覆盖余量可造成缺口，模块记录 `missing_samples` 并保留实际行，不做插值或补齐。重复窗口按计数去重，计数回绕受支持；坏数据、逆行主机时间、断线、失能提前发生时标记不完整。到窗终点停止此次截取，实时波形继续显示。采集可在同一页五通道回看并导出带状态、标称采样率、时间基准、主机时间和单位说明的 CSV。当前未实机触发，因此没有实际采集 CSV。

端口复核：当前 `netstat` 未显示 UDP 5530 占用，但这仅是检查时刻的快照。Linker [gui.py](../source%201027.7z/Linker/recv/gui.py) 87、212 行和 MCP [adapter.py](../src/dsp_mcp_service/adapter.py) 357 行均可监听 5530；现场不得同时启动两套接收器。Scope 的 MCP 模式只经现有 Web Bridge 取得缓存，未额外绑定 5530。

## 5. 本轮文件修改与测试

新增 [bearing_session.py](../source%201027.7z/Scope/show/bearing_session.py)、[bearing_panel.py](../source%201027.7z/Scope/show/bearing_panel.py)、[test_bearing_session.py](../test/test_bearing_session.py)、[test_bearing_panel.py](../test/test_bearing_panel.py) 以及本报告和两份映射文档。增量修改现有 [Scope.py](../source%201027.7z/Scope/show/Scope.py)、[Log_scope.py](../source%201027.7z/Scope/show/Log_scope.py)、[oscilloscope3.py](../source%201027.7z/Scope/show/oscilloscope3.py)、[test_scope_data.py](../test/test_scope_data.py)。这些现有文件在本轮开始前已有用户工作树改动，本轮仅在其上增补。未修改 DSP 固件、MCP 工具接口、DeepSeek 接入、UDP 格式、已有实验数据。

| 验证层级 | 结果 |
| --- | --- |
| 静态代码确认 | 使能候选、PID、旧 Linker 读写、CPU1/CPU2/CM、采样布局和 CCS 版本配置已映射；未确认现场加载版本 |
| 离线测试通过 | `pytest -m 'not integration' test`：76 通过；涵盖语法/导入、状态转换与重入、2 秒和不同采样率、缺失/无效/时间戳异常、PID 模拟读写、CSV、Scope/UI、UDP 解析与 Web Client 回归；`py_compile` 与 `git diff --check` 通过 |
| 只读软件链路集成 | MCP 子进程只读 HTTP/工具发现回归 1 通过；此测试允许 UDP 无新鲜数据返回错误，不构成真实硬件读数验证 |
| 只读硬件验证 | 本轮**未执行**；用户此前已能读数和显示波形，但本轮未重新确认实际反馈变量或实时 PID 值 |
| 真实 PID 写入 | **尚未验证且界面禁用** |
| 使能状态与计时真实同步 | **尚未验证；当前设备自动计时/采集不会启动** |

## 6. 尚待确认及下次现场人工验收

1. 由实验负责人核对实际 CPU1/CPU2/CM 固件、ELF/map、C2000Ware 版本；记录哈希或构建标识。只读 CCS Expressions 观察 `control_flag.all`、三位、功率级反馈、保护状态，确定真正能证明运行的反馈字段。**不要通过 Debug 改变量使能。**
2. 确认反馈从失能到实际使能的事件语义、更新率和可只读获取的路径，并确认是否有 DSP 事件时间戳。将经确认的本地反馈接入 `BearingPanel.observe_verified_enable` 后，再在不驱动功率的可控条件下验证状态、计时和 `pwm_cnt` 对齐。当前 UI 不会自行推测。
3. 确认 5530 只有一个监听进程、Linker 与 MCP 的运行模式以及实际包长、字段顺序、计数连续性和 20 kHz 标称采样率；先用只读数据核对时间轴、延迟、丢包及五个位置通道单位。
4. 由负责人书面确定五通道参数单位、安全上下界、最大单步变化、允许运行状态、Z 阶跃机制、异常停止与回滚步骤。使用匹配的现场 map 在人工监督下进行**只读** PID 回读，核对与源码默认值的偏差。
5. 前述条件全部满足后，另行人工评审旧 Linker 通用写协议的回执、重试、失败处理和写后独立回读；仅负责人明确授权后开展真实参数修改。每次记录旧值/新值、时间、运行工况和回读一致性，异常立即按现场规程停机并恢复旧值。
6. 在已确认实际使能反馈且现场安全人员操作设备的条件下，人工验收一次完整 2 秒窗口、一次提前失能、一例数据缺失和 CSV/回看。不得用发送命令时间代替实际反馈时间，不得补造缺失数据。
