#ifndef __LOW_PASS_FILER_H__
#define __LOW_PASS_FILER_H__

#include <stdint.h>
#include "driverlib.h"

typedef struct
{
    float32_t a;
    float32_t y;
} Low_pass_filter;


#define CAL_LOW_PASS_FILTER_MACRO(lpf, x) (lpf.y = lpf.a * x + (1 - lpf.a) * lpf.y)


void init_low_pass_filter(Low_pass_filter *lpf, float32_t w_lpf, float32_t Ts);













#endif


