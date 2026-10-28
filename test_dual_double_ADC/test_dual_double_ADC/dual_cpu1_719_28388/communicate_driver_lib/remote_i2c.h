#ifndef __REMOTE_I2C_H__
#define __REMOTE_I2C_H__

#include <stdint.h>
#include "driverlib.h"
#include "device.h"
#include "board.h"
#include "inc/hw_i2c.h"

#define F32_TO_DAC_16BIT_DATA(x) (__f32toui16r(__fsat((x + 2.5f), 5.0f, 0.0f) * 13107.0f))



void set_bias_voltage(uint16_t channel, float32_t voltage);


















#endif
