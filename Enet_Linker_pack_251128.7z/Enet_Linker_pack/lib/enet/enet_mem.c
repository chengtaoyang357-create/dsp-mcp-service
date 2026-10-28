#include "enet_mem.h"


// 初始化CPU1到CM的共享内存区域
uint16_t cpu1_to_cm_mem[2048] = {0};
#pragma DATA_SECTION(cpu1_to_cm_mem, "MSGRAM_CPU_TO_CM");

// 初始化CM到CPU1的共享内存区域，CPU1只读
uint16_t cm_to_cpu1_mem[2048];
#pragma DATA_SECTION(cm_to_cpu1_mem, "MSGRAM_CM_TO_CPU");

uint16_t *enet_tx_buffer_0 = cpu1_to_cm_mem;
uint16_t *enet_tx_buffer_1 = cpu1_to_cm_mem + 1024;

uint16_t *lazy_enet_tx_buffer = cpu1_to_cm_mem + 2032; //uint16_t [16]

uint16_t *enet_no = cpu1_to_cm_mem + 1023;

uint16_t enet_pack_cnt = 0;

uint16_t *enet_rx_buffer = cm_to_cpu1_mem;
uint16_t cpu_shadow_rx_buffer[16];

uint16_t *cm_send_state = (cm_to_cpu1_mem + 1024 + 0);
uint16_t *cm_init_state = (cm_to_cpu1_mem + 1024 + 1);
uint16_t enet_over_time_cnt = 0;

int16_t enet_rx_msg_id = 0;
int16_t enet_rx_this_msg_id = -1;

int16_t enet_down_sample_cnt = 1;
int16_t cm_wait_cnt = 1000;

uint16_t last_enet_pack_cnt = 2048;
uint16_t enet_tx_offset = 0;

uint16_t *current_enet_tx_buffer = cpu1_to_cm_mem;

uint32_t *cpu_enet_checksum = (uint32_t *)(cpu1_to_cm_mem + 1020);
uint32_t cpu_local_enet_checksum = 0;


uint16_t *cm_send_test_step = (cm_to_cpu1_mem + 1024 + 2);


uint32_t *enet_local_ip = (uint32_t *)(cpu1_to_cm_mem + 1016);
uint32_t *enet_remote_ip = (uint32_t *)(cpu1_to_cm_mem + 1018);
uint16_t *enet_remote_port = (cpu1_to_cm_mem + 1014);
uint16_t *enet_local_port = (cpu1_to_cm_mem + 1015);



