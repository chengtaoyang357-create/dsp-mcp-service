//
// Included Files
//
#include "driverlib.h"
#include "device.h"
#include "board.h"


#include "hw_cm2249.h"

#include "cpu1_vars_sharing.h"



#define EPWM_CMPA_OFFSET (0x0U)
#define EPWM_CMPB_OFFSET (0x2U)


#define EPWM_SET_COUNTER_COMPARE_VALUE_AB(base, comp_module, comp_count) \
        HWREGH((base) + (EPWM_O_CMPA) + (comp_module) + (0x1U)) = (comp_count)

#define F32_TO_UINT_SAT(x, x_max) (__min(x_max, __max(0, __f32toui16r(x))))


int16_t time_base_period_set;
float32_t time_base_period;

#include "ipc_lib.h"

#include "gpio_reg.h"

// dq_test
#include "PI.h"
PI_controller pi_id_all, pi_iq_all;

PI_controller pi_speed_hz;

PI_controller pi_ia_c, pi_ib_c, pi_ic_c;

#define PI_BUS_VOLTAGE (120.0)
#define PI_MOTOR_FC (600.0)
#define PI_MOTOR_R (0.1)
#define PI_MOTOR_L (0.000045)
float32_t pi_kP_radial = 2*3.1415926*PI_MOTOR_FC*PI_MOTOR_L/PI_BUS_VOLTAGE;
float32_t pi_kI_radial = 2*3.1415926*PI_MOTOR_FC*PI_MOTOR_R/PI_BUS_VOLTAGE;
float32_t pi_kP_c = 2*3.1415926*(5.0f)*PI_MOTOR_L/PI_BUS_VOLTAGE;
float32_t pi_kI_c = 2*3.1415926*(5.0f)*PI_MOTOR_R/PI_BUS_VOLTAGE;

float32_t d1=1.0, d2=1.0, d3=1.0;


// modulation
#include "vda_spwm.h"
#include "ad2s1210_lib.h"
#include "coordinate_transform.h"

uint16_t ad2s1210_init_check = 0, ad2s1210_err_flag = 0;
Data_ad2s1210 data_ad2s1210;
Trig_value trig_value;
float32_t rotor_pos_pu, fake_rotor_pos_pu = 0, fake_elec_pos_pu;
float32_t bias_rotor_pos_pu = 0.0764;
// modulation end

// #include "low_pass_filter.h"
// Low_pass_filter rotor_hz_lpf;

float32_t last_hz_ref = 0, delta_hz_ref, max_hz_ref_add, real_hz_ref = 0;
int16_t k = 0; //电周期编号
float32_t last_rotor_pos_pu = 0;


Rotor_mode rotor_mode_local;
//
// Main
//

void main(void)
{

    // 初始化设备时钟与外设
    Device_init();

    // 等待CPU1完成初始化
    while (READ_IPC_FLAG_CPUR_TO_CPUL(BIT_IPC29) == 0)
    {
        NOP;
    }
    ACK_IPC_FLAG_CPUL_TO_CPUR(BIT_IPC29);

    // 解锁引脚配置并启用上拉电阻
    Device_initGPIO();

    // 初始化 PIE 并清除 PIE 寄存器，禁用CPU中断
    Interrupt_initModule();

    // 初始化 PIE 向量表并指向 shell Interrupt Service Routines (ISR)
    Interrupt_initVectorTable();

    // 按 sysconfig 配置初始化设备
    Board_init();

    // ipc清空
    CLAER_IPC_FLAG_CPUL_TO_CPUR(IPC_FLAG_ALL);

    

    // 使能全局中断 (INTM) 与实时中断 (DBGM)
    EINT;
    ERTM;


    float32_t tmp_PI_Ts, tmp_pi_max, tmp_pi_min, tmp_pi_input_max, tmp_pi_input_min;
    tmp_pi_input_max = 5.0f;
    tmp_pi_input_min = -5.0f;
    tmp_pi_max = 1.154f;
    tmp_pi_min = -1.154f;
    tmp_PI_Ts = 1.0f/20000.0f;
    init_PI_controller(&pi_id_all, pi_kP_radial, pi_kI_radial, tmp_pi_input_max, tmp_pi_input_min,
                        tmp_pi_max, tmp_pi_min, tmp_PI_Ts);
    init_PI_controller(&pi_iq_all, pi_kP_radial, pi_kI_radial, tmp_pi_input_max, tmp_pi_input_min,
                        tmp_pi_max, tmp_pi_min, tmp_PI_Ts);

#define PI_C_MAX (0.02)
    init_PI_controller(&pi_ia_c, pi_kP_c, pi_kI_c, 1, -1,
                        PI_C_MAX, -PI_C_MAX, tmp_PI_Ts);
    init_PI_controller(&pi_ib_c, pi_kP_c, pi_kI_c, 1, -1,
                        PI_C_MAX, -PI_C_MAX, tmp_PI_Ts);
    init_PI_controller(&pi_ic_c, pi_kP_c, pi_kI_c, 1, -1,
                        PI_C_MAX, -PI_C_MAX, tmp_PI_Ts);


    init_PI_controller(&pi_speed_hz, 0.05, 0.006, 335, -335, 
                        3, -3, tmp_PI_Ts);


    Setting_ad2s1210 setting_ad2s1210; // 设置为0xFFFF使用上电后的默认值
    setting_ad2s1210.LOS_Threshold = 0x05;
    setting_ad2s1210.LOT_High_Threshold = 0xFFFF;
    setting_ad2s1210.LOT_Low_Threshold = 0xFFFF;
    setting_ad2s1210.Control = 0x7E;
    setting_ad2s1210.Excitation_Frequency = 0x28;
    setting_ad2s1210.DOS_setting.DOS_Mismatch_Threshold = 0x41;
    setting_ad2s1210.DOS_setting.DOS_Overrange_Threshold = 0x6C;
    setting_ad2s1210.DOS_setting.DOS_Reset_MAX_Threshold = 0x69;
    setting_ad2s1210.DOS_setting.DOS_Reset_MIN_Threshold = 0x3C;

    
    ad2s1210_init_check = hardreset_and_init_ad2s1210(setting_ad2s1210, &ad2s1210_err_flag);
    if (ad2s1210_init_check != 0)
    {
        ESTOP0;
    }

    change_ad2s1210_spi_bit_width(16);

    rotor_mode_local.mode = 0;
    rotor_mode_local.hz_ref = 0;
    rotor_mode_local.id_ref = 0;
    rotor_mode_local.iq_ref = 0;

    // init_low_pass_filter(&rotor_hz_lpf, 5, 0.00005);
    
    // 发出IPC31信号, 使CPU1同步重启全部EPWM模块
    SET_IPC_FLAG_CPUL_TO_CPUR(BIT_IPC31);
    while (READ_IPC_FLAG_CPUL_TO_CPUR(BIT_IPC31) != 0)
    {
        NOP;
    }
    
    time_base_period_set = (int16_t)HWREGH(myEPWM11_BASE + EPWM_O_TBPRD);
    time_base_period = time_base_period_set * 1.0;


    for (;;)
    {
        NOP;
    }

}


uint32_t epwm_cnt_cpu2 = 0;

uint32_t wait_cpu1_cnt = 0;

int16_t adc_all_channel_cla_shadow_local[16];
uint16_t cpu2_adc_read_wait_err = 0;

float32_t i_inverter_a1 = 0, i_inverter_b1 = 0, i_inverter_c1 = 0;
float32_t i_inverter_a2 = 0, i_inverter_b2 = 0, i_inverter_c2 = 0;

float32_t ia1_inverter_offset = 0.024, ia2_inverter_offset = -0.045, \
            ib1_inverter_offset = -0.085, ib2_inverter_offset = 0.12, \
            ic1_inverter_offset = 0.024, ic2_inverter_offset = -0.032;

float32_t all_i_inverter_a = 0, all_i_inverter_b = 0, all_i_inverter_c = 0;

float32_t ua1, ub1, uc1, ua2, ub2, uc2;
float32_t d11 = 0, d12 = 0, d13 = 0, d14 = 0, d15 = 0, d16 = 0;
float32_t all_id, all_iq;





__interrupt void INT_myEPWM11_ISR(void){

    pull_down_ad2s1210_sample(&data_ad2s1210);

    // 等待cpu1拷贝完成，在此指令前可以设置无需采样值的指令
    for (wait_cpu1_cnt = 0; wait_cpu1_cnt < 100; wait_cpu1_cnt++)
    {
        if (READ_IPC_FLAG_CPUR_TO_CPUL(BIT_IPC30) != 0)
        {
            memcpy(adc_all_channel_cla_shadow_local, adc_all_channel_cla_shadow2, 16);
            ACK_IPC_FLAG_CPUL_TO_CPUR(BIT_IPC30);
            break;
        }
    }
    if (wait_cpu1_cnt == 100)
    {
        cpu2_adc_read_wait_err++;
    }

    pull_up_ad2s1210_sample(&data_ad2s1210);

    i_inverter_a1 = adc_all_channel_cla_shadow_local[CM2249_I1B]*0.00007629395*0.01*1000*(-1) + ia1_inverter_offset;
    i_inverter_b1 = adc_all_channel_cla_shadow_local[CM2249_I2B]*0.00007629395*0.01*1000*(-1) + ib1_inverter_offset;
    i_inverter_c1 = adc_all_channel_cla_shadow_local[CM2249_I3B]*0.00007629395*0.01*1000*(-1) + ic1_inverter_offset;

    i_inverter_a2 = adc_all_channel_cla_shadow_local[CM2249_I7B]*0.00007629395*0.01*1000*(-1) + ia2_inverter_offset;
    i_inverter_b2 = adc_all_channel_cla_shadow_local[CM2249_I6B]*0.00007629395*0.01*1000*(-1) + ib2_inverter_offset;
    i_inverter_c2 = adc_all_channel_cla_shadow_local[CM2249_I5B]*0.00007629395*0.01*1000*(-1) + ic2_inverter_offset;

    all_i_inverter_a = i_inverter_a1 + i_inverter_a2;
    all_i_inverter_b = i_inverter_b1 + i_inverter_b2;
    all_i_inverter_c = i_inverter_c1 + i_inverter_c2;

    SET_PI_CONTROLLER(pi_id_all, pi_kP_radial, pi_kI_radial);
    SET_PI_CONTROLLER(pi_iq_all, pi_kP_radial, pi_kI_radial);

    if (rotor_mode_remote.mode >= 10)
    {
        rotor_mode_local.mode = rotor_mode_remote.mode - 10;
        rotor_mode_local.hz_ref = rotor_mode_remote.hz_ref;
        rotor_mode_local.id_ref = rotor_mode_remote.id_ref;
        rotor_mode_local.iq_ref = rotor_mode_remote.iq_ref;
    }

    read_pos_vel_ad2s1210(&data_ad2s1210);

    rotor_speed_hz = READ_AD2S1210_VEL_HZ_MACRO(data_ad2s1210) * 0.5;
    rotor_pos_pu = READ_AD2S1210_POS_PU_MACRO(data_ad2s1210);

    // mode 0: 仅可指定电流参考值
    // mode 1: 给定一个虚拟旋转速度, 指定电流数值
    // mode 2: 使用旋变反馈位置, 指定电流数值
    // mode 3: 速度闭环, 控制id=0
    if (rotor_mode_local.mode == 1)
    {
        fake_rotor_pos_pu += rotor_mode_local.hz_ref * 0.00005;
        if (fake_rotor_pos_pu > 1)
        {
            fake_rotor_pos_pu -= 1;
        }
    }
    else if ((rotor_mode_local.mode == 2) || (rotor_mode_local.mode == 3))
    {
        fake_rotor_pos_pu = rotor_pos_pu - bias_rotor_pos_pu;
    }
    else
    {
        fake_rotor_pos_pu = 0;
    }

    // fake_elec_pos_pu = fake_rotor_pos_pu * 2.0f;
    // if (fake_elec_pos_pu > 2.0f)
    // {
    //     fake_elec_pos_pu -= 2.0f;
    // }
    // else if (fake_elec_pos_pu > 1.0f)
    // {
    //     fake_elec_pos_pu -= 1.0f;
    // }

    // CAL_LOW_PASS_FILTER_MACRO(rotor_hz_lpf, rotor_mode_local.hz_ref);

    if (rotor_mode_local.mode == 3)
    {
        if (last_hz_ref != rotor_mode_local.hz_ref)
        {

            delta_hz_ref = rotor_mode_local.hz_ref - last_hz_ref;
            if (delta_hz_ref > 0)
            {
                if (delta_hz_ref > 50)
                {
                    max_hz_ref_add = 0.00005 * 20 * 5;
                }
                else if (delta_hz_ref > 25)
                {
                    max_hz_ref_add = 0.00005 * 15 * 5;
                }
                else
                {
                    max_hz_ref_add = 0.00005 * 10 * 5;
                }
            }
            else
            {
                max_hz_ref_add = 0.00005 * (-5);
            }
            last_hz_ref = rotor_mode_local.hz_ref;
            
        }
        if (real_hz_ref != rotor_mode_local.hz_ref)
        {
            real_hz_ref += max_hz_ref_add;
            if ((real_hz_ref > rotor_mode_local.hz_ref) || (real_hz_ref < rotor_mode_local.hz_ref))
            {
                real_hz_ref = rotor_mode_local.hz_ref;
            }
        }
        if (rotor_speed_hz < 1 && rotor_mode_local.hz_ref > 2)
        {
            real_hz_ref = 2;
            // 快速增大启动电流
            pi_speed_hz.data.sigma_n_1 += 0.00005;
        }
        

        pi_speed_hz.data.ref = real_hz_ref;
        CAL_PI_CONTROLLER(pi_speed_hz, rotor_speed_hz);
    }
    else
    {
        RESET_PI_CONTROLLER(pi_speed_hz);
    }
    
    

    CAL_TRIG_VALUE_PU_INPUT_MACRO(trig_value, fake_rotor_pos_pu);
    // CAL_TRIG_VALUE_PU_INPUT_MACRO(trig_value, fake_elec_pos_pu);
    
    T_ABC_TO_DQ_MACRO(trig_value, all_i_inverter_a, all_i_inverter_b, all_i_inverter_c, all_id, all_iq);

    if (rotor_mode_local.mode == 3)
    {
        pi_id_all.data.ref = 0;
        pi_iq_all.data.ref = pi_speed_hz.data.out;
    }
    else 
    {
        pi_id_all.data.ref = rotor_mode_local.id_ref;
        pi_iq_all.data.ref = rotor_mode_local.iq_ref;
    }

    CAL_PI_CONTROLLER(pi_id_all, all_id);
    CAL_PI_CONTROLLER(pi_iq_all, all_iq);

    T_DQ_TO_ABC_MACRO(trig_value, ua1, ub1, uc1, pi_id_all.data.out, pi_iq_all.data.out);


    // pi_ia_c.data.ref = 0;
    // CAL_PI_CONTROLLER(pi_ia_c, i_inverter_a1 - (all_i_inverter_a*0.5));
    // pi_ib_c.data.ref = 0;
    // CAL_PI_CONTROLLER(pi_ib_c, i_inverter_b1 - (all_i_inverter_b*0.5));
    // pi_ic_c.data.ref = 0;
    // CAL_PI_CONTROLLER(pi_ic_c, i_inverter_c1 - (all_i_inverter_c*0.5));


    vda_spwm_phase_to_leg(ua1, ub1, uc1, &d11, &d12, &d13);

    Tcmpa = all_i_inverter_a * 0.5;
    Tcmpb = all_i_inverter_b * 0.5;
    // d14 = d11 - pi_ia_c.data.out;
    // d15 = d12 - pi_ib_c.data.out;
    // d16 = d13 - pi_ib_c.data.out;

    // d11 += pi_ia_c.data.out;
    // d12 += pi_ib_c.data.out;
    // d13 += pi_ic_c.data.out;


    // EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM11_BASE, EPWM_CMPA_OFFSET, 
    //         F32_TO_UINT_SAT((0.5*d11)*time_base_period, time_base_period_set));
    // EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM11_BASE, EPWM_CMPB_OFFSET, 
    //         F32_TO_UINT_SAT((1-0.5*d11)*time_base_period, time_base_period_set));
    
    // EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM12_BASE, EPWM_CMPA_OFFSET, 
    //         F32_TO_UINT_SAT((0.5*d12)*time_base_period, time_base_period_set));
    // EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM12_BASE, EPWM_CMPB_OFFSET, 
    //         F32_TO_UINT_SAT((1-0.5*d12)*time_base_period, time_base_period_set));

    // EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM13_BASE, EPWM_CMPA_OFFSET, 
    //         F32_TO_UINT_SAT((0.5*d13)*time_base_period, time_base_period_set));
    // EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM13_BASE, EPWM_CMPB_OFFSET, 
    //         F32_TO_UINT_SAT((1-0.5*d13)*time_base_period, time_base_period_set));

    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM14_BASE, EPWM_CMPA_OFFSET, 
            F32_TO_UINT_SAT((0.5*d11)*time_base_period, time_base_period_set));
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM14_BASE, EPWM_CMPB_OFFSET, 
            F32_TO_UINT_SAT((1-0.5*d11)*time_base_period, time_base_period_set));
    
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM15_BASE, EPWM_CMPA_OFFSET, 
            F32_TO_UINT_SAT((0.5*d12)*time_base_period, time_base_period_set));
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM15_BASE, EPWM_CMPB_OFFSET, 
            F32_TO_UINT_SAT((1-0.5*d12)*time_base_period, time_base_period_set));

    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM16_BASE, EPWM_CMPA_OFFSET, 
            F32_TO_UINT_SAT((0.5*d13)*time_base_period, time_base_period_set));
    EPWM_SET_COUNTER_COMPARE_VALUE_AB(myEPWM16_BASE, EPWM_CMPB_OFFSET, 
            F32_TO_UINT_SAT((1-0.5*d13)*time_base_period, time_base_period_set));

    float32_t delta;
    delta = rotor_pos_pu - last_rotor_pos_pu;
    /* 正转：电角从接近 1 跳到接近 0 */
    if (delta < -0.5f)
    {
        k++;

        if (k >= 2)
        {
            k = 0;
        }
    }
    /* 反转：电角从接近 0 跳到接近 1 */
    else if (delta > 0.5f)
    {
        k--;
  
        if (k < 0)
        {
            k = 1;
        }
    }
    rotor_pos = 0.5f * ((float32_t)k + rotor_pos_pu);
    last_rotor_pos_pu = rotor_pos_pu;

    epwm_cnt_cpu2++;

	
    //
    // Clear INT flag for this timer
    //
    EPWM_clearEventTriggerInterruptFlag(myEPWM11_BASE);
    

    //
    // Acknowledge interrupt group
    //
    Interrupt_clearACKGroup(INT_myEPWM11_INTERRUPT_ACK_GROUP);

}
//
// End of File
//


