
#ifndef IQ_H_
#define IQ_H_

#include <stdint.h>
#include "inc/hw_types.h"
#include "math.h"

typedef struct {
    float32_t sin_phi;
    float32_t cos_phi;
    float32_t alpha;
    float32_t last_I;
    float32_t last_Q;
    float32_t Cur_phi;
    float32_t Cur_amp;
} CURRENT_PHI;

void cal_current_phi(CURRENT_PHI *IQ, float32_t cur);
void init_current_phi(CURRENT_PHI *IQ, float32_t alpha);

#endif



