#ifndef AMB_CAPTURE_V2_H_
#define AMB_CAPTURE_V2_H_

#include <stdint.h>

typedef struct{ // 注释：本行继续当前表达式/初始化参数；它与相邻行共同构成完整语句。
    uint16_t xy1:1; // 注释：声明/初始化控制状态或数据变量：X1/Y1 径向位置环使能位。
    uint16_t xy2:1; // 注释：声明/初始化控制状态或数据变量：X2/Y2 径向位置环使能位。
    uint16_t z:1; // 注释：声明/初始化控制状态或数据变量：Z 轴位置环使能位。
} control_flag_bit_AMB; // 注释：本行继续当前表达式/初始化参数；它与相邻行共同构成完整语句。

typedef union { // 注释：本行继续当前表达式/初始化参数；它与相邻行共同构成完整语句。
    uint16_t all; // 注释：声明并初始化本地变量或控制器对象；本行给出数据类型和初值。
    control_flag_bit_AMB bit; // 注释：本行继续当前表达式/初始化参数；它与相邻行共同构成完整语句。
} control_flag_AMB; // 注释：本行继续当前表达式/初始化参数；它与相邻行共同构成完整语句。

extern volatile control_flag_AMB control_flag;

/* 在ISR入口锁存使能；采样完成后推进窗口；失能时统一复位已关闭组的位置PID历史。 */
uint16_t amb_capture_begin_isr(void);
uint16_t amb_capture_update_isr(uint32_t tick, uint16_t mask);

/* Use the existing EPWM_FREQUENCY in cpu1_basic.c to calculate this window. */
#define AMB_CAPTURE_SECONDS (2.0f)
#define AMB_CAPTURE_PROTOCOL_VERSION (2U)
#define AMB_CAPTURE_MASK_XY1 (1U)
#define AMB_CAPTURE_MASK_XY2 (2U)

/* CCS Expressions: observations only. Never write these to enable an axis. */
extern volatile uint16_t capture_active;
extern volatile uint16_t amb_enable_mask;
extern volatile uint16_t capture_status; /* 0 idle, 1 active, 2 complete, 3 interrupted */
extern volatile uint16_t capture_phase;  /* 0 same ISR, 1 staged */
extern volatile uint32_t capture_id;
extern volatile uint32_t capture_start_tick;
extern volatile uint32_t xy1_enable_tick;
extern volatile uint32_t xy2_enable_tick;
extern volatile uint32_t capture_window_samples;

/* CCS/Linker manual request counter. Change once to switch both radial
   position-loop bits together in the next ISR. On normal capture completion
   CPU1 resets request and applied to 0, so the next manual write of 1 starts
   another round. This does not switch power. */
extern volatile uint16_t amb_pair_toggle_request;
extern volatile uint16_t amb_pair_toggle_applied;

/* Call once before EPWM interrupts are enabled. Does not enable an axis. */
void amb_capture_init(uint32_t window_samples);

/* 仅在控制 ISR 内使用；mask 位0=XY1，位1=XY2。Z和电流PI不复位。 */
void amb_reset_radial_position_state(uint16_t disabled_mask);
extern volatile uint32_t amb_pid_reset_count;
extern volatile uint16_t amb_pid_reset_mask;

/* Call once per position-control ISR, after incrementing pwm_cnt. */
void amb_capture_on_isr(uint32_t pwm_tick, uint16_t sampled_radial_mask);

/* After CPU1 clears both radial loop bits on normal window completion,
   establish the disabled baseline for an immediate next enable edge. */
void amb_capture_radial_disabled_after_completion(void);

/* ISR原打包位置调用：原60字节 + 采集与PID字段集中维护。 */
void amb_capture_pack_fast_sample(void);

/* Call inside the existing ENET packet block, after the original 60 bytes. */
void amb_capture_pack_sample(void);

#endif
