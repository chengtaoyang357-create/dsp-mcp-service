#ifndef __ENET_CONFIG_H__
#define __ENET_CONFIG_H__

// 网络相关配置
#define ENET_LOCAL_IP (0xC0A80216UL)
#define ENET_LOCAL_PORT (6600)
#define ENET_REMOTE_IP (0xFFFFFFFFUL)
#define ENET_REMOTE_PORT (5530)


// 发送数据配置
// 一般来说无需修改
// 需要与CM中的配置保持匹配(CM中的长度为32bit的长度), 
// ENET_SINGLE_PACK_SAMPLE_NUM * ENET_SINGLE_SAMPLE_OFFSET / ENET_DOWN_SAMPLE <= 720的情况下,
// 尽可能接近720(此为cpu中的16bit的长度)
// 需要与上位机的*.formats.c文件保持匹配
// 下方推荐配置以20kHz开关周期为例
// 推荐配置1 每12个开关周期发送一次, 每个开关周期可以发送60个16位数, 约18.3Mbit/s
// #define ENET_SINGLE_PACK_SAMPLE_NUM (12)
// #define ENET_SINGLE_SAMPLE_OFFSET (60)
// 推荐配置2 每8个开关周期发送一次, 每个开关周期可以发送90个16位数, 约27.4Mbit/s
#define ENET_SINGLE_PACK_SAMPLE_NUM (8)
#define ENET_SINGLE_SAMPLE_OFFSET (90)

#define ENET_DOWN_SAMPLE (1)



// 接收数据配置
// 不应被修改
#define ENET_RECV_LEN_2BYTES (16)









#endif


