
#include "enet_lwip.h"

#include "udma.h"

struct pbuf *p;

struct udp_pcb *UdpPcb;
struct ip4_addr ipaddr;
struct ip4_addr ipaddr_broadcast0;

/* CPU1 capture v2 keeps the original transport frame: 8 records x 180
 * bytes, followed by the existing 32-byte Linker response area. These
 * lengths are 32-bit words on CM. The extra fields fit inside each record.
 */
#define AMB_FAST_RECORDS (8U)
#define AMB_RECORD_BYTES (180U)
#define AMB_RESPONSE_BYTES (32U)
#define SYNC_BUFFER_LEN (AMB_FAST_RECORDS * AMB_RECORD_BYTES / 4U)
#define LAZY_BUFFER_LEN (AMB_RESPONSE_BYTES / 4U)
#define ENET_TX_BUFFER_LEN (SYNC_BUFFER_LEN + LAZY_BUFFER_LEN)
#if (AMB_FAST_RECORDS * AMB_RECORD_BYTES != 1440U) || \
    (SYNC_BUFFER_LEN != 360U) || (LAZY_BUFFER_LEN != 8U)
#error CPU1 and CM Ethernet frame lengths do not match capture v2
#endif


// CPU1到CM的共享内存初始化，只读
uint16_t cpu1_to_cm_mem_0[1024];
uint16_t cpu1_to_cm_mem_1[1024];
#pragma DATA_SECTION(cpu1_to_cm_mem_0, "MSGRAM_CPU1_TO_CM_0");
#pragma DATA_SECTION(cpu1_to_cm_mem_1, "MSGRAM_CPU1_TO_CM_1");

uint32_t *payload_p0 = NULL;
uint16_t *payload_lazy_p0_16bit = NULL;


uint32_t *enet_tx_buffer_0 = (uint32_t *)cpu1_to_cm_mem_0;
uint32_t *enet_tx_buffer_1 = (uint32_t *)cpu1_to_cm_mem_1;

uint32_t *enet_local_ip = (uint32_t *)(cpu1_to_cm_mem_0 + 1016);
uint32_t *enet_remote_ip = (uint32_t *)(cpu1_to_cm_mem_0 + 1018);
uint16_t *enet_remote_port = (cpu1_to_cm_mem_0 + 1014);
uint16_t *enet_local_port = (cpu1_to_cm_mem_0 + 1015);

// lazy_enet_tx_buffer_32bit = uint32_t (*)[LAZY_BUFFER_LEN];
uint32_t *lazy_enet_tx_buffer_32bit = (uint32_t *)(cpu1_to_cm_mem_1 + 1008); //uint32_t [8]

uint32_t local_checksum = 0;
uint32_t *remote_checksum = (uint32_t *)(cpu1_to_cm_mem_0 + 1020);
uint16_t *enet_no = cpu1_to_cm_mem_0 + 1023;
uint16_t local_enet_no = 0;

uint16_t sync_buffer_len = 0;
uint16_t lazy_buffer_len = 0;
uint16_t enet_rx_buffer_len = 0;


#define ENET_RX_BUFFER_LEN (8)

// CM到CPU1的共享内存初始化
uint16_t cm_to_cpu1_mem_0[1024];
#pragma DATA_SECTION(cm_to_cpu1_mem_0, "MSGRAM_CM_TO_CPU1_0");
uint16_t cm_to_cpu1_mem_1[1024];
#pragma DATA_SECTION(cm_to_cpu1_mem_1, "MSGRAM_CM_TO_CPU1_1");

// enet_rx_buffer = uint32_t (*)[ENET_RX_BUFFER_LEN];
uint32_t *enet_rx_buffer = (uint32_t *)(cm_to_cpu1_mem_0);

uint16_t *send_state = cm_to_cpu1_mem_1;
uint16_t *init_state = cm_to_cpu1_mem_1 + 1;

uint16_t *test_send_step = cm_to_cpu1_mem_1 + 2;


static void lwip_udp_callback(void *arg, struct udp_pcb *upcb, struct pbuf *p, 
                                const ip_addr_t *addr, u16_t port);



uint16_t loop_i;

#define BROADCAST_UDP_MODE


uint16_t local_port;
uint16_t remote_port;
uint32_t remote_ip;
#define LOCAL_PORT (local_port)
#define REMOTE_PORT (remote_port)



//*****************************************************************************
//
// This example demonstrates the use of the Ethernet Controller.
//
//*****************************************************************************
int
main(void)
{
    unsigned long ulUser0, ulUser1;
    unsigned char pucMACArray[8];

    //
    // Initializing the CM. Loading the required functions to SRAM.
    //
    CM_init();

    SYSTICK_setPeriod(systickPeriodValue);
    SYSTICK_enableCounter();
    SYSTICK_registerInterruptHandler(SysTickIntHandler);
    SYSTICK_enableInterrupt();

    //
    // Enable processor interrupts.
    //
    Interrupt_enableInProcessor();
    
    // Set user/company specific MAC octets
    // (for this code we are using A8-63-F2-00-00-80)
    // 0x00 MACOCT3 MACOCT2 MACOCT1
    ulUser0 = 0x00F263A8;

    // 0x00 MACOCT6 MACOCT5 MACOCT4
    ulUser1 = 0x00800000;

    //
    // Convert the 24/24 split MAC address from NV ram into a 32/16 split MAC
    // address needed to program the hardware registers, then program the MAC
    // address into the Ethernet Controller registers.
    //
    pucMACArray[0] = ((ulUser0 >>  0) & 0xff);
    pucMACArray[1] = ((ulUser0 >>  8) & 0xff);
    pucMACArray[2] = ((ulUser0 >> 16) & 0xff);
    pucMACArray[3] = ((ulUser1 >>  0) & 0xff);
    pucMACArray[4] = ((ulUser1 >>  8) & 0xff);
    pucMACArray[5] = ((ulUser1 >> 16) & 0xff);


    // 从cpu读取配置
    while (*enet_no < 20);
    // 设置本机IP地址
    unsigned long IPAddr = *enet_local_ip; 
    unsigned long NetMask = 0xFFFFFF00;
    unsigned long GWAddr = 0x00000000;
    remote_port = *enet_remote_port;

    // 设置远端IP地址
    remote_ip = *enet_remote_ip;
    local_port = *enet_local_port;

    // 告知CPU已读取完毕变量
    *init_state = 21;

    //
    // Initialize ethernet module.
    //
    Ethernet_init(pucMACArray);

    //
    // Initialze the lwIP library, using DHCP.
    //
    lwIPInit(0, pucMACArray, IPAddr, NetMask, GWAddr, IPADDR_USE_STATIC);

    //
    // Initialize the HTTP webserver daemon.
    //
    httpd_init();


    UdpPcb = udp_new();
    // 绑定0.0.0.0地址, 因为设备只有单网卡因此即为上方设置的IP地址
    udp_bind(UdpPcb, IP_ADDR_ANY, LOCAL_PORT); //绑定本地IP地址和端口号（开发板）

    #ifndef BROADCAST_UDP_MODE
    // 似乎其实不需要切换
    ipaddr.addr = PP_HTONL(remote_ip); //192.168.2.160
    udp_connect(UdpPcb, &ipaddr, REMOTE_PORT); //绑定远端IP地址和端口号（电脑）
    #else
    // 向广播地址发送消息, 仅支持一根网线直连的情况
    ipaddr_broadcast0.addr = PP_HTONL(remote_ip);
    #endif
    


    udp_recv(UdpPcb, lwip_udp_callback, NULL);

    p = pbuf_alloc(PBUF_TRANSPORT, ENET_TX_BUFFER_LEN * 4, PBUF_POOL);

    payload_p0 = (uint32_t *)p->payload;
    payload_lazy_p0_16bit = (uint16_t *)(payload_p0 + SYNC_BUFFER_LEN);


    while(1)
    {
        if ((*enet_no) > 50)
        {
            if (local_enet_no < 50)
            {
                // 初始化
                local_enet_no = (*enet_no);
                *send_state = 0;
                *init_state = 100;
            }

            if (local_enet_no != (*enet_no))
            {
                local_enet_no = 201 - local_enet_no;

                // 告知cpu正在发送，避免cpu试图修改正在发送的ram区域
                (*send_state) = 1;

                (*test_send_step) = 1;

                // 重置指针与长度, 从而实现复用
                p->payload = (void *)payload_p0;
                p->tot_len = ENET_TX_BUFFER_LEN * 4;
                p->len = ENET_TX_BUFFER_LEN * 4;

                (*test_send_step) = 2;

                // 变化enet_no后为偶数则发送缓冲区0，变化后为奇数则发送缓冲区1
                if (local_enet_no % 2 == 0)
                {
                    memcpy(payload_p0, enet_tx_buffer_0, SYNC_BUFFER_LEN * 4);
                }
                else 
                {
                    memcpy(payload_p0, enet_tx_buffer_1, SYNC_BUFFER_LEN * 4);
                }
                memcpy(payload_p0 + SYNC_BUFFER_LEN, lazy_enet_tx_buffer_32bit, \
                        LAZY_BUFFER_LEN * 4);

                local_checksum = *remote_checksum;
                // 计算lazy区域的校验和, 因为lazy区域随时可能写入, 因此在拷贝完成后单独计算
                for (loop_i = 0; loop_i < 16; loop_i++)
                {
                    local_checksum += *(payload_lazy_p0_16bit + loop_i);
                }

                (*test_send_step) = 3;
                
                // udp_send(UdpPcb, p);
                // udp_send展开后的发送流程, 使用了写入时计算的checksum
                struct netif *netif;
                if (UdpPcb->netif_idx != NETIF_NO_INDEX) {
                    netif = netif_get_by_index(UdpPcb->netif_idx);
                } else {
                    /* find the outgoing network interface for this packet */
                    netif = ip_route(&UdpPcb->local_ip, &UdpPcb->remote_ip);
                }

                const ip_addr_t *src_ip;
                if (ip4_addr_isany(ip_2_ip4(&UdpPcb->local_ip)) ||
                    ip4_addr_ismulticast(ip_2_ip4(&UdpPcb->local_ip))) {
                    /* if the local_ip is any or multicast
                    * use the outgoing network interface IP address as source address */
                    src_ip = netif_ip_addr4(netif);
                } else {
                    /* check if UDP PCB local IP address is correct
                    * this could be an old address if netif->ip_addr has changed */
                    // 由于使用固定IP地址而非临时建立连接，因此此部分检查可以注释
                    // if (!ip4_addr_cmp(ip_2_ip4(&(UdpPcb->local_ip)), netif_ip4_addr(netif))) {
                    //     /* local_ip doesn't match, drop the packet */
                    //     return ERR_RTE;
                    // }
                    /* use UDP PCB local IP address as source address */
                    src_ip = &UdpPcb->local_ip;
                }

                (*test_send_step) = 4;


                #ifndef BROADCAST_UDP_MODE
                udp_sendto_if_src_with_pre_checksum(UdpPcb, p, 
                    &UdpPcb->remote_ip, UdpPcb->remote_port, 
                    netif, src_ip, local_checksum, ENET_TX_BUFFER_LEN * 4);
                #else
                // 广播模式下端口
                udp_sendto_if_src_with_pre_checksum(UdpPcb, p, 
                    &ipaddr_broadcast0, REMOTE_PORT, 
                    netif, src_ip, local_checksum, ENET_TX_BUFFER_LEN * 4);
                #endif


                (*test_send_step) = 50;

                *send_state = 0; //1正在发送，0发送完成

            }

        }

    }
}




/** * @brief UDP服务器回调函数 
* @param arg ：传入参数 
* @param upcb：UDP控制块 
* @param p : 网络数据包 
* @param addr：IP地址 
* @param port：端口号 
* @retval 无 */

static void lwip_udp_callback(void *arg, struct udp_pcb *upcb, struct pbuf *p, 
                                const ip_addr_t *addr, u16_t port)
{
    uint32_t data_len = 0;
    struct pbuf *q; 
    if (p != NULL) /* 接收到不为空的数据时 */ 
    { 
        // memset(UDP_RECIVE_Data, 0, (UDP_RX_LEN*4)); /* 数据接收缓冲区清零 */

        for (q = p; q != NULL; q = q->next) /* 遍历完整个pbuf链表 */
        {
            if (q->len > ((ENET_RX_BUFFER_LEN*4) - data_len))
            {
                memcpy(enet_rx_buffer + data_len, q->payload, ((ENET_RX_BUFFER_LEN*4) - data_len));
            }
            else
            {
                memcpy(enet_rx_buffer + data_len, q->payload, q->len);
            }

            data_len += q->len;
            if (data_len > (ENET_RX_BUFFER_LEN*4))
            {
                break;
            }
        }
        pbuf_free(p);/* 释放内存 */
    }

}












