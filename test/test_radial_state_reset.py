"""Execute the actual CPU1 capture and PID C code on a host, with I/O stubbed."""
from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / 'test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388'


def test_actual_c_manual_auto_and_partial_disable_reset(tmp_path):
    gcc = shutil.which('gcc')
    if not gcc:
        pytest.skip('Host GCC unavailable; TI compilation is a separate check')
    (tmp_path / 'inc').mkdir()
    (tmp_path / 'inc/hw_types.h').write_text('typedef float float32_t;\n')
    (tmp_path / 'cpu.h').write_text('#include <stdlib.h>\n#define ESTOP0 abort()\n')
    (tmp_path / 'enet_lib.h').write_text('''#include <stdint.h>
void dump_u32_into_buffer(uint32_t v);
void dump_u16_into_buffer(uint16_t v);
void dump_f32_into_buffer(float v);
''')
    (tmp_path / 'enet_config.h').write_text('''#define ENET_SINGLE_PACK_SAMPLE_NUM 8
#define ENET_SINGLE_SAMPLE_OFFSET 90
#define ENET_DOWN_SAMPLE 1
''')
    (tmp_path / 'enet_pack.h').write_text('''#define ENET_WRITE_TX_BUFFER_INSIDE_TOP_MACRO ((void)0)
#define ENET_WRITE_TX_BUFFER_INSIDE_BOTTOM_MACRO ((void)0)
''')
    harness = tmp_path / 'check.c'
    harness.write_text('''#include <assert.h>
#include "PID.h"
#include "amb_capture.h"
PID_controller pid_x1, pid_y1, pid_x2, pid_y2, pid_z;
uint32_t pwm_cnt;
float rotor_speed_hz, fake_sine, fake_out, psgi_out;
float i_c_x1, i_c_y1, i_c_x2, i_c_y2, i_c_z;
float disp_x1, disp_y1, disp_x2, disp_y2, disp_z;
float pid_kP_x1, pid_kI_x1, pid_kD_x1;
float pid_kP_y1, pid_kI_y1, pid_kD_y1;
float pid_kP_x2, pid_kI_x2, pid_kD_x2;
float pid_kP_y2, pid_kI_y2, pid_kD_y2;
void dump_u32_into_buffer(uint32_t v) {(void)v;}
void dump_u16_into_buffer(uint16_t v) {(void)v;}
void dump_f32_into_buffer(float v) {(void)v;}
static float __fsat(float v, float hi, float lo) {return v>hi?hi:(v<lo?lo:v);}
static void dirty(PID_controller *p) {
 p->data.sigma_n=2; p->data.sigma_n_1=2;
 p->data.err_n=3; p->data.out=4; p->lpf.out_n=5; p->lpf.out_n_1=6;
}
static void zero(PID_controller *p) {
 assert(p->data.sigma_n==0 && p->data.sigma_n_1==0);
 assert(p->data.err_n==0 && p->data.out==0);
 assert(p->lpf.out_n==0 && p->lpf.out_n_1==0);
 assert(p->para.kP==1 && p->para.kI==0 && p->para.kD==1);
 assert(p->data.ref==7 && p->para.u_b==100 && p->para.l_b==-100);
 assert(p->data.Ts>0 && p->data.Fs>0 && p->lpf.f_c==10);
}
int main(void) {
 PID_controller *p[4]={&pid_x1,&pid_y1,&pid_x2,&pid_y2};
 for(int i=0;i<4;i++) {
  p[i]->lpf.out_n=99;
  init_PID_controller(p[i],1,0,1,100,-100,0.00005f,10);
  assert(p[i]->lpf.out_n==0); p[i]->data.ref=7;
 }
 /* Ki=0 alone retains the accumulated integral in the real macro. */
 dirty(&pid_x1); CAL_PID_CONTROLLER(pid_x1,7);
 assert(pid_x1.data.sigma_n==2);
 control_flag.all=4; amb_capture_init(2);
 control_flag.bit.xy1=1; control_flag.bit.xy2=1;
 amb_capture_update_isr(100,amb_capture_begin_isr());
 for(int i=0;i<4;i++) dirty(p[i]);
 control_flag.bit.xy1=0; control_flag.bit.xy2=0;
 amb_capture_update_isr(101,amb_capture_begin_isr());
 assert(capture_status==3 && !capture_active && amb_pid_reset_count==1);
 for(int i=0;i<4;i++) zero(p[i]);
 amb_capture_update_isr(102,amb_capture_begin_isr());
 assert(amb_pid_reset_count==1);
 /* Normal automatic completion uses exactly the same reset function. */
 amb_pair_toggle_request=1;
 amb_capture_update_isr(103,amb_capture_begin_isr());
 assert(capture_id==2 && capture_active);
 for(int i=0;i<4;i++) {zero(p[i]);dirty(p[i]);}
 amb_capture_update_isr(104,amb_capture_begin_isr());
 assert(capture_active);
 amb_capture_update_isr(105,amb_capture_begin_isr());
 assert(capture_status==2 && !capture_active && control_flag.all==4);
 assert(amb_pair_toggle_request==0 && amb_pair_toggle_applied==0);
 assert(amb_pid_reset_count==2 && amb_pid_reset_mask==3);
 for(int i=0;i<4;i++) zero(p[i]);
 amb_capture_update_isr(106,amb_capture_begin_isr());
 assert(amb_pid_reset_count==2);
 /* Single-group manual disable leaves the running pair intact. */
 amb_pair_toggle_request=1;
 amb_capture_update_isr(107,amb_capture_begin_isr());
 for(int i=0;i<4;i++) dirty(p[i]);
 control_flag.bit.xy1=0;
 amb_capture_update_isr(108,amb_capture_begin_isr());
 zero(&pid_x1);zero(&pid_y1);
 assert(pid_x2.data.sigma_n==2 && pid_y2.lpf.out_n==5);
 assert(control_flag.bit.z==1 && amb_pid_reset_mask==1);
 return 0;
}
''', encoding='utf-8')
    executable = tmp_path / 'check.exe'
    subprocess.run([gcc, '-std=c99', '-Wall', '-Werror', '-I'+str(tmp_path),
                    '-I'+str(PROJECT/'control_lib'), '-I'+str(PROJECT/'bearing_capture_v2'),
                    str(harness), str(PROJECT/'bearing_capture_v2/amb_capture.c'),
                    str(PROJECT/'control_lib/PID.c'), '-o', str(executable)],
                   check=True, capture_output=True, text=True)
    subprocess.run([str(executable)], check=True, capture_output=True, timeout=10)
