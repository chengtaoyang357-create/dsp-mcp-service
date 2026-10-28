#ifndef __REG_ACCESS_CLA_H__
#define __REG_ACCESS_CLA_H__


#define HWREG_CLA(x) (*((volatile uint32_t *)((uintptr_t)(x))))
#define HWREGH_CLA(x) (*((volatile uint16_t *)((uintptr_t)(x))))













#endif
