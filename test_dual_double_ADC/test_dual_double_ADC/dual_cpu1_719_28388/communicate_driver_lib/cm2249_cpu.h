#ifndef __CM2249_CPU_H__
#define __CM2249_CPU_H__

#include <stdint.h>
#include "driverlib.h"
#include "device.h"
#include "board.h"

#include "gpio_reg.h"



void wait_cvt_cm2249_finish(void);
void pulse_cvt_cm2249(void);
void release_RD_cm2249(void);
void hold_RD_cm2249(void);
void release_CS_cm2249(uint32_t n_cs_gpio);
void hold_CS_cm2249(uint32_t n_cs_gpio);
void pulse_WR_cm2249(uint32_t n_cs_gpio);
int16_t read_cm2249_data(void);
void write_cm2249_data_for_read(uint16_t t_reg);
void write_cm2249_data_for_write(uint16_t t_reg, uint16_t w_data);
void release_all_cm2249_Ctrl_IO(void);
void switch_ADC_IO_to_CPU1(void);
void switch_ADC_IO_to_CPU1_CLA1(void);
void set_ADC_DBIO_DIRECTION(GPIO_Direction direction);
void reset_full_cm2249(void);
void write_and_check_cm2249(uint32_t n_cs, uint16_t t_reg, uint16_t t_data, uint16_t e_data,
                            uint16_t *c_state_flag, uint16_t flag_offset);
int16_t init_cm2249(uint32_t n_cs);
void switch_all_adc_to_cla(CLA_TaskNumber task_num, CLA_Trigger trigger);










#endif



