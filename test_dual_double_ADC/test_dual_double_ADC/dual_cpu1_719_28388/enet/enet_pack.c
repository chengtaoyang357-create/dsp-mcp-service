#include "enet_pack.h"
#include "enet_mem.h"
#include "enet_config.h"

#define ENET_RESET_OFFSET if (last_enet_pack_cnt != enet_pack_cnt)\
                            {last_enet_pack_cnt = enet_pack_cnt;enet_tx_offset = 0;}

#ifndef BUFFER_WRITE_NOCHECK
    #define ENET_CHECK_BUFFER_WRITE(len) if(enet_tx_offset+len>=ENET_SINGLE_SAMPLE_OFFSET){return;}
#else
    #define ENET_CHECK_BUFFER_WRITE(len)
#endif

// #pragma FUNC_ALWAYS_INLINE (dump_u16_into_buffer)
void dump_u16_into_buffer(uint16_t data)
{
    ENET_RESET_OFFSET;
    ENET_CHECK_BUFFER_WRITE(1);
    ENET_TX_BUFFER_MACRO[enet_tx_offset] = data;
    cpu_local_enet_checksum += data;
    enet_tx_offset += 1;
}

// #pragma FUNC_ALWAYS_INLINE (dump_i16_into_buffer)
void dump_i16_into_buffer(int16_t data)
{
    ENET_RESET_OFFSET;
    ENET_CHECK_BUFFER_WRITE(1);
    ENET_TX_BUFFER_MACRO[enet_tx_offset] = data;
    cpu_local_enet_checksum += data;
    enet_tx_offset += 1;
}

// #pragma FUNC_ALWAYS_INLINE (dump_u32_into_buffer)
void dump_u32_into_buffer(uint32_t data)
{
    ENET_RESET_OFFSET;
    ENET_CHECK_BUFFER_WRITE(2);
    ENET_TX_BUFFER_MACRO[enet_tx_offset] = data & 0x0000FFFF;
    ENET_TX_BUFFER_MACRO[enet_tx_offset + 1] = (data >> 16) & 0x0000FFFF;
    // 重新进行一次移位比访问ENET_TX_BUFFER_MACRO并读取更快
    cpu_local_enet_checksum += data & 0x0000FFFF;
    cpu_local_enet_checksum += (data >> 16) & 0x0000FFFF;
    enet_tx_offset += 2;
}

// #pragma FUNC_ALWAYS_INLINE (dump_i32_into_buffer)
void dump_i32_into_buffer(int32_t data)
{
    ENET_RESET_OFFSET;
    ENET_CHECK_BUFFER_WRITE(2);
    ENET_TX_BUFFER_MACRO[enet_tx_offset] = data & 0x0000FFFF;
    ENET_TX_BUFFER_MACRO[enet_tx_offset + 1] = (data >> 16) & 0x0000FFFF;
    cpu_local_enet_checksum += data & 0x0000FFFF;
    cpu_local_enet_checksum += (data >> 16) & 0x0000FFFF;
    enet_tx_offset += 2;
}

// #pragma FUNC_ALWAYS_INLINE (dump_f32_into_buffer)
void dump_f32_into_buffer(float32_t data)
{
    ENET_RESET_OFFSET;
    ENET_CHECK_BUFFER_WRITE(2);
    ENET_TX_BUFFER_MACRO[enet_tx_offset] = __f32_bits_as_u32(data) & 0x0000FFFF;
    ENET_TX_BUFFER_MACRO[enet_tx_offset + 1] = (__f32_bits_as_u32(data) >> 16) & 0x0000FFFF;

    cpu_local_enet_checksum += __f32_bits_as_u32(data) & 0x0000FFFF;
    cpu_local_enet_checksum += (__f32_bits_as_u32(data) >> 16) & 0x0000FFFF;
    enet_tx_offset += 2;
}

// #pragma FUNC_ALWAYS_INLINE (dump_u64_into_buffer)
void dump_u64_into_buffer(uint64_t data)
{
    ENET_RESET_OFFSET;
    ENET_CHECK_BUFFER_WRITE(4);
    ENET_TX_BUFFER_MACRO[enet_tx_offset] = data & 0x0000FFFF;
    ENET_TX_BUFFER_MACRO[enet_tx_offset + 1] = (data >> 16) & 0x0000FFFF;
    ENET_TX_BUFFER_MACRO[enet_tx_offset + 2] = (data >> 32) & 0x0000FFFF;
    ENET_TX_BUFFER_MACRO[enet_tx_offset + 3] = (data >> 48) & 0x0000FFFF;
    cpu_local_enet_checksum += data & 0x0000FFFF;
    cpu_local_enet_checksum += (data >> 16) & 0x0000FFFF;
    cpu_local_enet_checksum += (data >> 32) & 0x0000FFFF;
    cpu_local_enet_checksum += (data >> 48) & 0x0000FFFF;
    enet_tx_offset += 4;
}

// #pragma FUNC_ALWAYS_INLINE (dump_i64_into_buffer)
void dump_i64_into_buffer(int64_t data)
{
    ENET_RESET_OFFSET;
    ENET_CHECK_BUFFER_WRITE(4);
    ENET_TX_BUFFER_MACRO[enet_tx_offset] = data & 0x0000FFFF;
    ENET_TX_BUFFER_MACRO[enet_tx_offset + 1] = (data >> 16) & 0x0000FFFF;
    ENET_TX_BUFFER_MACRO[enet_tx_offset + 2] = (data >> 32) & 0x0000FFFF;
    ENET_TX_BUFFER_MACRO[enet_tx_offset + 3] = (data >> 48) & 0x0000FFFF;
    cpu_local_enet_checksum += data & 0x0000FFFF;
    cpu_local_enet_checksum += (data >> 16) & 0x0000FFFF;
    cpu_local_enet_checksum += (data >> 32) & 0x0000FFFF;
    cpu_local_enet_checksum += (data >> 48) & 0x0000FFFF;
    enet_tx_offset += 4;
}

void dump_f64_into_buffer(float64_t data)
{
    ENET_RESET_OFFSET;
    ENET_CHECK_BUFFER_WRITE(4);
    ENET_TX_BUFFER_MACRO[enet_tx_offset] = __f64_bits_as_u64(data) & 0x0000FFFF;
    ENET_TX_BUFFER_MACRO[enet_tx_offset + 1] = (__f64_bits_as_u64(data) >> 16) & 0x0000FFFF;
    ENET_TX_BUFFER_MACRO[enet_tx_offset + 2] = (__f64_bits_as_u64(data) >> 32) & 0x0000FFFF;
    ENET_TX_BUFFER_MACRO[enet_tx_offset + 3] = (__f64_bits_as_u64(data) >> 48) & 0x0000FFFF;
    cpu_local_enet_checksum += __f64_bits_as_u64(data) & 0x0000FFFF;
    cpu_local_enet_checksum += (__f64_bits_as_u64(data) >> 16) & 0x0000FFFF;
    cpu_local_enet_checksum += (__f64_bits_as_u64(data) >> 32) & 0x0000FFFF;
    cpu_local_enet_checksum += (__f64_bits_as_u64(data) >> 48) & 0x0000FFFF;
    enet_tx_offset += 4;
}
