# GitHub 归档说明（2026-11-28）

本次归档分支：`archive/bearing-capture-pid-20261128`。保留当前磁轴承 DSP 采集、Linker 协议和变量读写、Scope 四轴 PID 界面、MCP 只读波形分析、DSH 接入、离线测试及相关说明。

归档的固件修改以 CPU1 工程源码、`bearing_capture_v2` 模块和 CM 协议开发副本为主。CCS 自动生成的对象文件、依赖文件、临时编译目录与实验采集输出没有作为本次改动提交。仓库历史中原本已追踪的构建产物可能仍存在；它们不能证明与本分支源码或芯片当前镜像一致。烧录前须由操作者在 CCS 中重新构建并核对工程、map 与镜像。

本次归档保存的是软件开发状态。离线假 DSP 的四轴 PID 写入及回读测试通过；真实芯片写入、使能与 2 秒采集仍需现场核对。当前 `integration/dsh/pid_proposal_policy.json` 中 Y2.Kp 的上下限同为 `-10`，真实写入前须确认该数值是否有意如此。

归档前离线测试分进程运行：除 Web 客户端外的 104 项通过，Web 客户端单独运行的 7 项通过。一次将全部测试放在同一进程运行时，后段在本机 ZeroMQ 接收后台线程与 Web 服务关闭阶段发生 Python 进程异常终止；该组合运行结果不能记为通过。测试没有向真实 DSP 发出命令。

本机的 `integration/bearing_capture/live_runs/`、`integration/bearing_capture/test_output/`、日志和 `.dsh/` 未上传。若需保存原始实验数据，应使用单独的受控数据存储，并标明采集轮次和校准依据。
