

#include "adrc.h"




void init_ADRC(ADRC_controller *adrc, float wo, float wc, float d, float b0,
                                       float fs)
{

    adrc->para.b0 = b0;
    adrc->para.beta1 =  wo;
    adrc->para.beta2 = wo;
    adrc->para.beta3 = wo;
    adrc->para.kP = wc * wc * (wo/(700.0*2.0*3.1415926)) * (wo/(700.0*2.0*3.1415926));
//    adrc->para.kP = wc * wc;
    adrc->para.kD = 2 * wc * d;
//    adrc->para.kD = 2 * wc * d * (wo/1500.0);

    adrc->para.fs = fs;
    adrc->para.Ts = 1.0/fs;

    adrc->LESO.z1 = 0;
    adrc->LESO.z2 = 0;
    adrc->LESO.z3 = 0;

    adrc->LESO.beta4_rate = 0;
    adrc->LESO.z4 = 0;

    adrc->data.ref_1 = 0;
    adrc->data.out = 0;

}





