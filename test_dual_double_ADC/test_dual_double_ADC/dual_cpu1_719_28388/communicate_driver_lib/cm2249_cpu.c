#include "cm2249_cpu.h"
#include "hw_cm2249.h"


void wait_cvt_cm2249_finish(void)
{
    while (GPIO_readPin(ADC_BUSY_OD) != 0)
    {
        NOP;
    }
}

void pulse_cvt_cm2249(void)
{
    GPIO_writePin(ADC_CONVST, 1);
    // convst高电平不小于50ns
    SysCtl_delay(1);
    GPIO_writePin(ADC_CONVST, 0);
    // 等待busy信号建立
    SysCtl_delay(1);
}

void release_RD_cm2249(void)
{
    GPIO_writePin(ADC_RD, 1);
    SysCtl_delay(1);
}

void hold_RD_cm2249(void)
{
    GPIO_writePin(ADC_RD, 0);
    SysCtl_delay(1);
}

void release_CS_cm2249(uint32_t n_cs_gpio)
{
    GPIO_writePin(n_cs_gpio, 1);
    SysCtl_delay(1000);
}

void hold_CS_cm2249(uint32_t n_cs_gpio)
{
    GPIO_writePin(n_cs_gpio, 0);
    SysCtl_delay(1000);
}

void pulse_WR_cm2249(uint32_t n_cs_gpio)
{
    // GPIO_writePin(n_cs_gpio, 0);
    // NOP;NOP;
    hold_CS_cm2249(n_cs_gpio);

    GPIO_writePin(ADC_WR, 0);
    SysCtl_delay(2);
    GPIO_writePin(ADC_WR, 1);
    SysCtl_delay(5);

    release_CS_cm2249(n_cs_gpio);
    // GPIO_writePin(n_cs_gpio, 1);
}

int16_t read_cm2249_data(void)
{
    volatile uint32_t IO_reg_data; 
    volatile int16_t cm2249_data;
    IO_reg_data = GPIO_readPortData(GPIO_PORT_C);
    cm2249_data = ((IO_reg_data & 0x000000FFU) + ((IO_reg_data & 0x000FF000U) >> 4));

    return cm2249_data;
}

void write_cm2249_data_for_read(uint16_t t_reg)
{
    uint32_t tmp = 0;
    GPIO_clearPortPins(GPIO_PORT_C, 0x000FF0FF);
    tmp = (((uint32_t)t_reg) << 13);
    GPIO_setPortPins(GPIO_PORT_C, tmp);
}

void write_cm2249_data_for_write(uint16_t t_reg, uint16_t w_data)
{
    uint32_t tmp = 0;
    tmp = ((((uint32_t)t_reg) << 13) | (0x00080000) | 
            ((uint32_t)w_data & 0x000000FF) | (((uint32_t)w_data & 0x00000100) << 4));
    GPIO_clearPortPins(GPIO_PORT_C, 0x000FF0FF);
    GPIO_setPortPins(GPIO_PORT_C, tmp);
}

void release_all_cm2249_Ctrl_IO(void)
{
    GPIO_writePin(ADC_WR, 1);
    GPIO_writePin(ADC_RD, 1);
    GPIO_writePin(ADC_CS0, 1);
    GPIO_writePin(ADC_CS1, 1);
    GPIO_writePin(ADC_CS2, 1);
    GPIO_writePin(ADC_CS3, 1);
}

/*
    void switch_ADC_IO_to_CPU1(void)

    将ADC相关引脚（RESET除外）的控制权移交给CPU1，由于初始化时就是这样设置的，所以没什么用
*/

void switch_ADC_IO_to_CPU1(void)
{
    EALLOW;
    GPIO_setControllerCore(ADC_CONVST, GPIO_CORE_CPU1);
    GPIO_setControllerCore(ADC_BUSY_OD, GPIO_CORE_CPU1);
    GPIO_setControllerCore(ADC_CS3, GPIO_CORE_CPU1);
    GPIO_setControllerCore(ADC_CS2, GPIO_CORE_CPU1);
    GPIO_setControllerCore(ADC_CS1, GPIO_CORE_CPU1);
    GPIO_setControllerCore(ADC_CS0, GPIO_CORE_CPU1);
    GPIO_setControllerCore(ADC_RD, GPIO_CORE_CPU1);
    GPIO_setControllerCore(ADC_WR, GPIO_CORE_CPU1);
    GPIO_setControllerCore(ADC_RESET, GPIO_CORE_CPU1); //复位引脚永远由CPU1控制
    GPIO_setControllerCore(ADC_DB0, GPIO_CORE_CPU1);
    GPIO_setControllerCore(ADC_DB1, GPIO_CORE_CPU1);
    GPIO_setControllerCore(ADC_DB2, GPIO_CORE_CPU1);
    GPIO_setControllerCore(ADC_DB3, GPIO_CORE_CPU1);
    GPIO_setControllerCore(ADC_DB4, GPIO_CORE_CPU1);
    GPIO_setControllerCore(ADC_DB5, GPIO_CORE_CPU1);
    GPIO_setControllerCore(ADC_DB6, GPIO_CORE_CPU1);
    GPIO_setControllerCore(ADC_DB7, GPIO_CORE_CPU1);
    GPIO_setControllerCore(ADC_DB8, GPIO_CORE_CPU1);
    GPIO_setControllerCore(ADC_DB9, GPIO_CORE_CPU1);
    GPIO_setControllerCore(ADC_DB10, GPIO_CORE_CPU1);
    GPIO_setControllerCore(ADC_DB11, GPIO_CORE_CPU1);
    GPIO_setControllerCore(ADC_DB12, GPIO_CORE_CPU1);
    GPIO_setControllerCore(ADC_DB13, GPIO_CORE_CPU1);
    GPIO_setControllerCore(ADC_DB14, GPIO_CORE_CPU1);
    GPIO_setControllerCore(ADC_DB15, GPIO_CORE_CPU1);
    EDIS;
}

/*
    void switch_ADC_IO_to_CPU1_CLA1(void)

    将ADC相关引脚（RESET除外）的控制权移交给CPU1_CLA1，在初始设置完成后使用使ADC进入工作状态
*/

void switch_ADC_IO_to_CPU1_CLA1(void)
{
    EALLOW;
    GPIO_setControllerCore(ADC_CONVST, GPIO_CORE_CPU1_CLA1);
    GPIO_setControllerCore(ADC_BUSY_OD, GPIO_CORE_CPU1_CLA1);
    GPIO_setControllerCore(ADC_CS3, GPIO_CORE_CPU1_CLA1);
    GPIO_setControllerCore(ADC_CS2, GPIO_CORE_CPU1_CLA1);
    GPIO_setControllerCore(ADC_CS1, GPIO_CORE_CPU1_CLA1);
    GPIO_setControllerCore(ADC_CS0, GPIO_CORE_CPU1_CLA1);
    GPIO_setControllerCore(ADC_RD, GPIO_CORE_CPU1_CLA1);
    GPIO_setControllerCore(ADC_WR, GPIO_CORE_CPU1_CLA1);
    // GPIO_setControllerCore(ADC_RESET, GPIO_CORE_CPU1_CLA1); //复位引脚永远由CPU1控制
    GPIO_setControllerCore(ADC_DB0, GPIO_CORE_CPU1_CLA1);
    GPIO_setControllerCore(ADC_DB1, GPIO_CORE_CPU1_CLA1);
    GPIO_setControllerCore(ADC_DB2, GPIO_CORE_CPU1_CLA1);
    GPIO_setControllerCore(ADC_DB3, GPIO_CORE_CPU1_CLA1);
    GPIO_setControllerCore(ADC_DB4, GPIO_CORE_CPU1_CLA1);
    GPIO_setControllerCore(ADC_DB5, GPIO_CORE_CPU1_CLA1);
    GPIO_setControllerCore(ADC_DB6, GPIO_CORE_CPU1_CLA1);
    GPIO_setControllerCore(ADC_DB7, GPIO_CORE_CPU1_CLA1);
    GPIO_setControllerCore(ADC_DB8, GPIO_CORE_CPU1_CLA1);
    GPIO_setControllerCore(ADC_DB9, GPIO_CORE_CPU1_CLA1);
    GPIO_setControllerCore(ADC_DB10, GPIO_CORE_CPU1_CLA1);
    GPIO_setControllerCore(ADC_DB11, GPIO_CORE_CPU1_CLA1);
    GPIO_setControllerCore(ADC_DB12, GPIO_CORE_CPU1_CLA1);
    GPIO_setControllerCore(ADC_DB13, GPIO_CORE_CPU1_CLA1);
    GPIO_setControllerCore(ADC_DB14, GPIO_CORE_CPU1_CLA1);
    GPIO_setControllerCore(ADC_DB15, GPIO_CORE_CPU1_CLA1);
    EDIS;
}

/*
    void set_ADC_DBIO_DIRECTION(GPIO_Direction direction)

    设置DBIO接口的方向

    direction：接口方向，可以输入GPIO_DIR_MODE_IN、GPIO_DIR_MODE_OUT
*/

void set_ADC_DBIO_DIRECTION(GPIO_Direction direction)
{
    volatile uint32_t *gpioDataReg;
    EALLOW;

    gpioDataReg = (uint32_t *)((uintptr_t)GPIOCTRL_BASE) +
                  ((uint32_t)GPIO_PORT_C * GPIO_CTRL_REGS_STEP);

    if (direction == GPIO_DIR_MODE_IN)
    {
        gpioDataReg[GPIO_GPxDIR_INDEX] &= 0xFFF00F00U;
    }
    else 
    {
        gpioDataReg[GPIO_GPxDIR_INDEX] |= 0x000FF0FFU;
    }
    EDIS;
}

/*
    void reset_full_cm2249(void)

    完全复位CM2249芯片
*/

void reset_full_cm2249(void)
{
    GPIO_writePin(ADC_RESET, 1);
    GPIO_writePin(ADC_RESET, 0);
    DEVICE_DELAY_US(5);
    GPIO_writePin(ADC_RESET, 1);
    DEVICE_DELAY_US(15000);
}

/*  
    void write_and_check_cm2249(uint32_t n_cs, uint16_t t_reg, uint16_t t_data, uint16_t e_data,
                                uint16_t *c_state_flag, uint16_t flag_offset)

    写入CM2249寄存器并回读检查，如果不匹配将c_state_flag的第flag_offset位置1

    n_cs：片选信号，可以输入ADC_CS0、ADC_CS1、ADC_CS2、ADC_CS3

    t_reg：目标寄存器地址

    t_data：目标数据

    e_data：期望数据

    c_state_flag：错误标志变量的指针

    flag_offset：偏移量
*/

void write_and_check_cm2249(uint32_t n_cs, uint16_t t_reg, uint16_t t_data, uint16_t e_data,
                            uint16_t *c_state_flag, uint16_t flag_offset)
{
    volatile uint16_t cm2249_readback_data, real_e_data;

    real_e_data = e_data | (t_reg << 9);

    release_all_cm2249_Ctrl_IO();

    set_ADC_DBIO_DIRECTION(GPIO_DIR_MODE_OUT);
    SysCtl_delay(50);

    write_cm2249_data_for_write(t_reg, t_data);
    SysCtl_delay(1);
    pulse_WR_cm2249(n_cs);

    write_cm2249_data_for_read(t_reg);
    SysCtl_delay(1);
    pulse_WR_cm2249(n_cs);
    set_ADC_DBIO_DIRECTION(GPIO_DIR_MODE_IN);
    SysCtl_delay(50);

    hold_CS_cm2249(n_cs);
    hold_RD_cm2249();
    cm2249_readback_data = read_cm2249_data();
    release_RD_cm2249();
    release_CS_cm2249(n_cs);

    if (cm2249_readback_data != real_e_data)
    {
        (*c_state_flag) |= (0x0001 << flag_offset);
    }
}


int16_t init_cm2249(uint32_t n_cs)
{
    uint16_t loop_i;
    int16_t init_adc_all_ch[16] = {0};
    uint16_t init_adc_state_check = 0x0000U;

    release_all_cm2249_Ctrl_IO();

    // 使能突发序列器模式
    write_and_check_cm2249(n_cs, CM2249_CONFIG, 
                            (CM2249_CONFIG_BURSTEN | CM2249_CONFIG_SEQEN), 0x0060U, 
                            &init_adc_state_check, 0);

    
    // 初始化通道输入范围为-2.5V至+2.5V
    for (loop_i = 0; loop_i < 4; loop_i++)
    {
        write_and_check_cm2249(n_cs, CM2249_RANGE_A1 + loop_i, 
        CM2249_GEN_V3210_RANGE(CM2249_2V5,CM2249_2V5,CM2249_2V5,CM2249_2V5), 0x0055U, 
                            &init_adc_state_check, 1 + loop_i);
        
    }

    for (loop_i = 0; loop_i < 7; loop_i++)
    {
        write_and_check_cm2249(n_cs, CM2249_STACK_START + loop_i, 
                            (CM2249_ASEL_CCHECK | CM2249_BSEL_CCHECK), 0x00BBU, 
                            &init_adc_state_check, 5+loop_i);
        
    }

    write_and_check_cm2249(n_cs, CM2249_STACK_START + 0x07U, 
                (CM2249_SSREN | CM2249_ASEL_CCHECK | CM2249_BSEL_CCHECK), 0x01BBU, 
                            &init_adc_state_check, 5+7);

    // 进行一次伪转换使CM2249读取所有寄存器配置值
    pulse_cvt_cm2249();
    wait_cvt_cm2249_finish();

    // 检查通讯端口是否正常
    pulse_cvt_cm2249();
    wait_cvt_cm2249_finish();

    hold_CS_cm2249(n_cs);
    for (loop_i = 0; loop_i < 16; loop_i++)
    {
        hold_RD_cm2249();
        init_adc_all_ch[loop_i]=read_cm2249_data();
        release_RD_cm2249();
    }

    release_CS_cm2249(n_cs);

    for (loop_i = 0; loop_i < 16; loop_i += 2)
    {
        // A通道数据应该为0xAAAA，B通道数据应该为0x5555
        if ((init_adc_all_ch[loop_i] != 0xAAAAU) | 
            (init_adc_all_ch[loop_i+1] != 0x5555U))
        {
            init_adc_state_check |= 0x8000U;
        }
    }

    // 设置转换序列寄存器为V0A-V7B
    for (loop_i = 0; loop_i < 7; loop_i++)
    {
        write_and_check_cm2249(n_cs, CM2249_STACK_START + loop_i, 
            0x0000U + (loop_i << 4) + loop_i, 0x0000U + (loop_i << 4) + loop_i, 
                            &init_adc_state_check, 5+loop_i);
        
    }

    write_and_check_cm2249(n_cs, CM2249_STACK_START + 7, 
                            (CM2249_SSREN | 0x0077U), 0x0177U, 
                            &init_adc_state_check, 5+7);

    // 进行一次伪转换使CM2249读取所有寄存器配置值
    pulse_cvt_cm2249();
    wait_cvt_cm2249_finish();

    if (init_adc_state_check == 0)
    {
        return 0;
    }
    else
    {
        return 1;
    }
}

void switch_all_adc_to_cla(CLA_TaskNumber task_num, CLA_Trigger trigger)
{
    set_ADC_DBIO_DIRECTION(GPIO_DIR_MODE_IN);
    switch_ADC_IO_to_CPU1_CLA1();
    EALLOW;
    CLA_setTriggerSource(task_num, trigger);
    EDIS;
}





















