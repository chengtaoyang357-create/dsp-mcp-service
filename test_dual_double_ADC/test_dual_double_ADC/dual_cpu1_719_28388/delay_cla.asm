; \brief CLA delay function
; \param[in] N counter in MR0
;
; This function basically loops "N" times
; cycles (SYSCLK) = 2(prologue) + 8*N + 4(epilogue)
;
    .if __TI_EABI__
        .asg delay_cla, _delay_cla
    .endif

    .def _delay_cla
    .global __delay_cla
    .sect "Cla1Prog"
_delay_cla: 
    .asmfunc
    MMOVIZ  MR1, #0 ; decrement value
    MMOVXI  MR1, #1 
_delay_cla_loop:
    MSUB32  MR0, MR0, MR1 ; set ZF when MR0 is 0
    MNOP
    MNOP
    MNOP
    MBCNDD  _delay_cla_loop, NEQ
    MNOP
    MNOP
    MNOP
    MRCNDD  UNC
    MNOP
    MNOP
    MNOP
    .endasmfunc
