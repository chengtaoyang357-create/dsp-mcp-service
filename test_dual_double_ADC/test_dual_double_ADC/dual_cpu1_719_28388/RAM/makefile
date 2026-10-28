################################################################################
# Automatically-generated file. Do not edit!
################################################################################

SHELL = cmd.exe

CG_TOOL_ROOT := C:/ti/ccs2031/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS

GEN_OPTS__FLAG := --cmd_file="syscfg/board.opt" --cmd_file="syscfg/device_cmd.opt" --cmd_file="syscfg/c2000ware_libraries.opt" 
GEN_CMDS__FLAG := -l"syscfg/device_cmd.cmd" 

ORDERED_OBJS += \
"./cla1_cpu1.obj" \
"./cpu1_basic.obj" \
"./syscfg/board.obj" \
"./syscfg/device.obj" \
"./syscfg/clb_config.obj" \
"./syscfg/clb_sim.obj" \
"./syscfg/device_cmd.obj" \
"./syscfg/c2000ware_libraries.obj" \
"./f2838x_codestartbranch.obj" \
"./delay_cla.obj" \
"./centering/auto_centering.obj" \
"./communicate_driver_lib/cm2249_cpu.obj" \
"./communicate_driver_lib/mram.obj" \
"./communicate_driver_lib/remote_i2c.obj" \
"./control_lib/IQ.obj" \
"./control_lib/PI.obj" \
"./control_lib/PID.obj" \
"./control_lib/adrc.obj" \
"./control_lib/psgi.obj" \
"./dual_sharing/sharings/cpu1_vars_full.obj" \
"./dual_sharing/sharings/cpu1_vars_readonly.obj" \
"./enet/enet_init.obj" \
"./enet/enet_lib.obj" \
"./enet/enet_mem.obj" \
"./enet/enet_pack.obj" \
"./expand_pwm_lib/clb_reg.obj" \
"./runtime_timer_lib/runtime_timer.obj" \
"./tools/sin_gen.obj" \
"./zcm/zcm.obj" \
"C:/ti/c2000/C2000Ware_6_00_01_00/driverlib/f2838x/driverlib/ccs/Debug/driverlib.lib" \
$(GEN_CMDS__FLAG) \
-llibc.a \

-include ../makefile.init

RM := DEL /F
RMDIR := RMDIR /S/Q

# All of the sources participating in the build are defined here
-include sources.mk
-include subdir_vars.mk
-include centering/subdir_vars.mk
-include communicate_driver_lib/subdir_vars.mk
-include control_lib/subdir_vars.mk
-include dual_sharing/sharings/subdir_vars.mk
-include enet/subdir_vars.mk
-include expand_pwm_lib/subdir_vars.mk
-include runtime_timer_lib/subdir_vars.mk
-include tools/subdir_vars.mk
-include zcm/subdir_vars.mk
-include subdir_rules.mk
-include centering/subdir_rules.mk
-include communicate_driver_lib/subdir_rules.mk
-include control_lib/subdir_rules.mk
-include dual_sharing/sharings/subdir_rules.mk
-include enet/subdir_rules.mk
-include expand_pwm_lib/subdir_rules.mk
-include runtime_timer_lib/subdir_rules.mk
-include tools/subdir_rules.mk
-include zcm/subdir_rules.mk
-include objects.mk

ifneq ($(MAKECMDGOALS),clean)
ifneq ($(strip $(C55_DEPS)),)
-include $(C55_DEPS)
endif
ifneq ($(strip $(C_UPPER_DEPS)),)
-include $(C_UPPER_DEPS)
endif
ifneq ($(strip $(S67_DEPS)),)
-include $(S67_DEPS)
endif
ifneq ($(strip $(S62_DEPS)),)
-include $(S62_DEPS)
endif
ifneq ($(strip $(S_DEPS)),)
-include $(S_DEPS)
endif
ifneq ($(strip $(OPT_DEPS)),)
-include $(OPT_DEPS)
endif
ifneq ($(strip $(C??_DEPS)),)
-include $(C??_DEPS)
endif
ifneq ($(strip $(ASM_UPPER_DEPS)),)
-include $(ASM_UPPER_DEPS)
endif
ifneq ($(strip $(S??_DEPS)),)
-include $(S??_DEPS)
endif
ifneq ($(strip $(C64_DEPS)),)
-include $(C64_DEPS)
endif
ifneq ($(strip $(CXX_DEPS)),)
-include $(CXX_DEPS)
endif
ifneq ($(strip $(S64_DEPS)),)
-include $(S64_DEPS)
endif
ifneq ($(strip $(CLA_DEPS)),)
-include $(CLA_DEPS)
endif
ifneq ($(strip $(S55_DEPS)),)
-include $(S55_DEPS)
endif
ifneq ($(strip $(SV7A_DEPS)),)
-include $(SV7A_DEPS)
endif
ifneq ($(strip $(C62_DEPS)),)
-include $(C62_DEPS)
endif
ifneq ($(strip $(C67_DEPS)),)
-include $(C67_DEPS)
endif
ifneq ($(strip $(K_DEPS)),)
-include $(K_DEPS)
endif
ifneq ($(strip $(C_DEPS)),)
-include $(C_DEPS)
endif
ifneq ($(strip $(CC_DEPS)),)
-include $(CC_DEPS)
endif
ifneq ($(strip $(C++_DEPS)),)
-include $(C++_DEPS)
endif
ifneq ($(strip $(C43_DEPS)),)
-include $(C43_DEPS)
endif
ifneq ($(strip $(S43_DEPS)),)
-include $(S43_DEPS)
endif
ifneq ($(strip $(ASM_DEPS)),)
-include $(ASM_DEPS)
endif
ifneq ($(strip $(S_UPPER_DEPS)),)
-include $(S_UPPER_DEPS)
endif
ifneq ($(strip $(CPP_DEPS)),)
-include $(CPP_DEPS)
endif
ifneq ($(strip $(SA_DEPS)),)
-include $(SA_DEPS)
endif
endif

-include ../makefile.defs

# Add inputs and outputs from these tool invocations to the build variables 
EXE_OUTPUTS += \
cpu1.out 

EXE_OUTPUTS__QUOTED += \
"cpu1.out" 


# All Target
all: $(OBJS) $(CMD_SRCS) $(LIB_SRCS) $(GEN_CMDS)
	@$(MAKE) --no-print-directory -Onone "cpu1.out"

# Tool invocations
cpu1.out: $(OBJS) $(CMD_SRCS) $(LIB_SRCS) $(GEN_CMDS)
	@echo 'C2000 Linker - building target: "$@"'
	"C:/ti/ccs2031/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS/bin/cl2000" -v28 -ml -mt --cla_support=cla2 --float_support=fpu64 --idiv_support=idiv0 --tmu_support=tmu0 --vcu_support=vcrc -Ooff --fp_mode=relaxed --define=CPU1 --define=RAM --define=NOEXADC0 --define=__TMS320C28XX__ --diag_suppress=10063 --diag_warning=225 --diag_wrap=off --display_error_number --gen_func_subsections=on --abi=eabi -z -m"cpu1.map" --heap_size=0x200 --stack_size=0x3F8 --warn_sections -i"C:/ti/ccs2031/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS/lib" -i"C:/ti/ccs2031/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS/include" --reread_libs --diag_wrap=off --display_error_number --xml_link_info="dual_cpu1_719_28388_linkInfo.xml" --entry_point=code_start --rom_model -o "cpu1.out" $(ORDERED_OBJS)
	@echo 'Finished building target: "$@"'
	@echo ' '

# Other Targets
clean:
	-$(RM) $(GEN_MISC_FILES__QUOTED)$(GEN_FILES__QUOTED)$(EXE_OUTPUTS__QUOTED)
	-$(RM) "cla1_cpu1.obj" "cpu1_basic.obj" "syscfg\board.obj" "syscfg\device.obj" "syscfg\clb_config.obj" "syscfg\clb_sim.obj" "syscfg\device_cmd.obj" "syscfg\c2000ware_libraries.obj" "f2838x_codestartbranch.obj" "delay_cla.obj" "centering\auto_centering.obj" "communicate_driver_lib\cm2249_cpu.obj" "communicate_driver_lib\mram.obj" "communicate_driver_lib\remote_i2c.obj" "control_lib\IQ.obj" "control_lib\PI.obj" "control_lib\PID.obj" "control_lib\adrc.obj" "control_lib\psgi.obj" "dual_sharing\sharings\cpu1_vars_full.obj" "dual_sharing\sharings\cpu1_vars_readonly.obj" "enet\enet_init.obj" "enet\enet_lib.obj" "enet\enet_mem.obj" "enet\enet_pack.obj" "expand_pwm_lib\clb_reg.obj" "runtime_timer_lib\runtime_timer.obj" "tools\sin_gen.obj" "zcm\zcm.obj" 
	-$(RM) "cpu1_basic.d" "syscfg\board.d" "syscfg\device.d" "syscfg\clb_config.d" "syscfg\device_cmd.d" "syscfg\c2000ware_libraries.d" "centering\auto_centering.d" "communicate_driver_lib\cm2249_cpu.d" "communicate_driver_lib\mram.d" "communicate_driver_lib\remote_i2c.d" "control_lib\IQ.d" "control_lib\PI.d" "control_lib\PID.d" "control_lib\adrc.d" "control_lib\psgi.d" "dual_sharing\sharings\cpu1_vars_full.d" "dual_sharing\sharings\cpu1_vars_readonly.d" "enet\enet_init.d" "enet\enet_lib.d" "enet\enet_mem.d" "enet\enet_pack.d" "expand_pwm_lib\clb_reg.d" "runtime_timer_lib\runtime_timer.d" "tools\sin_gen.d" "zcm\zcm.d" 
	-$(RM) "syscfg\clb_sim.d" 
	-$(RM) "cla1_cpu1.d" 
	-$(RM) "f2838x_codestartbranch.d" "delay_cla.d" 
	-$(RMDIR) $(GEN_MISC_DIRS__QUOTED)
	-@echo ' '

.PHONY: all clean dependents
.SECONDARY:

-include ../makefile.targets

