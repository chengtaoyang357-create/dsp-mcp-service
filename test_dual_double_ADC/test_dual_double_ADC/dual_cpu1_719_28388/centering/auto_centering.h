#ifndef __AUTO_CENTERING_H__
#define __AUTO_CENTERING_H__


#include "stdint.h"
#include "inc/hw_types.h"

#include "board.h"
#include "runtime_timer.h"

// #include "auto_centering_map.h"

typedef struct
{
    float32_t *current_a_ref[5];
    float32_t *current_c_ref[5];
    float32_t *disp_feedback[10];
    float32_t *disp_offset[10];
    float32_t current_a_inj[5];
    float32_t current_c_inj[5];
    uint16_t axis_no:4;
    uint16_t step:4;
    uint16_t is_in_wait:1;
    uint16_t reserved:7;
} Auto_centering_controller;

void reset_auto_centering_axis(void);
uint16_t get_auto_centering_axis(void);
// void auto_centering(void);

void init_center_controller_current(
    float32_t *p_ia1, float32_t *p_ia2, float32_t *p_ia3, float32_t *p_ia4, float32_t *p_ia5,
    float32_t *p_ic1, float32_t *p_ic2, float32_t *p_ic3, float32_t *p_ic4, float32_t *p_ic5,
    float32_t ia1_inj, float32_t ia2_inj, float32_t ia3_inj, float32_t ia4_inj, float32_t ia5_inj,
    float32_t ic1_inj, float32_t ic2_inj, float32_t ic3_inj, float32_t ic4_inj, float32_t ic5_inj);
void init_center_controller_displacement(
    float32_t *p_disp_x1_1, float32_t *p_disp_x1_2,
    float32_t *p_disp_y1_1, float32_t *p_disp_y1_2,
    float32_t *p_disp_x2_1, float32_t *p_disp_x2_2,
    float32_t *p_disp_y2_1, float32_t *p_disp_y2_2,
    float32_t *p_disp_z_1, float32_t *p_disp_z_2,
    float32_t *p_disp_bias_x1_1, float32_t *p_disp_bias_x1_2,
    float32_t *p_disp_bias_y1_1, float32_t *p_disp_bias_y1_2,
    float32_t *p_disp_bias_x2_1, float32_t *p_disp_bias_x2_2,
    float32_t *p_disp_bias_y2_1, float32_t *p_disp_bias_y2_2,
    float32_t *p_disp_bias_z_1, float32_t *p_disp_bias_z_2);


void auto_centering(void);

#endif








