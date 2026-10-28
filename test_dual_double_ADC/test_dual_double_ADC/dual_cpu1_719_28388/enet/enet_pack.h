#ifndef __ENET_PACK_H__
#define __ENET_PACK_H__

#include <stdlib.h>

#include <stdint.h>
#include "inc/hw_types.h"

// 函数形式的写入大约比宏定义形式的慢0.125微秒
void dump_u16_into_buffer(uint16_t data);
void dump_i16_into_buffer(int16_t data);
void dump_u32_into_buffer(uint32_t data);
void dump_i32_into_buffer(int32_t data);
void dump_f32_into_buffer(float32_t data);
void dump_u64_into_buffer(uint64_t data);
void dump_i64_into_buffer(int64_t data);
void dump_f64_into_buffer(float64_t data);

#define ENET_TX_BUFFER_MACRO (current_enet_tx_buffer + ENET_SINGLE_SAMPLE_OFFSET * enet_pack_cnt)
#define DUMP_U16_INTO_BUFFER_MACRO(data, no) (ENET_TX_BUFFER_MACRO)[(no)] = (data);\
                                                cpu_local_enet_checksum += (data)
#define DUMP_U32_INTO_BUFFER_MACRO(data, no) (ENET_TX_BUFFER_MACRO)[(no)] = ((data) & 0x0000FFFF);\
                                        (ENET_TX_BUFFER_MACRO)[(no + 1)] = ((data >> 16) & 0x0000FFFF);\
                                        cpu_local_enet_checksum += ((data) & 0x0000FFFF);\
                                        cpu_local_enet_checksum += ((data >> 16) & 0x0000FFFF)
#define DUMP_U64_INTO_BUFFER_MACRO(data, no) (ENET_TX_BUFFER_MACRO)[(no)] = ((data) & 0x0000FFFF);\
                                        (ENET_TX_BUFFER_MACRO)[(no + 1)] = ((data >> 16) & 0x0000FFFF);\
                                        (ENET_TX_BUFFER_MACRO)[(no + 2)] = ((data >> 32) & 0x0000FFFF);\
                                        (ENET_TX_BUFFER_MACRO)[(no + 3)] = ((data >> 48) & 0x0000FFFF);\
                                        cpu_local_enet_checksum += ((data) & 0x0000FFFF);\
                                        cpu_local_enet_checksum += ((data >> 16) & 0x0000FFFF);\
                                        cpu_local_enet_checksum += ((data >> 32) & 0x0000FFFF);\
                                        cpu_local_enet_checksum += ((data >> 48) & 0x0000FFFF)
#define DUMP_I16_INTO_BUFFER_MACRO(data, no) DUMP_U16_INTO_BUFFER_MACRO(data, no)
#define DUMP_I32_INTO_BUFFER_MACRO(data, no) DUMP_U32_INTO_BUFFER_MACRO(data, no)
#define DUMP_I64_INTO_BUFFER_MACRO(data, no) DUMP_U64_INTO_BUFFER_MACRO(data, no)
#define DUMP_F32_INTO_BUFFER_MACRO(data, no)\
        (ENET_TX_BUFFER_MACRO)[(no)] = ((__f32_bits_as_u32(data)) & 0x0000FFFF);\
        (ENET_TX_BUFFER_MACRO)[(no + 1)] = ((__f32_bits_as_u32(data) >> 16) & 0x0000FFFF);\
        cpu_local_enet_checksum += ((__f32_bits_as_u32(data)) & 0x0000FFFF);\
        cpu_local_enet_checksum += ((__f32_bits_as_u32(data) >> 16) & 0x0000FFFF)
#define DUMP_F64_INTO_BUFFER_MACRO(data, no)\
        (ENET_TX_BUFFER_MACRO)[(no)] = ((__f64_bits_as_u64(data)) & 0x0000FFFF);\
        (ENET_TX_BUFFER_MACRO)[(no + 1)] = ((__f64_bits_as_u64(data) >> 16) & 0x0000FFFF);\
        (ENET_TX_BUFFER_MACRO)[(no + 2)] = ((__f64_bits_as_u64(data) >> 32) & 0x0000FFFF);\
        (ENET_TX_BUFFER_MACRO)[(no + 3)] = ((__f64_bits_as_u64(data) >> 48) & 0x0000FFFF);\
        cpu_local_enet_checksum += ((__f64_bits_as_u64(data)) & 0x0000FFFF);\
        cpu_local_enet_checksum += ((__f64_bits_as_u64(data) >> 16) & 0x0000FFFF);\
        cpu_local_enet_checksum += ((__f64_bits_as_u64(data) >> 32) & 0x0000FFFF);\
        cpu_local_enet_checksum += ((__f64_bits_as_u64(data) >> 48) & 0x0000FFFF)

#endif

