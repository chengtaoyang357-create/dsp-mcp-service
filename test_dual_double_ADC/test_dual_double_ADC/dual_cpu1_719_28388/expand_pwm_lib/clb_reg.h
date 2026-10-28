#ifndef __CLB__REG__H__
#define __CLB__REG__H__

#include "clb.h"

#define HLC_REG_R0 CLB_ADDR_HLC_R0
#define HLC_REG_R1 CLB_ADDR_HLC_R1
#define HLC_REG_R2 CLB_ADDR_HLC_R2
#define HLC_REG_R3 CLB_ADDR_HLC_R3

#define CLB_WRITE_HLC_REG(base, reg, value) EALLOW;\
                HWREG((base) + CLB_LOGICCTL + CLB_O_LOAD_ADDR) = (reg);\
                HWREG((base) + CLB_LOGICCTL + CLB_O_LOAD_DATA) =  (value);\
                HWREG((base) + CLB_LOGICCTL + CLB_O_LOAD_EN) |= CLB_LOAD_EN_LOAD_EN;\
                EDIS

void init_clb_clk_200M(void);











#endif


