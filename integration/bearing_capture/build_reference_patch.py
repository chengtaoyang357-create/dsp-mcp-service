"""Regenerate the isolated CPU1 reference copy and its unified patch.

The original CCS project is read only. The patch is generated with git so its
line endings match the reference source on Windows.
"""

from pathlib import Path
import hashlib
import subprocess

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path("C:/Users/asus/Desktop/dsp-mcp-service2026.10.12/test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/cpu1_basic.c")
EXPECTED_SHA256 = "675c2bd93f5c80a2b90ed1f297b524dfe17cb75da29958e4d46bbf50a75d6bf5"
BASELINE = Path(__file__).with_name("cpu1_basic_network_baseline.c")
TARGET = Path(__file__).with_name("cpu1_basic_capture_dev.c")
PATCH = Path(__file__).with_name("dual_cpu1_capture.patch")
PROJECT_PATH = "test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/cpu1_basic.c"


def main():
    # Latin-1 is intentionally byte preserving for old CCS source encodings.
    source_bytes = SOURCE.read_bytes()
    if hashlib.sha256(source_bytes).hexdigest() != EXPECTED_SHA256:
        raise RuntimeError("desktop CPU1 baseline changed; inspect it before regenerating")
    BASELINE.write_bytes(source_bytes)
    source = source_bytes.decode("latin1")
    eol = "\r\n" if "\r\n" in source else "\n"

    def replace(old, new):
        nonlocal source
        old, new = old.replace("\n", eol), new.replace("\n", eol)
        if source.count(old) != 1:
            raise RuntimeError(f"reference differs at: {old[:80]!r}")
        source = source.replace(old, new)

    replace("control_flag_AMB control_flag;", "volatile control_flag_AMB control_flag;")
    # Keep the existing Ethernet initialization and make the required baseline
    # explicit in the patch: the older workspace reference has it commented out.
    replace("     enet_init();", "     enet_init(); // capture v2 uses the existing ENET path")
    replace("uint32_t pwm_cnt = 0;", """uint32_t pwm_cnt = 0;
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
static uint16_t previous_radial_mask = 0;""")
    replace("__interrupt void INT_myEPWM1_ISR(void)\n{", """__interrupt void INT_myEPWM1_ISR(void)
{
    const uint16_t sampled_radial_mask = (control_flag.bit.xy1 ? 1U : 0U) |
                                          (control_flag.bit.xy2 ? 2U : 0U);
    amb_enable_mask = sampled_radial_mask;""")
    replace("    ENET_WRITE_TX_BUFFER_INSIDE_TOP_MACRO;\n    pwm_cnt += 1;", """    // Advance the time base on every ISR, even without CM/UDP connectivity.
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
    ENET_WRITE_TX_BUFFER_INSIDE_TOP_MACRO;""")
    replace("    dump_f32_into_buffer(disp_z);", """    dump_f32_into_buffer(disp_z);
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
    dump_u16_into_buffer(2U); // protocol version, bytes 136-137""")
    replace("if (control_flag.bit.xy1 == 0)", "if ((sampled_radial_mask & 1U) == 0U)")
    replace("if (control_flag.bit.xy2 == 0)", "if ((sampled_radial_mask & 2U) == 0U)")
    TARGET.write_bytes(source.encode("latin1"))
    result = subprocess.run(
        ["git", "diff", "--no-index", "--unified=0", "--",
         str(BASELINE.relative_to(ROOT)).replace("\\", "/"),
         str(TARGET.relative_to(ROOT)).replace("\\", "/")],
        cwd=ROOT, capture_output=True, check=False,
    )
    if result.returncode != 1:
        raise RuntimeError(result.stderr.decode(errors="replace"))
    patch = result.stdout
    old = str(BASELINE.relative_to(ROOT)).replace("\\", "/").encode()
    new = str(TARGET.relative_to(ROOT)).replace("\\", "/").encode()
    # git no-index emits both paths. Make this an applicable patch for the
    # original project while leaving the source tree untouched.
    project_path = PROJECT_PATH.encode()
    patch = patch.replace(b"a/" + old, b"a/" + project_path)
    patch = patch.replace(b"b/" + new, b"b/" + project_path)
    PATCH.write_bytes(patch)
    print(f"generated {PATCH} ({len(patch)} bytes)")


if __name__ == "__main__":
    main()
