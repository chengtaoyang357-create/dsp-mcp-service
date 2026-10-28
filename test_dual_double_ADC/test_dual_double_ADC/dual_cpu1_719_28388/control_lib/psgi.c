#include "psgi.h"


void init_psgi_controller(PSGI_controller *psgi, float32_t fs)
{
    psgi->data.y_0 = 0;

    psgi->last_delay_deg = 0;
    psgi->last_fre = 0;
    psgi->omega = 0;
    
    psgi->fs = fs;
    psgi->Ts = __divf32(1, fs);

    psgi->tri.cos_phi = 1;
    psgi->tri.sin_phi = 0;

    psgi->data.x1 = 0;
    psgi->data.x2 = 0;
}















