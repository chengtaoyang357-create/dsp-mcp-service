//
// Included Files
//
#include "cla1_cpu1.h"

#include "driverlib.h"
#include "device.h"
#include "board.h"

#include "cm2249_cpu.h"
#include "hw_cm2249.h"

#include "enet_init.h"
#include "mram.h"
#include "remote_i2c.h"

#include "PI.h"
#include "PID.h"

#include "epwm_reg.h"
#include "expand_pwm.h"

// tuning
// #include "main_tuning.h"
// #include "tuning_commonucation.h"


// enet
#include "enet_pack.h"
#include "enet_parser.h"

// runtime timer
#include "runtime_timer.h"

// sharing vars
#include "cpu1_vars_sharing.h"

//ZCM
#include "zcm.h"

#include "ipc_lib.h"

// int16_t all_start = 0;
float inj_x1 = 0, inj_x2 = 0, inj_y1 = 0, inj_y2 = 0, inj_z = 0;

// int inj_enable = 0;
// int next_turn = 0;
// int tuning_finish = 0;
// tuning END


__interrupt void INT_myEPWM1_ISR(void);

//
// Main
//

// epwm
#define F32_TO_UINT_SAT(x, x_max) (__min(x_max, __max(0, __f32toui16r(x))))

int16_t time_base_period_set = 0;
float32_t time_base_period = 0;
float32_t d_epwm1a = 0.5, d_epwm1b = 0.5, d_epwm5a = 0.5, d_epwm7a = 0.5;
int16_t epwm_test = 0;
// epwn END

// fsi
uint16_t txBufData[8] = {1, 2, 3, 4, 5, 6, 7, 8};
uint16_t rxDataArray[8] = {0, 0, 0, 0, 0, 0, 0, 0};
// fsi end

// sync clb
int32_t last_sync_delay_match_value = 2;
int32_t sync_delay_match_value = 4932;

// sync clb end


// cla
// dac
// 避免数据竞争
uint16_t dac_all_channel_data_cla[16] = {0x0000U, 0x1000U, 0x2000U, 0x3000U, 
                                0x4000U, 0x5000U, 0x6000U, 0x7000U,
                                0x0000U, 0x1000U, 0x2000U, 0x3000U, 
                                0x4000U, 0x5000U, 0x6000U, 0x7000U};
#pragma DATA_SECTION(dac_all_channel_data_cla, "cpuToCla1MsgRAM");
uint16_t dac_all_channel_data_offset[8] = {8U, 8U, 8U, 8U, 
                                8U, 8U, 8U, 8U};
#pragma DATA_SECTION(dac_all_channel_data_offset, "cpuToCla1MsgRAM");

#define SET_DAC(channel_no, v) dac_all_channel_data_cla[(__min(7, __max(0,channel_no))) + \
                    (8-dac_all_channel_data_offset[(__min(7, __max(0,channel_no)))])] = \
                    (F32_TO_DAC_16BIT_DATA((v)));\
                    dac_all_channel_data_offset[(__min(7, __max(0,channel_no)))] = \
                    (8 - dac_all_channel_data_offset[(__min(7, __max(0,channel_no)))])
extern float32_t Tcmpa;
extern float32_t Tcmpb;
extern float32_t Tcmpc;
extern float32_t dac_iq1;

// adc
extern int16_t adc_all_channel_cla[16]; // CPU1只读
extern int16_t adc_all_channel_cla2[16]; // CPU1只读
extern uint16_t cm2249_busy;
uint16_t busy_wait = 0;
extern int16_t adc_cpu1_to_cpu2_flag;
// adc end

// cla end

// sci
uint16_t sci_rs232_test = 0;

// sci end


// current PI
#define EPWM_FREQUENCY (20000.0f)
PI_controller pi_a1, pi_c1, pi_a2, pi_c2, pi_a3, pi_c3, pi_a4, pi_c4, pi_a5, pi_c5;
#define PI_BUS_VOLTAGE (100.0)

// PI_controller pi_inverter;

//600 1000
// #define PI_RADIAL_FC (800.0)
#define PI_RADIAL_FC (800.0)
#define PI_RADIAL_R (0.22)
// #define PI_RADIAL_L (0.005)
#define PI_RADIAL_L (0.0025)
// #define PI_RADIAL_L (0.00125)
float32_t pi_kP_radial = 2*3.1415926*PI_RADIAL_FC*PI_RADIAL_L/PI_BUS_VOLTAGE;
float32_t pi_kI_radial = 2*3.1415926*PI_RADIAL_FC*PI_RADIAL_R/PI_BUS_VOLTAGE;

// #define PI_AXIAL_FC (1200.0)
#define PI_AXIAL_FC (1200.0)
#define PI_AXIAL_R (1.82)
// #define PI_AXIAL_L (0.00031)
#define PI_AXIAL_L (0.000155)
// #define PI_AXIAL_L (0.0000775)
float32_t pi_kP_axial = 2*3.1415926*PI_AXIAL_FC*PI_AXIAL_L/PI_BUS_VOLTAGE;
float32_t pi_kI_axial = 2*3.1415926*PI_AXIAL_FC*PI_AXIAL_R/PI_BUS_VOLTAGE;

float32_t ia1_ref = 0, ia1_fbk = 0, ic1_ref = 0, ic1_fbk = 0, 
            ia2_ref = 0, ia2_fbk = 0, ic2_ref = 0, ic2_fbk = 0,
            ia3_ref = 0, ia3_fbk = 0, ic3_ref = 0, ic3_fbk = 0,
            ia4_ref = 0, ia4_fbk = 0, ic4_ref = 0, ic4_fbk = 0,
            ia5_ref = 0, ia5_fbk = 0, ic5_ref = 0, ic5_fbk = 0;
float32_t ic4_offset = -0.05, ia4_offset = 0.0125, ic3_offset = -0.13, ia3_offset = -0.25,
            ia1_offset = -0.145, ic1_offset = -0.042, ia2_offset = -0.05, ic2_offset = -0.18,
            ia5_offset = 0.004, ic5_offset = 0.088;
float32_t d_test1=0.3,d_test2=0.2;

typedef struct{
    uint16_t xy1:1;
    uint16_t xy2:1;
    uint16_t z:1;
} control_flag_bit_AMB;

typedef union {
    uint16_t all;
    control_flag_bit_AMB bit;
} control_flag_AMB;

volatile control_flag_AMB control_flag;

// current PI end

// displacement PID

PID_controller pid_x1, pid_y1, pid_x2, pid_y2, pid_z;
float32_t pid_kI_x1 = 0.04, pid_f_c_x1 = 700.0;
float32_t pid_kI_y1 = 0.04, pid_f_c_y1 = 700.0;
float32_t pid_kI_x2 = 0.04, pid_f_c_x2 = 700.0;
float32_t pid_kI_y2 = 0.04, pid_f_c_y2 = 700.0;

float32_t pid_kP_x1 = 0.034; // 0.018
float32_t pid_kD_x1 = 2.4e-05;
float32_t pid_kP_y1 = 0.032;
float32_t pid_kD_y1 = 2.4e-05;
float32_t pid_kP_x2 = 0.037;// 0.02; // 0.022;
float32_t pid_kD_x2 = 3.3e-05;
float32_t pid_kP_y2 = 0.035; //0.012; // 0.020;
float32_t pid_kD_y2 = 3.3e-05;

float32_t pid_kP_z_step_1 = 0.024, pid_kD_z_step_1 = 4.2e-05;
float32_t pid_kP_z_step_2 = 0.028, pid_kD_z_step_2 = 8e-05;
uint32_t pid_z_step_cnt = 0;
float32_t pid_kP_z = 0.024, pid_kD_z = 4.2e-05;
float32_t pid_kI_z = 0.06, pid_f_c_z = 2600.0;
// z--> P = 0.028; D = 8e-05


float32_t disp_x1, disp_y1, disp_x2, disp_y2, disp_z, disp_z1, disp_z2;


float32_t disp_x1_offset = 669, disp_y1_offset = 849,
            disp_x2_offset = 647, disp_y2_offset = 481, 
            disp_z1_offset = 660, disp_z2_offset = 660;

float32_t disp_x1_offset_shadow = -200000, disp_y1_offset_shadow = -200000,
            disp_x2_offset_shadow = -200000, disp_y2_offset_shadow = -200000, 
            disp_z1_offset_shadow = -200000, disp_z2_offset_shadow = -200000;


// displacement PID end

// MRAM SPI

uint16_t mram_state = 0;

// MRAM SPI end

// remote i2c test

uint16_t is_i2c_send = 0, i2c_channel = 0;
float32_t i2c_a_voltage = 0;

// end remote i2c

// enet

#include "enet_lib.h"

// enet end

// auto centering
#include "auto_centering.h"
uint16_t start_auto_centering = 0;
// auto centering end

// zcm
uint16_t zcm_flag=0;
ZCMPWM zcm_x1=ZCMPWM_DEFAULTS,zcm_y1=ZCMPWM_DEFAULTS,zcm_x2=ZCMPWM_DEFAULTS,zcm_y2=ZCMPWM_DEFAULTS,zcm_z=ZCMPWM_DEFAULTS;
//510ns  56+19=75ns 56+166=222ns(44.4)
//uint16_t dead_comp=102,rise_comp=15,fall_comp=44;
// zcm end

#define SINGLE_ADC_CS ADC_CS1

// notch test
// #include "Notch.h"
// NotchFilter y2_notch;

// notch test end

float32_t test_ipm_d = 0.5;


float32_t theta_x1_deg = 0, theta_y1_deg = 0;
float32_t theta_x2_deg = 0, theta_y2_deg = 0;
float32_t A_theta_inv_x1y1 = 1.0, A_theta_inv_x2y2 = 1.0;

#define DEG_TO_RAD (0.01745329252f)

// inject current
#include "sin_gen.h"
Global_sin_gen gsc;

// adrc test
// #include "adrc.h"
// ADRC_controller adrc_x1, adrc_y1, adrc_x2, adrc_y2, adrc_z;
// uint16_t enable_adrc_x1 = 0, enable_adrc_y1 = 0, enable_adrc_x2 = 0, enable_adrc_y2 = 0, enable_adrc_z = 0;

extern uint16_t cm2249_busy;


// PSGI
#include "psgi.h"
PSGI_controller psgi_x1, psgi_y1, psgi_x2, psgi_y2;
float32_t psgi_gain_x1 = 0.4, psgi_gain_y1 = 0.4, psgi_gain_x2 = 0.4, psgi_gain_y2 = 0.4;
float32_t psgi_delay_deg_x1 = 0, psgi_delay_deg_y1 = 0, psgi_delay_deg_x2 = 0, psgi_delay_deg_y2 = 0;
float32_t psgi_fre = 0;
uint16_t is_apply_psgi_x1 = 0, is_apply_psgi_y1 = 0, is_apply_psgi_x2 = 0, is_apply_psgi_y2 = 0;
uint16_t is_auto_deg = 0;
float32_t global_auto_deg;

//phase detector
#include "IQ.h"
float32_t alpha = 2*3.1415926*0.5/(20000.0+2*3.1415926*0.5);
CURRENT_PHI IX1_PHI, IY1_PHI, IX2_PHI, IY2_PHI;

void main(void)
{

    // 初始化设备时钟与外设
    Device_init();

    // sysconfig不生成clb时钟初始化代码
    init_clb_clk_200M();

    // 解锁引脚配置并启用上拉电阻
    Device_initGPIO();

    // 初始化 PIE 并清除 PIE 寄存器，禁用CPU中断
    Interrupt_initModule();

    // 初始化 PIE 向量表并指向 shell Interrupt Service Routines (ISR)
    Interrupt_initVectorTable();

    // 禁用同步与 EPWM 时钟
    EALLOW;
    // SysCtl_disablePeripheral(SYSCTL_PERIPH_CLK_TBCLKSYNC);
    // 仅限多核器件
    SysCtl_disablePeripheral(SYSCTL_PERIPH_CLK_GTBCLKSYNC);
    EDIS; 

    // 按 sysconfig 配置初始化设备
    Board_init();


    // enet初始化
     enet_init(); // capture v2 uses the existing ENET path


    // ipc清空
    CLAER_IPC_FLAG_CPUL_TO_CPUR(IPC_FLAG_ALL);


    // 从syscfg配置中读取TIME BASE PERIOD
    time_base_period_set = (int16_t)HWREGH(myEPWM1_BASE + EPWM_O_TBPRD);
    time_base_period = time_base_period_set * 1.0;

    zcm_x1.time_base_period=time_base_period;
    zcm_y1.time_base_period=time_base_period;
    zcm_x2.time_base_period=time_base_period;
    zcm_y2.time_base_period=time_base_period;
    zcm_z.time_base_period=time_base_period;

    // DAC复位
    GPIO_writePin(DAC_CLR, 0);
    SysCtl_delay(50);
    GPIO_writePin(DAC_CLR, 1);
    // 初始化DAC数据数组
    uint16_t dac_array_i;
    for (dac_array_i = 0; dac_array_i < 8; dac_array_i++)
    {
        dac_all_channel_data_cla[dac_array_i] = 0;
        dac_all_channel_data_cla[dac_array_i + 8] = 0;
    }


    // 外部ADC初始化
    #ifndef NOEXADC
        int16_t adc_init_status = 0;

        switch_ADC_IO_to_CPU1();
        reset_full_cm2249();

        adc_init_status |= init_cm2249(SINGLE_ADC_CS);
        adc_init_status |= (init_cm2249(ADC_CS2) << 1);

        if (adc_init_status != 0)
        {
            ESTOP0;
        }
        else 
        {
            switch_all_adc_to_cla(CLA_TASK_6, CLA_TRIGGER_EPWM2INT);
        }

    #endif

    // 检查MRAM间通信和数据存储是否正常
    mram_check(&mram_state, 0);
    if (mram_state != 0)
    {
        ESTOP0;
    }

    disp_x1_offset = __u32_bits_as_f32(mram_read_32bit(0x30000U));
    disp_y1_offset = __u32_bits_as_f32(mram_read_32bit(0x30002U));
    disp_x2_offset = __u32_bits_as_f32(mram_read_32bit(0x30004U));
    disp_y2_offset = __u32_bits_as_f32(mram_read_32bit(0x30006U));
    disp_z1_offset = __u32_bits_as_f32(mram_read_32bit(0x30008U));
    disp_z2_offset = __u32_bits_as_f32(mram_read_32bit(0x3000AU));
    


    // FSI初始化
    // FSI_resetRxModule(myBoardFSI0_FSIRX_BASE, FSI_RX_MAIN_CORE_RESET);
    // FSI_executeTxFlushSequence(myBoardFSI0_FSITX_BASE, 2);
    // DEVICE_DELAY_US(1);
    // FSI_clearRxModuleReset(myBoardFSI0_FSIRX_BASE, FSI_RX_MAIN_CORE_RESET);
    // FSI_executeTxFlushSequence(myBoardFSI0_FSITX_BASE, 2);

    // FSI_setTxBufferPtr(myBoardFSI0_FSITX_BASE, 0U);
    // FSI_setRxBufferPtr(myBoardFSI0_FSIRX_BASE, 0U);
    // FSI_setTxUserDefinedData(myBoardFSI0_FSITX_BASE, 0x47);


    // notch test
//     NOTCH_INIT(&y2_notch, 85.0, 10.0);


    // PI控制器初始化
    float32_t tmp_PI_Ts, tmp_pi_max, tmp_pi_min, tmp_pi_in_max, tmp_pi_in_min;
    tmp_pi_in_max = 10.0f;
    tmp_pi_in_min = -10.0f;
    tmp_pi_max = 1.0f;
    tmp_pi_min = -1.0f;
    tmp_PI_Ts = 1.0f/EPWM_FREQUENCY;
    init_PI_controller(&pi_a1, pi_kP_radial, pi_kI_radial, tmp_pi_in_max, tmp_pi_in_min,
                        tmp_pi_max, tmp_pi_min, tmp_PI_Ts);
    init_PI_controller(&pi_c1, pi_kP_radial, pi_kI_radial, tmp_pi_in_max, tmp_pi_in_min,
                        tmp_pi_max, tmp_pi_min, tmp_PI_Ts);
    init_PI_controller(&pi_a2, pi_kP_radial, pi_kI_radial, tmp_pi_in_max, tmp_pi_in_min,
                        tmp_pi_max, tmp_pi_min, tmp_PI_Ts);
    init_PI_controller(&pi_c2, pi_kP_radial, pi_kI_radial, tmp_pi_in_max, tmp_pi_in_min,
                        tmp_pi_max, tmp_pi_min, tmp_PI_Ts);

    init_PI_controller(&pi_a3, pi_kP_radial, pi_kI_radial, tmp_pi_in_max, tmp_pi_in_min,
                        tmp_pi_max, tmp_pi_min, tmp_PI_Ts);
    init_PI_controller(&pi_c3, pi_kP_radial, pi_kI_radial, tmp_pi_in_max, tmp_pi_in_min,
                        tmp_pi_max, tmp_pi_min, tmp_PI_Ts);
    init_PI_controller(&pi_a4, pi_kP_radial, pi_kI_radial, tmp_pi_in_max, tmp_pi_in_min,
                        tmp_pi_max, tmp_pi_min, tmp_PI_Ts);
    init_PI_controller(&pi_c4, pi_kP_radial, pi_kI_radial, tmp_pi_in_max, tmp_pi_in_min,
                        tmp_pi_max, tmp_pi_min, tmp_PI_Ts);

    init_PI_controller(&pi_a5, pi_kP_axial, pi_kI_axial, tmp_pi_in_max, tmp_pi_in_min,
                        tmp_pi_max, tmp_pi_min, tmp_PI_Ts);
    init_PI_controller(&pi_c5, pi_kP_axial, pi_kI_axial, tmp_pi_in_max, tmp_pi_in_min,
                        tmp_pi_max, tmp_pi_min, tmp_PI_Ts);



    // PID控制器初始化
    float32_t tmp_PID_Ts, tmp_max_pid_out, tmp_min_pid_out;
    tmp_PID_Ts = 1.0f/EPWM_FREQUENCY;
    tmp_max_pid_out = 10.0f;
    tmp_min_pid_out = -10.0f;

    init_PID_controller(&pid_x1, pid_kP_x1, pid_kI_x1, pid_kD_x1,
                        tmp_max_pid_out, tmp_min_pid_out, tmp_PID_Ts, pid_f_c_x1);
    init_PID_controller(&pid_y1, pid_kP_y1, pid_kI_y1, pid_kD_y1,
                        tmp_max_pid_out, tmp_min_pid_out, tmp_PID_Ts, pid_f_c_y1);

    init_PID_controller(&pid_x2, pid_kP_x2, pid_kI_x2, pid_kD_x2,
                        tmp_max_pid_out, tmp_min_pid_out, tmp_PID_Ts, pid_f_c_x2);
    init_PID_controller(&pid_y2, pid_kP_y2, pid_kI_y2, pid_kD_y2,
                        tmp_max_pid_out, tmp_min_pid_out, tmp_PID_Ts, pid_f_c_y2);

    init_PID_controller(&pid_z, pid_kP_z, pid_kI_z, pid_kD_z,
                        tmp_max_pid_out, tmp_min_pid_out, tmp_PID_Ts, pid_f_c_z);


    // 自动对中初始化
    init_center_controller_current(&ia1_ref, &ia2_ref, &ia3_ref, &ia4_ref, &ia5_ref,
                                    &ic1_ref, &ic2_ref, &ic3_ref, &ic4_ref, &ic5_ref,
                                    9, 9, 9, 9, 9, 9, 9, 9, 9, 9);
    init_center_controller_displacement(&disp_x1, NULL, &disp_y1, NULL, &disp_x2, NULL,
                                        &disp_y2, NULL, &disp_z1, &disp_z2,
                                        &disp_x1_offset, NULL, &disp_y1_offset, NULL,
                                        &disp_x2_offset, NULL, &disp_y2_offset, NULL,
                                        &disp_z1_offset, &disp_z2_offset);


    // PSGI初始化
    init_psgi_controller(&psgi_x1, 20000);
    init_psgi_controller(&psgi_y1, 20000);
    init_psgi_controller(&psgi_x2, 20000);
    init_psgi_controller(&psgi_y2, 20000);

    //IQ鉴相初始化
    init_current_phi(&IX1_PHI, alpha);
    init_current_phi(&IX2_PHI, alpha);
    init_current_phi(&IY1_PHI, alpha);
    init_current_phi(&IY2_PHI, alpha);


    // 状态控制标志位变量初始化
    control_flag.all = 0;

    // 电机控制标志变量初始化
    rotor_mode_remote.mode = 0;
    rotor_mode_remote.hz_ref = 0;
    rotor_mode_remote.id_ref = 0;
    rotor_mode_remote.iq_ref = 0;

    // 初始化正弦发生器
    set_global_sin_gen(&gsc, 25, 1.0/20000.0);


    // 使能全局中断 (INTM) 与实时中断 (DBGM)
    EINT;
    ERTM;

    // 初始化全部完成后再启用EPWM时钟，避免中断影响初始化
    EALLOW;
    SysCtl_enablePeripheral(SYSCTL_PERIPH_CLK_TBCLKSYNC);
    // SysCtl_enablePeripheral(SYSCTL_PERIPH_CLK_GTBCLKSYNC);
    EDIS;

    // 告知cpu2已完成初始化
    SET_IPC_FLAG_CPUL_TO_CPUR(BIT_IPC29);

    // 1/390 == 0.002564102564f
    #define DISP_OFFSET_2_V (0.002564102564f)
    uint16_t disp_offset_i = 0;

    uint32_t pid_z_switch_step_time = 0;
    for(;;)
    {

        // EPWM同步
        if (READ_IPC_FLAG_CPUR_TO_CPUL(BIT_IPC31) != 0)
        {
            EALLOW;
            // SysCtl_disablePeripheral(SYSCTL_PERIPH_CLK_TBCLKSYNC);
            // 仅限多核器件
            SysCtl_disablePeripheral(SYSCTL_PERIPH_CLK_GTBCLKSYNC);
            EDIS; 

            SysCtl_delay(100);

            EALLOW;
            // SysCtl_disablePeripheral(SYSCTL_PERIPH_CLK_TBCLKSYNC);
            // 仅限多核器件
            SysCtl_enablePeripheral(SYSCTL_PERIPH_CLK_GTBCLKSYNC);
            EDIS; 

            ACK_IPC_FLAG_CPUL_TO_CPUR(BIT_IPC31);
        }
        

        // 719 z轴参数自动切换
        if (control_flag.bit.z == 0)
        {
            if (pid_kP_z == pid_kP_z_step_2 && pid_kD_z == pid_kD_z_step_2)
            {
                pid_kD_z = pid_kD_z_step_1;
                pid_kP_z = pid_kP_z_step_1;
                pid_z_switch_step_time = 0;
            }
        }
        else if (control_flag.bit.z == 1)
        {
            if (pid_kP_z == pid_kP_z_step_1 && pid_kD_z == pid_kD_z_step_1)
            {
                if (pid_z_switch_step_time == 0)
                {
                    pid_z_switch_step_time = get_runtime_countdown_ms();
                }
                else if ((pid_z_switch_step_time - get_runtime_countdown_ms()) > 1000) {
                    pid_kD_z = pid_kD_z_step_2;
                    pid_kP_z = pid_kP_z_step_2;
                    pid_z_switch_step_time = 0;
                }
                
            }
        }

        // 自动对中
        if (start_auto_centering != 0)
        {
            auto_centering();
            if (get_auto_centering_axis() > 5)
            {
                reset_auto_centering_axis();
                start_auto_centering = 0;
            }
        }

        // 位移偏置修改
        if (disp_offset_i == 0)
        {
            if (disp_x1_offset != disp_x1_offset_shadow)
            {
                disp_x1_offset_shadow = disp_x1_offset;
                set_bias_voltage(3, (disp_x1_offset_shadow * DISP_OFFSET_2_V));
                MRAM_WRITE_32BIT(0x30000U, __f32_bits_as_u32(disp_x1_offset));
                DEVICE_DELAY_US(50000);
            }
            disp_offset_i = 1;
        }
        else if (disp_offset_i == 1)
        {
            if (disp_y1_offset != disp_y1_offset_shadow)
            {
                disp_y1_offset_shadow = disp_y1_offset;
                set_bias_voltage(4, (disp_y1_offset_shadow * DISP_OFFSET_2_V));
                MRAM_WRITE_32BIT(0x30002U, __f32_bits_as_u32(disp_y1_offset));
                DEVICE_DELAY_US(50000);
            }
            disp_offset_i = 2;
        }
        else if (disp_offset_i == 2)
        {
            if (disp_x2_offset != disp_x2_offset_shadow)
            {
                disp_x2_offset_shadow = disp_x2_offset;
                set_bias_voltage(5, (disp_x2_offset_shadow * DISP_OFFSET_2_V));
                MRAM_WRITE_32BIT(0x30004U, __f32_bits_as_u32(disp_x2_offset));
                DEVICE_DELAY_US(50000);
            }
            disp_offset_i = 3;
        }
        else if (disp_offset_i == 3)
        {
            if (disp_y2_offset != disp_y2_offset_shadow)
            {
                disp_y2_offset_shadow = disp_y2_offset;
                set_bias_voltage(2, (disp_y2_offset_shadow * DISP_OFFSET_2_V));
                MRAM_WRITE_32BIT(0x30006U, __f32_bits_as_u32(disp_y2_offset));
                DEVICE_DELAY_US(50000);
            }
            disp_offset_i = 4;
        }
        else if (disp_offset_i == 4)
        {
            if (disp_z1_offset != disp_z1_offset_shadow)
            {
                disp_z1_offset_shadow = disp_z1_offset;
                set_bias_voltage(1, (disp_z1_offset_shadow * (DISP_OFFSET_2_V)));
                MRAM_WRITE_32BIT(0x30008U, __f32_bits_as_u32(disp_z1_offset));
                DEVICE_DELAY_US(50000);
            }
            disp_offset_i = 5;
        }
        else if (disp_offset_i == 5)
        {
            if (disp_z2_offset != disp_z2_offset_shadow)
            {
                disp_z2_offset_shadow = disp_z2_offset;
                set_bias_voltage(0, (disp_z2_offset_shadow * (DISP_OFFSET_2_V)));
                MRAM_WRITE_32BIT(0x3000AU, __f32_bits_as_u32(disp_z2_offset));
                DEVICE_DELAY_US(50000);
            }
            disp_offset_i = 0;
        }

        // ENET慢速内存解析与赋值
        enet_decode_rx_and_send_value();

    }

}

//
// epwm1ISR - ePWM 1 ISR
//

uint32_t test_epwm_cnt = 0;

#define BIAS_CURRENT (5.0f)
#define IN_ADC_16BIT_V (0.000045776)
#define IN_ADC_12BIT_V (0.00073242188)
#define IN_ADC_V (IN_ADC_12BIT_V)


// 时间基准
uint32_t pwm_cnt = 0;
// Capture v2 state; no control or protection action is performed here.
#define AMB_CAPTURE_SECONDS (2.0f)
#define AMB_CAPTURE_WINDOW_SAMPLES ((uint32_t)(EPWM_FREQUENCY * AMB_CAPTURE_SECONDS))
volatile uint16_t capture_active = 0;       // 1 throughout the window
volatile uint16_t amb_enable_mask = 0;      // bit0=xy1, bit1=xy2
volatile uint16_t capture_status = 0;       // 0=idle,1=active,2=complete,3=interrupted
volatile uint16_t capture_phase = 0;        // 0=same ISR,1=staged
volatile uint32_t capture_id = 0;
volatile uint32_t capture_start_tick = 0;
volatile uint32_t xy1_enable_tick = 0;
volatile uint32_t xy2_enable_tick = 0;
const uint32_t capture_window_samples = AMB_CAPTURE_WINDOW_SAMPLES;
static uint16_t previous_radial_mask = 0;

// 通过cpu定时器测PWM中断是否超时
uint32_t epwm_cnt_test0 = 0;
uint32_t epwm_cnt_test1 = 0;
uint32_t epwm_cnt_error = 0;
uint16_t epwm_overflow = 0;

// 电流注入
float32_t inj_x1_enable = 0, inj_y1_enable = 0, inj_x2_enable = 0, inj_y2_enable = 0, inj_z_enable = 0;
float32_t inj_c_fre = 25;
float32_t i_c_x1, i_c_y1, i_c_x2, i_c_y2, i_c_z;
float32_t i_inj_x1, i_inj_y1, i_inj_x2, i_inj_y2, i_inj_z;



uint16_t wait_cm2249_cnt = 0, adc_err_flag = 0;



uint16_t cpu2_adc_read_err = 0;

float32_t fake_sine = 0, fake_out = 0, psgi_out;

__interrupt void INT_myEPWM1_ISR(void)
{
    const uint16_t sampled_radial_mask = (control_flag.bit.xy1 ? 1U : 0U) |
                                          (control_flag.bit.xy2 ? 2U : 0U);
    amb_enable_mask = sampled_radial_mask;

    EALLOW;
    CPUTimer_stopTimer(myCPUTIMER0_BASE);
    (HWREG(myCPUTIMER0_BASE + CPUTIMER_O_TIM)) = 20000;
    CPUTimer_resumeTimer(myCPUTIMER0_BASE);
    EDIS;
    epwm_cnt_test0 = CPUTimer_getTimerCount(myCPUTIMER0_BASE);

    ENET_HEAD_MACRO;
    
    gsc.frequency = 20;//psgi_fre; // inj_c_fre;
    next_global_sin_gen(&gsc);

    // psgi_out = psgi_x1.data.ps_y_0;
    psgi_out = psgi_x1.data.y_0;
    fake_out = fake_sine - psgi_out;
    fake_sine = 50 * gsc.sin_out;
    

    for (wait_cm2249_cnt = 0; wait_cm2249_cnt < 100; wait_cm2249_cnt++)
    {
        if (cm2249_busy == 0)
        {
            break;
        }
        NOP;
    }

    SET_DAC(0x00, (float32_t)IY1_PHI.Cur_amp);
    SET_DAC(0x01, (float32_t)(IY1_PHI.Cur_phi * 0.5));

    // 28388内置的ADC性能非常糟糕，会大幅降低悬浮精度，使用外部ADC
    // 拷贝CLA内存中的数据到CPU中    
    memcpy(adc_all_channel_cla_shadow, adc_all_channel_cla, 16);
    memcpy(adc_all_channel_cla_shadow2, adc_all_channel_cla2, 16);

    // 告知cpu2已拷贝完成
    if (READ_IPC_FLAG_CPUL_TO_CPUR(BIT_IPC30) != 0)
    {
        cpu2_adc_read_err++;
    }
    SET_IPC_FLAG_CPUL_TO_CPUR(BIT_IPC30);


    // SET_DAC(0x00, (float32_t)(Tcmpa * 2.0));
    // SET_DAC(0x01, (float32_t)dac_iq1);
    // SET_DAC(0x02, (float32_t)(Tcmpc * 2.0));


    // 0.00007629395---1/(2^16)*5(V)
    // *0.01---/100(Omega/A) 输入电阻
    // *1000---*1000(A/mA)
    // 未写出1*---LA 25 1mA输出对应1A输入

    // 从排针侧往外看
    // CM2249每个RJ45接口最左侧为端口8
    // 从左往右依次为I0A I1A .... I7A I7B ... I1B I0B
    // 即左1 RJ45 1, 3, 4, 7 依次为I3A I2A I1A I0A
    // 即左2 RJ45 1, 3, 4, 7 依次为I7A I6A I5A I4A
    // 即左3 RJ45 1, 3, 4, 7 依次为I4B I5B I6B I7B
    // 即左4 RJ45 1, 3, 4, 7 依次为I0B I1B I2B I3B

    ic1_fbk = adc_all_channel_cla_shadow[CM2249_I7A]*0.00007629395*0.01*1000*0.1*(10) + ic1_offset; // c1
    ia1_fbk = adc_all_channel_cla_shadow[CM2249_I6A]*0.00007629395*0.01*1000*0.1*(10) + ia1_offset; // c3
    
    ic4_fbk = adc_all_channel_cla_shadow[CM2249_I0B]*0.00007629395*0.01*1000*0.1*(10) + ic4_offset; // a1
    ia4_fbk = adc_all_channel_cla_shadow[CM2249_I1B]*0.00007629395*0.01*1000*0.1*(10) + ia4_offset; // a3
    ia3_fbk = adc_all_channel_cla_shadow[CM2249_I2B]*0.00007629395*0.01*1000*0.1*(10) + ia3_offset; // a4
    ic3_fbk = adc_all_channel_cla_shadow[CM2249_I3B]*0.00007629395*0.01*1000*0.1*(10) + ic3_offset; // a7
    
    ia5_fbk = adc_all_channel_cla_shadow[CM2249_I4B]*0.00007629395*0.01*1000*0.1*(10) + ia5_offset; // b1
    ic5_fbk = adc_all_channel_cla_shadow[CM2249_I5B]*0.00007629395*0.01*1000*0.1*(10) + ic5_offset; // b3
    ic2_fbk = adc_all_channel_cla_shadow[CM2249_I6B]*0.00007629395*0.01*1000*0.1*(10) + ic2_offset; // b4
    ia2_fbk = adc_all_channel_cla_shadow[CM2249_I7B]*0.00007629395*0.01*1000*0.1*(10) + ia2_offset; // b7

    i_c_x1 = ia1_fbk - ic1_fbk - i_inj_x1;
    i_c_y1 = ia2_fbk - ic2_fbk - i_inj_y1;
    i_c_x2 = ia3_fbk - ic3_fbk - i_inj_x2;
    i_c_y2 = ia4_fbk - ic4_fbk - i_inj_y2;
    i_c_z = ia5_fbk - ic5_fbk - i_inj_z;

    i_inj_x1 = __fsat(inj_x1_enable, 0.5, -0.5)*gsc.sin_out;
    i_inj_y1 = __fsat(inj_y1_enable, 0.5, -0.5)*gsc.cos_out;
    i_inj_x2 = __fsat(inj_x2_enable, 0.5, -0.5)*gsc.sin_out;
    i_inj_y2 = __fsat(inj_y2_enable, 0.5, -0.5)*gsc.cos_out;
    i_inj_z = __fsat(inj_z_enable, 0.5, -0.5)*gsc.sin_out;

    SET_PI_CONTROLLER(pi_a1, pi_kP_radial, pi_kI_radial);
    SET_PI_CONTROLLER(pi_c1, pi_kP_radial, pi_kI_radial);
    SET_PI_CONTROLLER(pi_a2, pi_kP_radial, pi_kI_radial);
    SET_PI_CONTROLLER(pi_c2, pi_kP_radial, pi_kI_radial);
    SET_PI_CONTROLLER(pi_a3, pi_kP_radial, pi_kI_radial);
    SET_PI_CONTROLLER(pi_c3, pi_kP_radial, pi_kI_radial);
    SET_PI_CONTROLLER(pi_a4, pi_kP_radial, pi_kI_radial);
    SET_PI_CONTROLLER(pi_c4, pi_kP_radial, pi_kI_radial);

    SET_PI_CONTROLLER(pi_a5, pi_kP_axial, pi_kI_axial);
    SET_PI_CONTROLLER(pi_c5, pi_kP_axial, pi_kI_axial);

    // 0.00007629395---1/(2^16)*5(V)
    // *0.01---/100(Omega/A) 输入电阻
    // *0.1*1000(A/V)---XTR305电压转电流倍率为1(V)至10/1000(A)
    // *1---板上加法器/2,R_A=10k,R_B=10k,输入电压综合*1
    // 390(um/V)---传感器倍率


    disp_x1 = adc_all_channel_cla_shadow[CM2249_I3A]*0.00007629395*0.01*0.1*1000*390;
    disp_y1 = adc_all_channel_cla_shadow[CM2249_I4A]*0.00007629395*0.01*0.1*1000*390;

    disp_x2 = adc_all_channel_cla_shadow[CM2249_I5A]*0.00007629395*0.01*0.1*1000*390;
    disp_y2 = adc_all_channel_cla_shadow[CM2249_I2A]*0.00007629395*0.01*0.1*1000*390;


    disp_z1 = adc_all_channel_cla_shadow[CM2249_I1A]*0.00007629395*0.01*0.1*1000*390;
    disp_z2 = adc_all_channel_cla_shadow[CM2249_I0A]*0.00007629395*0.01*0.1*1000*390;
    disp_z = 0.5*(disp_z1 + disp_z2);

    psgi_fre = rotor_speed_hz;

    update_psgi_fre(&psgi_x1, psgi_fre);
    update_psgi_fre(&psgi_y1, psgi_fre);
    update_psgi_fre(&psgi_x2, psgi_fre);
    update_psgi_fre(&psgi_y2, psgi_fre);

    // 0-66Hz相位补偿曲线分段实现
    if (is_auto_deg != 0)
    {
        if (psgi_fre <= 25)
        {
            global_auto_deg = 25;
        }
        else if (psgi_fre <= 32)
        {
            global_auto_deg = 10;
        }
        else
        {
            global_auto_deg = (psgi_fre - 20) * (-2.65) + 25;
        }
        
        psgi_delay_deg_x1 = global_auto_deg;
        psgi_delay_deg_y1 = global_auto_deg;
        psgi_delay_deg_x2 = global_auto_deg;
        if (psgi_fre >= 48 && psgi_fre <= 52)
        {
            psgi_delay_deg_y2 = global_auto_deg - 10;
        }
        else
        {
            psgi_delay_deg_y2 = global_auto_deg;
        }
        
    }

    update_psgi_delay_deg(&psgi_x1, psgi_delay_deg_x1);
    update_psgi_delay_deg(&psgi_y1, psgi_delay_deg_y1);
    update_psgi_delay_deg(&psgi_x2, psgi_delay_deg_x2);
    update_psgi_delay_deg(&psgi_y2, psgi_delay_deg_y2);


    // if (is_apply_psgi_x1 == 1)
    // {
    //     cal_psgi(&psgi_x1, (psgi_gain_x1 * fake_out));
    // }
    // else
    // {
    //     reset_psgi(&psgi_x1);
    // }



    if (is_apply_psgi_x1 == 1)
    {
        if (disp_x1 > 200)
        {
            is_apply_psgi_x1 = 0;
        }
        cal_psgi(&psgi_x1, 0 - (psgi_gain_x1 * disp_x1));
    }
    else
    {
        reset_psgi(&psgi_x1);
    }

    if (is_apply_psgi_y1 == 1)
    {
        if (disp_y1 > 200)
        {
            is_apply_psgi_y1 = 0;
        }
        cal_psgi(&psgi_y1, 0 - (psgi_gain_y1 * disp_y1));
    }
    else
    {
        reset_psgi(&psgi_y1);
    }

    if (is_apply_psgi_x2 == 1)
    {
        if (disp_x2 > 200)
        {
            is_apply_psgi_x2 = 0;
        }
        cal_psgi(&psgi_x2, 0 - (psgi_gain_x2 * disp_x2));
    }
    else
    {
        reset_psgi(&psgi_x2);
    }

    if (is_apply_psgi_y2 == 1)
    {
        if (disp_y2 > 200)
        {
            is_apply_psgi_y2 = 0;
        }
        cal_psgi(&psgi_y2, 0 - (psgi_gain_y2 * disp_y2));
    }
    else
    {
        reset_psgi(&psgi_y2);
    }

    IX1_PHI.cos_phi = __cospuf32(rotor_pos);
    IX1_PHI.sin_phi = __sinpuf32(rotor_pos);
    IY1_PHI.cos_phi = IX1_PHI.cos_phi;
    IY1_PHI.sin_phi = IX1_PHI.sin_phi;
    IX2_PHI.cos_phi = IX1_PHI.cos_phi;
    IX2_PHI.sin_phi = IX1_PHI.sin_phi;
    IY2_PHI.cos_phi = IX1_PHI.cos_phi;
    IY2_PHI.sin_phi = IX1_PHI.sin_phi;
    cal_current_phi(&IX1_PHI, ia1_fbk - ic1_fbk);
    cal_current_phi(&IY1_PHI, ia2_fbk - ic2_fbk);
    cal_current_phi(&IX2_PHI, ia3_fbk - ic3_fbk);
    cal_current_phi(&IY2_PHI, ia4_fbk - ic4_fbk);
// #define UM2M (0.000001)
//     cal_ADRC_LESO(&adrc_x1, disp_x1*UM2M, (ia1_fbk - ic1_fbk));
//     cal_ADRC_LESO(&adrc_y1, disp_y1*UM2M, (ia2_fbk - ic2_fbk));
//     cal_ADRC_LESO(&adrc_x2, disp_x2*UM2M, (ia3_fbk - ic3_fbk));
//     cal_ADRC_LESO(&adrc_y2, disp_y2*UM2M, (ia4_fbk - ic4_fbk));
//     cal_ADRC_LESO(&adrc_z, disp_z*UM2M, (ia5_fbk - ic5_fbk));

    // enet修改数据测试
    // 以下这些内容大约需占用20kHz开关周期的20%
    // DUMP_U32_INTO_BUFFER_MACRO(pwm_cnt, 0);
    // DUMP_F32_INTO_BUFFER_MACRO(ia1_fbk, 2);
    // DUMP_F32_INTO_BUFFER_MACRO(ic1_fbk, 4);
    // DUMP_F32_INTO_BUFFER_MACRO(ia2_fbk, 6);
    // DUMP_F32_INTO_BUFFER_MACRO(ic2_fbk, 8);
    // DUMP_F32_INTO_BUFFER_MACRO(ia3_fbk, 10);
    // DUMP_F32_INTO_BUFFER_MACRO(ic3_fbk, 12);
    // DUMP_F32_INTO_BUFFER_MACRO(ia4_fbk, 14);
    // DUMP_F32_INTO_BUFFER_MACRO(ic4_fbk, 16);
    // DUMP_F32_INTO_BUFFER_MACRO(ia5_fbk, 18);
    // DUMP_F32_INTO_BUFFER_MACRO(ic5_fbk, 20);
    // DUMP_F32_INTO_BUFFER_MACRO(disp_x1, 22);
    // DUMP_F32_INTO_BUFFER_MACRO(disp_y1, 24);
    // DUMP_F32_INTO_BUFFER_MACRO(disp_x2, 26);
    // DUMP_F32_INTO_BUFFER_MACRO(disp_y2, 28);
//     DUMP_F32_INTO_BUFFER_MACRO(disp_z, 30);
    // DUMP_F32_INTO_BUFFER_MACRO(disp_z1, 32);
    // DUMP_F32_INTO_BUFFER_MACRO(disp_z2, 34);

    // Advance the time base on every ISR, even without CM/UDP connectivity.
    pwm_cnt += 1;
    if ((sampled_radial_mask & 1U) && !(previous_radial_mask & 1U))
        xy1_enable_tick = pwm_cnt;
    if ((sampled_radial_mask & 2U) && !(previous_radial_mask & 2U))
        xy2_enable_tick = pwm_cnt;
    if (capture_active)
    {
        if (sampled_radial_mask != 3U)
        {
            capture_active = 0;
            capture_status = 3;
        }
        else if ((uint32_t)(pwm_cnt - capture_start_tick) >= capture_window_samples)
        {
            capture_active = 0;
            capture_status = 2;
        }
    }
    if (!capture_active && sampled_radial_mask == 3U && previous_radial_mask != 3U)
    {
        capture_id += 1;
        if (capture_id == 0U) capture_id = 1U;
        capture_start_tick = pwm_cnt;
        capture_phase = (xy1_enable_tick == xy2_enable_tick) ? 0U : 1U;
        capture_status = 1;
        capture_active = 1;
    }
    previous_radial_mask = sampled_radial_mask;
    ENET_WRITE_TX_BUFFER_INSIDE_TOP_MACRO;
    // 以下这些内容大约需占用20kHz开关周期的25%
    dump_u32_into_buffer(pwm_cnt);
    dump_f32_into_buffer(rotor_speed_hz);
    dump_f32_into_buffer(fake_sine);
    dump_f32_into_buffer(fake_out);
    dump_f32_into_buffer(psgi_out);
    dump_f32_into_buffer(i_c_x1);
    dump_f32_into_buffer(i_c_y1);
    dump_f32_into_buffer(i_c_x2);
    dump_f32_into_buffer(i_c_y2);
    dump_f32_into_buffer(i_c_z);
    dump_f32_into_buffer(disp_x1);
    dump_f32_into_buffer(disp_y1);
    dump_f32_into_buffer(disp_x2);
    dump_f32_into_buffer(disp_y2);
    dump_f32_into_buffer(disp_z);
    // The original 60-byte prefix and packet size remain unchanged.
    dump_u32_into_buffer(capture_id);         // bytes 60-63
    dump_u32_into_buffer(capture_start_tick); // bytes 64-67
    dump_u16_into_buffer(capture_active);     // bytes 68-69
    dump_u16_into_buffer(amb_enable_mask);    // bytes 70-71
    dump_u32_into_buffer(xy1_enable_tick);    // bytes 72-75
    dump_u32_into_buffer(xy2_enable_tick);    // bytes 76-79
    dump_u16_into_buffer(capture_status);     // bytes 80-81
    dump_u16_into_buffer(capture_phase);      // bytes 82-83
    dump_u32_into_buffer(capture_window_samples); // bytes 84-87
    // These globals become the controller coefficients later in this ISR.
    dump_f32_into_buffer(pid_kP_x1); dump_f32_into_buffer(pid_kI_x1); dump_f32_into_buffer(pid_kD_x1);
    dump_f32_into_buffer(pid_kP_y1); dump_f32_into_buffer(pid_kI_y1); dump_f32_into_buffer(pid_kD_y1);
    dump_f32_into_buffer(pid_kP_x2); dump_f32_into_buffer(pid_kI_x2); dump_f32_into_buffer(pid_kD_x2);
    dump_f32_into_buffer(pid_kP_y2); dump_f32_into_buffer(pid_kI_y2); dump_f32_into_buffer(pid_kD_y2);
    dump_u16_into_buffer(2U); // protocol version, bytes 136-137

    ENET_WRITE_TX_BUFFER_INSIDE_BOTTOM_MACRO;


    SET_PID_CONTROLLER(pid_x1, pid_kP_x1, pid_kI_x1, pid_kD_x1);
    SET_PID_CONTROLLER(pid_y1, pid_kP_y1, pid_kI_y1, pid_kD_y1);

    SET_PID_CONTROLLER(pid_x2, pid_kP_x2, pid_kI_x2, pid_kD_x2);
    SET_PID_CONTROLLER(pid_y2, pid_kP_y2, pid_kI_y2, pid_kD_y2);

    SET_PID_CONTROLLER(pid_z, pid_kP_z, pid_kI_z, pid_kD_z);

    #define PSGI_OUT_I_THRESHOLD (3.0f)

    if ((sampled_radial_mask & 1U) == 0U)
    {
        pi_a1.data.ref = ia1_ref;
        pi_c1.data.ref = ic1_ref;
        pi_a2.data.ref = ia2_ref;
        pi_c2.data.ref = ic2_ref;
    }
    else 
    {
        CAL_PID_CONTROLLER(pid_x1, disp_x1);
        CAL_PID_CONTROLLER(pid_y1, disp_y1);

        if (psgi_x1.data.y_0 > PSGI_OUT_I_THRESHOLD || psgi_x1.data.y_0 < -PSGI_OUT_I_THRESHOLD)
        {
            psgi_x1.data.y_0 = 0;
        }

        if (psgi_y1.data.y_0 > PSGI_OUT_I_THRESHOLD || psgi_y1.data.y_0 < -PSGI_OUT_I_THRESHOLD)
        {
            psgi_y1.data.y_0 = 0;
        }

        pi_a1.data.ref = BIAS_CURRENT + (pid_x1.data.out) * 0.5 + i_inj_x1 * 0.5 + psgi_x1.data.y_0 * 0.5;
        pi_c1.data.ref = BIAS_CURRENT - (pid_x1.data.out) * 0.5 - i_inj_x1 * 0.5 - psgi_x1.data.y_0 * 0.5;
        pi_a2.data.ref = BIAS_CURRENT + (pid_y1.data.out) * 0.5 + i_inj_y1 * 0.5 + psgi_y1.data.y_0 * 0.5;
        pi_c2.data.ref = BIAS_CURRENT - (pid_y1.data.out) * 0.5 - i_inj_y1 * 0.5 - psgi_y1.data.y_0 * 0.5;

    }

    if ((sampled_radial_mask & 2U) == 0U)
    {
        pi_a3.data.ref = ia3_ref;
        pi_c3.data.ref = ic3_ref;
        pi_a4.data.ref = ia4_ref;
        pi_c4.data.ref = ic4_ref;
    }
    else 
    {

        CAL_PID_CONTROLLER(pid_x2, disp_x2);
        CAL_PID_CONTROLLER(pid_y2, disp_y2);
        
        if (psgi_x2.data.y_0 > PSGI_OUT_I_THRESHOLD || psgi_x2.data.y_0 < -PSGI_OUT_I_THRESHOLD)
        {
            psgi_x2.data.y_0 = 0;
        }

        if (psgi_y2.data.y_0 > PSGI_OUT_I_THRESHOLD || psgi_y2.data.y_0 < -PSGI_OUT_I_THRESHOLD)
        {
            psgi_y2.data.y_0 = 0;
        }

        pi_a3.data.ref = BIAS_CURRENT + (pid_x2.data.out) * 0.5 + i_inj_x2 * 0.5 + psgi_x2.data.y_0 * 0.5;
        pi_c3.data.ref = BIAS_CURRENT - (pid_x2.data.out) * 0.5 - i_inj_x2 * 0.5 - psgi_x2.data.y_0 * 0.5;
        pi_a4.data.ref = BIAS_CURRENT + (pid_y2.data.out) * 0.5 + i_inj_y2 * 0.5 + psgi_y2.data.y_0 * 0.5;
        pi_c4.data.ref = BIAS_CURRENT - (pid_y2.data.out) * 0.5 - i_inj_y2 * 0.5 - psgi_y2.data.y_0 * 0.5;
    }

    if (control_flag.bit.z == 0)
    {
        pi_a5.data.ref = ia5_ref;
        pi_c5.data.ref = ic5_ref;
    }
    else 
    {
        CAL_PID_CONTROLLER(pid_z, disp_z);
        pi_a5.data.ref = BIAS_CURRENT + pid_z.data.out * 0.5 + i_inj_z * 0.5;
        pi_c5.data.ref = BIAS_CURRENT - pid_z.data.out * 0.5 - i_inj_z * 0.5;
    }
    

    CAL_PI_CONTROLLER(pi_a1, ia1_fbk);
    CAL_PI_CONTROLLER(pi_c1, ic1_fbk);
    CAL_PI_CONTROLLER(pi_a2, ia2_fbk);
    CAL_PI_CONTROLLER(pi_c2, ic2_fbk);
    CAL_PI_CONTROLLER(pi_a3, ia3_fbk);
    CAL_PI_CONTROLLER(pi_c3, ic3_fbk);
    CAL_PI_CONTROLLER(pi_a4, ia4_fbk);
    CAL_PI_CONTROLLER(pi_c4, ic4_fbk);
    CAL_PI_CONTROLLER(pi_a5, ia5_fbk);
    CAL_PI_CONTROLLER(pi_c5, ic5_fbk);

    
    

    if(0==zcm_flag)
    {
    // 排序顺序为从左下角开始逆时针排序
    // 左侧绕组，A通道控制电流+对应桥臂的上管
    // ia1
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM1_BASE, EPWM_CMPA_OFFSET, 
            F32_TO_UINT_SAT((0.25+pi_a1.data.out*0.25)*time_base_period, time_base_period_set));
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM1_BASE, EPWM_CMPB_OFFSET, 
            F32_TO_UINT_SAT((0.75-pi_a1.data.out*0.25)*time_base_period, time_base_period_set));


    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPA(E_EPWM1_BASE,
            F32_TO_UINT_SAT((0.25-pi_a1.data.out*0.25)*time_base_period, time_base_period_set));
    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPB(E_EPWM1_BASE,
            F32_TO_UINT_SAT((0.75+pi_a1.data.out*0.25)*time_base_period, time_base_period_set));

    // ia1
    // EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM1_BASE, EPWM_CMPA_OFFSET, 
    //         F32_TO_UINT_SAT((0.25-d_test*0.25)*time_base_period, time_base_period_set));
    // EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM1_BASE, EPWM_CMPB_OFFSET, 
    //         F32_TO_UINT_SAT((0.75+d_test*0.25)*time_base_period, time_base_period_set));

    // LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPA(E_EPWM1_BASE,
    //         F32_TO_UINT_SAT((0.25+d_test*0.25)*time_base_period, time_base_period_set));
    // LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPB(E_EPWM1_BASE,
    //         F32_TO_UINT_SAT((0.75-d_test*0.25)*time_base_period, time_base_period_set));

    // ic1
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM2_BASE, EPWM_CMPA_OFFSET, 
            F32_TO_UINT_SAT((0.25-pi_c1.data.out*0.25)*time_base_period, time_base_period_set));
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM2_BASE, EPWM_CMPB_OFFSET, 
            F32_TO_UINT_SAT((0.75+pi_c1.data.out*0.25)*time_base_period, time_base_period_set));

    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPA(E_EPWM2_BASE,
            F32_TO_UINT_SAT((0.25+pi_c1.data.out*0.25)*time_base_period, time_base_period_set));
    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPB(E_EPWM2_BASE,
            F32_TO_UINT_SAT((0.75-pi_c1.data.out*0.25)*time_base_period, time_base_period_set));

    // ia2
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM3_BASE, EPWM_CMPA_OFFSET, 
            F32_TO_UINT_SAT((0.25+pi_a2.data.out*0.25)*time_base_period, time_base_period_set));
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM3_BASE, EPWM_CMPB_OFFSET, 
            F32_TO_UINT_SAT((0.75-pi_a2.data.out*0.25)*time_base_period, time_base_period_set));

    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPA(E_EPWM3_BASE,
            F32_TO_UINT_SAT((0.25-pi_a2.data.out*0.25)*time_base_period, time_base_period_set));
    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPB(E_EPWM3_BASE,
            F32_TO_UINT_SAT((0.75+pi_a2.data.out*0.25)*time_base_period, time_base_period_set));

    // ic2
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM4_BASE, EPWM_CMPA_OFFSET, 
            F32_TO_UINT_SAT((0.25-pi_c2.data.out*0.25)*time_base_period, time_base_period_set));
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM4_BASE, EPWM_CMPB_OFFSET, 
            F32_TO_UINT_SAT((0.75+pi_c2.data.out*0.25)*time_base_period, time_base_period_set));

    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPA(E_EPWM4_BASE,
            F32_TO_UINT_SAT((0.25+pi_c2.data.out*0.25)*time_base_period, time_base_period_set));
    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPB(E_EPWM4_BASE,
            F32_TO_UINT_SAT((0.75-pi_c2.data.out*0.25)*time_base_period, time_base_period_set));

    // ic3
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM5_BASE, EPWM_CMPA_OFFSET, 
            F32_TO_UINT_SAT((0.25-pi_c3.data.out*0.25)*time_base_period, time_base_period_set));
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM5_BASE, EPWM_CMPB_OFFSET, 
            F32_TO_UINT_SAT((0.75+pi_c3.data.out*0.25)*time_base_period, time_base_period_set));

    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPA(E_EPWM5_BASE,
            F32_TO_UINT_SAT((0.25+pi_c3.data.out*0.25)*time_base_period, time_base_period_set));
    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPB(E_EPWM5_BASE,
            F32_TO_UINT_SAT((0.75-pi_c3.data.out*0.25)*time_base_period, time_base_period_set));

    // 右侧绕组，B通道控制电流+对应桥臂的上管
    // ia3
    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPA(E_EPWM6_BASE,
            F32_TO_UINT_SAT((0.25+pi_a3.data.out*0.25)*time_base_period, time_base_period_set));
    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPB(E_EPWM6_BASE,
            F32_TO_UINT_SAT((0.75-pi_a3.data.out*0.25)*time_base_period, time_base_period_set));

    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM6_BASE, EPWM_CMPA_OFFSET, 
            F32_TO_UINT_SAT((0.25-pi_a3.data.out*0.25)*time_base_period, time_base_period_set));
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM6_BASE, EPWM_CMPB_OFFSET, 
            F32_TO_UINT_SAT((0.75+pi_a3.data.out*0.25)*time_base_period, time_base_period_set));

    // ia4
    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPA(E_EPWM7_BASE,
            F32_TO_UINT_SAT((0.25+pi_a4.data.out*0.25)*time_base_period, time_base_period_set));
    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPB(E_EPWM7_BASE,
            F32_TO_UINT_SAT((0.75-pi_a4.data.out*0.25)*time_base_period, time_base_period_set));

    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM7_BASE, EPWM_CMPA_OFFSET, 
            F32_TO_UINT_SAT((0.25-pi_a4.data.out*0.25)*time_base_period, time_base_period_set));
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM7_BASE, EPWM_CMPB_OFFSET, 
            F32_TO_UINT_SAT((0.75+pi_a4.data.out*0.25)*time_base_period, time_base_period_set));
            
    // ic4
    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPA(E_EPWM8_BASE,
            F32_TO_UINT_SAT((0.25-pi_c4.data.out*0.25)*time_base_period, time_base_period_set));
    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPB(E_EPWM8_BASE,
            F32_TO_UINT_SAT((0.75+pi_c4.data.out*0.25)*time_base_period, time_base_period_set));

    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM8_BASE, EPWM_CMPA_OFFSET, 
            F32_TO_UINT_SAT((0.25+pi_c4.data.out*0.25)*time_base_period, time_base_period_set));
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM8_BASE, EPWM_CMPB_OFFSET, 
            F32_TO_UINT_SAT((0.75-pi_c4.data.out*0.25)*time_base_period, time_base_period_set));

    // ia5
    HIGH_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPA(E_EPWM9_BASE,
            F32_TO_UINT_SAT((0.25+pi_a5.data.out*0.25)*time_base_period, time_base_period_set));
    HIGH_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPB(E_EPWM9_BASE,
            F32_TO_UINT_SAT((0.75-pi_a5.data.out*0.25)*time_base_period, time_base_period_set));

    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM9_BASE, EPWM_CMPA_OFFSET, 
            F32_TO_UINT_SAT((0.25-pi_a5.data.out*0.25)*time_base_period, time_base_period_set));
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM9_BASE, EPWM_CMPB_OFFSET, 
            F32_TO_UINT_SAT((0.75+pi_a5.data.out*0.25)*time_base_period, time_base_period_set));
            
    // ic5
    HIGH_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPA(E_EPWM10_BASE,
            F32_TO_UINT_SAT((0.25-pi_c5.data.out*0.25)*time_base_period, time_base_period_set));
    HIGH_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPB(E_EPWM10_BASE,
            F32_TO_UINT_SAT((0.75+pi_c5.data.out*0.25)*time_base_period, time_base_period_set));

    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM10_BASE, EPWM_CMPA_OFFSET, 
            F32_TO_UINT_SAT((0.25+pi_c5.data.out*0.25)*time_base_period, time_base_period_set));
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM10_BASE, EPWM_CMPB_OFFSET, 
            F32_TO_UINT_SAT((0.75-pi_c5.data.out*0.25)*time_base_period, time_base_period_set));
    }
    else
    {
    zcm_x1.V_a=pi_a1.data.out;
    zcm_x1.V_c=pi_c1.data.out;

    // zcm_x1.V_a=d_test1;
    // zcm_x1.V_c=d_test2;
    ZCMV_CMP_Update(&zcm_x1);
    // ia1
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM1_BASE, EPWM_CMPA_OFFSET, 
            F32_TO_UINT_SAT(zcm_x1.out.Vap_A, time_base_period_set));    
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM1_BASE, EPWM_CMPB_OFFSET, 
            F32_TO_UINT_SAT(zcm_x1.out.Vap_B, time_base_period_set));
    

    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPA(E_EPWM1_BASE,
            F32_TO_UINT_SAT(zcm_x1.out.Van_A, time_base_period_set));
    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPB(E_EPWM1_BASE,
            F32_TO_UINT_SAT(zcm_x1.out.Van_B, time_base_period_set));

    // ic1
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM2_BASE, EPWM_CMPA_OFFSET, 
            F32_TO_UINT_SAT(zcm_x1.out.Vcp_A, time_base_period_set));
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM2_BASE, EPWM_CMPB_OFFSET, 
            F32_TO_UINT_SAT(zcm_x1.out.Vcp_B, time_base_period_set));

    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPA(E_EPWM2_BASE,
            F32_TO_UINT_SAT(zcm_x1.out.Vcn_A, time_base_period_set));
    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPB(E_EPWM2_BASE,
            F32_TO_UINT_SAT(zcm_x1.out.Vcn_B, time_base_period_set));
    

    zcm_y1.V_a=pi_a2.data.out;
    zcm_y1.V_c=pi_c2.data.out;

    // zcm_y1.V_a=d_test1;
    // zcm_y1.V_c=d_test2;
    ZCMV_CMP_Update(&zcm_y1);
    // ia2
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM3_BASE, EPWM_CMPA_OFFSET, 
            F32_TO_UINT_SAT(zcm_y1.out.Vap_A, time_base_period_set));    
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM3_BASE, EPWM_CMPB_OFFSET, 
            F32_TO_UINT_SAT(zcm_y1.out.Vap_B, time_base_period_set));

    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPA(E_EPWM3_BASE,
            F32_TO_UINT_SAT(zcm_y1.out.Van_A, time_base_period_set));
    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPB(E_EPWM3_BASE,
            F32_TO_UINT_SAT(zcm_y1.out.Van_B, time_base_period_set));

    // ic2
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM4_BASE, EPWM_CMPA_OFFSET, 
            F32_TO_UINT_SAT(zcm_y1.out.Vcp_A, time_base_period_set));
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM4_BASE, EPWM_CMPB_OFFSET, 
            F32_TO_UINT_SAT(zcm_y1.out.Vcp_B, time_base_period_set));

    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPA(E_EPWM4_BASE,
            F32_TO_UINT_SAT(zcm_y1.out.Vcn_A, time_base_period_set));
    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPB(E_EPWM4_BASE,
            F32_TO_UINT_SAT(zcm_y1.out.Vcn_B, time_base_period_set));
        

    zcm_x2.V_a=pi_a3.data.out;
    zcm_x2.V_c=pi_c3.data.out;
    // zcm_x2.V_a=d_test1;
    // zcm_x2.V_c=d_test2;
    ZCMV_CMP_Update(&zcm_x2);
    // ia3
    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPA(E_EPWM6_BASE,
            F32_TO_UINT_SAT(zcm_x2.out.Vap_A, time_base_period_set));
    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPB(E_EPWM6_BASE,
            F32_TO_UINT_SAT(zcm_x2.out.Vap_B, time_base_period_set));
    
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM6_BASE, EPWM_CMPA_OFFSET, 
            F32_TO_UINT_SAT(zcm_x2.out.Van_A, time_base_period_set));
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM6_BASE, EPWM_CMPB_OFFSET, 
            F32_TO_UINT_SAT(zcm_x2.out.Van_B, time_base_period_set));

    
    // ic3
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM5_BASE, EPWM_CMPA_OFFSET, 
            F32_TO_UINT_SAT(zcm_x2.out.Vcp_A, time_base_period_set));
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM5_BASE, EPWM_CMPB_OFFSET, 
            F32_TO_UINT_SAT(zcm_x2.out.Vcp_B, time_base_period_set));

    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPA(E_EPWM5_BASE,
            F32_TO_UINT_SAT(zcm_x2.out.Vcn_A, time_base_period_set));
    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPB(E_EPWM5_BASE,
            F32_TO_UINT_SAT(zcm_x2.out.Vcn_B, time_base_period_set));
    

    zcm_y2.V_a=pi_a4.data.out;
    zcm_y2.V_c=pi_c4.data.out;
    // zcm_y2.V_a=d_test1;
    // zcm_y2.V_c=d_test2;
    ZCMV_CMP_Update(&zcm_y2);
    // ia4
    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPA(E_EPWM7_BASE,
            F32_TO_UINT_SAT(zcm_y2.out.Vap_A, time_base_period_set));
    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPB(E_EPWM7_BASE,
            F32_TO_UINT_SAT(zcm_y2.out.Vap_B, time_base_period_set));

    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM7_BASE, EPWM_CMPA_OFFSET, 
            F32_TO_UINT_SAT(zcm_y2.out.Van_A, time_base_period_set));
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM7_BASE, EPWM_CMPB_OFFSET, 
            F32_TO_UINT_SAT(zcm_y2.out.Van_B, time_base_period_set));

    
    // ic4
    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPA(E_EPWM8_BASE,
            F32_TO_UINT_SAT(zcm_y2.out.Vcp_A, time_base_period_set));
    LOW_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPB(E_EPWM8_BASE,
            F32_TO_UINT_SAT(zcm_y2.out.Vcp_B, time_base_period_set));

    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM8_BASE, EPWM_CMPA_OFFSET, 
            F32_TO_UINT_SAT(zcm_y2.out.Vcn_A, time_base_period_set));
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM8_BASE, EPWM_CMPB_OFFSET, 
            F32_TO_UINT_SAT(zcm_y2.out.Vcn_B, time_base_period_set));
    
    
    zcm_z.V_a=pi_a5.data.out;
    zcm_z.V_c=pi_c5.data.out;
    // zcm_z.V_a=d_test1;
    // zcm_z.V_c=d_test2;
    ZCMV_CMP_Update(&zcm_z);
    // ia5
    HIGH_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPA(E_EPWM9_BASE,
            F32_TO_UINT_SAT(zcm_z.out.Vap_A, time_base_period_set));
    HIGH_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPB(E_EPWM9_BASE,
            F32_TO_UINT_SAT(zcm_z.out.Vap_B, time_base_period_set));
    
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM9_BASE, EPWM_CMPA_OFFSET, 
            F32_TO_UINT_SAT(zcm_z.out.Van_A, time_base_period_set));
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM9_BASE, EPWM_CMPB_OFFSET, 
            F32_TO_UINT_SAT(zcm_z.out.Van_B, time_base_period_set));
    
    
    // ic5
    HIGH_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPA(E_EPWM10_BASE,
            F32_TO_UINT_SAT(zcm_z.out.Vcp_A, time_base_period_set));
    HIGH_E_EPWM_SET_COUNTER_COMPARE_VALUE_CMPB(E_EPWM10_BASE,
            F32_TO_UINT_SAT(zcm_z.out.Vcp_B, time_base_period_set));

    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM10_BASE, EPWM_CMPA_OFFSET, 
            F32_TO_UINT_SAT(zcm_z.out.Vcn_A, time_base_period_set));
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM10_BASE, EPWM_CMPB_OFFSET, 
            F32_TO_UINT_SAT(zcm_z.out.Vcn_B, time_base_period_set));  
  }
    test_epwm_cnt++; // 计数检查EPWM1中断工作状态


    epwm_cnt_test1 = CPUTimer_getTimerCount(myCPUTIMER0_BASE);
    epwm_cnt_error = epwm_cnt_test0 - epwm_cnt_test1;
    // 10000对应20kHz的开关周期，可用此数判断开关周期占用的时间
    if (epwm_cnt_error > 10000)
    {
        epwm_overflow = 1;
    }


    //
    // Clear INT flag for this timer
    //
    EPWM_clearEventTriggerInterruptFlag(myEPWM1_BASE);
    // EPWM2中断用于触发外部ADC采样，在此同步清除
    EPWM_clearEventTriggerInterruptFlag(myEPWM2_BASE); 

    //
    // Acknowledge interrupt group
    //
    Interrupt_clearACKGroup(INT_myEPWM1_INTERRUPT_ACK_GROUP);
    
}



