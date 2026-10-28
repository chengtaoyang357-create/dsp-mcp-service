#include "runtime_timer.h"


uint32_t get_runtime_countdown_ms(void)
{
    // RUNTIME_TIMER计数频率为1000Hz
    return (HWREG(RUNTIME_TIMER_BASE + CPUTIMER_O_TIM));
}

float32_t get_runtime_countdown_second(void)
{
    return ((float32_t)(HWREG(RUNTIME_TIMER_BASE + CPUTIMER_O_TIM)) * 0.001f);
}






