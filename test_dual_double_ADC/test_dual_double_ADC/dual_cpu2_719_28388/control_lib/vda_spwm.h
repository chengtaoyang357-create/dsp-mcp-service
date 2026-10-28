#ifndef __VDA_SPWM_H__
#define __VDA_SPWM_H__


#pragma FUNC_ALWAYS_INLINE (vda_spwm_phase_to_leg)
static inline void vda_spwm_phase_to_leg(float32_t ua, float32_t ub, float32_t uc, 
    float32_t *u1, float32_t *u2, float32_t *u3)
{
    // 输出映射到0-1区间便于直接进行pwm分配
    static float32_t tmp_min, tmp_max, tmp_ubias;

    tmp_max = __fmax(__fmax(ua, ub), uc);
    tmp_min = __fmin(__fmin(ua, ub), uc);
    tmp_ubias = (tmp_max + tmp_min) * 0.5;

    (*u1) = (ua - tmp_ubias + 1) * 0.5;
    (*u2) = (ub - tmp_ubias + 1) * 0.5;
    (*u3) = (uc - tmp_ubias + 1) * 0.5;

}










#endif
