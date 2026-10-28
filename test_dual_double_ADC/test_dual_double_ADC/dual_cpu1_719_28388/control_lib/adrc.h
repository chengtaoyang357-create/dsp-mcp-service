/*
 * adrc.h
 *
 *  Created on: 2026锟斤拷4锟斤拷3锟斤拷
 *      Author: mange
 */

#ifndef ADRC_ADRC_H_
#define ADRC_ADRC_H_


#define MAX_ADRC_OUT (10.0)
#define MIN_ADRC_OUT (-MAX_ADRC_OUT)

typedef struct
{
    float kP;
    float kD;
    float b0;
    float beta1;
    float beta2;
    float beta3;
    float Ts;
    float fs;
} ADRC_para;

typedef struct
{
    float z1;
    float z2;
    float z3;
    float beta4_rate;
    float z4;
} ADRC_LESO;

typedef struct
{
    float ref_1;
    float out;
} ADRC_data;

typedef struct
{
    ADRC_para para;
    ADRC_LESO LESO;
    ADRC_data data;
} ADRC_controller;

#pragma FUNC_ALWAYS_INLINE(cal_ADRC_LESO)
static inline void cal_ADRC_LESO(ADRC_controller *adrc, float x, float i)
{
    float hat_err;
    hat_err = (x - adrc->LESO.z1);

//    LESO进行观测
    adrc->LESO.z4 += (adrc->LESO.beta4_rate * adrc->para.beta3 * adrc->para.beta3 * adrc->para.beta3 * hat_err) * adrc->para.Ts;
    adrc->LESO.z3 += (adrc->para.beta3 * adrc->para.beta3 * adrc->para.beta3 * hat_err + adrc->LESO.z4) * adrc->para.Ts;
    adrc->LESO.z2 += (3 * adrc->para.beta2 * adrc->para.beta2 * hat_err + \
                        adrc->para.b0 * i + adrc->LESO.z3) * adrc->para.Ts;
    adrc->LESO.z1 += (3 * adrc->para.beta1 * hat_err + adrc->LESO.z2) * adrc->para.Ts;

    adrc->LESO.z1 = __fsat(adrc->LESO.z1, 500e-6, -500e-6);

//    单观测器状态停止输出
//    adrc->data.out = 0;
}

#pragma FUNC_ALWAYS_INLINE(cal_ADRC_CL)
static inline void cal_ADRC_CL(ADRC_controller *adrc, float ref)
{
    float tmp_out, tmp_dot_ref;
    tmp_dot_ref = (ref - adrc->data.ref_1) * adrc->para.fs;
    adrc->data.ref_1 = ref;

    tmp_out = __divf32((adrc->para.kP * (ref - adrc->LESO.z1) \
            + adrc->para.kD * (tmp_dot_ref - adrc->LESO.z2)\
            - adrc->LESO.z3), adrc->para.b0);

    adrc->data.out = __fsat(tmp_out, MAX_ADRC_OUT, MIN_ADRC_OUT);
}


void init_ADRC(ADRC_controller *adrc, float wo, float wc, float d, float b0,
                                       float fs);



#endif /* ADRC_ADRC_H_ */
