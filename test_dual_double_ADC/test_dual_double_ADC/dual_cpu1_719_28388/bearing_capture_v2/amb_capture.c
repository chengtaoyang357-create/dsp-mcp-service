#include "amb_capture.h"
#include "enet_config.h"
#include "enet_pack.h"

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
static uint16_t previous_radial_mask = 0;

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
    previous_radial_mask = 0U;
    amb_enable_mask = 0U;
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
