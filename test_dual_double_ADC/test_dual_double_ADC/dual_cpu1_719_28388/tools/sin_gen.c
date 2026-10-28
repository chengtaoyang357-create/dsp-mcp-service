/*
 * sin_gen.c
 *
 *  Created on: 2025年1月8日
 *      Author: MangetsuC
 */


#include "sin_gen.h"

void set_global_sin_gen(Global_sin_gen *gen, float fre, float Ts)
{
    gen->frequency = fre;
    gen->sin_out = 0;
    gen->cos_out = 1;
    gen->deg = 0;
    gen->Ts = Ts;
}

void update_global_sin_gen(Global_sin_gen *gen, float fre)
{
    gen->frequency = fre;
}

void next_global_sin_gen(Global_sin_gen *gen)
{
//    float rads;
    gen->deg += gen->frequency * gen->Ts;
//    rads = __mpy2pif32(gen->deg);
//    if (gen->deg > 360)
//    {
//        gen->deg -= 360;
//    }
//    0-1对应0-2pi, 因此应该取值范围是0-1
    if (gen->deg > 1)
    {
        gen->deg -= 1;
    }
    //gen->sin_out = __sin(gen->count * gen->frequency * APF_SAMPLE_TS * 2 * 3.14159265359);
    //gen->cos_out = __cos(gen->count * gen->frequency * APF_SAMPLE_TS * 2 * 3.14159265359);
    gen->sin_out = __sinpuf32(gen->deg);
    gen->cos_out = __cospuf32(gen->deg);
}



