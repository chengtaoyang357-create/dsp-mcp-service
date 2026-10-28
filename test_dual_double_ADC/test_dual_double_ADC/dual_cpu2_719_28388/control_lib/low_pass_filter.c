#include "low_pass_filter.h"

void init_low_pass_filter(Low_pass_filter *lpf, float32_t w_lpf, float32_t Ts)
{
    lpf->y = 0;
    lpf->a = (w_lpf * Ts) / (1 + w_lpf * Ts);
}















