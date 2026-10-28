#include "ad2s1210_lib.h"

void change_ad2s1210_spi_bit_width(uint16_t width)
{
    HWREG(SPI_AD2S1210_BASE + SPI_O_CCR) &= 0xFFEF;
    SysCtl_delay(1);
    HWREG(SPI_AD2S1210_BASE + SPI_O_CCR) = ((HWREG(SPI_AD2S1210_BASE + SPI_O_CCR) & 0xFFF0) | ((width - 1) & 0x000F));
    SysCtl_delay(1);
    HWREG(SPI_AD2S1210_BASE + SPI_O_CCR) |= 0x0080;
    SysCtl_delay(1);
}

uint16_t hardreset_and_init_ad2s1210(Setting_ad2s1210 settings, uint16_t *err_data)
{
    uint16_t init_flag = 0;
    uint16_t t_err_data = 0;
    set_ad2s1210_mode(MODE_CONFIGURATION);

    GPIO_writePin(RDC_RESET, 1);
    SysCtl_delay(1);

    GPIO_writePin(RDC_RESET, 0);
    // 根据手册, 至少保持低电平10us
    SysCtl_delay(100);
    GPIO_writePin(RDC_RESET, 1);
    // 根据手册, 至少保持10~60ms, 取最大值
    SysCtl_delay(2500000);

    // 写寄存器
    if (write_ad2s1210_reg_and_check(AD2S1210_LOS_THRESHOLD_ADDR, settings.LOS_Threshold) < 0)
    {
        init_flag |= (0x01 << 0);
    }
    if (write_ad2s1210_reg_and_check(AD2S1210_DOS_OVERRANGE_ADDR, settings.DOS_setting.DOS_Overrange_Threshold) < 0)
    {
        init_flag |= (0x01 << 1);
    }
    if (write_ad2s1210_reg_and_check(AD2S1210_DOS_MISMATCH_ADDR, settings.DOS_setting.DOS_Mismatch_Threshold) < 0)
    {
        init_flag |= (0x01 << 2);
    }
    if (write_ad2s1210_reg_and_check(AD2S1210_DOS_RESET_MAX_ADDR, settings.DOS_setting.DOS_Reset_MAX_Threshold) < 0)
    {
        init_flag |= (0x01 << 3);
    }
    if (write_ad2s1210_reg_and_check(AD2S1210_DOS_RESET_MIN_ADDR, settings.DOS_setting.DOS_Reset_MIN_Threshold) < 0)
    {
        init_flag |= (0x01 << 4);
    }
    if (write_ad2s1210_reg_and_check(AD2S1210_LOT_HIGH_THRESHOLD_ADDR, settings.LOT_High_Threshold) < 0)
    {
        init_flag |= (0x01 << 5);
    }
    if (write_ad2s1210_reg_and_check(AD2S1210_LOT_LOW_THRESHOLD_ADDR, settings.LOT_Low_Threshold) < 0)
    {
        init_flag |= (0x01 << 6);
    }
    if (write_ad2s1210_reg_and_check(AD2S1210_EXCITATION_FRE_ADDR, settings.Excitation_Frequency) < 0)
    {
        init_flag |= (0x01 << 7);
    }
    if (write_ad2s1210_reg_and_check(AD2S1210_CONTROL_ADDR, settings.Control) < 0)
    {
        init_flag |= (0x01 << 8);
    }



    pulse_sample_ad2s1210();

    read_ad2s1210_reg(AD2S1210_FAULT_ADDR);

    pulse_sample_ad2s1210();

    t_err_data = read_ad2s1210_reg(AD2S1210_FAULT_ADDR);

    *err_data = t_err_data;

    return init_flag;

}

void pulse_sample_ad2s1210(void)
{
    GPIO_writePin(RDC_SAMPLE, 0);
    SysCtl_delay(15);
    GPIO_writePin(RDC_SAMPLE, 1);
    SysCtl_delay(155);
}


void set_ad2s1210_mode(int16_t mode)
{
    if (mode == MODE_CONFIGURATION)
    {
        GPIO_writePin(RDC_A0, 1);
        GPIO_writePin(RDC_A1, 1);
    }
    else if (mode == MODE_NORMAL_VELOCITY)
    {
        GPIO_writePin(RDC_A0, 0);
        GPIO_writePin(RDC_A1, 1);
    }
    else
    {
        GPIO_writePin(RDC_A0, 0);
        GPIO_writePin(RDC_A1, 0);
    }
    SysCtl_delay(5);
}

#define CHECK_AD2S1210_SPI_TX_EMPTY \
    for (tmp_i = 0; tmp_i < 500; tmp_i++)\
    {\
        if ((HWREG(SPI_AD2S1210_BASE + SPI_O_FFTX) & 0x1F00U) == 0)\
        {\
            break;\
        }\
        NOP;\
    }\
    if (tmp_i == 500)\
    {\
        GPIO_writePin(RDC_WR, 1);\
        return -1;\
    }

#define CHECK_AD2S1210_SPI_RECEIVED \
    for (tmp_i = 0; tmp_i < 500; tmp_i++)\
    {\
        if ((HWREG(SPI_AD2S1210_BASE + SPI_O_FFRX) & 0x1F00U) != 0)\
        {\
            break;\
        }\
        NOP;\
    }\
    if (tmp_i == 500)\
    {\
        GPIO_writePin(RDC_WR, 1);\
        return -1;\
    }

int16_t write_ad2s1210_reg_and_check(uint16_t addr, uint16_t data)
{
    if ((data & 0xF000) != 0)
    {
        return 0;
    }

    uint16_t tmp_i, tmp_data;

    GPIO_writePin(RDC_WR, 1);
    SysCtl_delay(1);
    
    CHECK_AD2S1210_SPI_TX_EMPTY
    GPIO_writePin(RDC_WR, 0);
    SysCtl_delay(1);

    HWREG(SPI_AD2S1210_BASE + SPI_O_TXBUF) = (addr << 8);
    // 等待接受到数据
    CHECK_AD2S1210_SPI_RECEIVED;
    GPIO_writePin(RDC_WR, 1);
    // 丢弃该组值
    HWREG(SPI_AD2S1210_BASE + SPI_O_RXBUF);
    SysCtl_delay(12);

    CHECK_AD2S1210_SPI_TX_EMPTY;
    GPIO_writePin(RDC_WR, 0);
    SysCtl_delay(1);

    HWREG(SPI_AD2S1210_BASE + SPI_O_TXBUF) = (data << 8);
    // 等待接受到数据
    CHECK_AD2S1210_SPI_RECEIVED;
    GPIO_writePin(RDC_WR, 1);
    HWREG(SPI_AD2S1210_BASE + SPI_O_RXBUF);

    SysCtl_delay(155);

    CHECK_AD2S1210_SPI_TX_EMPTY;
    GPIO_writePin(RDC_WR, 0);
    SysCtl_delay(1);
    HWREG(SPI_AD2S1210_BASE + SPI_O_TXBUF) = (addr << 8);
    // 等待接受到数据
    CHECK_AD2S1210_SPI_RECEIVED;

    GPIO_writePin(RDC_WR, 1);

    tmp_data = HWREG(SPI_AD2S1210_BASE + SPI_O_RXBUF);
    SysCtl_delay(155);

    if ((tmp_data & 0x7FU) != data)
    {
        return -1;
    }

    return 0;


}

int16_t read_ad2s1210_reg(uint16_t addr)
{
    int16_t tmp_i, tmp_data;
    CHECK_AD2S1210_SPI_TX_EMPTY;
    GPIO_writePin(RDC_WR, 0);
    SysCtl_delay(1);
    HWREG(SPI_AD2S1210_BASE + SPI_O_TXBUF) = (addr << 8);
    // 等待接受到数据
    CHECK_AD2S1210_SPI_RECEIVED;
    GPIO_writePin(RDC_WR, 1);

    // 丢弃该组值
    HWREG(SPI_AD2S1210_BASE + SPI_O_RXBUF);
    SysCtl_delay(155);

    CHECK_AD2S1210_SPI_TX_EMPTY;
    GPIO_writePin(RDC_WR, 0);
    SysCtl_delay(1);
    HWREG(SPI_AD2S1210_BASE + SPI_O_TXBUF) = (addr << 8);
    // 等待接受到数据
    CHECK_AD2S1210_SPI_RECEIVED;
    GPIO_writePin(RDC_WR, 1);

    tmp_data = HWREG(SPI_AD2S1210_BASE + SPI_O_RXBUF);
    SysCtl_delay(155);

    return tmp_data;
}


















