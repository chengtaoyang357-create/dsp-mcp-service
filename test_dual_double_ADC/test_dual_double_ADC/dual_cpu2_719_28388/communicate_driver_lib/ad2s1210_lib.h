#ifndef __AD2S1210_H__
#define __AD2S1210_H__

#include <stdint.h>
#include "driverlib.h"
#include "device.h"
#include "board.h"

#include "gpio_reg.h"

#include "hw_ad2s1210.h"

#define SPI_AD2S1210_BASE (reserved_SPI_BASE)
#define CPU_TIMER_AD2S1210_ASYNC_BASE (RDC_ASYNC_TIMER_BASE)

#define MODE_NORMAL_POSITION (0)
#define MODE_NORMAL_VELOCITY (1)
#define MODE_CONFIGURATION (3)

#define AD2S1210_POS_TO_PU (0.00024414062)
#define AD2S1210_POS_TO_RAD (0.00153398079)
#define AD2S1210_VEL_TO_HZ (0.0625 * 0.488)
#define AD2S1210_VEL_TO_RPM (0.0625 * 0.488 * 60)

typedef struct
{
    uint16_t DOS_Overrange_Threshold;
    uint16_t DOS_Mismatch_Threshold;
    uint16_t DOS_Reset_MAX_Threshold;
    uint16_t DOS_Reset_MIN_Threshold;
} DOS_setting_ad2s1210;

typedef struct
{
    uint16_t LOS_Threshold;
    uint16_t LOT_High_Threshold;
    uint16_t LOT_Low_Threshold;
    uint16_t Excitation_Frequency;
    uint16_t Control;
    DOS_setting_ad2s1210 DOS_setting;

} Setting_ad2s1210;


typedef struct
{
    uint32_t timer_cnt;
    uint32_t timer_wait;
    uint16_t orig_pos_data;
    int16_t orig_vel_data;
    uint16_t error;
} Data_ad2s1210;

#define READ_AD2S1210_POS_PU_MACRO(data) (data.orig_pos_data * AD2S1210_POS_TO_PU)
#define READ_AD2S1210_POS_RAD_MACRO(data) (data.orig_pos_data * AD2S1210_POS_TO_RAD)
#define READ_AD2S1210_VEL_HZ_MACRO(data) (data.orig_vel_data * AD2S1210_VEL_TO_HZ)
#define READ_AD2S1210_VEL_RPM_MACRO(data) (data.orig_vel_data * AD2S1210_VEL_TO_RPM)

#define CYCLIC_MINUS_AD2S1210_MACRO(a, b) ((a - b + 100000000) % (100000000))

#pragma FUNC_ALWAYS_INLINE (start_ad2s1210_async)
static inline void start_ad2s1210_async(Data_ad2s1210 *data, uint32_t wait_cnt)
{
    /*
        等待时间为 (wait_cnt*50)ns
    */
    data->timer_cnt = CPUTimer_getTimerCount(CPU_TIMER_AD2S1210_ASYNC_BASE);
    data->timer_wait = wait_cnt;
}

#pragma FUNC_ALWAYS_INLINE (wait_ad2s1210_async)
static inline void wait_ad2s1210_async(Data_ad2s1210 *data)
{
    while (CYCLIC_MINUS_AD2S1210_MACRO(data->timer_cnt, \
        CPUTimer_getTimerCount(CPU_TIMER_AD2S1210_ASYNC_BASE)) < data->timer_wait)
    {
        NOP;
    }
}

#pragma FUNC_ALWAYS_INLINE (pull_down_ad2s1210_sample)
static inline void pull_down_ad2s1210_sample(Data_ad2s1210 *data)
{
    CLEAR_GPIO(RDC_SAMPLE);
    // sample保持低电平至少265ns
    start_ad2s1210_async(data, 6);
}

#pragma FUNC_ALWAYS_INLINE (pull_up_ad2s1210_sample)
static inline void pull_up_ad2s1210_sample(Data_ad2s1210 *data)
{
    wait_ad2s1210_async(data);
    SET_GPIO(RDC_SAMPLE);
    // sample恢复高电平后到读取至少753ns
    start_ad2s1210_async(data, 16);
}

#pragma FUNC_ALWAYS_INLINE (read_pos_vel_ad2s1210)
static inline void read_pos_vel_ad2s1210(Data_ad2s1210 *data)
{
    static uint16_t tmp_i;
    wait_ad2s1210_async(data);

    data->error = 0;

    CLEAR_GPIO(RDC_A0);
    CLEAR_GPIO(RDC_A1);
    NOP;
    CLEAR_GPIO(RDC_WR);
    NOP;NOP;NOP;NOP;NOP;NOP;NOP;NOP;


    for (tmp_i = 0; tmp_i < 500; tmp_i++)
    {
        if ((HWREG(SPI_AD2S1210_BASE + SPI_O_FFTX) & 0x1F00U) == 0)\
        {
            break;
        }
        NOP;
    }
    if (tmp_i == 500)
    {
        data->error |= (0x01 << 0);
    }
    HWREG(SPI_AD2S1210_BASE + SPI_O_TXBUF) = 0x0000U;
    for (tmp_i = 0; tmp_i < 500; tmp_i++)\
    {
        if ((HWREG(SPI_AD2S1210_BASE + SPI_O_FFRX) & 0x1F00U) != 0)\
        {
            break;
        }
        NOP;
    }
    if (tmp_i == 500)
    {
        data->error |= (0x01 << 1);
    }
    SET_GPIO(RDC_WR);
    data->orig_pos_data = (HWREG(SPI_AD2S1210_BASE + SPI_O_RXBUF) >> 4);
    NOP;NOP;

    SET_GPIO(RDC_A1);
    NOP;
    CLEAR_GPIO(RDC_WR);
    NOP;NOP;NOP;NOP;NOP;NOP;NOP;NOP;

    for (tmp_i = 0; tmp_i < 500; tmp_i++)
    {
        if ((HWREG(SPI_AD2S1210_BASE + SPI_O_FFTX) & 0x1F00U) == 0)\
        {
            break;
        }
        NOP;
    }
    if (tmp_i == 500)
    {
        data->error |= (0x01 << 2);
    }
    HWREG(SPI_AD2S1210_BASE + SPI_O_TXBUF) = 0x0000U;
    for (tmp_i = 0; tmp_i < 500; tmp_i++)\
    {
        if ((HWREG(SPI_AD2S1210_BASE + SPI_O_FFRX) & 0x1F00U) != 0)\
        {
            break;
        }
        NOP;
    }
    if (tmp_i == 500)
    {
        data->error |= (0x01 << 3);
    }
    SET_GPIO(RDC_WR);
    data->orig_vel_data = HWREG(SPI_AD2S1210_BASE + SPI_O_RXBUF) & 0xFFF0;

}


void change_ad2s1210_spi_bit_width(uint16_t width);
uint16_t hardreset_and_init_ad2s1210(Setting_ad2s1210 settings, uint16_t *err_data);
void pulse_sample_ad2s1210(void);
void set_ad2s1210_mode(int16_t mode);
int16_t write_ad2s1210_reg_and_check(uint16_t addr, uint16_t data);
int16_t read_ad2s1210_reg(uint16_t addr);















#endif

