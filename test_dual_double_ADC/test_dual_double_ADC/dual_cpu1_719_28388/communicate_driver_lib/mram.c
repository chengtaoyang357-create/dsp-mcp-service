#include "mram.h"


void mram_check(uint16_t *check_bit, uint16_t offset)
{
    uint16_t mram_check_data;
    MRAM_READ(0x3FFFF, mram_check_data);
    MRAM_READ(0x3FFFF, mram_check_data); // 读取两次，避免初次上电时的误码
    if (mram_check_data != 0x1234)
    {
        MRAM_READ(0x3FFFF, mram_check_data);
        if (mram_check_data != 0x1234) // 再次验证，避免误判断
        {
            (*check_bit) |= (1 << offset);
            HWREGH(MRAM_SPI_BASE + SPI_O_TXBUF) = 0x023F;
            HWREGH(MRAM_SPI_BASE + SPI_O_TXBUF) = 0xFFFF;
            HWREGH(MRAM_SPI_BASE + SPI_O_TXBUF) = 0x1234;
            while ((HWREGH(MRAM_SPI_BASE + SPI_O_FFRX) & 0x1F00) != 0x0300);
            HWREGH(MRAM_SPI_BASE + SPI_O_FFRX) &= 0xDFFF; /* 清空FIFO */
            HWREGH(MRAM_SPI_BASE + SPI_O_FFRX) |= 0x2000; /* 恢复FIFO */
        }
        
    }
}
    


uint32_t mram_read_32bit(uint32_t address)
{
    uint16_t tmp_low_16, tmp_high_16;
    MRAM_READ(address, (tmp_low_16));
    MRAM_READ((address + 1), (tmp_high_16));
    return ((uint32_t)tmp_high_16 << 16) | (uint32_t)tmp_low_16;
}













