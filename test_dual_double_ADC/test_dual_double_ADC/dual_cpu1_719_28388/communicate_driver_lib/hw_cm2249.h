#ifndef __HW_CM2249_H__
#define  __HW_CM2249_H__


// CM2249寄存器地址
#define CM2249_CONFIG (0x0002U)
#define CM2249_CHANNEL (0x0003U)
#define CM2249_RANGE_A1 (0x0004U)
#define CM2249_RANGE_A2 (0x0005U)
#define CM2249_RANGE_B1 (0x0006U)
#define CM2249_RANGE_B2 (0x0007U)

#define CM2249_STACK_START (0x0020U)

#define CM2249_CONFIG_SEQEN (0x0020)
#define CM2249_CONFIG_BURSTEN (0x0040)

#define CM2249_10V (0x0000U)
#define CM2249_2V5 (0x0001U)
#define CM2249_5V (0x0002U)
#define CM2249_GEN_V3210_RANGE(v3r, v2r, v1r, v0r) ((v3r)<<6)|((v2r)<<4)|((v1r)<<2)|((v0r)<<0)

#define CM2249_ASEL_CCHECK (0x000BU)
#define CM2249_BSEL_CCHECK (0x00B0U)
#define CM2249_SSREN (0x0100U)


// 默认情况下通道对应数组索引
#define CM2249_I0A (0)
#define CM2249_I0B (1)
#define CM2249_I1A (2)
#define CM2249_I1B (3)
#define CM2249_I2A (4)
#define CM2249_I2B (5)
#define CM2249_I3A (6)
#define CM2249_I3B (7)
#define CM2249_I4A (8)
#define CM2249_I4B (9)
#define CM2249_I5A (10)
#define CM2249_I5B (11)
#define CM2249_I6A (12)
#define CM2249_I6B (13)
#define CM2249_I7A (14)
#define CM2249_I7B (15)


#endif
