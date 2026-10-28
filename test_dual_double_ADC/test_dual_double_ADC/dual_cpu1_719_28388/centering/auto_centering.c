#include "auto_centering.h"


Auto_centering_controller auto_centering_controller = {{NULL},
                                                    {NULL},
                                                    {NULL},
                                                    {NULL},
                                                    {0},
                                                    {0},
                                                    0,
                                                    0,
                                                    0,
                                                    0};

uint16_t get_auto_centering_axis(void)
{
    return (auto_centering_controller.axis_no + 1);
}

void reset_auto_centering_axis(void)
{
    auto_centering_controller.axis_no = 0;
    auto_centering_controller.is_in_wait = 0;
}

void init_center_controller_current(
    float32_t *p_ia1, float32_t *p_ia2, float32_t *p_ia3, float32_t *p_ia4, float32_t *p_ia5,
    float32_t *p_ic1, float32_t *p_ic2, float32_t *p_ic3, float32_t *p_ic4, float32_t *p_ic5,
    float32_t ia1_inj, float32_t ia2_inj, float32_t ia3_inj, float32_t ia4_inj, float32_t ia5_inj,
    float32_t ic1_inj, float32_t ic2_inj, float32_t ic3_inj, float32_t ic4_inj, float32_t ic5_inj)
{
    auto_centering_controller.current_a_ref[0] = p_ia1;
    auto_centering_controller.current_a_ref[1] = p_ia2;
    auto_centering_controller.current_a_ref[2] = p_ia3;
    auto_centering_controller.current_a_ref[3] = p_ia4;
    auto_centering_controller.current_a_ref[4] = p_ia5;

    auto_centering_controller.current_c_ref[0] = p_ic1;
    auto_centering_controller.current_c_ref[1] = p_ic2;
    auto_centering_controller.current_c_ref[2] = p_ic3;
    auto_centering_controller.current_c_ref[3] = p_ic4;
    auto_centering_controller.current_c_ref[4] = p_ic5;

    auto_centering_controller.current_a_inj[0] = ia1_inj;
    auto_centering_controller.current_a_inj[1] = ia2_inj;
    auto_centering_controller.current_a_inj[2] = ia3_inj;
    auto_centering_controller.current_a_inj[3] = ia4_inj;
    auto_centering_controller.current_a_inj[4] = ia5_inj;

    auto_centering_controller.current_c_inj[0] = ic1_inj;
    auto_centering_controller.current_c_inj[1] = ic2_inj;
    auto_centering_controller.current_c_inj[2] = ic3_inj;
    auto_centering_controller.current_c_inj[3] = ic4_inj;
    auto_centering_controller.current_c_inj[4] = ic5_inj;

    auto_centering_controller.is_in_wait = 0;
    auto_centering_controller.step = 0;
    auto_centering_controller.axis_no = 0;
    auto_centering_controller.reserved = 0;
}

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
    float32_t *p_disp_bias_z_1, float32_t *p_disp_bias_z_2)
{
    auto_centering_controller.disp_feedback[0] = p_disp_x1_1;
    auto_centering_controller.disp_feedback[1] = p_disp_x1_2;
    auto_centering_controller.disp_feedback[2] = p_disp_y1_1;
    auto_centering_controller.disp_feedback[3] = p_disp_y1_2;
    auto_centering_controller.disp_feedback[4] = p_disp_x2_1;
    auto_centering_controller.disp_feedback[5] = p_disp_x2_2;
    auto_centering_controller.disp_feedback[6] = p_disp_y2_1;
    auto_centering_controller.disp_feedback[7] = p_disp_y2_2;
    auto_centering_controller.disp_feedback[8] = p_disp_z_1;
    auto_centering_controller.disp_feedback[9] = p_disp_z_2;

    auto_centering_controller.disp_offset[0] = p_disp_bias_x1_1;
    auto_centering_controller.disp_offset[1] = p_disp_bias_x1_2;
    auto_centering_controller.disp_offset[2] = p_disp_bias_y1_1;
    auto_centering_controller.disp_offset[3] = p_disp_bias_y1_2;
    auto_centering_controller.disp_offset[4] = p_disp_bias_x2_1;
    auto_centering_controller.disp_offset[5] = p_disp_bias_x2_2;
    auto_centering_controller.disp_offset[6] = p_disp_bias_y2_1;
    auto_centering_controller.disp_offset[7] = p_disp_bias_y2_2;
    auto_centering_controller.disp_offset[8] = p_disp_bias_z_1;
    auto_centering_controller.disp_offset[9] = p_disp_bias_z_2;
}

void auto_centering(void)
{
    static float32_t disp_stored_1, disp_stored_2;
    static uint32_t current_time = 0;

    if (auto_centering_controller.is_in_wait != 0)
    {
        if ((current_time - get_runtime_countdown_ms()) > 1500)
        {
            auto_centering_controller.is_in_wait = 0;
        }
        return;
    }

    if (auto_centering_controller.axis_no >= 5)
    {
        return;
    }
    
    if (auto_centering_controller.step == 0)
    {
        *(auto_centering_controller.current_a_ref[auto_centering_controller.axis_no]) = \
                    auto_centering_controller.current_a_inj[auto_centering_controller.axis_no];
        *(auto_centering_controller.current_c_ref[auto_centering_controller.axis_no]) = 0;
    }
    else if (auto_centering_controller.step == 1)
    {
        if (auto_centering_controller.disp_feedback[auto_centering_controller.axis_no*2] != NULL)
        {
            disp_stored_1 = *(auto_centering_controller.disp_feedback[auto_centering_controller.axis_no*2]);
        }
        
        if (auto_centering_controller.disp_feedback[auto_centering_controller.axis_no*2 + 1] != NULL)
        {
            disp_stored_2 = *(auto_centering_controller.disp_feedback[auto_centering_controller.axis_no*2 + 1]);
        }
        *(auto_centering_controller.current_a_ref[auto_centering_controller.axis_no]) = 0;
        *(auto_centering_controller.current_c_ref[auto_centering_controller.axis_no]) = 0;
    }
    else if (auto_centering_controller.step == 2)
    {
        *(auto_centering_controller.current_a_ref[auto_centering_controller.axis_no]) = 0;
        *(auto_centering_controller.current_c_ref[auto_centering_controller.axis_no]) = \
                    auto_centering_controller.current_c_inj[auto_centering_controller.axis_no];
    }
    else if (auto_centering_controller.step == 3)
    {
        float32_t disp_err_for_check = 10000;
        uint16_t is_centered = 1;
        if (auto_centering_controller.disp_feedback[auto_centering_controller.axis_no*2] != NULL)
        {
            disp_err_for_check = (disp_stored_1 + \
                    *(auto_centering_controller.disp_feedback[auto_centering_controller.axis_no*2]));
            if (disp_err_for_check > 10 || disp_err_for_check < -10)
            {
                is_centered = 0;
                *(auto_centering_controller.disp_offset[auto_centering_controller.axis_no*2]) -= \
                                                                            disp_err_for_check*0.5;
            }
        }
        
        if (auto_centering_controller.disp_feedback[auto_centering_controller.axis_no*2 + 1] != NULL)
        {
            disp_err_for_check = (disp_stored_2 + \
                    *(auto_centering_controller.disp_feedback[auto_centering_controller.axis_no*2 + 1]));
            if (disp_err_for_check > 10 || disp_err_for_check < -10)
            {
                is_centered = 0;
                *(auto_centering_controller.disp_offset[auto_centering_controller.axis_no*2 + 1]) -= \
                                                                                disp_err_for_check*0.5;
            }
        }

        *(auto_centering_controller.current_a_ref[auto_centering_controller.axis_no]) = 0;
        *(auto_centering_controller.current_c_ref[auto_centering_controller.axis_no]) = 0;

        if (is_centered != 0)
        {
            auto_centering_controller.axis_no++;
        }

    }

    current_time = get_runtime_countdown_ms();
    auto_centering_controller.is_in_wait = 1;
    auto_centering_controller.step = (auto_centering_controller.step + 1) % 4;


}











