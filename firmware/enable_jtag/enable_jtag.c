#include <stdio.h>
#include <stdint.h>
#include <soc.h>

int main()
{
  // Wait for FPGA to be configured over SPI
  while (*REG_FABRIC_CONFIG_BUSY) {;}

  if (*REG_JTAG_USERCODE != 0x1) {
    return -1;
  }

  *REG_JTAG_CONFIG = 0x7;

  // Wait for FPGA to be configured over JTAG
  while (*REG_FABRIC_CONFIG_BUSY) {;}

  if (*REG_JTAG_USERCODE != 0x1) {
    return -1;
  }

  return 0;
}
