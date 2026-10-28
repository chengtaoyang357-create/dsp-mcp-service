/*
 * ZCM.h
 *
 *  Created on: 2025年12月15日
 *      Author: LMJ
 *
 * H-Bridge
 */

#ifndef _ZCM_H_
#define _ZCM_H_


typedef struct {
    //Va两端为负脉冲，Vc两端为正脉冲（从1100开始）
    float Vap_A;
    float Vap_B;

    float Van_A;
    float Van_B;

    float Vcp_A;
    float Vcp_B;

    float Vcn_A;
    float Vcn_B;
} ZCMPWM_OUTPUT;

typedef struct {
    float V_a;
    float V_c;///输入量，两个差模占空比

    int Num;//扇区编号
    float Ts;
    float t1;//矢量1作用时间 1010 0101
    float t2;//矢量2作用时间 0110 1001
    float t3;//+CM矢量作用时间 0011
    float t0;//-CM矢量作用时间 1100
    float t_CM;//共模矢量作用的总时间

    //Va两端为负脉冲，Vc两端为正脉冲（从1100开始）
    float Vap_A;
    float Vap_B;

    float Van_A;
    float Van_B;

    float Vcp_A;
    float Vcp_B;

    float Vcn_A;
    float Vcn_B;

    //输出补偿相关
    float time_base_period;
    ZCMPWM_OUTPUT out; 
} ZCMPWM;

#define ZCMPWM_OUTPUT_DEFAULTS {0,0,0,0,0,0,0,0}

#define ZCMPWM_DEFAULTS {0,0,\
                        0,1.0,\
                        0,0,0,0,0,\
                        0,0,\
                        0,0,\
                        0,0,\
                        0,0,\
                        0,ZCMPWM_OUTPUT_DEFAULTS}

void ZCMV_CMP_Update(ZCMPWM *p);
#endif 
