#ifndef __COORDINATE_TRANSFORM_H__
#define __COORDINATE_TRANSFORM_H__

#include <stdint.h>
#include "driverlib.h"

typedef struct
{
    float32_t cos_0;
    float32_t cos_1;
    float32_t cos_2;
    float32_t sin_0;
    float32_t sin_1;
    float32_t sin_2;
} Trig_value;

#define T_PI2_DIV_3 (2.09439510239f)
#define T_DIV_1_3 (0.333333333f)
#define T_DIV_2_3 (0.666666667f)


#define T_ABC_TO_DQ_MACRO(trig, ua, ub, uc, ud, uq) \
    ud = T_DIV_2_3 * (trig.cos_0 * ua + trig.cos_1 * ub + trig.cos_2 * uc);\
    uq = T_DIV_2_3 * (-1) * (trig.sin_0 * ua + trig.sin_1 * ub + trig.sin_2 * uc)

#define T_DQ_TO_ABC_MACRO(trig, ua, ub, uc, ud, uq) \
    ua = trig.cos_0 * ud - trig.sin_0 * uq;\
    ub = trig.cos_1 * ud - trig.sin_1 * uq;\
    uc = trig.cos_2 * ud - trig.sin_2 * uq

#define T_DQ_TO_ALPHA_BETA_MACRO(trig, ualpha, ubeta, ud, uq) \
    ualpha = trig.cos_0 * ud - trig.sin_0 * uq;\
    ubeta = trig.sin_0 * ud + trig.cos_0 * uq

#define CAL_TRIG_VALUE_MACRO(trig, rad) \
    trig.cos_0 = __cos(rad);\
    trig.cos_1 = __cos(rad - T_PI2_DIV_3);\
    trig.cos_2 = __cos(rad + T_PI2_DIV_3);\
    trig.sin_0 = __sin(rad);\
    trig.sin_1 = __sin(rad - T_PI2_DIV_3);\
    trig.sin_2 = __sin(rad + T_PI2_DIV_3)

#define CAL_TRIG_VALUE_PU_INPUT_MACRO(trig, pu) \
    trig.cos_0 = __cospuf32(pu);\
    trig.cos_1 = __cospuf32(pu - T_DIV_1_3);\
    trig.cos_2 = __cospuf32(pu + T_DIV_1_3);\
    trig.sin_0 = __sinpuf32(pu);\
    trig.sin_1 = __sinpuf32(pu - T_DIV_1_3);\
    trig.sin_2 = __sinpuf32(pu + T_DIV_1_3)


// #pragma FUNC_ALWAYS_INLINE (vda_spwm_phase_to_leg)
// void trans_abc_to_dq(Trig_value)

// all_id = DIV_2_3 * (cos_0 * all_i_inverter_a + cos_1 * all_i_inverter_b + cos_2 * all_i_inverter_c);
//     all_iq = DIV_2_3 * (-1) * (sin_0 * all_i_inverter_a + sin_1 * all_i_inverter_b  + sin_2 * all_i_inverter_c);

// ua1 = cos_0 * pi_id_all.data.out - sin_0 * pi_iq_all.data.out;
//     ub1 = cos_1 * pi_id_all.data.out - sin_1 * pi_iq_all.data.out;
//     uc1 = cos_2 * pi_id_all.data.out - sin_2 * pi_iq_all.data.out;









#endif
