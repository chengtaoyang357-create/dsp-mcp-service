/*
 * ZCM.c
 *
 *  Created on: 2025年12月15日
 *      Author: LMJ
 *
 * H-Bridge
 */


#include "zcm.h"


//510ns  56+19=75ns 56+166=222ns(44.4)
int dead_comp=102,rise_comp=15,fall_comp=44;

void ZCMV_CMP_Update(ZCMPWM *p) {
    // 确定扇区，扇区由象限对角线分隔
    // 1001<->1010
    if (p->V_a >= 0 && p->V_a >= p->V_c && p->V_a >= -p->V_c) {
        p->Num = 1;
    }
    // 1010<->0110
    else if (p->V_c >= 0 && p->V_c >= p->V_a && p->V_c >= -p->V_a) {
        p->Num = 2;
    }
    // 0110<->0101
    else if (p->V_a < 0 && -p->V_a >= p->V_c && -p->V_a >= -p->V_c) {
        p->Num = 3;
    }
    // 0101<->1001
    else {
        p->Num = 4;
    }

    switch (p->Num) {
    case 1:
    // 扇区1:1010<->1001
    // PWM:1100->1010->0011->1001->1100
    // Vap ‾‾‾‾‾‾|___|‾‾‾‾‾‾ 11011
    // Van ‾‾‾|_________|‾‾‾ 10001
    // Vcp ___|‾‾‾‾‾‾|______ 01100
    // Vcn ______|‾‾‾‾‾‾|___ 00110
    //     t0/2 t1 t3 t2 t0/2

    //计算时间
        p->t1=(p->V_a+p->V_c)*0.5;
        p->t2=(p->V_a-p->V_c)*0.5;

        p->t_CM=1-p->t1-p->t2;
        p->t0=p->t_CM*0.5;
        p->t3=p->t_CM*0.5;

    //分配时间
        p->Vap_A=p->t0*0.5+p->t1;
        p->Vap_B=p->Vap_A+p->t3;

        p->Van_A=p->t0*0.5;
        p->Van_B=p->Van_A+p->t1+p->t3+p->t2;

        p->Vcp_A=p->t0*0.5;
        p->Vcp_B=p->Vcp_A+p->t1+p->t3;

        p->Vcn_A=p->t0*0.5+p->t1;
        p->Vcn_B=p->Vcn_A+p->t3+p->t2;
        break;
    case 2:
    // 扇区2:1010<->0110
    // PWM:1100->1010->0011->0110->1100
    // Vap ‾‾‾‾‾‾|______|‾‾‾ 11001
    // Van ‾‾‾|______|‾‾‾‾‾‾ 10011
    // Vcp ___|‾‾‾‾‾‾‾‾‾|___ 01110
    // Vcn ______|‾‾‾|______ 00100
    //     t0/2 t1 t3 t2 t0/2

    //计算时间
        p->t1=(p->V_a+p->V_c)*0.5;
        p->t2=(p->V_c-p->V_a)*0.5;

        p->t_CM=1-p->t1-p->t2;
        p->t0=p->t_CM*0.5;
        p->t3=p->t_CM*0.5;

    //分配时间
        p->Vap_A=p->t0*0.5+p->t1;
        p->Vap_B=p->Vap_A+p->t3+p->t2;

        p->Van_A=p->t0*0.5;
        p->Van_B=p->Van_A+p->t1+p->t3;

        p->Vcp_A=p->t0*0.5;
        p->Vcp_B=p->Vcp_A+p->t1+p->t3+p->t2;

        p->Vcn_A=p->t0*0.5+p->t1;
        p->Vcn_B=p->Vcn_A+p->t3;
        break;
    case 3:
    // 扇区3:0101<->0110
    // PWM:1100->0101->0011->0110->1100
    // Vap ‾‾‾|_________|‾‾‾ 10001
    // Van ‾‾‾‾‾‾|___|‾‾‾‾‾‾ 11011
    // Vcp ______|‾‾‾‾‾‾|___ 00110
    // Vcn ___|‾‾‾‾‾‾|______ 01100
    //     t0/2 t1 t3 t2 t0/2

    //计算时间
        p->t1=(-p->V_a-p->V_c)*0.5;
        p->t2=(p->V_c-p->V_a)*0.5;

        p->t_CM=1-p->t1-p->t2;
        p->t0=p->t_CM*0.5;
        p->t3=p->t_CM*0.5;

    //分配时间
        p->Vap_A=p->t0*0.5;
        p->Vap_B=p->Vap_A+p->t1+p->t3+p->t2;

        p->Van_A=p->t0*0.5+p->t1;
        p->Van_B=p->Van_A+p->t3;

        p->Vcp_A=p->t0*0.5+p->t1;
        p->Vcp_B=p->Vcp_A+p->t3+p->t2;

        p->Vcn_A=p->t0*0.5;
        p->Vcn_B=p->Vcn_A+p->t1+p->t3;
        break;
    case 4:
    // 扇区4:0101<->1001
    // PWM:1100->0101->0011->1001->1100
    // Vap ‾‾‾|______|‾‾‾‾‾‾ 10011
    // Van ‾‾‾‾‾‾|______|‾‾‾ 11001
    // Vcp ______|‾‾‾|______ 00100
    // Vcn ___|‾‾‾‾‾‾‾‾‾|___ 01110
    //     t0/2 t1 t3 t2 t0/2

    //计算时间
        p->t1=(-p->V_a-p->V_c)*0.5;
        p->t2=(p->V_a-p->V_c)*0.5;

        p->t_CM=1-p->t1-p->t2;
        p->t0=p->t_CM*0.5;
        p->t3=p->t_CM*0.5;

    //分配时间
        p->Vap_A=p->t0*0.5;
        p->Vap_B=p->Vap_A+p->t1+p->t3;

        p->Van_A=p->t0*0.5+p->t1;
        p->Van_B=p->Van_A+p->t3+p->t2;

        p->Vcp_A=p->t0*0.5+p->t1;
        p->Vcp_B=p->Vcp_A+p->t3;

        p->Vcn_A=p->t0*0.5;
        p->Vcn_B=p->Vcn_A+p->t1+p->t3+p->t2;
        break;
    }

    //补偿算法
    p->out.Vap_A=p->Vap_A*p->time_base_period;
    p->out.Vap_B=p->Vap_B*p->time_base_period;

    p->out.Van_A=p->Van_A*p->time_base_period;
    p->out.Van_B=p->Van_B*p->time_base_period;

    p->out.Vcp_A=p->Vcp_A*p->time_base_period;
    p->out.Vcp_B=p->Vcp_B*p->time_base_period;

    p->out.Vcn_A=p->Vcn_A*p->time_base_period;
    p->out.Vcn_B=p->Vcn_B*p->time_base_period;

    if(p->out.Vap_A-fall_comp>0) p->out.Vap_A=p->out.Vap_A-fall_comp;
    if(p->out.Vap_A<p->out.Vap_B-dead_comp) p->out.Vap_B=p->out.Vap_B-dead_comp;
    if(p->out.Vap_A<p->out.Vap_B-rise_comp) p->out.Vap_B=p->out.Vap_B-rise_comp;
    
    if(p->out.Van_A-dead_comp>0) p->out.Van_A=p->out.Van_A-dead_comp;
    if(p->out.Van_A-fall_comp>0) p->out.Van_A=p->out.Van_A-fall_comp;
    if(p->out.Van_A<p->out.Van_B-rise_comp) p->out.Van_B=p->out.Van_B-rise_comp;
    
    if(p->out.Vcp_A-dead_comp>0) p->out.Vcp_A=p->out.Vcp_A-dead_comp;
    if(p->out.Vcp_A-rise_comp>0) p->out.Vcp_A=p->out.Vcp_A-rise_comp;
    if(p->out.Vcp_A<p->out.Vcp_B-fall_comp) p->out.Vcp_B=p->out.Vcp_B-fall_comp;
    
    if(p->out.Vcn_A-rise_comp>0) p->out.Vcn_A=p->out.Vcn_A-rise_comp;
    if(p->out.Vcn_A<p->out.Vcn_B-dead_comp) p->out.Vcn_B=p->out.Vcn_B-dead_comp;
    if(p->out.Vcn_A<p->out.Vcn_B-fall_comp) p->out.Vcn_B=p->out.Vcn_B-fall_comp;
   
}

