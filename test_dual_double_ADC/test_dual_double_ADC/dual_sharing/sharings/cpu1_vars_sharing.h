#ifndef __CPU1_VARS_SHAING_H__
#define __CPU1_VARS_SHAING_H__

#include <stdint.h>
#include "driverlib.h"


// cpu1 read and write
extern int16_t adc_all_channel_cla_shadow[16];
extern int16_t adc_all_channel_cla_shadow2[16];


// cpu2 read and write
extern float32_t Tcmpa;
extern float32_t Tcmpb;
extern float32_t Tcmpc;
extern float32_t dac_iq1;

extern float32_t rotor_pos;
extern float32_t rotor_speed_hz;


typedef struct
{
    uint16_t mode;
    float32_t hz_ref;
    float32_t id_ref;
    float32_t iq_ref;
} Rotor_mode;
extern Rotor_mode rotor_mode_remote;










#endif

