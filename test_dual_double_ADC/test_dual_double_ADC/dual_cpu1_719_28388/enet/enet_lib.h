#ifndef __ENET_LIB_H__
#define __ENET_LIB_H__

#include "enet_mem.h"
#include "enet_config.h"
#include "enet_pack.h"
#include "enet_parser.h"
#include "enet_init.h"


#define ENET_HEAD_MACRO \
    if ((*cm_init_state > 50) && (enet_down_sample_cnt >= ENET_DOWN_SAMPLE))\
    {\
        enet_down_sample_cnt = 0;\
        if (enet_pack_cnt >= ENET_SINGLE_PACK_SAMPLE_NUM)\
        {\
            if (*cm_send_state == 0)\
            {\
                (*cpu_enet_checksum) = cpu_local_enet_checksum;\
                cpu_local_enet_checksum = 0;\
                (*enet_no) = 201 - (*enet_no);\
            }\
            else\
            {\
                enet_over_time_cnt++;\
            }\
            enet_pack_cnt = 0;\
        }\
    }


#define ENET_WRITE_TX_BUFFER_INSIDE_TOP_MACRO\
    enet_down_sample_cnt++;\
    if ((*cm_init_state > 50) && (enet_down_sample_cnt >= ENET_DOWN_SAMPLE))\
    {\
        if ((*enet_no) % 2 == 1)\
        {\
            current_enet_tx_buffer = enet_tx_buffer_0;\
        }\
        else \
        {\
            current_enet_tx_buffer = enet_tx_buffer_1;\
        }


#define ENET_WRITE_TX_BUFFER_INSIDE_BOTTOM_MACRO\
        enet_pack_cnt++;\
    }
    


void enet_init(void);
void enet_decode_rx_and_send_value(void);














#endif
