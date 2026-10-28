################################################################################
# Automatically-generated file. Do not edit!
################################################################################

SHELL = cmd.exe

# Each subdirectory must supply rules for building sources it contributes
sharings/%.obj: ../sharings/%.c $(GEN_OPTS) | $(GEN_FILES) $(GEN_MISC_FILES)
	@echo 'Building file: "$<"'
	@echo 'Invoking: C2000 Compiler'
	"C:/tibase/ccs2040/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS/bin/cl2000" -v28 -ml -mt --cla_support=cla2 --float_support=fpu64 --idiv_support=idiv0 --tmu_support=tmu0 --vcu_support=vcrc -Ooff --fp_mode=relaxed --include_path="F:/Downloads/test_dual_double_ADC_0629/test_dual_double_ADC_0623/dual_cpu1_719_28388" --include_path="F:/Downloads/test_dual_double_ADC_0629/test_dual_double_ADC_0623/dual_cpu1_719_28388/device" --include_path="C:/ti/C2000Ware_5_05_00_00/driverlib/f2838x/driverlib" --include_path="C:/tibase/ccs2040/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS/include" --include_path="F:/Downloads/test_dual_double_ADC_0629/test_dual_double_ADC_0623/dual_cpu1_719_28388/ipc_lib" --include_path="F:/Downloads/test_dual_double_ADC_0629/test_dual_double_ADC_0623/dual_cpu1_719_28388/sharings" --include_path="F:/Downloads/test_dual_double_ADC_0629/test_dual_double_ADC_0623/dual_cpu1_719_28388/communicate_driver_lib" --include_path="F:/Downloads/test_dual_double_ADC_0629/test_dual_double_ADC_0623/dual_cpu1_719_28388/runtime_timer_lib" --include_path="F:/Downloads/test_dual_double_ADC_0629/test_dual_double_ADC_0623/dual_cpu1_719_28388/device_driver" --include_path="F:/Downloads/test_dual_double_ADC_0629/test_dual_double_ADC_0623/dual_cpu1_719_28388/enet" --include_path="F:/Downloads/test_dual_double_ADC_0629/test_dual_double_ADC_0623/dual_cpu1_719_28388/control_lib" --include_path="F:/Downloads/test_dual_double_ADC_0629/test_dual_double_ADC_0623/dual_cpu1_719_28388/expand_pwm_lib" --include_path="F:/Downloads/test_dual_double_ADC_0629/test_dual_double_ADC_0623/dual_cpu1_719_28388/centering" --include_path="F:/Downloads/test_dual_double_ADC_0629/test_dual_double_ADC_0623/dual_cpu1_719_28388/zcm" --include_path="F:/Downloads/test_dual_double_ADC_0629/test_dual_double_ADC_0623/dual_cpu1_719_28388/tools" --define=CPU1 --define=RAM --define=NOEXADC --define=__TMS320C28XX__ --diag_suppress=10063 --diag_warning=225 --diag_wrap=off --display_error_number --gen_func_subsections=on --abi=eabi --preproc_with_compile --preproc_dependency="sharings/$(basename $(<F)).d_raw" --include_path="F:/Downloads/test_dual_double_ADC_0629/test_dual_double_ADC_0623/dual_cpu1_719_28388/RAM/syscfg" --obj_directory="sharings" $(GEN_OPTS__FLAG) "$<"
	@echo 'Finished building: "$<"'
	@echo ' '


