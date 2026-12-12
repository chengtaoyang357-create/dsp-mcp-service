# Scope 四轴 PID 一键写入与回读

## 数据通路

Scope 的“轴承状态 / PID / 采集”页从模型、JSON 或人工填入四轴 `Kp/Ki/Kd`，共 12 项。点击“一键写入四轴 PID 并逐项回读”并在确认框核对数值后，Scope 通过 `127.0.0.1:11038` 请求正在运行的 Linker。该本机接口由 Linker 进程提供；UDP 5530 仍只由 Linker 原接收线程绑定。MCP 和 DSH 不获得写入接口。

Linker 从当前加载的 CPU1 map 查找 `pid_kP/I/D_x1/y1/x2/y2` 与 `control_flag` 地址，按现有 32 位变量协议发送到 DSP；不会使用固定地址或新命令字。读取命令的 size 字段为 `0xAA20`，写入为 `0x0020`，应答在原 32 字节慢速区。每次写入的应答之后，Linker 另发一次读取命令，按地址、位宽、mask 和 float32 位模式核对。四轴 PID 在 ISR 中逐周期复制到位置控制器的参数成员。

## 写入前提

先关闭旧版 Linker 和 Scope，避免 UDP 5530 重复绑定；从项目根目录分别启动修改后的源码：

```powershell
Set-Location 'C:\Users\asus\dsp-mcp-service'
& .\.venv\Scripts\python.exe '.\source 1027.7z\Linker\recv\gui.py'
```

在另一个 PowerShell 窗口运行：

```powershell
Set-Location 'C:\Users\asus\dsp-mcp-service'
& .\.venv\Scripts\python.exe '.\source 1027.7z\Scope\show\Scope.py' --source mcp --api_url http://127.0.0.1:8765
```

可先只读查看 `Invoke-RestMethod http://127.0.0.1:11038/pid/status` 的 `ready` 和 `reason`；它不会向 DSP 发送变量命令。

1. 启动修改后的 Linker 和 Scope。Linker 当前配置应指向实际已加载 CPU1 固件对应的 map、四轴 PID 变量表和采集 v2 格式；本机接口状态要求已收到并解出 v2 数据。仅靠 map 文件不能自动证明它与芯片镜像相同，操作者必须在确认框再核对。
2. [策略文件](../integration/dsh/pid_proposal_policy.json)的`bounds`是后续调参范围；`initial_bounds`是12项独立回读全零时的首轮范围（四轴各Kp/Ki/Kd的min/max）。首轮范围不能借用后续范围。后续未配置Kd范围时保留旧行为，但仍校验有限数值及独立回读。`null`表示该阶段范围未提供，不能进入该阶段真实写入。离线演示配置不会用于真实写入。
3. 按现有流程先让 `control_flag.bit.xy1` 与 `.xy2` 均为 0，并由 Linker 当场读取确认。程序在**每一项写入前**重新读取 `control_flag`；只要任一径向位置环使能，就停止继续写入。
4. 完成一轮完整采集后，可使用 Scope 中已有的默认模型指令生成四轴 12 项建议并自动预填，无需手动给出 PID 数值。核对建议后点击按钮及确认框。Linker 先独立读取当前 12 项，再检查建议 Kp/Ki 范围，最后逐项写入和回读。

全部 12 项独立回读一致才报告成功，并在 Scope 中显示设备回读值和前后对比。任一写入、应答或独立回读失败时，停止后续写入；若仍能确认径向位置环失能，则尝试把所有已尝试项回退到本轮开始时的回读值并再次核对。若状态改变、断线或回退失败，报告不完整与具体项目，需人工核对 DSP 所有 PID。12 项是顺序写入，写入期间不能视为原子同时生效；不要在位置环运行中使用此流程。

## 当前状态

2026-12-09：后续四轴Kp/Ki范围已填写，Y2.Kp按操作者确认修正为-10～10；首轮`initial_bounds`仍待确认。当前连接提示与最近一次写入结果分开，12项逐项结果和回退情况由Linker持久保存，Scope重启可恢复。双次独立回读确认全零后可在已确认首轮范围内生成初始化候选；本轮离线验证不等于真实芯片写入验收。完整结果和启动步骤见[交付报告](./bench_tuning_fixes_20261209.md)。
