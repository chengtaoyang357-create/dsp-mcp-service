# CPU1 four-axis startup capture v2

## 2026-12-09 模块调用更新

最新时序、协议和人工验收见[联调交付报告](../../../../docs/bench_tuning_fixes_20261209.md)。主ISR入口调用`amb_capture_begin_isr()`锁存使能，位移采样及计数增加后调用`amb_capture_update_isr()`更新窗口，再调用`amb_capture_pack_fast_sample()`集中打包原60字节及采集/PID字段。底层`amb_capture_on_isr()`、`amb_capture_pack_sample()`留在模块内部调用；不要在主ISR再调用一遍。`control_flag`的原类型与定义迁入本模块，z位布局及控制语义保留，重建后须使用配套新map。

默认完整40000点后，按现有约定复位xy1/xy2、request及applied；没有清空PID历史，也不等于断功率。本轮主文件和模块编译及离线链接通过，没有自动烧录或操作台架。下文保留早期集成说明，调用位置以本节与当前源码为准。

This folder is CPU1 **source code**, compiled as part of the existing CCS project. It is not a standalone image to flash. Flash only a newly built, reviewed `cpu1.out` together with the matching CPU2/CM images required by the bench. Do not apply the older monolithic `integration/bearing_capture/dual_cpu1_capture.patch` on top of this integration; it implements the same feature a second time.

## Files and calls

- `amb_capture.h`: public interface, protocol constants and CCS Expressions globals.
- `amb_capture.c`: two-group enable edge/window state machine, manual pair request acknowledgement, and appended Ethernet sample fields. It does not write PWM, current references or PID gains.
- `../cpu1_basic.c`: contains only the call sites and a single ISR snapshot of the existing `control_flag.bit.xy1` and `.xy2` bits. The `z` bit and all existing control and protection branches remain in place.

The main function calls `amb_capture_init((uint32_t)(EPWM_FREQUENCY * AMB_CAPTURE_SECONDS))` immediately after `control_flag.all = 0`, before interrupts are enabled. With 20 kHz and the default 2.0 s this sets a 40,000-ISR-point window. Change `AMB_CAPTURE_SECONDS` in `amb_capture.h` if a different duration is approved, and use the same value in the host collector. `amb_pair_toggle_request` is an optional manual CCS/Linker request counter. At initialization the module copies its value to `amb_pair_toggle_applied`, so startup does not produce an enable request. A later value change is consumed once at ISR entry: both xy bits become 0 if both were 1, otherwise both become 1. The z bit is untouched. This selects position PID versus manual current reference; it does not prove power is off. The operator must use the bench procedure and verify `amb_pair_toggle_applied`, `amb_enable_mask`, and `capture_id` by readback. Never write `control_flag.all` for this action.

The position-control ISR first consumes any pair request and snapshots xy1/xy2 once, increments `pwm_cnt` on every ISR, calls `amb_capture_on_isr(pwm_cnt, sampled_radial_mask)` after measuring displacement, then calls `amb_capture_pack_sample()` **inside** the existing ENET packet block after the original 60-byte prefix. The same mask selects the existing xy1/xy2 PID branches later in that ISR. The first active record is displacement before the first position-PID calculation under the new enable state. A 0 value means the manual current-reference branch, not a power-off confirmation. Disabling either target group within the window marks it interrupted. The PID integrator and derivative history are not reset.

## Build and protocol gates

The existing `.cproject` has a root source entry, so CCS should discover `amb_capture.c`; confirm that the new source is compiled and that `amb_capture_init`/`amb_capture_pack_sample` appear in the new link map. The RAM map built on November 10 includes the capture module, while the FLASH map does not. Regenerate and inspect the selected CCS build after the November 15 changes. `amb_capture.c` checks the existing ENET layout at compile time: 8 records per packet, 90 16-bit words (180 bytes) per record, and one record per ISR. The original first 60 bytes are unchanged; appended v2 data uses bytes 60..137, with byte 136..137 holding protocol version 2. The 42 remaining bytes and 32-byte response tail are unchanged. The host Linker must load [`cpu1_capture_v2.formats.c`](../../../../integration/bearing_capture/cpu1_capture_v2.formats.c) only with this firmware.

The current workspace source calls `enet_init()` before ISR setup. It waits for CM to report initialization; if CM does not start, the control ISR and all telemetry may never run. The existing RAM image was built before the November 15 pair request change, and the existing FLASH image predates capture v2. Neither proves what was loaded on the board. Build and inspect a new image first. CCS compilation, ISR timing margin, exact 20 kHz rate, actual CM image and sensor µm calibration remain site acceptance checks.

To verify before manual enable: launch the existing Linker with matching v2 format, start the Python collector, then power the board while keeping both radial position loops disabled. Wait for `valid protocol-v2 samples received`; confirm the actual firmware/build identity separately. Only the operator should then use the established bench procedure to enable the loops. A complete 2 s round has `capture_active` for 40,000 consecutive ISR ticks and `complete=true`, `issues=[]` in the exported metrics. Two-stage enable is marked `staged` and starts the joint window at the second group edge.
