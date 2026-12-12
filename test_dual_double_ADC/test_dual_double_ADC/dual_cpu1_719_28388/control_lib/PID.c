#include "PID.h"

void init_PID_controller(PID_controller *ctrl, float32_t kP, float32_t kI, float32_t kD,
                        float32_t u_b, float32_t l_b, float32_t Ts, float32_t f_c)
{
    ctrl->para.kP = kP;
    ctrl->para.kI = kI;
    ctrl->para.kD = kD;
    ctrl->para.u_b = u_b;
    if (l_b < u_b)
    {
        ctrl->para.l_b = l_b;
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
    ctrl->data.Fs = 1.0 / Ts;

    ctrl->lpf.f_c = f_c;
    ctrl->lpf.out_n_1 = 0;
    ctrl->lpf.out_n = 0; /* 两项微分滤波历史初始化一致。 */
}












