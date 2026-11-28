#ifndef AMB_CAPTURE_V2_H_
#define AMB_CAPTURE_V2_H_

#include <stdint.h>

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

/* Call once per position-control ISR, after incrementing pwm_cnt. */
void amb_capture_on_isr(uint32_t pwm_tick, uint16_t sampled_radial_mask);

/* After CPU1 clears both radial loop bits on normal window completion,
   establish the disabled baseline for an immediate next enable edge. */
void amb_capture_radial_disabled_after_completion(void);

/* Call inside the existing ENET packet block, after the original 60 bytes. */
void amb_capture_pack_sample(void);

#endif
