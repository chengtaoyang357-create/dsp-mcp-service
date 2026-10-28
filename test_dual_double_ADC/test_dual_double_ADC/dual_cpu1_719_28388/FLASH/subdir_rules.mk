################################################################################
# Automatically-generated file. Do not edit!
################################################################################

SHELL = cmd.exe

# Each subdirectory must supply rules for building sources it contributes
%.obj: ../%.cla $(GEN_OPTS) | $(GEN_FILES) $(GEN_MISC_FILES)
	@echo 'C2000 Compiler - building file: "$<"'
	"C:/ti/ccs2031/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS/bin/cl2000" -v28 -ml -mt --cla_support=cla2 --float_support=fpu64 --idiv_support=idiv0 --tmu_support=tmu0 --vcu_support=vcrc -Ooff --fp_mode=relaxed --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/centering" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/device" --include_path="C:/ti/c2000/C2000Ware_6_00_01_00/driverlib/f2838x/driverlib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/communicate_driver_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/control_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/device_driver" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/enet" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/expand_pwm_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/runtime_timer_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/zcm" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/tools" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/sharings" --include_path="C:/ti/ccs2031/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS/include" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/sharings" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/ipc_lib" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/device_driver" --define=_FLASH --define=DEBUG --define=CPU1 --define=_RAM --diag_suppress=10063 --diag_warning=225 --diag_wrap=off --display_error_number --gen_func_subsections=on --abi=eabi --preproc_with_compile --preproc_dependency="$(basename $(<F)).d_raw" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/FLASH/syscfg" $(GEN_OPTS__FLAG) "$<"
	@echo 'Finished building: "$<"'
	@echo ' '

%.obj: ../%.c $(GEN_OPTS) | $(GEN_FILES) $(GEN_MISC_FILES)
	@echo 'C2000 Compiler - building file: "$<"'
	"C:/ti/ccs2031/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS/bin/cl2000" -v28 -ml -mt --cla_support=cla2 --float_support=fpu64 --idiv_support=idiv0 --tmu_support=tmu0 --vcu_support=vcrc -Ooff --fp_mode=relaxed --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/centering" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/device" --include_path="C:/ti/c2000/C2000Ware_6_00_01_00/driverlib/f2838x/driverlib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/communicate_driver_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/control_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/device_driver" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/enet" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/expand_pwm_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/runtime_timer_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/zcm" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/tools" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/sharings" --include_path="C:/ti/ccs2031/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS/include" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/sharings" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/ipc_lib" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/device_driver" --define=_FLASH --define=DEBUG --define=CPU1 --define=_RAM --diag_suppress=10063 --diag_warning=225 --diag_wrap=off --display_error_number --gen_func_subsections=on --abi=eabi --preproc_with_compile --preproc_dependency="$(basename $(<F)).d_raw" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/FLASH/syscfg" $(GEN_OPTS__FLAG) "$<"
	@echo 'Finished building: "$<"'
	@echo ' '

build-1388220936: ../cpu1_basic.syscfg
	@echo 'SysConfig - building file: "$<"'
	"C:/ti/ccs2031/ccs/utils/sysconfig_1.27.0/sysconfig_cli.bat" -s "C:/ti/c2000/C2000Ware_6_00_01_00/.metadata/sdk.json" -d "F2838x" --script "C:/ti/test_dual_double_ADC/dual_cpu2_719_28388/cpu2_basic.syscfg" --context "CPU2" --script "C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/cpu1_basic.syscfg" --context "CPU1" -o "syscfg" --compiler ccs
	@echo 'Finished building: "$<"'
	@echo ' '

syscfg/board.c: build-1388220936 ../cpu1_basic.syscfg
syscfg/board.h: build-1388220936
syscfg/board.cmd.genlibs: build-1388220936
syscfg/board.opt: build-1388220936
syscfg/board.json: build-1388220936
syscfg/pinmux.csv: build-1388220936
syscfg/epwm.dot: build-1388220936
syscfg/device.c: build-1388220936
syscfg/device.h: build-1388220936
syscfg/adc.dot: build-1388220936
syscfg/clb_config.h: build-1388220936
syscfg/clb_config.c: build-1388220936
syscfg/clb.dot: build-1388220936
syscfg/clb_sim.cpp: build-1388220936
syscfg/clb_simulation.bat: build-1388220936
syscfg/device_cmd.cmd: build-1388220936
syscfg/device_cmd.c: build-1388220936
syscfg/device_cmd.h: build-1388220936
syscfg/device_cmd.opt: build-1388220936
syscfg/device_cmd.cmd.genlibs: build-1388220936
syscfg/c2000ware_libraries.cmd.genlibs: build-1388220936
syscfg/c2000ware_libraries.opt: build-1388220936
syscfg/c2000ware_libraries.c: build-1388220936
syscfg/c2000ware_libraries.h: build-1388220936
syscfg/clocktree.h: build-1388220936
syscfg: build-1388220936

syscfg/%.obj: ./syscfg/%.c $(GEN_OPTS) | $(GEN_FILES) $(GEN_MISC_FILES)
	@echo 'C2000 Compiler - building file: "$<"'
	"C:/ti/ccs2031/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS/bin/cl2000" -v28 -ml -mt --cla_support=cla2 --float_support=fpu64 --idiv_support=idiv0 --tmu_support=tmu0 --vcu_support=vcrc -Ooff --fp_mode=relaxed --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/centering" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/device" --include_path="C:/ti/c2000/C2000Ware_6_00_01_00/driverlib/f2838x/driverlib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/communicate_driver_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/control_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/device_driver" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/enet" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/expand_pwm_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/runtime_timer_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/zcm" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/tools" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/sharings" --include_path="C:/ti/ccs2031/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS/include" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/sharings" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/ipc_lib" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/device_driver" --define=_FLASH --define=DEBUG --define=CPU1 --define=_RAM --diag_suppress=10063 --diag_warning=225 --diag_wrap=off --display_error_number --gen_func_subsections=on --abi=eabi --preproc_with_compile --preproc_dependency="syscfg/$(basename $(<F)).d_raw" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/FLASH/syscfg" --obj_directory="syscfg" $(GEN_OPTS__FLAG) "$<"
	@echo 'Finished building: "$<"'
	@echo ' '

syscfg/%.obj: ./syscfg/%.cpp $(GEN_OPTS) | $(GEN_FILES) $(GEN_MISC_FILES)
	@echo 'C2000 Compiler - building file: "$<"'
	"C:/ti/ccs2031/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS/bin/cl2000" -v28 -ml -mt --cla_support=cla2 --float_support=fpu64 --idiv_support=idiv0 --tmu_support=tmu0 --vcu_support=vcrc -Ooff --fp_mode=relaxed --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/centering" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/device" --include_path="C:/ti/c2000/C2000Ware_6_00_01_00/driverlib/f2838x/driverlib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/communicate_driver_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/control_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/device_driver" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/enet" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/expand_pwm_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/runtime_timer_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/zcm" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/tools" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/sharings" --include_path="C:/ti/ccs2031/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS/include" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/sharings" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/ipc_lib" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/device_driver" --define=_FLASH --define=DEBUG --define=CPU1 --define=_RAM --diag_suppress=10063 --diag_warning=225 --diag_wrap=off --display_error_number --gen_func_subsections=on --abi=eabi --preproc_with_compile --preproc_dependency="syscfg/$(basename $(<F)).d_raw" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/FLASH/syscfg" --obj_directory="syscfg" $(GEN_OPTS__FLAG) "$<"
	@echo 'Finished building: "$<"'
	@echo ' '

f2838x_codestartbranch.obj: C:/ti/c2000/C2000Ware_6_00_01_00/device_support/f2838x/common/source/f2838x_codestartbranch.asm $(GEN_OPTS) | $(GEN_FILES) $(GEN_MISC_FILES)
	@echo 'C2000 Compiler - building file: "$<"'
	"C:/ti/ccs2031/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS/bin/cl2000" -v28 -ml -mt --cla_support=cla2 --float_support=fpu64 --idiv_support=idiv0 --tmu_support=tmu0 --vcu_support=vcrc -Ooff --fp_mode=relaxed --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/centering" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/device" --include_path="C:/ti/c2000/C2000Ware_6_00_01_00/driverlib/f2838x/driverlib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/communicate_driver_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/control_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/device_driver" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/enet" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/expand_pwm_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/runtime_timer_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/zcm" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/tools" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/sharings" --include_path="C:/ti/ccs2031/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS/include" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/sharings" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/ipc_lib" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/device_driver" --define=_FLASH --define=DEBUG --define=CPU1 --define=_RAM --diag_suppress=10063 --diag_warning=225 --diag_wrap=off --display_error_number --gen_func_subsections=on --abi=eabi --preproc_with_compile --preproc_dependency="$(basename $(<F)).d_raw" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/FLASH/syscfg" $(GEN_OPTS__FLAG) "$<"
	@echo 'Finished building: "$<"'
	@echo ' '

%.obj: ../%.asm $(GEN_OPTS) | $(GEN_FILES) $(GEN_MISC_FILES)
	@echo 'C2000 Compiler - building file: "$<"'
	"C:/ti/ccs2031/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS/bin/cl2000" -v28 -ml -mt --cla_support=cla2 --float_support=fpu64 --idiv_support=idiv0 --tmu_support=tmu0 --vcu_support=vcrc -Ooff --fp_mode=relaxed --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/centering" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/device" --include_path="C:/ti/c2000/C2000Ware_6_00_01_00/driverlib/f2838x/driverlib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/communicate_driver_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/control_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/device_driver" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/enet" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/expand_pwm_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/runtime_timer_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/zcm" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/tools" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/sharings" --include_path="C:/ti/ccs2031/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS/include" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/sharings" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/ipc_lib" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/device_driver" --define=_FLASH --define=DEBUG --define=CPU1 --define=_RAM --diag_suppress=10063 --diag_warning=225 --diag_wrap=off --display_error_number --gen_func_subsections=on --abi=eabi --preproc_with_compile --preproc_dependency="$(basename $(<F)).d_raw" --include_path="C:/ti/test_dual_double_ADC/dual_cpu1_719_28388/FLASH/syscfg" $(GEN_OPTS__FLAG) "$<"
	@echo 'Finished building: "$<"'
	@echo ' '


