
#ifndef __ZCMPWN_H_H__
#define __ZCMPWN_H_H__

#pragma FUNC_ALWAYS_INLINE (cal_zcmpwm_cmp)
void cal_zcmpwm_cmp(float32_t d1, float32_t d2, 
                float32_t *cmpa1, float32_t *cmpb1, float32_t *cmpa2, float32_t *cmpb2,
                float32_t *cmpa3, float32_t *cmpb3, float32_t *cmpa4, float32_t *cmpb4)
{
    static float32_t abs_d1, abs_d2, t_x, t_y, t_t0, t_t0_x, t_t0_x_2t0, t_t0_x_2t0_y;
    static float32_t tmp_cmpa1a4, tmp_cmpb1b3, tmp_cmpa2a3, tmp_cmpb2b4;
    // static float32_t tmp_cmpa1, tmp_cmpb1, tmp_cmpa2, tmp_cmpb2;
    // static float32_t tmp_cmpa3, tmp_cmpb3, tmp_cmpa4, tmp_cmpb4;
    
    abs_d1 = fabsf(d1);
    abs_d2 = fabsf(d2);
    t_x = (abs_d1 + abs_d2) * 0.5;
    t_y = fabsf(abs_d1 - abs_d2) * 0.5;

    t_t0 = (1 - (t_x + t_y)) * 0.25;
    t_t0_x = t_t0 + t_x;
    t_t0_x_2t0 = t_t0_x + t_t0 * 2;
    t_t0_x_2t0_y = t_t0_x_2t0 + t_y;

    tmp_cmpa1a4 = t_t0_x;
    tmp_cmpa2a3 = t_t0;

    if (abs_d1 > abs_d2)
    {
        tmp_cmpb1b3 = t_t0_x_2t0;
        tmp_cmpb2b4 = t_t0_x_2t0_y;
    }
    else 
    {
        tmp_cmpb1b3 = t_t0_x_2t0_y;
        tmp_cmpb2b4 = t_t0_x_2t0;
    }

    if (d1 > 0)
    {
        *cmpa1 = tmp_cmpa1a4;
        *cmpb1 = tmp_cmpb1b3;
        *cmpa2 = tmp_cmpa2a3;
        *cmpb2 = tmp_cmpb2b4;
    }
    else
    {
        *cmpa1 = tmp_cmpa2a3;
        *cmpb1 = tmp_cmpb2b4;
        *cmpa2 = tmp_cmpa1a4;
        *cmpb2 = tmp_cmpb1b3;
    }

    if (d2 > 0)
    {
        *cmpa3 = tmp_cmpa2a3;
        *cmpb3 = tmp_cmpb1b3;
        *cmpa4 = tmp_cmpa1a4;
        *cmpb4 = tmp_cmpb2b4;
    }
    else
    {
        *cmpa3 = tmp_cmpa1a4;
        *cmpb3 = tmp_cmpb2b4;
        *cmpa4 = tmp_cmpa2a3;
        *cmpb4 = tmp_cmpb1b3;
    }


}










#endif
