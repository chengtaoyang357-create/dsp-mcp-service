#ifndef __ENET_INIT_H__
#define __ENET_INIT_H__

#include "driverlib.h"

/*
TI的sysconfig工具（1.24.0）即便选了也不配置ENET的时钟和IO端口，必须手动初始化
*/

void enet_init_clk(void);
void enet_init_io(void);
void enet_start_cm(void);



#endif


