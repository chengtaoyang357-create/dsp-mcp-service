#include "cpu1_vars_sharing.h"


#pragma DATA_SECTION(Tcmpa, "MSGRAM_CPU2_TO_CPU1");
float32_t Tcmpa;
#pragma DATA_SECTION(Tcmpb, "MSGRAM_CPU2_TO_CPU1");
float32_t Tcmpb;
#pragma DATA_SECTION(Tcmpc, "MSGRAM_CPU2_TO_CPU1");
float32_t Tcmpc;
#pragma DATA_SECTION(dac_iq1, "MSGRAM_CPU2_TO_CPU1");
float32_t dac_iq1;

#pragma DATA_SECTION(rotor_speed_hz, "MSGRAM_CPU2_TO_CPU1");
float32_t rotor_speed_hz;
#pragma DATA_SECTION(rotor_pos, "MSGRAM_CPU2_TO_CPU1");
float32_t rotor_pos;










