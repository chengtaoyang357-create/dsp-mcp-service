#include "remote_i2c.h"


void set_bias_voltage(uint16_t channel, float32_t voltage)
{
    float32_t tmp_voltage;
    uint16_t voltage_16bit;
    if (channel > 0x05)
    {
        return;
    }
    // 719改配置电阻后，DAC到加法器输出为±5V
    tmp_voltage = __fsat(voltage, 5.0f, -5.0f);
    tmp_voltage *= 0.5;
    voltage_16bit = F32_TO_DAC_16BIT_DATA(tmp_voltage);

    while (HWREGH(remote_i2c_BASE + I2C_O_MDR) & 0x0800 != 0);
    while (HWREGH(remote_i2c_BASE + I2C_O_STR) & 0x1000 != 0);
    I2C_sendStartCondition(remote_i2c_BASE);
    I2C_putData(remote_i2c_BASE, 0x30 | channel);
    I2C_putData(remote_i2c_BASE, (voltage_16bit & 0xFF00) >> 8);
    I2C_putData(remote_i2c_BASE, voltage_16bit & 0x00FF);

    
}










