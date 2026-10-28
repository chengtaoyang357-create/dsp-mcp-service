#include "enet_lib.h"


void enet_init(void)
{
    enet_init_clk();
    enet_init_io();

    *enet_local_ip = ENET_LOCAL_IP;
    *enet_local_port = ENET_LOCAL_PORT;
    *enet_remote_ip = ENET_REMOTE_IP;
    *enet_remote_port = ENET_REMOTE_PORT;

    *enet_no = 21;
    enet_start_cm();
    while (*cm_init_state < 20);

    *enet_no = 100;
}


void enet_decode_rx_and_send_value(void)
{
    if ((enet_rx_buffer)[0] != enet_rx_msg_id)
    {
        uint16_t tmp_enet_loop_i;
        for (tmp_enet_loop_i = 0; tmp_enet_loop_i < 16; tmp_enet_loop_i++)
        {
            cpu_shadow_rx_buffer[tmp_enet_loop_i] = enet_rx_buffer[tmp_enet_loop_i];
        }
        enet_rx_msg_id = (cpu_shadow_rx_buffer)[0];
        uint32_t tmp_enet_p = (uint32_t)((cpu_shadow_rx_buffer)[1]) | \
                                ((uint32_t)((cpu_shadow_rx_buffer)[2]) << 16);
        uint16_t tmp_enet_reset_2bytes = 0;

        uint16_t *tmp_16bit_p = NULL;
        uint32_t *tmp_32bit_p = NULL;
        uint64_t *tmp_64bit_p = NULL;

        uint16_t tmp_16bit_value, tmp_16bit_mask;
        uint32_t tmp_32bit_value, tmp_32bit_mask;
        uint64_t tmp_64bit_value, tmp_64bit_mask;

        switch ((cpu_shadow_rx_buffer)[3] & 0x00FF)
        {
            case 16:
            tmp_enet_reset_2bytes = 1;
            ENET_CHECK_AND_APPLY(cpu_shadow_rx_buffer, tmp_enet_reset_2bytes, \
                tmp_enet_p, tmp_16bit_p, tmp_16bit_mask, tmp_16bit_value, \
                tmp_enet_loop_i, uint16_t);

            ENET_LOAD_AND_SEND(lazy_enet_tx_buffer, cpu_shadow_rx_buffer, tmp_enet_reset_2bytes,\
                enet_rx_msg_id, tmp_16bit_p, tmp_16bit_mask, tmp_16bit_value, tmp_enet_loop_i);

            break;
            case 32:
            tmp_enet_reset_2bytes = 2;
            ENET_CHECK_AND_APPLY(cpu_shadow_rx_buffer, tmp_enet_reset_2bytes, \
                tmp_enet_p, tmp_32bit_p, tmp_32bit_mask, tmp_32bit_value, \
                tmp_enet_loop_i, uint32_t);

            ENET_LOAD_AND_SEND(lazy_enet_tx_buffer, cpu_shadow_rx_buffer, tmp_enet_reset_2bytes,\
                enet_rx_msg_id, tmp_32bit_p, tmp_32bit_mask, tmp_32bit_value, tmp_enet_loop_i);
            break;
            case 64:
            tmp_enet_reset_2bytes = 4;
            ENET_CHECK_AND_APPLY(cpu_shadow_rx_buffer, tmp_enet_reset_2bytes, \
                tmp_enet_p, tmp_64bit_p, tmp_64bit_mask, tmp_64bit_value, \
                tmp_enet_loop_i, uint64_t);

            ENET_LOAD_AND_SEND(lazy_enet_tx_buffer, cpu_shadow_rx_buffer, tmp_enet_reset_2bytes,\
                enet_rx_msg_id, tmp_64bit_p, tmp_64bit_mask, tmp_64bit_value, tmp_enet_loop_i);
            break;
        }
    }
}






