
#include "IQ.h"

void cal_current_phi(CURRENT_PHI *IQ, float32_t cur)
{
    float32_t I = 0, Q = 0;
    I = IQ->cos_phi * cur;
    Q = IQ->sin_phi * cur;
    float32_t LPF_I = 0, LPF_Q = 0;
    LPF_I = IQ->alpha * I + (1.0f - IQ->alpha) * IQ->last_I;
    LPF_Q = IQ->alpha * Q + (1.0f - IQ->alpha) * IQ->last_Q;
    IQ->Cur_phi = atan2f(LPF_Q, LPF_I);
    IQ->Cur_amp = sqrt(LPF_I * LPF_I + LPF_Q * LPF_Q) * 2.0;

    IQ->last_I = LPF_I;
    IQ->last_Q = LPF_Q;
}

void init_current_phi(CURRENT_PHI *IQ, float32_t alpha)
{
    IQ->alpha = alpha;
    IQ->cos_phi = 1.0;
    IQ->sin_phi = 0.0;
    IQ->last_I = 0.0;
    IQ->last_Q = 0.0;
}


