#include "clb_reg.h"
#include "sysctl.h"

void init_clb_clk_200M(void)
{
    SysCtl_setCLBClkDivider(SYSCTL_CLBCLKOUT_DIV_1, SYSCTL_CLBTCLKOUT_DIV_1);
    SysCtl_CLBClkConfig(SYSCTL_CLB1, SYSCTL_CLBCLK_SYNC);
    SysCtl_CLBClkConfig(SYSCTL_CLB2, SYSCTL_CLBCLK_SYNC);
    SysCtl_CLBClkConfig(SYSCTL_CLB3, SYSCTL_CLBCLK_SYNC);
    SysCtl_CLBClkConfig(SYSCTL_CLB4, SYSCTL_CLBCLK_SYNC);
    SysCtl_CLBClkConfig(SYSCTL_CLB5, SYSCTL_CLBCLK_SYNC);
    SysCtl_CLBClkConfig(SYSCTL_CLB6, SYSCTL_CLBCLK_SYNC);
    SysCtl_CLBClkConfig(SYSCTL_CLB7, SYSCTL_CLBCLK_SYNC);
    SysCtl_CLBClkConfig(SYSCTL_CLB8, SYSCTL_CLBCLK_SYNC);
}


















