

#ifndef TUNING_SIN_GEN_H_
#define TUNING_SIN_GEN_H_


typedef struct{
    float sin_out;
    float cos_out;
    float frequency;
    float deg;
    float Ts;

} Global_sin_gen;


void set_global_sin_gen(Global_sin_gen *gen, float fre, float Ts);
void update_global_sin_gen(Global_sin_gen *gen, float fre);
void next_global_sin_gen(Global_sin_gen *gen);








#endif /* TUNING_SIN_GEN_H_ */
