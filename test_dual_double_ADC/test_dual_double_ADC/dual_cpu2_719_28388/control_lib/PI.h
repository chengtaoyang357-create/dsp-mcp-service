#ifndef __PI__H__
#define __PI__H__

#include <stdint.h>
#include "inc/hw_types.h"
#include "cpu.h"

typedef struct
{
    float32_t kP;
    float32_t kI;
    float32_t output_u_b;
    float32_t output_l_b;
    float32_t input_u_b;
    float32_t input_l_b;
} PI_controller_para;

typedef struct
{
    float32_t ref;
    float32_t err_n;
    float32_t out;
    float32_t sigma_n;
    float32_t sigma_n_1;
    float32_t Ts;
} PI_controller_data;

typedef struct
{
    PI_controller_para para;
    PI_controller_data data;
} PI_controller;

#define CAL_PI_CONTROLLER(ctrl, in) (ctrl).data.ref = __fsat((ctrl).data.ref, (ctrl).para.input_u_b, (ctrl).para.input_l_b);\
        (ctrl).data.err_n = (ctrl).data.ref - (in);\
        if ((((ctrl).data.err_n) * ((ctrl).data.out) < 0) ||\
         (((ctrl).data.out < (ctrl).para.output_u_b) && ((ctrl).data.out > (ctrl).para.output_l_b)))\
        {\
            (ctrl).data.sigma_n = (ctrl).data.sigma_n_1 + \
            (ctrl).para.kI * (ctrl).data.err_n * (ctrl).data.Ts;\
        }\
        (ctrl).data.out = (ctrl).data.err_n * (ctrl).para.kP + (ctrl).data.sigma_n;\
        (ctrl).data.out = __fsat((ctrl).data.out, (ctrl).para.output_u_b, (ctrl).para.output_l_b);\
        (ctrl).data.sigma_n_1 = (ctrl).data.sigma_n

#define SET_PI_CONTROLLER(ctrl, n_kP, n_kI) (ctrl).para.kP = n_kP;\
                                            (ctrl).para.kI = n_kI

#define RESET_PI_CONTROLLER(ctrl) (ctrl).data.out = 0;\
                                  (ctrl).data.ref = 0;\
                                  (ctrl).data.err_n = 0;\
                                  (ctrl).data.sigma_n = 0;\
                                  (ctrl).data.sigma_n_1 = 0


void init_PI_controller(PI_controller *ctrl, float32_t kP, float32_t kI, float32_t input_ub, float32_t input_lb,
                        float32_t output_ub, float32_t output_lb, float32_t Ts);


#endif





