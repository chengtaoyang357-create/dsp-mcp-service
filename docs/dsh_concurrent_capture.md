# DSH 与 2 秒四轴采集同时运行

## 数据路径

DSP → Linker（唯一接收 UDP 5530 的进程）→ 本机 ZeroMQ `tcp://127.0.0.1:11037` → Scope、四轴采集器、MCP/DSH 等订阅者。`config.json` 必须保持 `mode=udp`、`dsp_udp.transport=linker_zmq`。DSH 启动脚本检查的是 Linker 发布端口 11037；UDP 5530 被 Linker 占用是正常情况。

## 操作顺序

1. 保持已正常接收 DSP 数据的 Linker 运行，确认 Scope 原有曲线仍在更新。不要另外启动一个直接绑定 UDP 5530 的接收器。
2. 在项目根目录打开一个 PowerShell 窗口，启动四轴采集器，并在人工使能前保持窗口运行：

   ```powershell
   Set-Location 'C:\Users\asus\dsp-mcp-service'
   .\.venv\Scripts\python.exe -m integration.bearing_capture.run_linker_capture --output integration/bearing_capture/live_runs/dsh_parallel
   ```

   出现 `valid protocol-v2 samples received` 表示采集器已接收到 Linker 发布的 v2 采样；`waiting for both radial loops enabled` 表示正在等待两组径向位置环使能。它不会发送使能命令。
3. 在另一个 PowerShell 窗口启动 DSH，保持该窗口运行：

   ```powershell
   Set-Location 'C:\Users\asus\dsp-mcp-service'
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\integration\dsh\start.ps1
   ```

   使用该窗口给出的、带本次认证 token 的 `dsh web` 链接打开页面。DSH 的 **DSP read-only** 预设通过 MCP 订阅相同的 Linker 数据，不绑定 UDP 5530。API Key 由操作者在 DSH 的正常配置界面管理，不贴入聊天。
4. 操作者按现有台架流程人工使能。采集器应打印新 `capture_id`、`capture_start_tick`、采样进度和缺失计数。完成后到输出目录查看同轮次的 `_raw.csv`、`_metrics.json`、`_feedback.json`、`_preview.svg`；浏览器打开 SVG 即可看四轴叠加预览。
5. 在更新后的DSH预设中说“开始整定”或“继续整定”。`get_dsp_status`检查实时状态；`read_displacement`直接返回主机计算的轮次指标、501点波形、本轮实际PID、有效性、当前独立回读及历史摘要，不需手动粘贴完整原始数据。`analyze_displacement_window`保留实时排查用途，不代替2秒轮次反馈。最新启动及验收见[交付报告](./bench_tuning_fixes_20261209.md)。

模型建议到 Scope 的预填格式、操作和真实写入的验收前提见 [四轴 PID 建议交接](./dsh_pid_proposal_handoff.md)。

## 当前验证边界

2026-11-15：Linker 占用 UDP 5530 且在 TCP 11037 发布；修改后的 DSH 脚本已通过端口检查并启动。并行四轴采集器已接收 v2 流，显示 `capture_id=5`、`amb_enable_mask=0`，正在等待下一次人工使能。由于采集器是在第 5 轮之后启动，它将该轮记为 `missed_capture_5`，未伪造历史波形。Web Client 对 `get_dsp_status` 的只读调用返回 `transport=linker_zmq`、`receiver_state=valid_data_fresh`。DSH 页面使用 **DSP read-only** 预设，模型实际调用了 `get_dsp_status`、`read_displacement` 和 `analyze_displacement_window`；窗口分析返回 128 点和四轴原始峰峰值，说明本机 MCP、云模型读数与有限窗口处理链路可用。工具仍报告旧设备标识 `DSP_SIMULATOR`，同时报告 `simulated=false`；不能只凭设备标识判断本次波形来自模拟器。当前未触发新的使能事件，因此下一轮 2 秒文件完整性尚待人工使能后验收。

若采集器显示 `No Linker broadcast received`，先检查 Linker 及 11037 发布；若 DSH 报 `Linker publisher is not reachable`，先启动 Linker。若 DSH 页面能打开但模型请求失败，再检查 DSH 的 API Key/账号状态。不要停止正常工作的 Linker 来释放 UDP 5530。
