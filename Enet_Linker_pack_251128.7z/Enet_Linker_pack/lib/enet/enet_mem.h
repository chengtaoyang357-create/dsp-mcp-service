#ifndef __ENET_MEM_H__
#define __ENET_MEM_H__

#include <stdlib.h>

#include <stdint.h>
#include "inc/hw_types.h"


extern uint16_t cpu1_to_cm_mem[];
extern uint16_t cm_to_cpu1_mem[];

extern uint16_t *enet_tx_buffer_0;
extern uint16_t *enet_tx_buffer_1;

extern uint16_t *lazy_enet_tx_buffer;

extern uint16_t *enet_no;

extern uint16_t enet_pack_cnt;

extern uint16_t *enet_rx_buffer;
extern uint16_t cpu_shadow_rx_buffer[];

extern uint16_t *cm_send_state;
extern uint16_t *cm_init_state;
extern uint16_t enet_over_time_cnt;

extern int16_t enet_rx_msg_id;
extern int16_t enet_rx_this_msg_id;

extern int16_t enet_down_sample_cnt;
extern int16_t cm_wait_cnt;

extern uint16_t last_enet_pack_cnt;
extern uint16_t enet_tx_offset;

extern uint16_t *current_enet_tx_buffer;



extern uint32_t *cpu_enet_checksum;
extern uint32_t cpu_local_enet_checksum;



extern uint32_t *enet_local_ip;
extern uint32_t *enet_remote_ip;
extern uint16_t *enet_remote_port;
extern uint16_t *enet_local_port;





#endif
