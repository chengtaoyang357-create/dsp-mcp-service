/*
 * Copyright (c) 2020 Texas Instruments Incorporated - http://www.ti.com
 * All rights reserved.
 *
 * Redistribution and use in source and binary forms, with or without
 * modification, are permitted provided that the following conditions
 * are met:
 *
 * *  Redistributions of source code must retain the above copyright
 *    notice, this list of conditions and the following disclaimer.
 *
 * *  Redistributions in binary form must reproduce the above copyright
 *    notice, this list of conditions and the following disclaimer in the
 *    documentation and/or other materials provided with the distribution.
 *
 * *  Neither the name of Texas Instruments Incorporated nor the names of
 *    its contributors may be used to endorse or promote products derived
 *    from this software without specific prior written permission.
 *
 * THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
 * AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO,
 * THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR
 * PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT OWNER OR
 * CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL,
 * EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO,
 * PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS;
 * OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY,
 * WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR
 * OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE,
 * EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
 *
 */

#ifndef BOARD_H
#define BOARD_H

//*****************************************************************************
//
// If building with a C++ compiler, make all of the definitions in this header
// have a C binding.
//
//*****************************************************************************
#ifdef __cplusplus
extern "C"
{
#endif

//
// Included Files
//

#include "driverlib.h"
#include "device.h"

//*****************************************************************************
//
// PinMux Configurations
//
//*****************************************************************************

//
// EPWM1 -> myEPWM1 Pinmux
//
//
// EPWM1A - GPIO Settings
//
#define GPIO_PIN_EPWM1A 0
#define myEPWM1_EPWMA_GPIO 0
#define myEPWM1_EPWMA_PIN_CONFIG GPIO_0_EPWM1A
//
// EPWM1B - GPIO Settings
//
#define GPIO_PIN_EPWM1B 1
#define myEPWM1_EPWMB_GPIO 1
#define myEPWM1_EPWMB_PIN_CONFIG GPIO_1_EPWM1B

//
// EPWM2 -> myEPWM2 Pinmux
//
//
// EPWM2A - GPIO Settings
//
#define GPIO_PIN_EPWM2A 2
#define myEPWM2_EPWMA_GPIO 2
#define myEPWM2_EPWMA_PIN_CONFIG GPIO_2_EPWM2A
//
// EPWM2B - GPIO Settings
//
#define GPIO_PIN_EPWM2B 3
#define myEPWM2_EPWMB_GPIO 3
#define myEPWM2_EPWMB_PIN_CONFIG GPIO_3_EPWM2B

//
// EPWM3 -> myEPWM3 Pinmux
//
//
// EPWM3A - GPIO Settings
//
#define GPIO_PIN_EPWM3A 4
#define myEPWM3_EPWMA_GPIO 4
#define myEPWM3_EPWMA_PIN_CONFIG GPIO_4_EPWM3A
//
// EPWM3B - GPIO Settings
//
#define GPIO_PIN_EPWM3B 5
#define myEPWM3_EPWMB_GPIO 5
#define myEPWM3_EPWMB_PIN_CONFIG GPIO_5_EPWM3B

//
// EPWM4 -> myEPWM4 Pinmux
//
//
// EPWM4A - GPIO Settings
//
#define GPIO_PIN_EPWM4A 6
#define myEPWM4_EPWMA_GPIO 6
#define myEPWM4_EPWMA_PIN_CONFIG GPIO_6_EPWM4A
//
// EPWM4B - GPIO Settings
//
#define GPIO_PIN_EPWM4B 7
#define myEPWM4_EPWMB_GPIO 7
#define myEPWM4_EPWMB_PIN_CONFIG GPIO_7_EPWM4B

//
// EPWM5 -> myEPWM5 Pinmux
//
//
// EPWM5A - GPIO Settings
//
#define GPIO_PIN_EPWM5A 8
#define myEPWM5_EPWMA_GPIO 8
#define myEPWM5_EPWMA_PIN_CONFIG GPIO_8_EPWM5A
//
// EPWM5B - GPIO Settings
//
#define GPIO_PIN_EPWM5B 9
#define myEPWM5_EPWMB_GPIO 9
#define myEPWM5_EPWMB_PIN_CONFIG GPIO_9_EPWM5B

//
// EPWM6 -> myEPWM6 Pinmux
//
//
// EPWM6A - GPIO Settings
//
#define GPIO_PIN_EPWM6A 10
#define myEPWM6_EPWMA_GPIO 10
#define myEPWM6_EPWMA_PIN_CONFIG GPIO_10_EPWM6A
//
// EPWM6B - GPIO Settings
//
#define GPIO_PIN_EPWM6B 11
#define myEPWM6_EPWMB_GPIO 11
#define myEPWM6_EPWMB_PIN_CONFIG GPIO_11_EPWM6B

//
// EPWM7 -> myEPWM7 Pinmux
//
//
// EPWM7A - GPIO Settings
//
#define GPIO_PIN_EPWM7A 12
#define myEPWM7_EPWMA_GPIO 12
#define myEPWM7_EPWMA_PIN_CONFIG GPIO_12_EPWM7A
//
// EPWM7B - GPIO Settings
//
#define GPIO_PIN_EPWM7B 13
#define myEPWM7_EPWMB_GPIO 13
#define myEPWM7_EPWMB_PIN_CONFIG GPIO_13_EPWM7B

//
// EPWM8 -> myEPWM8 Pinmux
//
//
// EPWM8A - GPIO Settings
//
#define GPIO_PIN_EPWM8A 14
#define myEPWM8_EPWMA_GPIO 14
#define myEPWM8_EPWMA_PIN_CONFIG GPIO_14_EPWM8A
//
// EPWM8B - GPIO Settings
//
#define GPIO_PIN_EPWM8B 15
#define myEPWM8_EPWMB_GPIO 15
#define myEPWM8_EPWMB_PIN_CONFIG GPIO_15_EPWM8B

//
// EPWM9 -> myEPWM9 Pinmux
//
//
// EPWM9A - GPIO Settings
//
#define GPIO_PIN_EPWM9A 16
#define myEPWM9_EPWMA_GPIO 16
#define myEPWM9_EPWMA_PIN_CONFIG GPIO_16_EPWM9A
//
// EPWM9B - GPIO Settings
//
#define GPIO_PIN_EPWM9B 17
#define myEPWM9_EPWMB_GPIO 17
#define myEPWM9_EPWMB_PIN_CONFIG GPIO_17_EPWM9B

//
// EPWM10 -> myEPWM10 Pinmux
//
//
// EPWM10A - GPIO Settings
//
#define GPIO_PIN_EPWM10A 18
#define myEPWM10_EPWMA_GPIO 18
#define myEPWM10_EPWMA_PIN_CONFIG GPIO_18_EPWM10A
//
// EPWM10B - GPIO Settings
//
#define GPIO_PIN_EPWM10B 19
#define myEPWM10_EPWMB_GPIO 19
#define myEPWM10_EPWMB_PIN_CONFIG GPIO_19_EPWM10B
//
// GPIO32 - GPIO Settings
//
#define ADC_CONVST_GPIO_PIN_CONFIG GPIO_32_GPIO32
//
// GPIO33 - GPIO Settings
//
#define ADC_BUSY_OD_GPIO_PIN_CONFIG GPIO_33_GPIO33
//
// GPIO40 - GPIO Settings
//
#define ADC_CS3_GPIO_PIN_CONFIG GPIO_40_GPIO40
//
// GPIO41 - GPIO Settings
//
#define ADC_CS2_GPIO_PIN_CONFIG GPIO_41_GPIO41
//
// GPIO96 - GPIO Settings
//
#define ADC_CS1_GPIO_PIN_CONFIG GPIO_96_GPIO96
//
// GPIO98 - GPIO Settings
//
#define ADC_CS0_GPIO_PIN_CONFIG GPIO_98_GPIO98
//
// GPIO43 - GPIO Settings
//
#define ADC_RD_GPIO_PIN_CONFIG GPIO_43_GPIO43
//
// GPIO46 - GPIO Settings
//
#define ADC_WR_GPIO_PIN_CONFIG GPIO_46_GPIO46
//
// GPIO63 - GPIO Settings
//
#define ADC_RESET_GPIO_PIN_CONFIG GPIO_63_GPIO63
//
// GPIO64 - GPIO Settings
//
#define ADC_DB0_GPIO_PIN_CONFIG GPIO_64_GPIO64
//
// GPIO65 - GPIO Settings
//
#define ADC_DB1_GPIO_PIN_CONFIG GPIO_65_GPIO65
//
// GPIO66 - GPIO Settings
//
#define ADC_DB2_GPIO_PIN_CONFIG GPIO_66_GPIO66
//
// GPIO67 - GPIO Settings
//
#define ADC_DB3_GPIO_PIN_CONFIG GPIO_67_GPIO67
//
// GPIO68 - GPIO Settings
//
#define ADC_DB4_GPIO_PIN_CONFIG GPIO_68_GPIO68
//
// GPIO69 - GPIO Settings
//
#define ADC_DB5_GPIO_PIN_CONFIG GPIO_69_GPIO69
//
// GPIO70 - GPIO Settings
//
#define ADC_DB6_GPIO_PIN_CONFIG GPIO_70_GPIO70
//
// GPIO71 - GPIO Settings
//
#define ADC_DB7_GPIO_PIN_CONFIG GPIO_71_GPIO71
//
// GPIO76 - GPIO Settings
//
#define ADC_DB8_GPIO_PIN_CONFIG GPIO_76_GPIO76
//
// GPIO77 - GPIO Settings
//
#define ADC_DB9_GPIO_PIN_CONFIG GPIO_77_GPIO77
//
// GPIO78 - GPIO Settings
//
#define ADC_DB10_GPIO_PIN_CONFIG GPIO_78_GPIO78
//
// GPIO79 - GPIO Settings
//
#define ADC_DB11_GPIO_PIN_CONFIG GPIO_79_GPIO79
//
// GPIO80 - GPIO Settings
//
#define ADC_DB12_GPIO_PIN_CONFIG GPIO_80_GPIO80
//
// GPIO81 - GPIO Settings
//
#define ADC_DB13_GPIO_PIN_CONFIG GPIO_81_GPIO81
//
// GPIO82 - GPIO Settings
//
#define ADC_DB14_GPIO_PIN_CONFIG GPIO_82_GPIO82
//
// GPIO83 - GPIO Settings
//
#define ADC_DB15_GPIO_PIN_CONFIG GPIO_83_GPIO83
//
// GPIO61 - GPIO Settings
//
#define DAC_CLR_GPIO_PIN_CONFIG GPIO_61_GPIO61
//
// GPIO97 - GPIO Settings
//
#define RDC_RESET_GPIO_PIN_CONFIG GPIO_97_GPIO97
//
// GPIO44 - GPIO Settings
//
#define RDC_WR_GPIO_PIN_CONFIG GPIO_44_GPIO44
//
// GPIO42 - GPIO Settings
//
#define RDC_A0_GPIO_PIN_CONFIG GPIO_42_GPIO42
//
// GPIO99 - GPIO Settings
//
#define RDC_A1_GPIO_PIN_CONFIG GPIO_99_GPIO99
//
// GPIO47 - GPIO Settings
//
#define RDC_SAMPLE_GPIO_PIN_CONFIG GPIO_47_GPIO47

//
// I2CA -> remote_i2c Pinmux
//
//
// I2CA_SDA - GPIO Settings
//
#define GPIO_PIN_I2CA_SDA 56
#define remote_i2c_I2CSDA_GPIO 56
#define remote_i2c_I2CSDA_PIN_CONFIG GPIO_56_I2CA_SDA
//
// I2CA_SCL - GPIO Settings
//
#define GPIO_PIN_I2CA_SCL 57
#define remote_i2c_I2CSCL_GPIO 57
#define remote_i2c_I2CSCL_PIN_CONFIG GPIO_57_I2CA_SCL

//
// OUTPUTXBAR2 -> myOUTPUTXBAR_DAC_SPI_STE_remap Pinmux
//
//
// OUTPUTXBAR2 - GPIO Settings
//
#define GPIO_PIN_OUTPUTXBAR2 59
#define myOUTPUTXBAR_DAC_SPI_STE_remap_OUTPUTXBAR_GPIO 59
#define myOUTPUTXBAR_DAC_SPI_STE_remap_OUTPUTXBAR_PIN_CONFIG GPIO_59_OUTPUTXBAR2

//
// SCIB -> SCI_RS232 Pinmux
//
//
// SCIB_RX - GPIO Settings
//
#define GPIO_PIN_SCIB_RX 87
#define SCI_RS232_SCIRX_GPIO 87
#define SCI_RS232_SCIRX_PIN_CONFIG GPIO_87_SCIB_RX
//
// SCIB_TX - GPIO Settings
//
#define GPIO_PIN_SCIB_TX 86
#define SCI_RS232_SCITX_GPIO 86
#define SCI_RS232_SCITX_PIN_CONFIG GPIO_86_SCIB_TX

//
// SPIA -> DAC_SPI Pinmux
//
//
// SPIA_PICO - GPIO Settings
//
#define GPIO_PIN_SPIA_PICO 58
#define DAC_SPI_SPIPICO_GPIO 58
#define DAC_SPI_SPIPICO_PIN_CONFIG GPIO_58_SPIA_SIMO
//
// SPIA_CLK - GPIO Settings
//
#define GPIO_PIN_SPIA_CLK 60
#define DAC_SPI_SPICLK_GPIO 60
#define DAC_SPI_SPICLK_PIN_CONFIG GPIO_60_SPIA_CLK

//
// SPID -> MRAM_SPI Pinmux
//
//
// SPID_PICO - GPIO Settings
//
#define GPIO_PIN_SPID_PICO 91
#define MRAM_SPI_SPIPICO_GPIO 91
#define MRAM_SPI_SPIPICO_PIN_CONFIG GPIO_91_SPID_SIMO
//
// SPID_POCI - GPIO Settings
//
#define GPIO_PIN_SPID_POCI 92
#define MRAM_SPI_SPIPOCI_GPIO 92
#define MRAM_SPI_SPIPOCI_PIN_CONFIG GPIO_92_SPID_SOMI
//
// SPID_CLK - GPIO Settings
//
#define GPIO_PIN_SPID_CLK 93
#define MRAM_SPI_SPICLK_GPIO 93
#define MRAM_SPI_SPICLK_PIN_CONFIG GPIO_93_SPID_CLK
//
// SPID_PTE - GPIO Settings
//
#define GPIO_PIN_SPID_PTE 94
#define MRAM_SPI_SPIPTE_GPIO 94
#define MRAM_SPI_SPIPTE_PIN_CONFIG GPIO_94_SPID_STEN

//
// EPWM13 -> myEPWM13 Pinmux
//
//
// EPWM13A - GPIO Settings
//
#define GPIO_PIN_EPWM13A 24
#define myEPWM13_EPWMA_GPIO 24
#define myEPWM13_EPWMA_PIN_CONFIG GPIO_24_EPWM13A
//
// EPWM13B - GPIO Settings
//
#define GPIO_PIN_EPWM13B 25
#define myEPWM13_EPWMB_GPIO 25
#define myEPWM13_EPWMB_PIN_CONFIG GPIO_25_EPWM13B

//
// EPWM14 -> myEPWM14 Pinmux
//
//
// EPWM14A - GPIO Settings
//
#define GPIO_PIN_EPWM14A 26
#define myEPWM14_EPWMA_GPIO 26
#define myEPWM14_EPWMA_PIN_CONFIG GPIO_26_EPWM14A
//
// EPWM14B - GPIO Settings
//
#define GPIO_PIN_EPWM14B 27
#define myEPWM14_EPWMB_GPIO 27
#define myEPWM14_EPWMB_PIN_CONFIG GPIO_27_EPWM14B

//
// EPWM15 -> myEPWM15 Pinmux
//
//
// EPWM15A - GPIO Settings
//
#define GPIO_PIN_EPWM15A 28
#define myEPWM15_EPWMA_GPIO 28
#define myEPWM15_EPWMA_PIN_CONFIG GPIO_28_EPWM15A
//
// EPWM15B - GPIO Settings
//
#define GPIO_PIN_EPWM15B 29
#define myEPWM15_EPWMB_GPIO 29
#define myEPWM15_EPWMB_PIN_CONFIG GPIO_29_EPWM15B

//
// EPWM16 -> myEPWM16 Pinmux
//
//
// EPWM16A - GPIO Settings
//
#define GPIO_PIN_EPWM16A 30
#define myEPWM16_EPWMA_GPIO 30
#define myEPWM16_EPWMA_PIN_CONFIG GPIO_30_EPWM16A
//
// EPWM16B - GPIO Settings
//
#define GPIO_PIN_EPWM16B 31
#define myEPWM16_EPWMB_GPIO 31
#define myEPWM16_EPWMB_PIN_CONFIG GPIO_31_EPWM16B

//
// EPWM11 -> myEPWM11 Pinmux
//
//
// EPWM11A - GPIO Settings
//
#define GPIO_PIN_EPWM11A 20
#define myEPWM11_EPWMA_GPIO 20
#define myEPWM11_EPWMA_PIN_CONFIG GPIO_20_EPWM11A
//
// EPWM11B - GPIO Settings
//
#define GPIO_PIN_EPWM11B 21
#define myEPWM11_EPWMB_GPIO 21
#define myEPWM11_EPWMB_PIN_CONFIG GPIO_21_EPWM11B

//
// EPWM12 -> myEPWM12 Pinmux
//
//
// EPWM12A - GPIO Settings
//
#define GPIO_PIN_EPWM12A 22
#define myEPWM12_EPWMA_GPIO 22
#define myEPWM12_EPWMA_PIN_CONFIG GPIO_22_EPWM12A
//
// EPWM12B - GPIO Settings
//
#define GPIO_PIN_EPWM12B 23
#define myEPWM12_EPWMB_GPIO 23
#define myEPWM12_EPWMB_PIN_CONFIG GPIO_23_EPWM12B

//
// SPIC -> reserved_SPI Pinmux
//
//
// SPIC_PICO - GPIO Settings
//
#define GPIO_PIN_SPIC_PICO 100
#define reserved_SPI_SPIPICO_GPIO 100
#define reserved_SPI_SPIPICO_PIN_CONFIG GPIO_100_SPIC_SIMO
//
// SPIC_POCI - GPIO Settings
//
#define GPIO_PIN_SPIC_POCI 101
#define reserved_SPI_SPIPOCI_GPIO 101
#define reserved_SPI_SPIPOCI_PIN_CONFIG GPIO_101_SPIC_SOMI
//
// SPIC_CLK - GPIO Settings
//
#define GPIO_PIN_SPIC_CLK 102
#define reserved_SPI_SPICLK_GPIO 102
#define reserved_SPI_SPICLK_PIN_CONFIG GPIO_102_SPIC_CLK

//*****************************************************************************
//
// CPUTIMER Configurations
//
//*****************************************************************************
#define RDC_ASYNC_TIMER_BASE CPUTIMER0_BASE
void RDC_ASYNC_TIMER_init();

//*****************************************************************************
//
// EPWM Configurations
//
//*****************************************************************************
#define myEPWM13_BASE EPWM13_BASE
#define myEPWM13_TBPRD 10000
#define myEPWM13_COUNTER_MODE EPWM_COUNTER_MODE_UP
#define myEPWM13_TBPHS 0
#define myEPWM13_CMPA 0
#define myEPWM13_CMPB 10000
#define myEPWM13_CMPC 0
#define myEPWM13_CMPD 0
#define myEPWM13_DBRED 400
#define myEPWM13_DBFED 400
#define myEPWM13_TZA_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM13_TZB_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM13_INTERRUPT_SOURCE EPWM_INT_TBCTR_DISABLED
#define myEPWM14_BASE EPWM14_BASE
#define myEPWM14_TBPRD 10000
#define myEPWM14_COUNTER_MODE EPWM_COUNTER_MODE_UP
#define myEPWM14_TBPHS 0
#define myEPWM14_CMPA 0
#define myEPWM14_CMPB 10000
#define myEPWM14_CMPC 0
#define myEPWM14_CMPD 0
#define myEPWM14_DBRED 400
#define myEPWM14_DBFED 400
#define myEPWM14_TZA_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM14_TZB_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM14_INTERRUPT_SOURCE EPWM_INT_TBCTR_DISABLED
#define myEPWM15_BASE EPWM15_BASE
#define myEPWM15_TBPRD 10000
#define myEPWM15_COUNTER_MODE EPWM_COUNTER_MODE_UP
#define myEPWM15_TBPHS 0
#define myEPWM15_CMPA 0
#define myEPWM15_CMPB 10000
#define myEPWM15_CMPC 0
#define myEPWM15_CMPD 0
#define myEPWM15_DBRED 400
#define myEPWM15_DBFED 400
#define myEPWM15_TZA_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM15_TZB_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM15_INTERRUPT_SOURCE EPWM_INT_TBCTR_DISABLED
#define myEPWM16_BASE EPWM16_BASE
#define myEPWM16_TBPRD 10000
#define myEPWM16_COUNTER_MODE EPWM_COUNTER_MODE_UP
#define myEPWM16_TBPHS 0
#define myEPWM16_CMPA 0
#define myEPWM16_CMPB 10000
#define myEPWM16_CMPC 0
#define myEPWM16_CMPD 0
#define myEPWM16_DBRED 400
#define myEPWM16_DBFED 400
#define myEPWM16_TZA_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM16_TZB_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM16_INTERRUPT_SOURCE EPWM_INT_TBCTR_DISABLED
#define myEPWM11_BASE EPWM11_BASE
#define myEPWM11_TBPRD 10000
#define myEPWM11_COUNTER_MODE EPWM_COUNTER_MODE_UP
#define myEPWM11_TBPHS 0
#define myEPWM11_CMPA 0
#define myEPWM11_CMPB 10000
#define myEPWM11_CMPC 0
#define myEPWM11_CMPD 0
#define myEPWM11_DBRED 400
#define myEPWM11_DBFED 400
#define myEPWM11_TZA_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM11_TZB_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM11_INTERRUPT_SOURCE EPWM_INT_TBCTR_ZERO
#define myEPWM12_BASE EPWM12_BASE
#define myEPWM12_TBPRD 10000
#define myEPWM12_COUNTER_MODE EPWM_COUNTER_MODE_UP
#define myEPWM12_TBPHS 0
#define myEPWM12_CMPA 0
#define myEPWM12_CMPB 10000
#define myEPWM12_CMPC 0
#define myEPWM12_CMPD 0
#define myEPWM12_DBRED 400
#define myEPWM12_DBFED 400
#define myEPWM12_TZA_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM12_TZB_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM12_INTERRUPT_SOURCE EPWM_INT_TBCTR_DISABLED

//*****************************************************************************
//
// INTERRUPT Configurations
//
//*****************************************************************************

// Interrupt Settings for INT_myEPWM11
// ISR need to be defined for the registered interrupts
#define INT_myEPWM11 INT_EPWM11
#define INT_myEPWM11_INTERRUPT_ACK_GROUP INTERRUPT_ACK_GROUP3
extern __interrupt void INT_myEPWM11_ISR(void);

//*****************************************************************************
//
// IPC Configurations
//
//*****************************************************************************
#define CPU1_to_CPU2_IPC_FLAG29 IPC_FLAG29
#define CPU1_to_CPU2_IPC_FLAG30 IPC_FLAG30
#define CPU1_to_CPU2_IPC_FLAG31 IPC_FLAG31
#define CPU2_to_CPU1_IPC_FLAG30 IPC_FLAG30
#define CPU2_to_CPU1_IPC_FLAG31 IPC_FLAG31

//*****************************************************************************
//
// MEMCFG Configurations
//
//*****************************************************************************

//*****************************************************************************
//
// SPI Configurations
//
//*****************************************************************************
#define reserved_SPI_BASE SPIC_BASE
#define reserved_SPI_BITRATE 12000000
#define reserved_SPI_DATAWIDTH 8
void reserved_SPI_init();

//*****************************************************************************
//
// SYNC Scheme Configurations
//
//*****************************************************************************

//*****************************************************************************
//
// SYSCTL Configurations
//
//*****************************************************************************

//*****************************************************************************
//
// GPIO Configurations
//
//*****************************************************************************
#define ADC_CONVST 32
#define ADC_BUSY_OD 33
#define ADC_CS3 40
#define ADC_CS2 41
#define ADC_CS1 96
#define ADC_CS0 98
#define ADC_RD 43
#define ADC_WR 46
#define ADC_RESET 63
#define ADC_DB0 64
#define ADC_DB1 65
#define ADC_DB2 66
#define ADC_DB3 67
#define ADC_DB4 68
#define ADC_DB5 69
#define ADC_DB6 70
#define ADC_DB7 71
#define ADC_DB8 76
#define ADC_DB9 77
#define ADC_DB10 78
#define ADC_DB11 79
#define ADC_DB12 80
#define ADC_DB13 81
#define ADC_DB14 82
#define ADC_DB15 83
#define DAC_CLR 61
#define RDC_RESET 97
#define RDC_WR 44
#define RDC_A0 42
#define RDC_A1 99
#define RDC_SAMPLE 47

//*****************************************************************************
//
// Board Configurations
//
//*****************************************************************************
void	Board_init();
void	CPUTIMER_init();
void	EPWM_init();
void	INTERRUPT_init();
void	IPC_SYSCFG_init();
void	MEMCFG_init();
void	SPI_init();
void	SYNC_init();
void	SYSCTL_init();

//*****************************************************************************
//
// Mark the end of the C bindings section for C++ compilers.
//
//*****************************************************************************
#ifdef __cplusplus
}
#endif

#endif  // end of BOARD_H definition
