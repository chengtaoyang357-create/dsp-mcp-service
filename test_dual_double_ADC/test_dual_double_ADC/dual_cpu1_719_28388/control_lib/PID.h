#ifndef __PID__H__
#define __PID__H__

#include <stdint.h>
#include "inc/hw_types.h"
#include "cpu.h"


typedef struct
{
    float32_t kP;
    float32_t kI;
    float32_t kD;
    float32_t u_b;
    float32_t l_b;
} PID_controller_para;

typedef struct
{
    float32_t ref;
    float32_t err_n;
    float32_t out;
    float32_t sigma_n;
    float32_t sigma_n_1;
    float32_t Ts;
    float32_t Fs;
} PID_controller_data;

typedef struct
{
    float32_t out_n_1;
    float32_t out_n;
    float32_t f_c;
} PID_controller_lpf;

typedef struct
{
    PID_controller_para para;
    PID_controller_data data;
    PID_controller_lpf lpf;
} PID_controller;

#define CAL_PID_CONTROLLER(ctrl, in) (ctrl).data.err_n = (ctrl).data.ref - (in);\
        if ((((ctrl).data.err_n) * ((ctrl).data.out) < 0) ||\
         (((ctrl).data.out < (ctrl).para.u_b) && ((ctrl).data.out > (ctrl).para.l_b)))\
        {\
            (ctrl).data.sigma_n = (ctrl).data.sigma_n_1 + \
            (ctrl).para.kI * (ctrl).data.err_n * (ctrl).data.Ts;\
        }\
        (ctrl).lpf.out_n_1 = (ctrl).lpf.out_n; \
        (ctrl).lpf.out_n = (ctrl).lpf.out_n_1 + \
                    (ctrl).data.Ts*6.28318530718*(ctrl).lpf.f_c*((ctrl).data.err_n - (ctrl).lpf.out_n_1);\
        (ctrl).data.out = (ctrl).data.err_n * (ctrl).para.kP + (ctrl).data.sigma_n +\
                    (ctrl).para.kD * (ctrl).data.Fs * ((ctrl).lpf.out_n - (ctrl).lpf.out_n_1);\
        (ctrl).data.out = __fsat((ctrl).data.out, (ctrl).para.u_b, (ctrl).para.l_b);\
        (ctrl).data.sigma_n_1 = (ctrl).data.sigma_n

// #define CAL_PID_CONTROLLER(ctrl, in) (ctrl).data.err_n = (ctrl).data.ref - (in);\
//         (ctrl).data.sigma_n = (ctrl).data.sigma_n_1 + \
//         (ctrl).para.kI * (ctrl).data.err_n * (ctrl).data.Ts;\
//         (ctrl).lpf.out_n_1 = (ctrl).lpf.out_n; \
//         (ctrl).lpf.out_n = (ctrl).lpf.out_n_1 + \
//                     (ctrl).data.Ts*6.28318530718*(ctrl).lpf.f_c*((ctrl).data.err_n - (ctrl).lpf.out_n_1);\
//         (ctrl).data.out = (ctrl).data.err_n * (ctrl).para.kP + (ctrl).data.sigma_n +\
//                     (ctrl).para.kD * (ctrl).data.Fs * ((ctrl).lpf.out_n - (ctrl).lpf.out_n_1);\
//         if ((ctrl).data.out < (ctrl).para.l_b)\
//         {\
//             (ctrl).data.out = (ctrl).para.l_b;\
//         }\
//         else if ((ctrl).data.out > (ctrl).para.u_b)\
//         {\
//             (ctrl).data.out = (ctrl).para.u_b;\
//         }\
//         else\
//         {\
//             (ctrl).data.sigma_n_1 = (ctrl).data.sigma_n;\
//         }
        

#define SET_PID_CONTROLLER(ctrl, n_kP, n_kI, n_kD) (ctrl).para.kP = n_kP;\
                                            (ctrl).para.kI = n_kI;\
                                            (ctrl).para.kD = n_kD



void init_PID_controller(PID_controller *ctrl, float32_t kP, float32_t kI, float32_t kD,
                        float32_t u_b, float32_t l_b, float32_t Ts, float32_t f_c);



#endif
