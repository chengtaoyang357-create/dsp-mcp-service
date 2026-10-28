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
// ADC Configurations
//
//*****************************************************************************
#define myADC0_BASE ADCA_BASE
#define myADC0_RESULT_BASE ADCARESULT_BASE
#define myADC0_SOC0 ADC_SOC_NUMBER0
#define myADC0_FORCE_SOC0 ADC_FORCE_SOC0
#define myADC0_SAMPLE_WINDOW_SOC0 75
#define myADC0_TRIGGER_SOURCE_SOC0 ADC_TRIGGER_SW_ONLY
#define myADC0_CHANNEL_SOC0 ADC_CH_ADCIN4
void myADC0_init();


//*****************************************************************************
//
// CLA Configurations
//
//*****************************************************************************
#define myCLA0_BASE CLA1_BASE

//
// The following are symbols defined in the CLA assembly code
// Including them in the shared header file makes them global
// and the main CPU can make use of them.
//
__attribute__((interrupt)) void Cla1Task1();
__attribute__((interrupt)) void Cla1Task2();
__attribute__((interrupt)) void Cla1Task3();
__attribute__((interrupt)) void Cla1Task4();
__attribute__((interrupt)) void Cla1Task5();
__attribute__((interrupt)) void Cla1Task6();
__attribute__((interrupt)) void Cla1Task7();
__attribute__((interrupt)) void Cla1Task8();
void myCLA0_init();


//*****************************************************************************
//
// CLB Configurations
//
//*****************************************************************************
#define myCLB1_BASE CLB1_BASE
void myCLB1_init();
#define myCLB2_BASE CLB2_BASE
void myCLB2_init();
#define myCLB3_BASE CLB3_BASE
void myCLB3_init();
#define myCLB4_BASE CLB4_BASE
void myCLB4_init();
#define myCLB5_BASE CLB5_BASE
void myCLB5_init();
#define myCLB6_BASE CLB6_BASE
void myCLB6_init();
#define myCLB7_BASE CLB7_BASE
void myCLB7_init();
#define myCLB8_BASE CLB8_BASE
void myCLB8_init();
//
// Tile Configurations for all CLBs are in this file
//
#include "clb_config.h"

//*****************************************************************************
//
// CPUTIMER Configurations
//
//*****************************************************************************
#define myCPUTIMER0_BASE CPUTIMER0_BASE
void myCPUTIMER0_init();
#define myCPUTIMER1_BASE CPUTIMER1_BASE
void myCPUTIMER1_init();
#define RUNTIME_TIMER_BASE CPUTIMER2_BASE
void RUNTIME_TIMER_init();

//*****************************************************************************
//
// EPWM Configurations
//
//*****************************************************************************
#define myEPWM1_BASE EPWM1_BASE
#define myEPWM1_TBPRD 10000
#define myEPWM1_COUNTER_MODE EPWM_COUNTER_MODE_UP
#define myEPWM1_TBPHS 0
#define myEPWM1_CMPA 1000
#define myEPWM1_CMPB 500
#define myEPWM1_CMPC 0
#define myEPWM1_CMPD 0
#define myEPWM1_DBRED 0
#define myEPWM1_DBFED 0
#define myEPWM1_TZA_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM1_TZB_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM1_INTERRUPT_SOURCE EPWM_INT_TBCTR_ZERO
#define myEPWM2_BASE EPWM2_BASE
#define myEPWM2_TBPRD 10000
#define myEPWM2_COUNTER_MODE EPWM_COUNTER_MODE_UP
#define myEPWM2_TBPHS 0
#define myEPWM2_CMPA 1000
#define myEPWM2_CMPB 5000
#define myEPWM2_CMPC 5000
#define myEPWM2_CMPD 0
#define myEPWM2_DBRED 0
#define myEPWM2_DBFED 0
#define myEPWM2_TZA_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM2_TZB_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM2_INTERRUPT_SOURCE EPWM_INT_TBCTR_U_CMPC
#define myEPWM3_BASE EPWM3_BASE
#define myEPWM3_TBPRD 10000
#define myEPWM3_COUNTER_MODE EPWM_COUNTER_MODE_UP
#define myEPWM3_TBPHS 0
#define myEPWM3_CMPA 5000
#define myEPWM3_CMPB 5000
#define myEPWM3_CMPC 2499
#define myEPWM3_CMPD 0
#define myEPWM3_DBRED 0
#define myEPWM3_DBFED 0
#define myEPWM3_TZA_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM3_TZB_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM3_INTERRUPT_SOURCE EPWM_INT_TBCTR_U_CMPC
#define myEPWM4_BASE EPWM4_BASE
#define myEPWM4_TBPRD 10000
#define myEPWM4_COUNTER_MODE EPWM_COUNTER_MODE_UP
#define myEPWM4_TBPHS 0
#define myEPWM4_CMPA 1000
#define myEPWM4_CMPB 0
#define myEPWM4_CMPC 2499
#define myEPWM4_CMPD 0
#define myEPWM4_DBRED 0
#define myEPWM4_DBFED 0
#define myEPWM4_TZA_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM4_TZB_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM4_INTERRUPT_SOURCE EPWM_INT_TBCTR_U_CMPC
#define myEPWM5_BASE EPWM5_BASE
#define myEPWM5_TBPRD 10000
#define myEPWM5_COUNTER_MODE EPWM_COUNTER_MODE_UP
#define myEPWM5_TBPHS 0
#define myEPWM5_CMPA 0
#define myEPWM5_CMPB 5000
#define myEPWM5_CMPC 2499
#define myEPWM5_CMPD 0
#define myEPWM5_DBRED 0
#define myEPWM5_DBFED 0
#define myEPWM5_TZA_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM5_TZB_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM5_INTERRUPT_SOURCE EPWM_INT_TBCTR_U_CMPC
#define myEPWM6_BASE EPWM6_BASE
#define myEPWM6_TBPRD 10000
#define myEPWM6_COUNTER_MODE EPWM_COUNTER_MODE_UP
#define myEPWM6_TBPHS 0
#define myEPWM6_CMPA 1000
#define myEPWM6_CMPB 500
#define myEPWM6_CMPC 2499
#define myEPWM6_CMPD 0
#define myEPWM6_DBRED 0
#define myEPWM6_DBFED 0
#define myEPWM6_TZA_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM6_TZB_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM6_INTERRUPT_SOURCE EPWM_INT_TBCTR_U_CMPC
#define myEPWM7_BASE EPWM7_BASE
#define myEPWM7_TBPRD 10000
#define myEPWM7_COUNTER_MODE EPWM_COUNTER_MODE_UP
#define myEPWM7_TBPHS 0
#define myEPWM7_CMPA 0
#define myEPWM7_CMPB 0
#define myEPWM7_CMPC 2499
#define myEPWM7_CMPD 0
#define myEPWM7_DBRED 0
#define myEPWM7_DBFED 0
#define myEPWM7_TZA_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM7_TZB_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM7_INTERRUPT_SOURCE EPWM_INT_TBCTR_U_CMPC
#define myEPWM8_BASE EPWM8_BASE
#define myEPWM8_TBPRD 10000
#define myEPWM8_COUNTER_MODE EPWM_COUNTER_MODE_UP
#define myEPWM8_TBPHS 0
#define myEPWM8_CMPA 1000
#define myEPWM8_CMPB 500
#define myEPWM8_CMPC 2499
#define myEPWM8_CMPD 0
#define myEPWM8_DBRED 0
#define myEPWM8_DBFED 0
#define myEPWM8_TZA_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM8_TZB_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM8_INTERRUPT_SOURCE EPWM_INT_TBCTR_U_CMPC
#define myEPWM9_BASE EPWM9_BASE
#define myEPWM9_TBPRD 10000
#define myEPWM9_COUNTER_MODE EPWM_COUNTER_MODE_UP
#define myEPWM9_TBPHS 0
#define myEPWM9_CMPA 1000
#define myEPWM9_CMPB 5000
#define myEPWM9_CMPC 2499
#define myEPWM9_CMPD 0
#define myEPWM9_DBRED 0
#define myEPWM9_DBFED 0
#define myEPWM9_TZA_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM9_TZB_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM9_INTERRUPT_SOURCE EPWM_INT_TBCTR_U_CMPC
#define myEPWM10_BASE EPWM10_BASE
#define myEPWM10_TBPRD 10000
#define myEPWM10_COUNTER_MODE EPWM_COUNTER_MODE_UP
#define myEPWM10_TBPHS 0
#define myEPWM10_CMPA 0
#define myEPWM10_CMPB 2450
#define myEPWM10_CMPC 2499
#define myEPWM10_CMPD 0
#define myEPWM10_DBRED 0
#define myEPWM10_DBFED 0
#define myEPWM10_TZA_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM10_TZB_ACTION EPWM_TZ_ACTION_DISABLE
#define myEPWM10_INTERRUPT_SOURCE EPWM_INT_TBCTR_U_CMPC

//*****************************************************************************
//
// EPWMXBAR Configurations
//
//*****************************************************************************
void myEPWMXBAR0_init();
#define myEPWMXBAR0 XBAR_TRIP4
#define myEPWMXBAR0_ENABLED_MUXES (XBAR_MUX03)
void myEPWMXBAR1_init();
#define myEPWMXBAR1 XBAR_TRIP5
#define myEPWMXBAR1_ENABLED_MUXES (XBAR_MUX07)
void myEPWMXBAR2_init();
#define myEPWMXBAR2 XBAR_TRIP7
#define myEPWMXBAR2_ENABLED_MUXES (XBAR_MUX11)
void myEPWMXBAR3_init();
#define myEPWMXBAR3 XBAR_TRIP8
#define myEPWMXBAR3_ENABLED_MUXES (XBAR_MUX15)
void myEPWMXBAR4_init();
#define myEPWMXBAR4 XBAR_TRIP9
#define myEPWMXBAR4_ENABLED_MUXES (XBAR_MUX19)
void myEPWMXBAR5_init();
#define myEPWMXBAR5 XBAR_TRIP10
#define myEPWMXBAR5_ENABLED_MUXES (XBAR_MUX23)
void myEPWMXBAR6_init();
#define myEPWMXBAR6 XBAR_TRIP11
#define myEPWMXBAR6_ENABLED_MUXES (XBAR_MUX27)
void myEPWMXBAR7_init();
#define myEPWMXBAR7 XBAR_TRIP12
#define myEPWMXBAR7_ENABLED_MUXES (XBAR_MUX31)

//*****************************************************************************
//
// GPIO Configurations
//
//*****************************************************************************
#define ADC_CONVST 32
void ADC_CONVST_init();
#define ADC_BUSY_OD 33
void ADC_BUSY_OD_init();
#define ADC_CS3 40
void ADC_CS3_init();
#define ADC_CS2 41
void ADC_CS2_init();
#define ADC_CS1 96
void ADC_CS1_init();
#define ADC_CS0 98
void ADC_CS0_init();
#define ADC_RD 43
void ADC_RD_init();
#define ADC_WR 46
void ADC_WR_init();
#define ADC_RESET 63
void ADC_RESET_init();
#define ADC_DB0 64
void ADC_DB0_init();
#define ADC_DB1 65
void ADC_DB1_init();
#define ADC_DB2 66
void ADC_DB2_init();
#define ADC_DB3 67
void ADC_DB3_init();
#define ADC_DB4 68
void ADC_DB4_init();
#define ADC_DB5 69
void ADC_DB5_init();
#define ADC_DB6 70
void ADC_DB6_init();
#define ADC_DB7 71
void ADC_DB7_init();
#define ADC_DB8 76
void ADC_DB8_init();
#define ADC_DB9 77
void ADC_DB9_init();
#define ADC_DB10 78
void ADC_DB10_init();
#define ADC_DB11 79
void ADC_DB11_init();
#define ADC_DB12 80
void ADC_DB12_init();
#define ADC_DB13 81
void ADC_DB13_init();
#define ADC_DB14 82
void ADC_DB14_init();
#define ADC_DB15 83
void ADC_DB15_init();
#define DAC_CLR 61
void DAC_CLR_init();
#define RDC_RESET 97
void RDC_RESET_init();
#define RDC_WR 44
void RDC_WR_init();
#define RDC_A0 42
void RDC_A0_init();
#define RDC_A1 99
void RDC_A1_init();
#define RDC_SAMPLE 47
void RDC_SAMPLE_init();

//*****************************************************************************
//
// I2C Configurations
//
//*****************************************************************************
#define remote_i2c_BASE I2CA_BASE
#define remote_i2c_BITRATE 100000
#define remote_i2c_TARGET_ADDRESS 12
#define remote_i2c_OWN_ADDRESS 0
#define remote_i2c_MODULE_CLOCK_FREQUENCY 10000000
void remote_i2c_init();

//*****************************************************************************
//
// INTERRUPT Configurations
//
//*****************************************************************************

// Interrupt Settings for INT_myEPWM1
// ISR need to be defined for the registered interrupts
#define INT_myEPWM1 INT_EPWM1
#define INT_myEPWM1_INTERRUPT_ACK_GROUP INTERRUPT_ACK_GROUP3
extern __interrupt void INT_myEPWM1_ISR(void);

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
#define BOOT_MODE_CPU2 BOOTMODE_BOOT_TO_M0RAM

//*****************************************************************************
//
// MEMCFG Configurations
//
//*****************************************************************************

//*****************************************************************************
//
// OUTPUTXBAR Configurations
//
//*****************************************************************************
void myOUTPUTXBAR_DAC_SPI_STE_remap_init();
#define myOUTPUTXBAR_DAC_SPI_STE_remap XBAR_OUTPUT2
#define myOUTPUTXBAR_DAC_SPI_STE_remap_ENABLED_MUXES (XBAR_MUX05)

//*****************************************************************************
//
// SCI Configurations
//
//*****************************************************************************
#define SCI_RS232_BASE SCIB_BASE
#define SCI_RS232_BAUDRATE 115200
#define SCI_RS232_CONFIG_WLEN SCI_CONFIG_WLEN_8
#define SCI_RS232_CONFIG_STOP SCI_CONFIG_STOP_ONE
#define SCI_RS232_CONFIG_PAR SCI_CONFIG_PAR_NONE
void SCI_RS232_init();

//*****************************************************************************
//
// SPI Configurations
//
//*****************************************************************************
#define DAC_SPI_BASE SPIA_BASE
#define DAC_SPI_BITRATE 30000000
#define DAC_SPI_DATAWIDTH 8
void DAC_SPI_init();
#define MRAM_SPI_BASE SPID_BASE
#define MRAM_SPI_BITRATE 50000000
#define MRAM_SPI_DATAWIDTH 16
void MRAM_SPI_init();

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
// Board Configurations
//
//*****************************************************************************
void	Board_init();
void	ADC_init();
void	CLA_init();
void	CLB_init();
void	CPUTIMER_init();
void	EPWM_init();
void	EPWMXBAR_init();
void	GPIO_init();
void	I2C_init();
void	INTERRUPT_init();
void	IPC_SYSCFG_init();
void	MEMCFG_init();
void	OUTPUTXBAR_init();
void	SCI_init();
void	SPI_init();
void	SYNC_init();
void	SYSCTL_init();
void	PinMux_init();

//*****************************************************************************
//
// Mark the end of the C bindings section for C++ compilers.
//
//*****************************************************************************
#ifdef __cplusplus
}
#endif

#endif  // end of BOARD_H definition
