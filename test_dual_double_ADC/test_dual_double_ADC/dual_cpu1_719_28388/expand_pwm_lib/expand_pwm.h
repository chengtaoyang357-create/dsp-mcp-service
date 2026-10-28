#ifndef __EXPAND_PWM_H__
#define __EXPAND_PWM_H__

#include "clb_reg.h"

#define LOW_E_EPWM_CMPA (HLC_REG_R0)
#define LOW_E_EPWM_CMPB (HLC_REG_R1)

#define HIGH_E_EPWM_CMPA (HLC_REG_R2)
#define HIGH_E_EPWM_CMPB (HLC_REG_R3)

#define E_EPWM1_BASE (myCLB1_BASE)
#define E_EPWM2_BASE (myCLB2_BASE)
#define E_EPWM3_BASE (myCLB3_BASE)
#define E_EPWM4_BASE (myCLB4_BASE)
#define E_EPWM5_BASE (myCLB5_BASE)
#define E_EPWM6_BASE (myCLB6_BASE)
#define E_EPWM7_BASE (myCLB7_BASE)
#define E_EPWM8_BASE (myCLB8_BASE)

#define E_EPWM9_BASE (myCLB1_BASE)
#define E_EPWM10_BASE (myCLB2_BASE)
#define E_EPWM11_BASE (myCLB3_BASE)
#define E_EPWM12_BASE (myCLB4_BASE)
#define E_EPWM13_BASE (myCLB5_BASE)
#define E_EPWM14_BASE (myCLB6_BASE)
#define E_EPWM15_BASE (myCLB7_BASE)
#define E_EPWM16_BASE (myCLB8_BASE)



#define LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPA(e_epwm, value) \
        CLB_WRITE_HLC_REG(e_epwm, LOW_E_EPWM_CMPA, value)

#define LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPB(e_epwm, value) \
        CLB_WRITE_HLC_REG(e_epwm, LOW_E_EPWM_CMPB, value)

#define HIGH_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPA(e_epwm, value) \
        CLB_WRITE_HLC_REG(e_epwm, HIGH_E_EPWM_CMPA, value)

#define HIGH_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPB(e_epwm, value) \
        CLB_WRITE_HLC_REG(e_epwm, HIGH_E_EPWM_CMPB, value)




#endif


