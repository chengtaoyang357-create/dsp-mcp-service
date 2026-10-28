################################################################################
# Automatically-generated file. Do not edit!
################################################################################

SHELL = cmd.exe

# Each subdirectory must supply rules for building sources it contributes
dual_sharing/sharings/cpu1_vars_full.obj: C:/ti/test_dual_double_ADC/dual_sharing/sharings/cpu1_vars_full.c $(GEN_OPTS) | $(GEN_FILES) $(GEN_MISC_FILES)
	@echo 'C2000 Compiler - building file: "$<"'
	"C:/ti/ccs2031/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS/bin/cl2000" -v28 -ml -mt --cla_support=cla2 --float_support=fpu64 --idiv_support=idiv0 --tmu_support=tmu0 --vcu_support=vcrc -Ooff --fp_mode=relaxed --include_path="C:/ti/test_dual_double_ADC/dual_cpu2_719_28388" --include_path="C:/ti/test_dual_double_ADC/dual_cpu2_719_28388/control_lib" --include_path="C:/ti/c2000/C2000Ware_6_00_01_00/driverlib/f2838x/driverlib" --include_path="C:/ti/ccs2031/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS/include" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/sharings" --include_path="C:/ti/test_dual_double_ADC/dual_cpu2_719_28388/PMSM_Control" --include_path="C:/ti/test_dual_double_ADC/dual_cpu2_719_28388/MY_DEVICE" --include_path="C:/ti/test_dual_double_ADC/dual_cpu2_719_28388/device_driver" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/ipc_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu2_719_28388/communicate_driver_lib" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/ipc_lib" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/sharings" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/device_driver" --define=_FLASH --define=DEBUG --define=CPU2 --define=_RAM --diag_suppress=10063 --diag_warning=225 --diag_wrap=off --display_error_number --gen_func_subsections=on --abi=eabi --preproc_with_compile --preproc_dependency="dual_sharing/sharings/$(basename $(<F)).d_raw" --include_path="C:/ti/test_dual_double_ADC/dual_cpu2_719_28388/FLASH/syscfg" --obj_directory="dual_sharing/sharings" $(GEN_OPTS__FLAG) "$<"
	@echo 'Finished building: "$<"'
	@echo ' '

dual_sharing/sharings/cpu1_vars_readonly.obj: C:/ti/test_dual_double_ADC/dual_sharing/sharings/cpu1_vars_readonly.c $(GEN_OPTS) | $(GEN_FILES) $(GEN_MISC_FILES)
	@echo 'C2000 Compiler - building file: "$<"'
	"C:/ti/ccs2031/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS/bin/cl2000" -v28 -ml -mt --cla_support=cla2 --float_support=fpu64 --idiv_support=idiv0 --tmu_support=tmu0 --vcu_support=vcrc -Ooff --fp_mode=relaxed --include_path="C:/ti/test_dual_double_ADC/dual_cpu2_719_28388" --include_path="C:/ti/test_dual_double_ADC/dual_cpu2_719_28388/control_lib" --include_path="C:/ti/c2000/C2000Ware_6_00_01_00/driverlib/f2838x/driverlib" --include_path="C:/ti/ccs2031/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS/include" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/sharings" --include_path="C:/ti/test_dual_double_ADC/dual_cpu2_719_28388/PMSM_Control" --include_path="C:/ti/test_dual_double_ADC/dual_cpu2_719_28388/MY_DEVICE" --include_path="C:/ti/test_dual_double_ADC/dual_cpu2_719_28388/device_driver" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/ipc_lib" --include_path="C:/ti/test_dual_double_ADC/dual_cpu2_719_28388/communicate_driver_lib" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/ipc_lib" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/sharings" --include_path="C:/ti/test_dual_double_ADC/dual_sharing/device_driver" --define=_FLASH --define=DEBUG --define=CPU2 --define=_RAM --diag_suppress=10063 --diag_warning=225 --diag_wrap=off --display_error_number --gen_func_subsections=on --abi=eabi --preproc_with_compile --preproc_dependency="dual_sharing/sharings/$(basename $(<F)).d_raw" --include_path="C:/ti/test_dual_double_ADC/dual_cpu2_719_28388/FLASH/syscfg" --obj_directory="dual_sharing/sharings" $(GEN_OPTS__FLAG) "$<"
	@echo 'Finished building: "$<"'
	@echo ' '


