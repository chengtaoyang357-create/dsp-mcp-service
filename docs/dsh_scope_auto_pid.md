# DSH 模型分析自动预填 Scope 四轴 PID

## 当前数据链路

在 Scope 的“轴承状态 / PID / 采集”页输入指令，点击“让 DSH 分析最近完整采集并自动预填”：

1. 本机读取 `integration/bearing_capture/live_runs/` 中时间最新的 `_feedback.json`。最近一轮必须是完整、无缺失、四轴同时使能、正常结束，指标轮次和采集轮次一致，且包含 12 项 PID 采样快照。不会在最近一轮不完整时悄悄退回更旧的轮次。
2. 后台调用已安装的 DSH `headless` 一次性模式，使用同一个 `.dsh` 已保存账号。调用不打开新端口，不接收 UDP，不修改 DSH 网页会话。Scope 波形的 GUI 线程不会等待云模型。
3. 模型必须返回 `capture_id`、`host_epoch`、`capture_start_tick`、`rationale` 和完整的 `suggested_pid`。本机再次核对轮次、12 个有限数值及四轴 Kp/Ki 上下限。通过才预填 Scope 四轴表格，并在页内显示依据。
4. 模型预填仅改本机界面，不发使能、复位或 PID 命令。另设的[人工一键写入流程](./pid_one_click_write.md)在 Kp/Ki 上下限和 Linker 在线核对通过后允许操作者点击；模型拒绝、输出残缺、轮次不符或越界时，原有表格不被覆盖。

DSH 网页聊天本身没有向 Scope 发布模型回复的接口。当前无需在网页聊天里复制 JSON：在 Scope 页直接输入给模型的指令，点击上述按钮即可调用相同 DSH 模型并自动接收结果。网页聊天和 Scope 可同时打开。

## 第一次使用

只需在 [Kp/Ki 上下限](../integration/dsh/pid_proposal_policy.json) 中填写四轴各 Kp、Ki 的 `min` 与 `max`，共 16 个数值。无需填写其他策略字段或手动输入 12 项 PID 建议；Scope 已有默认指令，可让模型根据最近完整采集生成并预填。`null` 表示该范围尚未提供，真实写入仍禁用；不要根据源码默认值猜测范围。若缺少控制结构、参考/误差/输出等因果依据，模型可以返回 `insufficient_evidence`，Scope 会保持原表不变。

完成一轮采集并确认最新反馈后，关闭旧 Scope 窗口，在 PowerShell 中启动修改后的源码：

```powershell
Set-Location 'C:\Users\asus\dsp-mcp-service'
& .\.venv\Scripts\python.exe '.\source 1027.7z\Scope\show\Scope.py' --source mcp --api_url http://127.0.0.1:8765
```

在“轴承状态 / PID / 采集”页的“给 DSH 模型的本轮分析指令”中写明本轮希望分析的问题，再点击“让 DSH 分析最近完整采集并自动预填”。页内会显示轮次、是否成功预填及建议依据。按钮调用期间仍可正常查看波形。原有“从剪贴板预填”和“从本机 JSON 预填”可作为人工备用入口。

## 验证边界

### 断电离线演示

未接磁轴承电源时，[Kp/Ki 上下限](../integration/dsh/pid_proposal_policy.json) 的 `null` 可保持不变，先用[离线演示配置](../integration/dsh/pid_offline_demo_policy.json)测试模型回复、Scope 预填及模拟回读。演示数值是无量纲软件测试值，真实试验入口会拒绝该配置。

重新启动 Scope 后，在“轴承状态 / PID / 采集”页点击“断电离线演示：让 DSH 生成合成测试值并预填”。此按钮只向 DSH 提供 `capture_id=0`、12 项无量纲 1.0 和软件测试范围，要求返回 12 项 1.1。它不会读取实测轮次、连接 DSP 或发送 PID。表格和状态栏明确标注“离线合成测试值，非设备建议”。如需检查修改和回读，再点“离线模拟应用四轴建议并回读（不发送 DSP）”；本机内存中的四轴值会变成 1.1，关闭 Scope 后恢复源码默认值。可以先把任一表格值改成 `nan`，验证整批拒绝且原值不变。

真实轮次分析按钮需要四轴 Kp/Ki 上下限、完整采集反馈和模型有效回复。当前上下限仍为 `null`，真实设备批量写入按钮仍禁用；离线演示不能用来证明磁轴承参数已修改。填写范围后的操作见[一键写入说明](./pid_one_click_write.md)。

2026-11-15 已验证本机 Python→DSH→DeepSeek 实际返回 JSON；离线测试覆盖完整性、轮次、12 项校验、Kp/Ki 越界拒绝和 Scope 表格预填。当前 [Kp/Ki 上下限](../integration/dsh/pid_proposal_policy.json) 尚为 `null`，因此真实采集的数值建议与设备写入仍需填写范围后验收。模型建议需要人工审核，不代表已经写入 DSP。
