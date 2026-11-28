# 四轴采集完成后的径向位置环复位与预览

## 固件行为（待重新编译、烧录及现场验收）

CPU1 `cpu1_basic.c` 的 EPWM1 ISR 在 `amb_capture_on_isr` 将一轮采集从活动状态变为 `capture_status == 2`（完整窗口结束）时，只把 `control_flag.bit.xy1`、`control_flag.bit.xy2` 清为 0。随后本 ISR 的径向位置控制分支使用清零后的采样掩码；Z 位不变。提前失能导致的 `capture_status == 3` 不执行此动作。采集编号、起点和完成状态继续保留，供上位机识别轮次。

同一完成分支把 `amb_pair_toggle_request` 和 `amb_pair_toggle_applied` 一起清为 0，并把采集模块的上一拍径向使能基线清为 0。下一次操作者将请求值从 0 改为 1，下一 ISR 会同时使能 xy1/xy2，并由 0→1 边沿触发新 `capture_id`。仅清请求值而不清已应用值会在下一 ISR 产生误切换；仅清两个请求值而不清采集基线则可能漏掉紧接着的新触发。

**位为 0 选择原有手动电流给定，电流 PI 与功率驱动逻辑仍按原程序运行。此动作不是功率断开，也不清零位置 PID 的积分/微分历史。** 现场须先确认从位置闭环自动切回当前手动电流给定的安全性。本次仅改源码，没有烧录运行中的板卡。

## 每轮查看四轴预览

先启动 Linker 和 `integration.bearing_capture.run_linker_capture`，并把 `--output` 设为一个固定目录，例如：

```powershell
& 'C:\Users\asus\dsp-mcp-service\.venv\Scripts\python.exe' -m integration.bearing_capture.run_linker_capture --port 11037 --output 'C:\Users\asus\dsp-mcp-service\integration\bearing_capture\live_runs\manual_trials' --sample-rate-hz 20000 --window-seconds 2
```

采集进程必须在人工使能前运行。每轮结束后，它在指定目录生成 `capture_e<epoch>_id<id>_preview.svg`，以及同名的原始 CSV、指标 JSON 和反馈 JSON。用资源管理器双击 SVG，或在 PowerShell 中打开该目录最新的一轮预览：

```powershell
$root = 'C:\Users\asus\dsp-mcp-service\integration\bearing_capture\live_runs\manual_trials'
$preview = Get-ChildItem -LiteralPath $root -Filter '*_preview.svg' -File | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($preview) { Invoke-Item -LiteralPath $preview.FullName } else { Write-Host '尚无完成导出的预览图' }
```

当前已经保存的第一次实测预览位于 `integration/bearing_capture/live_runs/20261115_session1/capture_e0_id1_preview.svg`。预览图为减采样显示；评价峰值和调节时间仍按原始 CSV 计算。若轮次不完整，先查看相应 `metrics.json` 的 `complete`、`end_reason` 和 `issues`。

如果各轮文件都放在 `live_runs` 下，直接运行脚本打开最新预览：

```powershell
& 'C:\Users\asus\dsp-mcp-service\integration\bearing_capture\open_latest_preview.ps1'
```

若使用自定义输出目录，添加 `-CaptureRoot '你的输出目录'`。脚本只打开已经生成的 SVG，不负责触发使能或采集。

## 现场验收

1. 核对重新编译的 CPU1 镜像与实际加载镜像，确认 Z 轴原状态、两组径向手动电流给定及保护动作适合自动切换。
2. 人工使能前确认采集器正在收包，记录 `capture_id`、`capture_start_tick`、`capture_window_samples`。
3. 窗口内确认 `capture_active=1`、`amb_enable_mask=3`。终止采样点后应出现 `capture_status=2`、`capture_active=0`、`amb_enable_mask=0`；CCS 只读观察 `control_flag.bit.xy1=0`、`control_flag.bit.xy2=0`、`amb_pair_toggle_request=0`、`amb_pair_toggle_applied=0`，Z 位应保持原值。
4. 再由操作者把 `amb_pair_toggle_request` 改为 1，确认两组径向位变为 1、新 `capture_id` 递增，且紧接着的新轮次不会漏触发。提前失能的轮次应标为中断而非完整。
5. 查看预览 SVG 与原始 CSV；核对 40,000 点、计数连续、PID 快照、单位及指标文件。
