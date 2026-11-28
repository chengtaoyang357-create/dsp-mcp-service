// CPU1 capture protocol v2; use only with a CPU1 image that includes bearing_capture_v2.
// 8 x 180-byte records = 1440 fast bytes; existing 32-byte response tail unchanged.
pack_byte_num 1440;
pack_repeat 8;
pack_bytes_per_sample 180;
time_var_name pwm_cnt;

uint32 pwm_cnt;
float32 rotor_speed_hz;
float32 fake_sine;
float32 fake_out;
float32 psgi_out;
float32 i_c_x1;
float32 i_c_y1;
float32 i_c_x2;
float32 i_c_y2;
float32 i_c_z;
float32 disp_x1;
float32 disp_y1;
float32 disp_x2;
float32 disp_y2;
float32 disp_z;
uint32 capture_id;
uint32 capture_start_tick;
uint16 capture_active;
uint16 amb_enable_mask;
uint32 xy1_enable_tick;
uint32 xy2_enable_tick;
uint16 capture_status;
uint16 capture_phase;
uint32 capture_window_samples;
float32 pid_kP_x1;
float32 pid_kI_x1;
float32 pid_kD_x1;
float32 pid_kP_y1;
float32 pid_kI_y1;
float32 pid_kD_y1;
float32 pid_kP_x2;
float32 pid_kI_x2;
float32 pid_kD_x2;
float32 pid_kP_y2;
float32 pid_kI_y2;
float32 pid_kD_y2;
uint16 capture_protocol_version;

// The parser automatically skips the remaining 42 bytes per record.
