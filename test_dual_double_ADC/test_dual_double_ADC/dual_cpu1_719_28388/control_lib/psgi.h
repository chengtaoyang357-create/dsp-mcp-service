#ifndef __PSGI_H__
#define __PSGI_H__

#include <stdint.h>
#include "inc/hw_types.h"

typedef struct
{
    // 输出
    float32_t y_0;

    // 状态空间方程状态量
    float32_t x1;
    float32_t x1b;
    float32_t x2;
    float32_t x2b;

} PSGI_controller_data;

typedef struct
{
    float32_t cos_phi;
    float32_t sin_phi;
    float32_t cos_Tsomega;
    float32_t sin_Tsomega;
    float32_t div_Ts2omega;
    float32_t div_Tsomega;
    float32_t div_2omega;

} PSGI_controller_triangle;

typedef struct
{
    float32_t omega;
    float32_t last_fre;
    float32_t last_delay_deg;
    float32_t Ts;
    float32_t fs;
    PSGI_controller_data data;
    PSGI_controller_triangle tri;

} PSGI_controller;


#pragma FUNC_ALWAYS_INLINE (cal_psgi)
static inline void cal_psgi(PSGI_controller *psgi, float32_t x)
{
    if (psgi->omega < 6)
    {
        psgi->data.y_0 = 0;
    }
    else
    {

        psgi->data.y_0 = psgi->tri.div_Ts2omega*( \
                        2*(1-psgi->tri.cos_Tsomega)*psgi->tri.sin_phi - \
                        (psgi->tri.sin_phi*(psgi->tri.cos_Tsomega-1)-psgi->tri.cos_phi*psgi->tri.sin_Tsomega) * \
                        (psgi->tri.cos_Tsomega-1) )*psgi->data.x1 + \
                    psgi->tri.div_Tsomega*( \
                        2*psgi->tri.sin_phi*(1-psgi->tri.cos_Tsomega) + psgi->tri.sin_Tsomega*psgi->tri.cos_phi - \
                        (psgi->tri.sin_phi*(psgi->tri.cos_Tsomega-1)-psgi->tri.cos_phi*psgi->tri.sin_Tsomega) * \
                        (psgi->tri.cos_Tsomega-1))*psgi->data.x2 - \
                    psgi->tri.div_2omega*( \
                    (psgi->tri.sin_phi*(psgi->tri.cos_Tsomega-1)-psgi->tri.cos_phi*psgi->tri.sin_Tsomega))*x;

        psgi->data.x1b = psgi->data.x1;
        psgi->data.x2b = psgi->data.x2;

        psgi->data.x1 = psgi->data.x1b + psgi->Ts*psgi->data.x2b;
        psgi->data.x2 = psgi->fs*2*(psgi->tri.cos_Tsomega-1)*psgi->data.x1b + \
                        (2*psgi->tri.cos_Tsomega-1)*psgi->data.x2b + \
                        psgi->Ts*x;


    }
    

}

#pragma FUNC_ALWAYS_INLINE (reset_psgi)
static inline reset_psgi(PSGI_controller *psgi)
{

    psgi->data.x1 = 0;
    psgi->data.x2 = 0;
    psgi->data.y_0 = 0;

}

#pragma FUNC_ALWAYS_INLINE (update_psgi_fre)
static inline update_psgi_fre(PSGI_controller *psgi, float32_t f)
{
    if (f != psgi->last_fre)
    {
        psgi->omega = 2.0f * 3.14159265358979f * f;
        // 使用二倍角公式计算保持数值稳定
        psgi->tri.cos_Tsomega = 1 - 2*__sinpuf32(psgi->Ts*f*0.5f)*__sinpuf32(psgi->Ts*f*0.5f);
        psgi->tri.sin_Tsomega = __sinpuf32(psgi->Ts*f);
        psgi->tri.div_2omega = __divf32(1, 2*psgi->omega);
        psgi->tri.div_Tsomega = psgi->tri.div_2omega * 2.0f * psgi->fs; //__divf32(1, psgi->Ts*psgi->omega);
        psgi->tri.div_Ts2omega = psgi->tri.div_Tsomega * psgi->fs;
        psgi->last_fre = f;
    }

    
}

#pragma FUNC_ALWAYS_INLINE (update_psgi_delay_deg)
static inline update_psgi_delay_deg(PSGI_controller *psgi, float32_t deg)
{
    if (deg != psgi->last_delay_deg)
    {
        psgi->tri.cos_phi = __cospuf32(deg * 0.00277777778f);
        psgi->tri.sin_phi = __sinpuf32(deg * 0.00277777778f);
        psgi->last_delay_deg = deg;
    }
}


void init_psgi_controller(PSGI_controller *psgi, float32_t fs);




#endif


