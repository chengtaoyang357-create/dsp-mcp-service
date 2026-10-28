#ifndef __MRAM_H__
#define __MRAM_H__

#include <stdint.h>
#include "driverlib.h"
#include "device.h"
#include "board.h"

/* 
    外部存储芯片PM004MNIATR操作库，非易失性存储器
    存储空间4M，对应地址18位，单次读出16bit数据
    地址0x3FFFF处预先写入数据0x1234，上电时校验，请勿在此处写入数据
*/

#define MRAM_WRITE(address, data) \
        if (address < 0x3FFFFU) {\
            HWREGH(MRAM_SPI_BASE + SPI_O_TXBUF) = 0x0200 | ((address & 0x00FF0000) >> 16);\
            HWREGH(MRAM_SPI_BASE + SPI_O_TXBUF) = (address & 0xFFFF);\
            HWREGH(MRAM_SPI_BASE + SPI_O_TXBUF) = (data & 0xFFFF);\
            while ((HWREGH(MRAM_SPI_BASE + SPI_O_FFRX) & 0x1F00) != 0x0300);\
            HWREGH(MRAM_SPI_BASE + SPI_O_FFRX) &= 0xDFFF; /* 清空FIFO */\
            HWREGH(MRAM_SPI_BASE + SPI_O_FFRX) |= 0x2000; /* 恢复FIFO */\
        }

#define MRAM_READ(address, target) \
        if (address <= 0x3FFFFU) {\
            HWREGH(MRAM_SPI_BASE + SPI_O_TXBUF) = 0x0300 | ((address & 0x00FF0000) >> 16);\
            HWREGH(MRAM_SPI_BASE + SPI_O_TXBUF) = (address & 0xFFFF);\
            HWREGH(MRAM_SPI_BASE + SPI_O_TXBUF) = 0x0000;\
            while ((HWREGH(MRAM_SPI_BASE + SPI_O_FFRX) & 0x1F00) != 0x0300);\
            HWREGH(MRAM_SPI_BASE + SPI_O_RXBUF);\
            HWREGH(MRAM_SPI_BASE + SPI_O_RXBUF);\
            target = HWREGH(MRAM_SPI_BASE + SPI_O_RXBUF);\
            HWREGH(MRAM_SPI_BASE + SPI_O_FFRX) &= 0xDFFF; /* 清空FIFO */\
            HWREGH(MRAM_SPI_BASE + SPI_O_FFRX) |= 0x2000; /* 恢复FIFO */\
        }

#define MRAM_WRITE_32BIT(adress, data) \
        MRAM_WRITE(adress, (data) & 0xFFFF);\
        MRAM_WRITE((adress + 1), ((data) >> 16) & 0xFFFF)



void mram_check(uint16_t *check_bit, uint16_t offset);
uint32_t mram_read_32bit(uint32_t address);

#endif
