#ifndef __ENET_PARSER_H__
#define __ENET_PARSER_H__

#define ENET_CHECK_AND_APPLY(buffer, len, check_p, target_p, mask, value, loop_i, type)\
    if (((uint32_t)((buffer)[3 + (len*2) + 1]) | \
        (uint32_t)((buffer)[3 + (len*2) + 2]) << 16)\
        == check_p)\
    {\
        target_p = (type *)check_p;\
        mask = 0;\
        for (loop_i = 0; loop_i < len; loop_i++)\
        {\
            mask |= ((type)((buffer)[3 + loop_i + 1]) << (16*loop_i));\
        }\
        if (buffer[3] < 0x00FF)\
        {\
            value = 0;\
            for (loop_i = 0; loop_i < len; loop_i++)\
            {\
                value |= ((type)((buffer)[3 + len + loop_i + 1]) << (16*loop_i));\
            }\
            *target_p = ((*target_p) & (~mask)) | (value & mask);\
        }\
    }


#define ENET_LOAD_AND_SEND(send_buffer, rx_buffer, len, msg_id, pointer, mask, value, loop_i)\
    for (loop_i = 1; loop_i < 4 + len; loop_i++)\
    {\
        send_buffer[loop_i] = rx_buffer[loop_i];\
    }\
    value = (*pointer) & mask;\
    for (loop_i = 0; loop_i < len; loop_i++)\
    {\
        send_buffer[4 + len + loop_i] = \
        ((value >> (16 * loop_i)) & 0xFFFF);\
    }\
    for (loop_i = 0; loop_i < 2; loop_i++)\
    {\
        send_buffer[4 + len * 2 + loop_i] = \
        rx_buffer[4 + len * 2 + loop_i];\
    }\
    send_buffer[0] = msg_id



    // if (((uint32_t)((rx_buffer)[3 + (len*2) + 1]) | \
    //     (uint32_t)((rx_buffer)[3 + (len*2) + 2]) << 16)\
    //     == (uint32_t)pointer)\
    // {\
    //     for (loop_i = 1; loop_i < 4 + len; loop_i++)\
    //     {\
    //         send_buffer[loop_i] = rx_buffer[loop_i];\
    //     }\
    //     value = (*pointer) & mask;\
    //     for (loop_i = 0; loop_i < len; loop_i++)\
    //     {\
    //         send_buffer[4 + len + loop_i] = \
    //         ((value >> (16 * loop_i)) & 0xFFFF);\
    //     }\
    //     for (loop_i = 0; loop_i < 2; loop_i++)\
    //     {\
    //         send_buffer[4 + len * 2 + loop_i] = \
    //         rx_buffer[4 + len * 2 + loop_i];\
    //     }\
    //     send_buffer[0] = msg_id;\
    // }











#endif

