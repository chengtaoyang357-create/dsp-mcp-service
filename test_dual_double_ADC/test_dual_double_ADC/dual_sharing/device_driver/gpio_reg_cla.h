#ifndef __GPIO_REG_CLA_H__
#define __GPIO_REG_CLA_H__

#include "reg_access_cla.h"

/*
    GPIO高速操作的宏定义，直接修改寄存器，比内联函数速度快很多。
    建议仅在需要高速IO翻转的场合使用，其余实时性要求不高的场合应当使用内联函数。
*/


#define GPIO_GPDAT_OFFSET_CLA (0x00U)
#define GPIO_GPSET_OFFSET_CLA (0x02U)
#define GPIO_GPCLEAR_OFFSET_CLA (0x04U)
#define GPIO_GPATOGGLE_OFFSET_CLA (0x06U)

#define GPIO_DATA_REG_GROUP_STEP_CLA (0x08U)

#define SET_GPIO_CLA(io) (HWREG_CLA(GPIODATA_BASE + GPIO_GPSET_OFFSET_CLA + \
                            (GPIO_DATA_REG_GROUP_STEP_CLA * (io/32))) = (0x01U << (io % 32)))
#define CLEAR_GPIO_CLA(io) (HWREG_CLA(GPIODATA_BASE + GPIO_GPCLEAR_OFFSET_CLA + \
                            (GPIO_DATA_REG_GROUP_STEP_CLA * (io/32))) = (0x01U << (io % 32)))
#define TOGGLE_GPIO_CLA(io) (HWREG_CLA(GPIODATA_BASE + GPIO_GPATOGGLE_OFFSET_CLA + \
                            (GPIO_DATA_REG_GROUP_STEP_CLA * (io/32))) = (0x01U << (io % 32)))
#define CHECK_GPIO_CLA(io) (HWREG_CLA(GPIODATA_BASE + GPIO_GPDAT_OFFSET_CLA + \
                            (GPIO_DATA_REG_GROUP_STEP_CLA * (io/32))) & (0x01U << (io % 32)))

















#endif
