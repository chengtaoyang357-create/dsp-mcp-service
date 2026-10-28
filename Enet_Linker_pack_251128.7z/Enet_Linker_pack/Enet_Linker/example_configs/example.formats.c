// 使用"//"进行注释，注释必须独立一行
// 不支持多行注释符号
// pack_byte_num为DSP发送的数据包的总字节长度
// pack_repeat为DSP设置单个数据包发送几个周期的数据

// enet_config.h中的推荐配置1
// pack_byte_num 1440;
// pack_repeat 12;
// pack_bytes_per_sample 120;

// enet_config.h中的推荐配置2
pack_byte_num 1440;
pack_repeat 8;
pack_bytes_per_sample 180;

time_var_name pwm_cnt;

c_file F:\test_28388\epwm_ex3_synchronization.c;

// 定义接收数据的格式为: 类型 名称，中间使用空格分隔，例如uint16 adc_disp_x1
// 可以在同一行定义多个同类型变量，使用英文逗号","分隔，例如uint16 adc_disp_x1,  adc_disp_y1
// 支持的数据类型有，int16, uint16, int32, uint32, int64, uint64, float32, float64
// uint32 time;
// float32 ia1;
// int32 ic1;
// float32 ia2, ic2, ia3, ic3, ia4, ic4, ia5, ic5;
// // skip a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a;
// float32 disp_x1, disp_y1, disp_x2, disp_y2, disp_z;
