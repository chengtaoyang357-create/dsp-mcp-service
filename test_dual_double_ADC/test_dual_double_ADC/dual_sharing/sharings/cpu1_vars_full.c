#include "cpu1_vars_sharing.h"

#pragma DATA_SECTION(adc_all_channel_cla_shadow, "MSGRAM_CPU1_TO_CPU2");
int16_t adc_all_channel_cla_shadow[16];
#pragma DATA_SECTION(adc_all_channel_cla_shadow2, "MSGRAM_CPU1_TO_CPU2");
int16_t adc_all_channel_cla_shadow2[16];

#pragma DATA_SECTION(rotor_mode_remote, "MSGRAM_CPU1_TO_CPU2");
Rotor_mode rotor_mode_remote;














