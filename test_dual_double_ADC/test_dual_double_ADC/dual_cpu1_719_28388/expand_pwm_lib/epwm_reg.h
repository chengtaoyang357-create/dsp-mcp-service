#ifndef __EPWM__REG__H__
#define __EPWM__REG__H__

#include "inc/hw_epwm.h"

#define EPWM_CMPA_OFFSET (0x0U)
#define EPWM_CMPB_OFFSET (0x2U)



#define EPWM_SET_COUNTER_COMPARE_VALUE_AB(base, comp_module, comp_count) \
        HWREGH((base) + (EPWM_O_CMPA) + (comp_module) + (0x1U)) = (comp_count)







#endif


