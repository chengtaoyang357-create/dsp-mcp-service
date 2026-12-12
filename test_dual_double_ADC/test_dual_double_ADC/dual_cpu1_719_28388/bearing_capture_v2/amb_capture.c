#include "amb_capture.h"
#include "PID.h"
#include "enet_lib.h"
#include "enet_config.h"
#include "enet_pack.h"

/* 原协议的全部高速字段仍读取原全局量；只集中打包位置，不增加收发器。 */
extern uint32_t pwm_cnt;
extern float32_t rotor_speed_hz, fake_sine, fake_out, psgi_out;
extern float32_t i_c_x1, i_c_y1, i_c_x2, i_c_y2, i_c_z;
extern float32_t disp_x1, disp_y1, disp_x2, disp_y2, disp_z;

/* Protocol v2 retains 8 x 180 fast bytes and the existing 32-byte response. */
#if ENET_SINGLE_PACK_SAMPLE_NUM != 8 || ENET_SINGLE_SAMPLE_OFFSET != 90 || ENET_DOWN_SAMPLE != 1
#error Bearing capture v2 requires 8 records x 180 bytes at every control ISR
#endif

/* Existing CPU1 position gains: packed before SET_PID_CONTROLLER in the ISR. */
extern float32_t pid_kP_x1, pid_kI_x1, pid_kD_x1;
extern float32_t pid_kP_y1, pid_kI_y1, pid_kD_y1;
extern float32_t pid_kP_x2, pid_kI_x2, pid_kD_x2;
extern float32_t pid_kP_y2, pid_kI_y2, pid_kD_y2;

volatile uint16_t capture_active = 0;
volatile uint16_t amb_enable_mask = 0;
volatile uint16_t capture_status = 0;
volatile uint16_t capture_phase = 0;
volatile uint32_t capture_id = 0;
volatile uint32_t capture_start_tick = 0;
volatile uint32_t xy1_enable_tick = 0;
volatile uint32_t xy2_enable_tick = 0;
volatile uint32_t capture_window_samples = 0;
volatile uint16_t amb_pair_toggle_request = 0;
volatile uint16_t amb_pair_toggle_applied = 0;
volatile control_flag_AMB control_flag;
static uint16_t previous_radial_mask = 0;

extern PID_controller pid_x1, pid_y1, pid_x2, pid_y2;
volatile uint32_t amb_pid_reset_count = 0;
volatile uint16_t amb_pid_reset_mask = 0;

static void reset_position_state(PID_controller *ctrl)
{
    /* 只清动态状态，保留增益、参考值、限幅、采样周期及滤波截止频率。
       微分历史从零开始；下次使能首拍仍按原微分公式计算，不假定无冲击。 */
    ctrl->data.sigma_n = 0;
    ctrl->data.sigma_n_1 = 0;
    ctrl->data.err_n = 0;
    ctrl->data.out = 0;
    ctrl->lpf.out_n = 0;
    ctrl->lpf.out_n_1 = 0;
}

void amb_reset_radial_position_state(uint16_t disabled_mask)
{
    /* 两条失能路径共用本函数；仅复位刚失能的组，不干扰仍使能的另一组。 */
    disabled_mask &= AMB_CAPTURE_MASK_XY1 | AMB_CAPTURE_MASK_XY2;
    if (!disabled_mask) return;
    if (disabled_mask & AMB_CAPTURE_MASK_XY1)
    {
        reset_position_state(&pid_x1);
        reset_position_state(&pid_y1);
    }
    if (disabled_mask & AMB_CAPTURE_MASK_XY2)
    {
        reset_position_state(&pid_x2);
        reset_position_state(&pid_y2);
    }
    amb_pid_reset_mask = disabled_mask;
    amb_pid_reset_count++;
}

void amb_capture_init(uint32_t window_samples)
{
    capture_active = 0;
    amb_enable_mask = 0;
    capture_status = 0;
    capture_phase = 0;
    capture_id = 0;
    capture_start_tick = 0;
    xy1_enable_tick = 0;
    xy2_enable_tick = 0;
    capture_window_samples = window_samples;
    previous_radial_mask = 0;
    /* A value written before initialization is a baseline, not a command. */
    amb_pair_toggle_applied = amb_pair_toggle_request;
}

void amb_capture_on_isr(uint32_t pwm_tick, uint16_t sampled_radial_mask)
{
    sampled_radial_mask &= (AMB_CAPTURE_MASK_XY1 | AMB_CAPTURE_MASK_XY2);
    amb_reset_radial_position_state(previous_radial_mask & ~sampled_radial_mask);
    amb_enable_mask = sampled_radial_mask;

    if ((sampled_radial_mask & AMB_CAPTURE_MASK_XY1) &&
        !(previous_radial_mask & AMB_CAPTURE_MASK_XY1))
        xy1_enable_tick = pwm_tick;
    if ((sampled_radial_mask & AMB_CAPTURE_MASK_XY2) &&
        !(previous_radial_mask & AMB_CAPTURE_MASK_XY2))
        xy2_enable_tick = pwm_tick;

    if (capture_active)
    {
        if (sampled_radial_mask != (AMB_CAPTURE_MASK_XY1 | AMB_CAPTURE_MASK_XY2))
        {
            capture_active = 0;
            capture_status = 3;
        }
        else if ((uint32_t)(pwm_tick - capture_start_tick) >= capture_window_samples)
        {
            capture_active = 0;
            capture_status = 2;
        }
    }

    if (capture_window_samples != 0U && !capture_active &&
        sampled_radial_mask == (AMB_CAPTURE_MASK_XY1 | AMB_CAPTURE_MASK_XY2) &&
        previous_radial_mask != (AMB_CAPTURE_MASK_XY1 | AMB_CAPTURE_MASK_XY2))
    {
        capture_id += 1U;
        if (capture_id == 0U)
            capture_id = 1U;
        capture_start_tick = pwm_tick;
        capture_phase = (xy1_enable_tick == xy2_enable_tick) ? 0U : 1U;
        capture_status = 1;
        capture_active = 1;
    }
    previous_radial_mask = sampled_radial_mask;
}

void amb_capture_radial_disabled_after_completion(void)
{
    amb_reset_radial_position_state(AMB_CAPTURE_MASK_XY1 | AMB_CAPTURE_MASK_XY2);
    previous_radial_mask = 0U;
    amb_enable_mask = 0U;
}

/* 人工请求只在ISR处理一次；不覆盖整个control_flag.all，保留Z位。 */
uint16_t amb_capture_begin_isr(void)
{
    const uint16_t pair_request = amb_pair_toggle_request; // 注释：声明/初始化控制状态或数据变量：上位机/调试端请求翻转两组径向使能的握手变量。
    if (pair_request != amb_pair_toggle_applied) // 注释：判断ISR 已响应的请求值，用于避免每周期重复翻转是否满足括号条件；成立才执行下方代码。
    { // 注释：开启当前函数、循环或条件分支的代码块。
        /* One manual request changes both existing radial position-loop bits.
           A mixed state is normalized to both enabled; z is untouched. */
        const uint16_t both_enabled = control_flag.bit.xy1 && control_flag.bit.xy2; // 注释：声明/初始化控制状态或数据变量：位置环模式选择状态：xy1、xy2、z 分别选择位置 PID 或手动电流参考；X1/Y1 径向位置环使能位；X2/Y2 径向位置环使能位。
        control_flag.bit.xy1 = both_enabled ? 0U : 1U; // 注释：更新X1/Y1 径向位置环使能位；通过 = 运算应用右侧表达式。
        control_flag.bit.xy2 = both_enabled ? 0U : 1U; // 注释：更新X2/Y2 径向位置环使能位；通过 = 运算应用右侧表达式。
        amb_pair_toggle_applied = pair_request; // 注释：更新ISR 已响应的请求值，用于避免每周期重复翻转；通过 = 运算应用右侧表达式。
    } // 注释：结束当前函数、循环或条件分支的代码块。
    uint16_t sampled_radial_mask = (control_flag.bit.xy1 ? AMB_CAPTURE_MASK_XY1 : 0U) | // 注释：声明/初始化控制状态或数据变量：在本 ISR 入口锁存的径向使能快照；位置环模式选择状态：xy1、xy2、z 分别选择位置 PID 或手动电流参考；X1/Y1 径向位置环使能位。
                                   (control_flag.bit.xy2 ? AMB_CAPTURE_MASK_XY2 : 0U); // 注释：本行继续当前表达式/初始化参数；它与相邻行共同构成完整语句。

    return sampled_radial_mask;
}

/* t=0位移在首次位置控制计算之前；完成窗口后按现有约定关闭径向位置环。 */
uint16_t amb_capture_update_isr(uint32_t tick, uint16_t sampled_radial_mask)
{
    const uint16_t capture_was_active = capture_active;
    amb_capture_on_isr(tick, sampled_radial_mask); // 注释：用本周期使能快照推进采集状态机。
    if (capture_was_active && !capture_active && capture_status == 2U) // 注释：判断当前是否处于采集窗口、采集状态：空闲、进行中、完成或中断是否满足括号条件；成立才执行下方代码。
    { // 注释：开启当前函数、循环或条件分支的代码块。
        /* The 2 s window ended. Disable only the two radial position loops.
           The existing manual-current and protection paths remain unchanged;
           this does not turn off the power stage. PID history is reset below. */
        control_flag.bit.xy1 = 0U; // 注释：更新X1/Y1 径向位置环使能位；通过 = 运算应用右侧表达式。
        control_flag.bit.xy2 = 0U; // 注释：更新X2/Y2 径向位置环使能位；通过 = 运算应用右侧表达式。
        /* Reset both sides of the manual request handshake together.
           Clearing only request would toggle the loops back on next ISR. */
        amb_pair_toggle_request = 0U; // 注释：更新上位机/调试端请求翻转两组径向使能的握手变量；通过 = 运算应用右侧表达式。
        amb_pair_toggle_applied = 0U; // 注释：更新ISR 已响应的请求值，用于避免每周期重复翻转；通过 = 运算应用右侧表达式。
        amb_capture_radial_disabled_after_completion(); // 注释：调用 amb_capture_radial_disabled_after_completion 函数/宏，参数说明该操作作用的对象和值。
        sampled_radial_mask = 0U; // 注释：更新在本 ISR 入口锁存的径向使能快照；通过 = 运算应用右侧表达式。
    } // 注释：结束当前函数、循环或条件分支的代码块。
    return sampled_radial_mask;
}

/* 每条仍预留180字节，使用138字节；沿用原打包函数和校验和。 */
void amb_capture_pack_fast_sample(void)
{
    ENET_WRITE_TX_BUFFER_INSIDE_TOP_MACRO; // 注释：执行以太网高速数据缓冲区/发送流程中的宏步骤。
    // 以下这些内容大约需占用20kHz开关周期的25%
    dump_u32_into_buffer(pwm_cnt); // 注释：把本周期计数值写入样本，作为 DSP 采样时间轴。
    dump_f32_into_buffer(rotor_speed_hz); // 注释：按协议顺序写入转速反馈字段。
    dump_f32_into_buffer(fake_sine); // 注释：写入测试正弦信号字段，供上位机观察。
    dump_f32_into_buffer(fake_out); // 注释：写入测试合成输出字段。
    dump_f32_into_buffer(psgi_out); // 注释：写入 PSGI 补偿输出字段。
    dump_f32_into_buffer(i_c_x1); // 注释：写入 X1 两侧线圈电流差信号。
    dump_f32_into_buffer(i_c_y1); // 注释：写入 Y1 两侧线圈电流差信号。
    dump_f32_into_buffer(i_c_x2); // 注释：写入 X2 两侧线圈电流差信号。
    dump_f32_into_buffer(i_c_y2); // 注释：写入 Y2 两侧线圈电流差信号。
    dump_f32_into_buffer(i_c_z); // 注释：写入 Z 两侧线圈电流差信号。
    dump_f32_into_buffer(disp_x1); // 注释：写入 X1 位移反馈字段。
    dump_f32_into_buffer(disp_y1); // 注释：写入 Y1 位移反馈字段。
    dump_f32_into_buffer(disp_x2); // 注释：写入 X2 位移反馈字段。
    dump_f32_into_buffer(disp_y2); // 注释：写入 Y2 位移反馈字段。
    dump_f32_into_buffer(disp_z); // 注释：写入 Z 位移反馈字段。
    amb_capture_pack_sample(); // 注释：把采集元数据和 PID 增益写入当前记录。

    ENET_WRITE_TX_BUFFER_INSIDE_BOTTOM_MACRO; // 注释：执行以太网高速数据缓冲区/发送流程中的宏步骤。
}

void amb_capture_pack_sample(void)
{
    /* Offsets 0..59 remain in cpu1_basic.c. All writes use the original
       packer and checksum. Used bytes per 180-byte record: 138. */
    dump_u32_into_buffer(capture_id);           /* 60..63 */
    dump_u32_into_buffer(capture_start_tick);   /* 64..67 */
    dump_u16_into_buffer(capture_active);       /* 68..69 */
    dump_u16_into_buffer(amb_enable_mask);      /* 70..71 */
    dump_u32_into_buffer(xy1_enable_tick);      /* 72..75 */
    dump_u32_into_buffer(xy2_enable_tick);      /* 76..79 */
    dump_u16_into_buffer(capture_status);       /* 80..81 */
    dump_u16_into_buffer(capture_phase);        /* 82..83 */
    dump_u32_into_buffer(capture_window_samples); /* 84..87 */
    dump_f32_into_buffer(pid_kP_x1); dump_f32_into_buffer(pid_kI_x1); dump_f32_into_buffer(pid_kD_x1);
    dump_f32_into_buffer(pid_kP_y1); dump_f32_into_buffer(pid_kI_y1); dump_f32_into_buffer(pid_kD_y1);
    dump_f32_into_buffer(pid_kP_x2); dump_f32_into_buffer(pid_kI_x2); dump_f32_into_buffer(pid_kD_x2);
    dump_f32_into_buffer(pid_kP_y2); dump_f32_into_buffer(pid_kI_y2); dump_f32_into_buffer(pid_kD_y2);
    dump_u16_into_buffer(AMB_CAPTURE_PROTOCOL_VERSION); /* 136..137 */
}
