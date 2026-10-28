################################################################################
# Automatically-generated file. Do not edit!
################################################################################

SHELL = cmd.exe

# Each subdirectory must supply rules for building sources it contributes
tuning/%.obj: ../tuning/%.c $(GEN_OPTS) | $(GEN_FILES) $(GEN_MISC_FILES)
	@echo 'Building file: "$<"'
	@echo 'Invoking: C2000 Compiler'
	"C:/tibase/ccs2040/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS/bin/cl2000" -v28 -ml -mt --cla_support=cla2 --float_support=fpu64 --idiv_support=idiv0 --tmu_support=tmu0 --vcu_support=vcrc -Ooff --fp_mode=relaxed --include_path="F:/Downloads/dual_719_28388/empty_c28x_dual_sysconfig_cpu1" --include_path="F:/Downloads/dual_719_28388/empty_c28x_dual_sysconfig_cpu1/device" --include_path="C:/ti/C2000Ware_5_05_00_00/driverlib/f2838x/driverlib" --include_path="C:/tibase/ccs2040/ccs/tools/compiler/ti-cgt-c2000_22.6.3.LTS/include" --define=CPU1 --define=RAM --define=DEBUG --diag_suppress=10063 --diag_warning=225 --diag_wrap=off --display_error_number --gen_func_subsections=on --abi=eabi --preproc_with_compile --preproc_dependency="tuning/$(basename $(<F)).d_raw" --include_path="F:/Downloads/dual_719_28388/empty_c28x_dual_sysconfig_cpu1/RAM/syscfg" --obj_directory="tuning" $(GEN_OPTS__FLAG) "$<"
	@echo 'Finished building: "$<"'
	@echo ' '


