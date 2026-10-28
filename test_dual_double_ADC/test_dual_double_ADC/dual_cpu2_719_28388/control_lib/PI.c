#include "PI.h"


void init_PI_controller(PI_controller *ctrl, float32_t kP, float32_t kI, float32_t input_ub, float32_t input_lb,
                        float32_t output_ub, float32_t output_lb, float32_t Ts)
{
    ctrl->para.kP = kP;
    ctrl->para.kI = kI;
    ctrl->para.output_u_b = output_ub;
    if (output_lb < output_ub)
    {
        ctrl->para.output_l_b = output_lb;
    }
    else
    {
        ESTOP0;
    }

    ctrl->para.input_u_b = input_ub;
    if (input_lb < input_ub)
    {
        ctrl->para.input_l_b = input_lb;
    }
    else
    {
        ESTOP0;
    }

    ctrl->data.out = 0;
    ctrl->data.ref = 0;
    ctrl->data.err_n = 0;
    ctrl->data.sigma_n = 0;
    ctrl->data.sigma_n_1 = 0;

    ctrl->data.Ts = Ts;
}



















