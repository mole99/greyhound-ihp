# SPDX-FileCopyrightText: © 2025 Leo Moser <leomoser99@gmail.com>
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileContributor: Modified by Stefan Huwar <stefan.huwar@gmail.com>

import os
import subprocess
import random
import cocotb
import sys
import threading
import telnetlib
from pathlib import Path
from cocotb.clock import Clock
from cocotb.queue import Queue
from cocotb.triggers import ClockCycles
from cocotb.triggers import Timer, Edge, RisingEdge, FallingEdge, Event
from cocotb.regression import TestFactory
from cocotb_tools.runner import get_runner

from cocotbext.spi import SpiBus, SpiConfig, SpiMaster
from cocotbext.jtag import JTAGDriver, JTAGBus, JTAGDevice
from cocotb.types import LogicArray, Range

testbench_path = Path(__file__).resolve().parent

sim             = os.getenv("SIM", "icarus")
pdk_root        = os.getenv("PDK_ROOT", Path("~/.ciel").expanduser())
pdk             = os.getenv("PDK", "ihp-sg13g2")
scl             = os.getenv("SCL", "sg13g2_stdcell")
gl              = os.getenv("GL", False)
tile_library    = os.getenv("TILE_LIBRARY", "classic")
fabric          = os.getenv("FABRIC", "classic_fabric_greyhound")

hdl_toplevel = "greyhound_ihp_top"
tb_toplevel = "greyhound_ihp_top_tb"

testcase = os.getenv("TESTCASE", "hello_world")

testcases = {
    "hello_world": {
        'flash0_slot0': '../../../firmware/hello_world/hello_world.hex',
        'flash0_slot1': '',
        'flash1_slot0': '',
        'flash1_slot1': '',
        'connect_flash1': False,
        'dump_waveforms': True,
    },

    "fpga_all_ones": {
        'flash0_slot0': '',
        'flash0_slot1': '',
        'flash1_slot0': '',
        'flash1_slot1': '',
        'connect_flash1': False,
        'dump_waveforms': False,
    },

    "fpga_all_zeros": {
        'flash0_slot0': '',
        'flash0_slot1': '',
        'flash1_slot0': '../../../user_designs/designs/classic/all_zeros/all_zeros.hex',
        'flash1_slot1': '',
        'connect_flash1': True,
        'dump_waveforms': False,
    },

    "cpu_trigger_fpga": {
        'flash0_slot0': '../../../firmware/trigger_fpga/trigger_fpga.hex',
        'flash0_slot1': '',
        'flash1_slot0': '../../../user_designs/designs/classic/all_zeros/all_zeros.hex',
        'flash1_slot1': '../../../user_designs/designs/classic/all_ones/all_ones.hex',
        'connect_flash1': True,
        'dump_waveforms': False,
    },

    "custom_instruction": {
        'flash0_slot0': '../../../firmware/custom_instruction/custom_instruction.hex',
        'flash0_slot1': '../../../user_designs/designs/classic/custom_instruction/custom_instruction.hex',
        'flash1_slot0': '',
        'flash1_slot1': '',
        'connect_flash1': False,
        'dump_waveforms': False,
    },

    "fpga_peripheral": {
        'flash0_slot0': '../../../firmware/access_peripheral/access_peripheral.hex',
        'flash0_slot1': '',
        'flash1_slot0': '../../../user_designs/designs/classic/peripheral/peripheral.hex',
        'flash1_slot1': '',
        'connect_flash1': True,
        'dump_waveforms': False,
    },

    "fpga_peripheral_sram": {
        'flash0_slot0': '../../../firmware/access_peripheral_sram/access_peripheral_sram.hex',
        'flash0_slot1': '',
        'flash1_slot0': '../../../user_designs/designs/classic/peripheral_sram/peripheral_sram.hex',
        'flash1_slot1': '',
        'connect_flash1': True,
        'dump_waveforms': False,
    },

    "fpga_irq": {
        'flash0_slot0': '../../../firmware/wait_for_irq/wait_for_irq.hex',
        'flash0_slot1': '',
        'flash1_slot0': '../../../user_designs/designs/classic/trigger_irq/trigger_irq.hex',
        'flash1_slot1': '',
        'connect_flash1': True,
        'dump_waveforms': True,
    },

    "fpga_blinky": {
        'flash0_slot0': '',
        'flash0_slot1': '',
        'flash1_slot0': '../../../user_designs/designs/classic/trigger_slot1/trigger_slot1.hex',
        'flash1_slot1': '../../../user_designs/designs/classic/trigger_slot0/trigger_slot0.hex',
        'connect_flash1': True,
        'dump_waveforms': False,
    },

    "jtag_enable": {
        'flash0_slot0': '',
        'flash0_slot1': '',
        'flash1_slot0': '',
        'flash1_slot1': '',
        'connect_flash1': False,
        'dump_waveforms': True,
        'jtag': True,
    },

    "jtag_enable_cpu": {
        'flash0_slot0': '../../../firmware/enable_jtag/enable_jtag.hex',
        'flash0_slot1': '',
        'flash1_slot0': '',
        'flash1_slot1': '',
        'connect_flash1': False,
        'dump_waveforms': True,
        'jtag': True,
    },

    "jtag_sample":  {
        'flash0_slot0': '',
        'flash0_slot1': '',
        'flash1_slot0': '',
        'flash1_slot1': '',
        'connect_flash1': False,
        'dump_waveforms': True,
        'jtag': True,
    },

    "jtag_extest":  {
        'flash0_slot0': '',
        'flash0_slot1': '',
        'flash1_slot0': '',
        'flash1_slot1': '',
        'connect_flash1': False,
        'dump_waveforms': True,
        'jtag': True,
    },

    "jtag_intest":  {
        'flash0_slot0': '',
        'flash0_slot1': '',
        'flash1_slot0': '',
        'flash1_slot1': '',
        'connect_flash1': False,
        'dump_waveforms': True,
        'jtag': True,
    },

    "jtag_single_step": {
        'flash0_slot0': '',
        'flash0_slot1': '',
        'flash1_slot0': '../../../user_designs/designs/classic/single_stepping/single_stepping.hex',
        'flash1_slot1': '',
        'connect_flash1': False,
        'dump_waveforms': True,
        'jtag': True,
    },

    "jtag_isc":  {
        'flash0_slot0': '',
        'flash0_slot1': '',
        'flash1_slot0': '',
        'flash1_slot1': '',
        'connect_flash1': False,
        'dump_waveforms': True,
        'jtag': True,
    },

    "jtag_cpu": {
        'flash0_slot0': '../../../firmware/write_fpga/write_fpga.hex',
        'flash0_slot1': '',
        'flash1_slot0': '',
        'flash1_slot1': '',
        'connect_flash1': False,
        'dump_waveforms': True,
        'jtag': True,
    },

    "hello_world_openocd": {
        'flash0_slot0': '../../../firmware/hello_world_dbg/hello_world.hex',
        'flash0_slot1': '',
        'flash1_slot0': '',
        'flash1_slot1': '',
        'connect_flash1': False,
        'dump_waveforms': True,
        'openocd'       : True,
    },

    "bitstream_upload_openocd": {
        'flash0_slot0': '../../../firmware/hello_world/hello_world.hex',
        'flash0_slot1': '',
        'flash1_slot0': '',
        'flash1_slot1': '',
        'connect_flash1': False,
        'dump_waveforms': True,
        'openocd'       : True,
    }
}

enabled = testcases[testcase] # TODO check enabled

# Process control
sem_openocd = threading.Semaphore(0)
sem_gdb = threading.Semaphore(0)
sem_telnet = threading.Semaphore(0)
ev_stop_printing = threading.Event()

async def start_clock(clock, freq=50):
    """ Start the clock @ freq MHz """
    c = Clock(clock, 1/freq*1000, 'ns')
    cocotb.start_soon(c.start())

async def reset(dut, system_reset, tap_reset, active_low=True, time_ns=1000):
    """ Reset dut """
    cocotb.log.info("Reset asserted...")
    
    system_reset.value = not active_low
    if tap_reset is not None: tap_reset.value = not active_low
    await Timer(time_ns, "ns")

    if 'openocd' in enabled and enabled['openocd']:
        # Wait for jtag to be enabled
        if gl:
            await ClockCycles(dut.io_clock_PAD, int(50*8)) # Wait for 8µs
        else:
            await RisingEdge(getattr(dut, hdl_toplevel).i_greyhound_ihp_core.en_jtag_receiver)
        
    system_reset.value = active_low
    if tap_reset is not None: tap_reset.value = active_low
    
    cocotb.log.info("Reset deasserted.")

async def start_up(dut, tap_reset=True):
    """ Startup sequence """
    await start_clock(dut.io_clock_PAD)
    await reset(dut, dut.io_reset_PAD, dut.io_fpga_mode_PAD if tap_reset else None)

async def write_bitstream_spi(filename, spi_master):
    with open(filename, 'br') as f:
        data = f.read(4)
        while data:
            number = int.from_bytes(data, "big")
            
            number_bytes = []            
            for _ in range(4):
                number_bytes.append((number & 0xFF000000) >> 24)
                number = number << 8
            
            print(f'Bitstream data: {number_bytes}')
            await spi_master.write(number_bytes)

            data = f.read(4)

class UartSource:
    def __init__(self, tx_handle, baud=115200, bits=8):
        self.tx_handle = tx_handle
        self.baud = baud
        self.bits = bits
        self.tx_handle.value = 1 # idle
        assert(self.bits == 8)
    
    async def write(self, data: bytearray):
        for byte in data:
            # Start bit
            self.tx_handle.value = 0 # start
            await Timer(round(1.0 / self.baud / 1e-9), "ns")
        
            # LSB first
            for i in range(self.bits):
                self.tx_handle.value = (byte >> i) & 0x1
                await Timer(round(1.0 / self.baud / 1e-9), "ns")
            
            # Stop bit
            self.tx_handle.value = 1 # stop
            await Timer(round(1.0 / self.baud / 1e-9), "ns")

class UartSink:
    def __init__(self, rx_handle, baud=115200, bits=8):
        self.rx_handle = rx_handle
        self.baud = baud
        self.bits = bits
        assert(self.bits == 8)
        
        self.recv_data = Queue()
        self.recv_wait = Event()
        
        self.coroutine = cocotb.start_soon(self.recv())
    
    async def recv(self):
        while True:
            await FallingEdge(self.rx_handle)
            
            # Shift by half a bit
            await Timer(round(1.0 / self.baud / 1e-9) // 2, "ns")
            
            byte = 0
            # LSB first
            for i in range(self.bits):
                await Timer(round(1.0 / self.baud / 1e-9), "ns")
                byte = byte | (int(self.rx_handle.value) << i)
            
            # Check the stop bit
            await Timer(round(1.0 / self.baud / 1e-9), "ns")
            assert(self.rx_handle.value == 1)
            
            self.recv_data.put_nowait(byte)
            self.recv_wait.set()

    def read_nowait(self, num_bytes=-1):
        data = bytearray()
        if num_bytes < 0:
            num_bytes = self.recv_data.qsize()
        for _ in range(num_bytes):
            data.append(self.recv_data.get_nowait())
        return data

    async def read(self, num_bytes):
        while self.recv_data.qsize() < num_bytes:
            self.recv_wait.clear()
            await self.recv_wait.wait()
        return self.read_nowait(num_bytes)

@cocotb.test(skip=testcase!="hello_world")
async def test_hello_world(dut):
    """Run the "Hello World!" program"""

    # Setup UART
    uart_source = UartSource(dut.io_ser_rx_PAD, baud=115200, bits=8)
    uart_sink = UartSink(dut.io_ser_tx_PAD, baud=115200, bits=8)

    # Static setup
    dut.io_fetch_enable_PAD.value = 1

    # Start up
    await start_up(dut)
    
    # Static setup, apply after reset happened (fpga_mode and tap reset share a line)
    dut.io_fpga_mode_PAD.value = 1 # Configure FPGA as receiver

    # Wait for UART to get clocked
    await ClockCycles(dut.io_clock_PAD, int(50000*2.5))
    
    # Send char
    await uart_source.write(b'A')
    
    # Read char
    data = await uart_sink.read(1)
    print(data)
    assert data == b'A'

    # Wait for message
    await ClockCycles(dut.io_clock_PAD, int(50000*2.0))
    
    # Read message
    data = uart_sink.read_nowait(-1)
    print(data)
    assert data == b'Hello World!\n'

@cocotb.test(skip=testcase!="custom_instruction")
async def test_custom_instruction(dut):
    """Run the custom instruction program"""

    # Setup UART
    uart_source = UartSource(dut.io_ser_rx_PAD, baud=115200, bits=8)
    uart_sink = UartSink(dut.io_ser_tx_PAD, baud=115200, bits=8)

    # Static setup
    dut.io_fetch_enable_PAD.value = 1

    # Start up
    await start_up(dut)

    # Static setup, apply after reset happened (fpga_mode and tap reset share a line)
    dut.io_fpga_mode_PAD.value = 1 # Configure FPGA as receiver

    # Wait for message
    #await ClockCycles(dut.io_clock_PAD, int(50000*3))
    
    # Ignore x -> 0 rising edge
    await ClockCycles(dut.io_clock_PAD, 10)
    
    # Wait until core has finished
    await RisingEdge(dut.io_core_sleep_PAD)
    
    # Read message
    data = uart_sink.read_nowait(-1)
    print(data)
    
    # 0x0EED42E6 + 0x258AE222 = 0x34782508
    assert data == b'0x34782508\n'

@cocotb.test(skip=testcase!="fpga_all_zeros")
async def test_fpga_all_zeros(dut):
    """Run the all_zeros FPGA bitstream"""

    # Static setup
    dut.io_fetch_enable_PAD.value = 0

    # Start up
    await start_up(dut)
    
    # Static setup, apply after reset happened (fpga_mode and tap reset share a line)
    dut.io_fpga_mode_PAD.value = 0 # Configure FPGA as controller

    print("Waiting for configuration to start.")
    await RisingEdge(dut.io_config_busy_PAD)
    print("Waiting for configuration to end.")
    await FallingEdge(dut.io_config_busy_PAD)
    
    print("FPGA configured!")

    await ClockCycles(dut.io_clock_PAD, 10)
    
    assert(dut.io_gpio_PAD.value == 0x00000000)

@cocotb.test(skip=testcase!="fpga_all_ones")
async def test_fpga_all_ones(dut):
    """Run the all_ones FPGA bitstream"""

    # Setup SPI
    spi_bus = SpiBus.from_prefix(dut, "io_fpga", bus_separator="_", sclk_name="sclk_PAD", cs_name="cs_n_PAD", mosi_name='mosi_PAD', miso_name='miso_PAD')

    spi_config = SpiConfig(
        word_width = 8,
        sclk_freq  = 10e6,
        cpol       = False,
        cpha       = True,
        msb_first  = True,
        frame_spacing_ns = 500
    )

    spi_master = SpiMaster(spi_bus, spi_config)

    # Static setup
    dut.io_fetch_enable_PAD.value = 0

    # Start up
    await start_up(dut)

    # Static setup, apply after reset happened (fpga_mode and tap reset share a line)
    dut.io_fpga_mode_PAD.value = 1 # Configure FPGA as receiver

    print("Writing bitstream via SPI!")

    # Configure FPGA via SPI
    spi_coroutine = await cocotb.start(write_bitstream_spi('../../../user_designs/designs/classic/all_ones/all_ones.bit', spi_master))

    # Wait until FPGA is configured
    await spi_coroutine
    
    print("FPGA configured!")
    
    await ClockCycles(dut.io_clock_PAD, 10)
    
    assert(dut.io_config_busy_PAD.value == 0)
    assert(dut.io_gpio_PAD.value == 0xFFFFFFFF)

@cocotb.test(skip=testcase!="cpu_trigger_fpga")
async def test_cpu_trigger_fpga(dut):
    """Run the trigger_fpga program"""

    # Static setup
    dut.io_fetch_enable_PAD.value = 1

    # Start up
    await start_up(dut)
    
    # Static setup, apply after reset happened (fpga_mode and tap reset share a line)
    dut.io_fpga_mode_PAD.value = 0 # Configure FPGA as controller

    # Ignore x -> 0 rising edge
    await ClockCycles(dut.io_clock_PAD, 10)

    # Wait until core has finished waiting for the FPGA
    await RisingEdge(dut.io_core_sleep_PAD)
    
    assert(dut.io_gpio_PAD.value == 0xFFFFFFFF)

@cocotb.test(skip=testcase!="fpga_peripheral")
async def test_fpga_peripheral(dut):
    """Run the access_peripheral program"""

    # Setup UART
    uart_source = UartSource(dut.io_ser_rx_PAD, baud=115200, bits=8)
    uart_sink = UartSink(dut.io_ser_tx_PAD, baud=115200, bits=8)

    # Static setup
    dut.io_fetch_enable_PAD.value = 1

    # Start up
    await start_up(dut)

    # Static setup, apply after reset happened (fpga_mode and tap reset share a line)
    dut.io_fpga_mode_PAD.value = 0 # Configure FPGA as controller

    # Ignore x -> 0 rising edge
    await ClockCycles(dut.io_clock_PAD, 10)
    
    # Wait until core has finished
    await RisingEdge(dut.io_core_sleep_PAD)
    
    # Read message
    data = uart_sink.read_nowait(-1)
    print(data)
    
    assert data == b'Ok!\n'

@cocotb.test(skip=testcase!="fpga_peripheral_sram")
async def test_fpga_peripheral_sram(dut):
    """Run the access_peripheral_sram program"""

    # Setup UART
    uart_source = UartSource(dut.io_ser_rx_PAD, baud=115200, bits=8)
    uart_sink = UartSink(dut.io_ser_tx_PAD, baud=115200, bits=8)

    # Static setup
    dut.io_fetch_enable_PAD.value = 1

    # Start up
    await start_up(dut)

    # Static setup, apply after reset happened (fpga_mode and tap reset share a line)
    dut.io_fpga_mode_PAD.value = 0 # Configure FPGA as controller

    # Ignore x -> 0 rising edge
    await ClockCycles(dut.io_clock_PAD, 10)
    
    # Wait until core has finished
    await RisingEdge(dut.io_core_sleep_PAD)
    
    # Read message
    data = uart_sink.read_nowait(-1)
    print(data)
    
    assert data == b'Ok!\n'

@cocotb.test(skip=testcase!="fpga_irq")
async def test_fpga_irq(dut):
    """Run the wait_for_irq program"""
    # Setup UART
    uart_sink = UartSink(dut.io_ser_tx_PAD, baud=115200, bits=8)

    # Static setup
    dut.io_fetch_enable_PAD.value = 1

    # Start up
    await start_up(dut)

    # Static setup, apply after reset happened (fpga_mode and tap reset share a line)
    dut.io_fpga_mode_PAD.value = 0 # Configure FPGA as controller

    # Ignore x -> 0 rising edge
    await ClockCycles(dut.io_clock_PAD, 10)

    # Wait until core is sleeping
    await RisingEdge(dut.io_core_sleep_PAD)
    
    print("Core is sleeping!")
    
    # Wait until core has woken up from the IRQ
    await FallingEdge(dut.io_core_sleep_PAD)
    
    print("Core has woken up!")
    
    read_data = await uart_sink.read(len(b'Upload!\n'))
    assert(read_data == b'Upload!\n')

    read_data = await uart_sink.read(len(b'Interrupt!\n'))
    assert(read_data == b'Interrupt!\n')

    assert(dut.io_gpio_PAD.value == 0xCAFECAFE)

@cocotb.test(skip=testcase!="fpga_blinky")
async def test_fpga_blinky(dut):
    """Alternate between two bistreams in slot 0 and slot 1"""

    # Static setup
    dut.io_fetch_enable_PAD.value = 0

    # Start up
    await start_up(dut)

    # Static setup, apply after reset happened (fpga_mode and tap reset share a line)
    dut.io_fpga_mode_PAD.value = 0 # Configure FPGA as controller
    
    print("Waiting for configuration to start.")
    await RisingEdge(dut.io_config_busy_PAD)
    print("Waiting for configuration to end.")
    await FallingEdge(dut.io_config_busy_PAD)
    
    print("FPGA configured!")
    
    await ClockCycles(dut.io_clock_PAD, 10)
    assert(dut.io_gpio_PAD.value == 0x00000000)
    
    print("Waiting for configuration to start.")
    await RisingEdge(dut.io_config_busy_PAD)
    print("Waiting for configuration to end.")
    await FallingEdge(dut.io_config_busy_PAD)
    
    print("FPGA configured!")
    
    await ClockCycles(dut.io_clock_PAD, 10)
    assert(dut.io_gpio_PAD.value == 0xFFFFFFFF)
    
    print("Waiting for configuration to start.")
    await RisingEdge(dut.io_config_busy_PAD)
    print("Waiting for configuration to end.")
    await FallingEdge(dut.io_config_busy_PAD)
    
    print("FPGA configured!")
    
    await ClockCycles(dut.io_clock_PAD, 10)
    assert(dut.io_gpio_PAD.value == 0x00000000)

# Define JTAG devices
class JTAGCore(JTAGDevice):
    def __init__(self, name="jtagcore", idcode=0x2_5256_001, ir_len=5):
        super().__init__(name, idcode, ir_len)
        self.add_jtag_reg("IDCODE", 32, 0x1)

        self.idle_delay = 10

class JTAGFPGA(JTAGDevice):
    def __init__(self, name="jtagfpga", idcode=0x2_4646_001, ir_len=5):
        super().__init__(name, idcode, ir_len)
        self.add_jtag_reg("IDCODE", 32, 0x1)
        self.add_jtag_reg("USERCODE", 32,0x2)
        
        self.add_jtag_reg("SAMPLE", 1, 0x3)
        self.add_jtag_reg("PRELOAD", 1, 0x3, write=True)
        self.add_jtag_reg("EXTEST", 1, 0x4, write=True)
        self.add_jtag_reg("INTEST", 1, 0x5, write=True)

        self.add_jtag_reg("JTAG_CONFIG", 3, 0x10, write=True)
        self.add_jtag_reg("ISC_ENABLE", 1, 0x14)
        self.add_jtag_reg("ISC_DISABLE", 1,0x15)
        self.add_jtag_reg("ISC_PROGRAM", 32,0x16, write=True)
        self.add_jtag_reg("ISC_NOOP", 1, 0x17)

        self.idle_delay = 10

JTAG_CONFIG_BSR_EXTERNAL = 0x1
JTAG_CONFIG_BSR_INTERNAL = 0x2

def set_jtag_bsr_length(jtag, bsr_length):

    if bsr_length == JTAG_CONFIG_BSR_EXTERNAL:
        length = 64
    elif bsr_length == JTAG_CONFIG_BSR_INTERNAL:
        length = 245
    elif bsr_length == (JTAG_CONFIG_BSR_EXTERNAL|JTAG_CONFIG_BSR_INTERNAL):
        length = 309
    else:
        length = 1

    jtag.devices[1].names["SAMPLE"].width = length
    jtag.devices[1].names["PRELOAD"].width = length
    jtag.devices[1].names["EXTEST"].width = length
    jtag.devices[1].names["INTEST"].width = length

async def setup_for_jtag(dut, cpu_fetch=1):
    """Setup soc for jtag"""
    # Setup JTAG
    jtag_signals:dict = {"tck" :"io_fpga_sclk_PAD",
                         "tms" :"io_fpga_cs_n_PAD",
                         "tdi" :"io_fpga_mosi_PAD",
                         "tdo" :"io_fpga_miso_PAD",
                         "trst":"io_fpga_mode_PAD"}

    bus = JTAGBus(dut, signals=jtag_signals)
    jtag = JTAGDriver(bus, period=200) # 5MHz tclk
    jtag.add_device(JTAGCore())
    jtag.add_device(JTAGFPGA())
    jtag.devices[0].print_regs()
    jtag.devices[1].print_regs()

    # Static setup
    dut.io_fetch_enable_PAD.value = cpu_fetch

    # Start up
    await start_up(dut, False)
    dut.io_reset_PAD.value = 0

    # Enable JTAG mode of FPGA
    cocotb.log.info("Enable JTAG interface.")
    await ClockCycles(dut.io_clock_PAD, 100)

    # All jtag operations have to be one after the other, else jtag lib runs into issues
    # Test perm enable of JTAG interface
    await jtag.write("JTAG_CONFIG", 0x7, device=1)
    await jtag.write("JTAG_CONFIG", 0x7, device=1)
    bsr_enabled = jtag.ret_val == 0x7
    print(f"BSR enabled" if bsr_enabled else f"No BSR")
    jtag.devices[1].names["JTAG_CONFIG"].width = 3 if bsr_enabled else 1
    await jtag.write("BYPASS", 0x1, device=1)
    dut.io_reset_PAD.value = 1
    cocotb.log.info("JTAG interface enabled.")
    jtag.devices[0].idle_delay = 0
    jtag.devices[1].idle_delay = 0
    return (jtag, bsr_enabled)

async def test_instr_force_run(jtag, instr, write_val): # Work around for entering RUN/IDLE between loading ir and dr
    width = jtag.devices[1].names[instr].width
    jtag.devices[1].names[instr].width = -1
    await jtag.read(instr, device=1)
    jtag.devices[1].names[instr].width = width
    await jtag.write(instr, write_val, device=1)

@cocotb.test(skip=testcase!="jtag_enable")
async def test_jtag_enable(dut):
    """Permanently enable jtag interface"""
    top = getattr(dut, hdl_toplevel)
    (jtag, bsr_enabled) = await setup_for_jtag(dut, 0)

    # Test interface enabled
    if gl:
        await jtag.read("IDCODE", device=1)
        print("Returned %x" % (jtag.ret_val))
        assert (jtag.ret_val == 0x4646001)
    else:
        assert(top.i_greyhound_ihp_core.en_jtag_receiver.value == 1)

    await jtag.write("BYPASS", 0x1, device=1)
    await jtag.write("JTAG_CONFIG", 0x0, device=1)
    cocotb.log.info("JTAG interface disabled.")
    # Test interface disable
    if gl:
        await jtag.read("IDCODE", device=1)
        print("Returned %x" % (jtag.ret_val))
        assert (jtag.ret_val == 0x0)
    else:
        assert(top.i_greyhound_ihp_core.en_jtag_receiver.value == 0)

    await ClockCycles(dut.io_clock_PAD, 10)

async def write_bitstream_jtag(filename, jtag):
    with open(filename, 'br') as f:
        data = f.read(4)
        nbr = 0
        while data:
            number = int.from_bytes(data, "big")
            cocotb.log.info("Program word %d of %d" % (nbr, 4565))
            await jtag.write("ISC_PROGRAM", number, device=1)
            data = f.read(4)
            nbr = nbr + 1

@cocotb.test(skip=testcase!="jtag_enable_cpu")
async def test_jtag_enable_cpu(dut):
    """Permanently enable jtag interface from cpu"""
    top = getattr(dut, hdl_toplevel)
    # Setup SPI
    spi_bus = SpiBus.from_prefix(dut, "io_fpga", bus_separator="_", sclk_name="sclk_PAD", cs_name="cs_n_PAD", mosi_name='mosi_PAD', miso_name='miso_PAD')

    spi_config = SpiConfig(
        word_width = 8,
        sclk_freq  = 10e6,
        cpol       = False,
        cpha       = True,
        msb_first  = True,
        frame_spacing_ns = 500
    )

    spi_master = SpiMaster(spi_bus, spi_config)

    # Static setup
    dut.io_fetch_enable_PAD.value = 1

    # Start up
    await start_up(dut)

    # Static setup, apply after reset happened (fpga_mode and tap reset share a line)
    dut.io_fpga_mode_PAD.value = 1 # Configure FPGA as receiver

    print("Writing bitstream via SPI!")

    # Configure FPGA via SPI
    spi_coroutine = await cocotb.start(write_bitstream_spi('../../../user_designs/designs/classic/all_ones/all_ones.bit', spi_master))

    # Wait until FPGA is configured
    await spi_coroutine
    
    print("FPGA configured!")
    
    await ClockCycles(dut.io_clock_PAD, 10)
    
    assert(dut.io_config_busy_PAD.value == 0)
    assert(dut.io_gpio_PAD.value == 0xFFFFFFFF)

    await ClockCycles(dut.io_clock_PAD, 100)

    # Setup JTAG
    jtag_signals:dict = {"tck" :"io_fpga_sclk_PAD",
                         "tms" :"io_fpga_cs_n_PAD",
                         "tdi" :"io_fpga_mosi_PAD",
                         "tdo" :"io_fpga_miso_PAD"}

    bus = JTAGBus(dut, signals=jtag_signals)
    jtag = JTAGDriver(bus, period=200)
    jtag.add_device(JTAGCore())
    jtag.add_device(JTAGFPGA())
    jtag.devices[0].print_regs()
    jtag.devices[1].print_regs()

    await jtag.read("IDCODE", device=1)
    cocotb.log.info("Returned %x" % (jtag.ret_val))
    assert (jtag.ret_val == 0x4646001)

    cocotb.log.info("JTAG interface enabled.")
    jtag.devices[0].idle_delay = 0
    jtag.devices[1].idle_delay = 0

    await jtag.write("ISC_ENABLE", 0x1, device=1)
    await write_bitstream_jtag('../../../user_designs/designs/classic/all_zeros/all_zeros.bit', jtag)
    await jtag.write("ISC_DISABLE", 0x1, device=1)
    await jtag.write("ISC_NOOP", 0x1, device=1)
    await jtag.write("ISC_NOOP", 0x1, device=1)

    assert(dut.io_config_busy_PAD.value == 0)
    assert(dut.io_gpio_PAD.value == 0x00000000)

    await jtag.write("JTAG_CONFIG", 0x0, device=1)
    cocotb.log.info("JTAG interface disabled.")
    
    # Test interface disable
    if gl:
        await jtag.read("IDCODE", device=1)
        print("Returned %x" % (jtag.ret_val))
        assert (jtag.ret_val == 0x0)
    else:
        await ClockCycles(dut.io_clock_PAD, 10)
        assert(top.i_greyhound_ihp_core.en_jtag_receiver.value == 0)

    await ClockCycles(dut.io_clock_PAD, 100)

@cocotb.test(skip=testcase!="jtag_sample" or gl)
async def test_jtag_sample(dut):
    """JTAG SAMPLE command"""
    top = getattr(dut, hdl_toplevel)
    (jtag, bsr_enabled) = await setup_for_jtag(dut, 0)

    if not bsr_enabled:
        return

    for bsr_config in [JTAG_CONFIG_BSR_EXTERNAL, JTAG_CONFIG_BSR_INTERNAL, JTAG_CONFIG_BSR_EXTERNAL|JTAG_CONFIG_BSR_INTERNAL]:
        await jtag.write("JTAG_CONFIG", (bsr_config<<1)|1, device=1)
        set_jtag_bsr_length(jtag, bsr_config)

        # Set outputs
        if bsr_config&JTAG_CONFIG_BSR_EXTERNAL:
            # GPIOs
            top.i_greyhound_ihp_core.fabric_io_west_oe_o.value = 0xffffffff
            top.i_greyhound_ihp_core.fabric_io_west_out_o.value = 0x0
        
        if bsr_config&JTAG_CONFIG_BSR_INTERNAL:
            # CPU_IRQ
            top.i_greyhound_ihp_core.fabric_irq_dm.value = 0 # 4 bit
            # CUSTOM_INSTRUCTION
            top.i_greyhound_ihp_core.fabric_issue_ready_dm.value  = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_issue_accept_dm.value = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_result_valid_dm.value = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_result_id_dm.value    = 0 # 4 bit
            top.i_greyhound_ihp_core.fabric_result_rd_dm.value    = 0 # 5 bit
            top.i_greyhound_ihp_core.fabric_result_dm.value       = 0 # 32 bit
            top.i_greyhound_ihp_core.fabric_issue_valid_soc.value = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_issue_instr_soc.value = 0 # 32 bit
            top.i_greyhound_ihp_core.fabric_issue_op0_soc.value   = 0 # 32 bit
            top.i_greyhound_ihp_core.fabric_issue_op1_soc.value   = 0 # 32 bit
            top.i_greyhound_ihp_core.fabric_issue_id_soc.value    = 0 # 4 bit
            # OBI_PERIPHERAL
            top.i_greyhound_ihp_core.fabric_gnt_dm.value    = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_rvalid_dm.value = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_rdata_dm.value  = 0 # 32 bit
            top.i_greyhound_ihp_core.fabric_req_soc.value   = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_we_soc.value    = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_be_soc.value    = 0 # 4 bit
            top.i_greyhound_ihp_core.fabric_addr_soc.value  = 0 # 24 bit
            top.i_greyhound_ihp_core.fabric_wdata_soc.value = 0 # 32 bit

        # Set expected test vectors
        if bsr_config == JTAG_CONFIG_BSR_EXTERNAL:
            ret_val = [0x55555555_55555555, 0xd7f57d5f_d7f57d5f]
        if bsr_config == JTAG_CONFIG_BSR_INTERNAL:
            ret_val = [0x0,
                    0x180000_000001ef_67ab23cd_45890555_55555a22_f7b3d591_e6a2c407_77777774]
        if bsr_config == (JTAG_CONFIG_BSR_EXTERNAL|JTAG_CONFIG_BSR_INTERNAL):
            ret_val = [0xaaaaa_aaaaaaaa_aaa00000_00000000_00000000_00000000_00000000_00000000_00000000_00000000,
                    0x1afeaf_abfafeaf_abf80000_000001ef_67ab23cd_45890555_55555a22_f7b3d591_e6a2c407_77777774]

        # Change isc state to operational (without device programming)
        await jtag.write("ISC_ENABLE", 0x1, device=1)
        await jtag.write("ISC_DISABLE", 0x1, device=1)
        await jtag.write("BYPASS", 0x1, device=1)
        assert(top.i_greyhound_ihp_core.fpga_dm.i_dm_jtag_tap.tap_isc_state_q.value == 0x2) # ISC Operational

        await jtag.read("SAMPLE", device=1)
        assert(jtag.ret_val == ret_val[0])

        if bsr_config&JTAG_CONFIG_BSR_EXTERNAL:
            top.i_greyhound_ihp_core.fabric_io_west_out_o.value = 0xc639c639
        
        if bsr_config&JTAG_CONFIG_BSR_INTERNAL:
            # CPU_IRQ
            top.i_greyhound_ihp_core.fabric_irq_dm.value = 0x3 # 4 bit
            # CUSTOM_INSTRUCTION
            top.i_greyhound_ihp_core.fabric_issue_accept_dm.value = 0x1 # 1 bit
            top.i_greyhound_ihp_core.fabric_result_id_dm.value    = 0x2 # 4 bit
            top.i_greyhound_ihp_core.fabric_result_rd_dm.value    = 0x5 # 5 bit
            top.i_greyhound_ihp_core.fabric_result_dm.value       = 0xaaaaaaaa # 32 bit
            top.i_greyhound_ihp_core.fabric_issue_instr_soc.value = 0x12345678 # 32 bit
            top.i_greyhound_ihp_core.fabric_issue_op0_soc.value   = 0x9abcdef0 # 32 bit
            # OBI_PERIPHERAL
            top.i_greyhound_ihp_core.fabric_rdata_dm.value  = 0xbbbbbbbb # 32 bit
            top.i_greyhound_ihp_core.fabric_req_soc.value   = 0x1 # 1 bit
            top.i_greyhound_ihp_core.fabric_addr_soc.value  = 0x234567 # 24 bit
            top.i_greyhound_ihp_core.fabric_wdata_soc.value = 0x89abcdef # 32 bit

        await jtag.read("SAMPLE", device=1)
        assert(jtag.ret_val == ret_val[1])

        await jtag.read("BYPASS", device=1)

    await ClockCycles(dut.io_clock_PAD, 10)

@cocotb.test(skip=testcase!="jtag_extest")
async def test_jtag_extest(dut):
    """JTAG EXTEST command, with stepping through ICS (IEEE1532) testmode"""
    top = getattr(dut, hdl_toplevel)
    (jtag, bsr_enabled) = await setup_for_jtag(dut, 0)

    if not bsr_enabled:
        return

    for bsr_config in [JTAG_CONFIG_BSR_EXTERNAL, JTAG_CONFIG_BSR_INTERNAL, JTAG_CONFIG_BSR_EXTERNAL|JTAG_CONFIG_BSR_INTERNAL]:
        await jtag.write("JTAG_CONFIG", (bsr_config<<1)|1, device=1)
        set_jtag_bsr_length(jtag, bsr_config)

        # Set extest inputs
        if bsr_config&JTAG_CONFIG_BSR_EXTERNAL:
            if not gl: # Reset from sample
                top.i_greyhound_ihp_core.fabric_io_west_oe_o.value =  LogicArray("XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX")
                top.i_greyhound_ihp_core.fabric_io_west_out_o.value = LogicArray("XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX")

            # GPIOs
            dut.io_gpio_PAD.value = LogicArray("Z0Z00Z0ZZ0Z00Z0ZZ0Z00Z0ZZ0Z00Z0Z")
            
        if not gl and (bsr_config&JTAG_CONFIG_BSR_INTERNAL):
            # CPU_IRQ
            top.i_greyhound_ihp_core.fabric_irq_dm.value = 0x3 # 4 bit
            # CUSTOM_INSTRUCTION
            top.i_greyhound_ihp_core.fabric_issue_ready_dm.value  = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_issue_accept_dm.value = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_result_valid_dm.value = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_result_id_dm.value    = 0 # 4 bit
            top.i_greyhound_ihp_core.fabric_result_rd_dm.value    = 0 # 5 bit
            top.i_greyhound_ihp_core.fabric_result_dm.value       = 0 # 32 bit
            top.i_greyhound_ihp_core.fabric_issue_valid_soc.value = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_issue_instr_soc.value = 0 # 32 bit
            top.i_greyhound_ihp_core.fabric_issue_op0_soc.value   = 0 # 32 bit
            top.i_greyhound_ihp_core.fabric_issue_op1_soc.value   = 0 # 32 bit
            top.i_greyhound_ihp_core.fabric_issue_id_soc.value    = 0 # 4 bit
            # OBI_PERIPHERAL
            top.i_greyhound_ihp_core.fabric_gnt_dm.value    = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_rvalid_dm.value = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_rdata_dm.value  = 0 # 32 bit
            top.i_greyhound_ihp_core.fabric_req_soc.value   = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_we_soc.value    = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_be_soc.value    = 0 # 4 bit
            top.i_greyhound_ihp_core.fabric_addr_soc.value  = 0 # 24 bit
            top.i_greyhound_ihp_core.fabric_wdata_soc.value = 0 # 32 bit
        
        # Set expected test vectors
        if bsr_config == JTAG_CONFIG_BSR_EXTERNAL:
            write_val = 0xc639c639_c639c639
            ret_val   = [0xc431c431_c431c431, 0xc431c431_c431c431, 0xe6b9e6b1_c431c431, 0xe6b9e6b9_e6b9e6b9]
            mask_val  = 0xffffffff_ffffffff
        if bsr_config == JTAG_CONFIG_BSR_INTERNAL:
            write_val = 0x000000_0000001a_bfafeaff_aefafbaa_bfafeafc_00000000_0c123456_bfafeafc
            ret_val   = [0x180000_00000000_00000000_00000000_00000000_00000000_00000000_00000000,
                        0x180000_00000000_00000000_00000000_00000000_00000000_00000000_00000000,
                        0x1861ef_67ab23cd_45890aaa_aaaab000_00000000_00000000_00000000_00000000,
                        0x1861ef_67ab23cd_45890aaa_aaaab000_00000000_f7b3d591_e6a2c484_00000000]
            mask_val  =  0x0
        if bsr_config == (JTAG_CONFIG_BSR_EXTERNAL|JTAG_CONFIG_BSR_INTERNAL):
            write_val = 0x18c738_c738c738_c7200000_0000001a_bfafeaff_aefafbaa_bfafeafc_00000000_0c123456_bfafeafc
            ret_val   = [0x188638_86388638_86380000_00000000_00000000_00000000_00000000_00000000_00000000_00000000,
                        0x188638_86388638_86380000_00000000_00000000_00000000_00000000_00000000_00000000_00000000,
                        0x1cd73c_d6388638_863861ef_67ab23cd_45890aaa_aaaab000_00000000_00000000_00000000_00000000,
                        0x1cd73c_d73cd73c_d73861ef_67ab23cd_45890aaa_aaaab000_00000000_f7b3d591_e6a2c484_00000000]
            mask_val  = 0xffffff_ffffffff_ffe00000_00000000_00000000_00000000_00000000_00000000_00000000_00000000

        if gl:
            write_val = write_val & mask_val

        # Test isc preload
        if not gl:
            assert(top.i_greyhound_ihp_core.fpga_dm.i_dm_jtag_tap.tap_isc_state_q.value == 0x0) # ISC Unprogrammed

        await jtag.write("PRELOAD", write_val, device=1)
        if bsr_config&JTAG_CONFIG_BSR_EXTERNAL:
            assert(dut.io_gpio_PAD.value == LogicArray("Z0Z00Z0ZZ0Z00Z0ZZ0Z00Z0ZZ0Z00Z0Z"))
        
        await test_instr_force_run(jtag, "EXTEST", write_val)
        if gl:
            assert((jtag.ret_val & mask_val) == (ret_val[0] & mask_val))
        else:
            assert(jtag.ret_val == ret_val[0])
        
        await jtag.write("BYPASS", 0x1, device=1)
        if not gl:
            assert(top.i_greyhound_ihp_core.fpga_dm.i_dm_jtag_tap.tap_isc_state_q.value == 0x0) # ISC Unprogrammed

        # Change isc state to operational (without device programming) and test testmode behaviour
        await jtag.write("ISC_ENABLE", 0x1, device=1)
        if not gl:
            assert(top.i_greyhound_ihp_core.fpga_dm.i_dm_jtag_tap.isc_enabled_q.value == 0x1) # ISC Accessed
        
        if bsr_config&JTAG_CONFIG_BSR_EXTERNAL:
            assert(dut.io_gpio_PAD.value == LogicArray("Z0Z00Z0ZZ0Z00Z0ZZ0Z00Z0ZZ0Z00Z0Z"))
        
        await test_instr_force_run(jtag, "EXTEST", write_val)
        if not gl:
            assert(top.i_greyhound_ihp_core.fpga_dm.i_dm_jtag_tap.isc_enabled_q.value == 0x1) # ISC Accessed
        
        await jtag.write("ISC_DISABLE", 0x1, device=1)
        if not gl:
            assert(top.i_greyhound_ihp_core.fpga_dm.i_dm_jtag_tap.isc_disable_completing_q.value == 0x1) # ISC Complete
        
        if bsr_config&JTAG_CONFIG_BSR_EXTERNAL:
            assert(dut.io_gpio_PAD.value == LogicArray("Z0Z00Z0ZZ0Z00Z0ZZ0Z00Z0ZZ0Z00Z0Z"))

        await test_instr_force_run(jtag, "EXTEST", write_val)
        if not gl:
            assert(top.i_greyhound_ihp_core.fpga_dm.i_dm_jtag_tap.tap_isc_state_q.value == 0x2) # ISC Operational

        # Test if preload holds the value until test
        await jtag.write("PRELOAD", write_val, device=1)
        await jtag.write("BYPASS", 0x1, device=1)

        if bsr_config&JTAG_CONFIG_BSR_EXTERNAL:
            assert(dut.io_gpio_PAD.value == LogicArray("XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX"))
        
        # Reset extest inputs
        if bsr_config&JTAG_CONFIG_BSR_EXTERNAL:
            # GPIOs
            dut.io_gpio_PAD.value = LogicArray("Z0Z00Z0ZZ0Z00Z0ZZ0Z00Z0ZZ0Z00Z0Z")
            
        if not gl and (bsr_config&JTAG_CONFIG_BSR_INTERNAL):
            # CPU_IRQ
            top.i_greyhound_ihp_core.fabric_irq_dm.value = 0x3 # 4 bit
            # CUSTOM_INSTRUCTION
            top.i_greyhound_ihp_core.fabric_issue_ready_dm.value  = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_issue_accept_dm.value = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_result_valid_dm.value = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_result_id_dm.value    = 0 # 4 bit
            top.i_greyhound_ihp_core.fabric_result_rd_dm.value    = 0 # 5 bit
            top.i_greyhound_ihp_core.fabric_result_dm.value       = 0 # 32 bit
            top.i_greyhound_ihp_core.fabric_issue_valid_soc.value = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_issue_instr_soc.value = 0 # 32 bit
            top.i_greyhound_ihp_core.fabric_issue_op0_soc.value   = 0 # 32 bit
            top.i_greyhound_ihp_core.fabric_issue_op1_soc.value   = 0 # 32 bit
            top.i_greyhound_ihp_core.fabric_issue_id_soc.value    = 0 # 4 bit
            # OBI_PERIPHERAL
            top.i_greyhound_ihp_core.fabric_gnt_dm.value    = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_rvalid_dm.value = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_rdata_dm.value  = 0 # 32 bit
            top.i_greyhound_ihp_core.fabric_req_soc.value   = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_we_soc.value    = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_be_soc.value    = 0 # 4 bit
            top.i_greyhound_ihp_core.fabric_addr_soc.value  = 0 # 24 bit
            top.i_greyhound_ihp_core.fabric_wdata_soc.value = 0 # 32 bit

        # Check for correct extest scan reg value, when input changes (output is set by test vector)
        await test_instr_force_run(jtag, "EXTEST", write_val)
        if gl:
            assert((jtag.ret_val & mask_val) == (ret_val[0] & mask_val))
        else:
            assert(jtag.ret_val == ret_val[0])

        await jtag.write("EXTEST", write_val, device=1)
        if gl:
            assert((jtag.ret_val & mask_val) == (ret_val[1] & mask_val))
        else:
            assert(jtag.ret_val == ret_val[1])

        if bsr_config&JTAG_CONFIG_BSR_EXTERNAL:
            # GPIOs
            dut.io_gpio_PAD.value = LogicArray("Z0Z00Z0ZZ0Z00Z0ZZ0Z11Z1ZZ1Z11Z1Z")

        if not gl and (bsr_config&JTAG_CONFIG_BSR_INTERNAL):
            top.i_greyhound_ihp_core.fabric_issue_valid_soc.value = 0x1 # 1 bit
            top.i_greyhound_ihp_core.fabric_issue_instr_soc.value = 0xaaaaaaaa # 32 bit
            top.i_greyhound_ihp_core.fabric_issue_op0_soc.value   = 0x12345678 # 32 bit
            top.i_greyhound_ihp_core.fabric_issue_op1_soc.value   = 0x9abcdef0 # 32 bit
            top.i_greyhound_ihp_core.fabric_issue_id_soc.value    = 0xc # 4 bit

        await jtag.write("EXTEST", write_val, device=1)
        if gl:
            assert((jtag.ret_val & mask_val) == (ret_val[2] & mask_val))
        else:
            assert(jtag.ret_val == ret_val[2])

        if bsr_config&JTAG_CONFIG_BSR_EXTERNAL:
            # GPIOs
            dut.io_gpio_PAD.value = LogicArray("Z1Z11Z1ZZ1Z11Z1ZZ1Z11Z1ZZ1Z11Z1Z")

        if not gl and (bsr_config&JTAG_CONFIG_BSR_INTERNAL):
            top.i_greyhound_ihp_core.fabric_req_soc.value   = 0x1 # 1 bit
            top.i_greyhound_ihp_core.fabric_we_soc.value    = 0x0 # 1 bit
            top.i_greyhound_ihp_core.fabric_be_soc.value    = 0x1 # 4 bit
            top.i_greyhound_ihp_core.fabric_addr_soc.value  = 0x234567 # 24 bit
            top.i_greyhound_ihp_core.fabric_wdata_soc.value = 0x89abcdef # 32 bit

        await jtag.write("EXTEST", write_val, device=1)
        if gl:
            assert((jtag.ret_val & mask_val) == (ret_val[3] & mask_val))
        else:
            assert(jtag.ret_val == ret_val[3])

        await jtag.write("ISC_ENABLE", 0x1, device=1)
        await jtag.reset_fsm()
    
    await ClockCycles(dut.io_clock_PAD, 10)

@cocotb.test(skip=testcase!="jtag_intest" or gl)
async def test_jtag_intest(dut):
    """JTAG INTEST command"""
    top = getattr(dut, hdl_toplevel)
    (jtag, bsr_enabled) = await setup_for_jtag(dut, 0)

    if not bsr_enabled:
        return

    for bsr_config in [JTAG_CONFIG_BSR_EXTERNAL, JTAG_CONFIG_BSR_INTERNAL, JTAG_CONFIG_BSR_EXTERNAL|JTAG_CONFIG_BSR_INTERNAL]:
        await jtag.write("JTAG_CONFIG", (bsr_config<<1)|1, device=1)
        set_jtag_bsr_length(jtag, bsr_config)

        # Set intest outputs
        if bsr_config&JTAG_CONFIG_BSR_EXTERNAL:
            # GPIOs
            top.i_greyhound_ihp_core.fabric_io_west_oe_o.value = 0xa5a5a5a5
            top.i_greyhound_ihp_core.fabric_io_west_out_o.value = LogicArray("0Z0ZZ0Z00Z0ZZ0Z00Z0ZZ0Z00Z0ZZ0Z0")

        if bsr_config&JTAG_CONFIG_BSR_INTERNAL:
            # CPU_IRQ
            top.i_greyhound_ihp_core.fabric_irq_dm.value = 0x3 # 4 bit
            # CUSTOM_INSTRUCTION
            top.i_greyhound_ihp_core.fabric_issue_ready_dm.value  = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_issue_accept_dm.value = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_result_valid_dm.value = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_result_id_dm.value    = 0 # 4 bit
            top.i_greyhound_ihp_core.fabric_result_rd_dm.value    = 0 # 5 bit
            top.i_greyhound_ihp_core.fabric_result_dm.value       = 0 # 32 bit
            top.i_greyhound_ihp_core.fabric_issue_valid_soc.value = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_issue_instr_soc.value = 0 # 32 bit
            top.i_greyhound_ihp_core.fabric_issue_op0_soc.value   = 0 # 32 bit
            top.i_greyhound_ihp_core.fabric_issue_op1_soc.value   = 0 # 32 bit
            top.i_greyhound_ihp_core.fabric_issue_id_soc.value    = 0 # 4 bit
            # OBI_PERIPHERAL
            top.i_greyhound_ihp_core.fabric_gnt_dm.value    = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_rvalid_dm.value = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_rdata_dm.value  = 0 # 32 bit
            top.i_greyhound_ihp_core.fabric_req_soc.value   = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_we_soc.value    = 0 # 1 bit
            top.i_greyhound_ihp_core.fabric_be_soc.value    = 0 # 4 bit
            top.i_greyhound_ihp_core.fabric_addr_soc.value  = 0 # 24 bit
            top.i_greyhound_ihp_core.fabric_wdata_soc.value = 0 # 32 bit

        # Set expected test vectors
        if bsr_config == JTAG_CONFIG_BSR_EXTERNAL:
            write_val = 0xc639c639_c639c639
            ret_val   = [0x46194619_46194619, 0x46194619_46194619, 0xce3bce39_46194619, 0xce3bce3b_ce3bce3b]
        if bsr_config == JTAG_CONFIG_BSR_INTERNAL:
            write_val = 0x000000_0000001a_bfafeaff_aefafbaa_bfafeafc_00000000_0c123456_bfafeafc
            ret_val   = [0x180000_0000001a_bfafeaff_aefaf000_00000000_00000000_0c123454_00000000,
                        0x180000_0000001a_bfafeaff_aefaf000_00000000_00000000_0c123454_00000000,
                        0x180000_0000001a_bfafeaff_aefaff7b_3d5916d2_00000000_0c123454_00000000,
                        0x180000_0000001a_bfafeaff_aefaff7b_3d5916d2_00000000_0c123456_479a8b11]
        if bsr_config == (JTAG_CONFIG_BSR_EXTERNAL|JTAG_CONFIG_BSR_INTERNAL):
            write_val = 0x18c738_c738c738_c7200000_0000001a_bfafeaff_aefafbaa_bfafeafc_00000000_0c123456_bfafeafc
            ret_val   = [0x08c328_c328c328_c3380000_0000001a_bfafeaff_aefaf000_00000000_00000000_0c123454_00000000,
                        0x08c328_c328c328_c3380000_0000001a_bfafeaff_aefaf000_00000000_00000000_0c123454_00000000,
                        0x19c779_c728c328_c3380000_0000001a_bfafeaff_aefaff7b_3d5916d2_00000000_0c123454_00000000,
                        0x19c779_c779c779_c7780000_0000001a_bfafeaff_aefaff7b_3d5916d2_00000000_0c123456_479a8b11]

        # Change isc state to operational (without device programming)
        await jtag.write("ISC_ENABLE", 0x1, device=1)
        await jtag.write("ISC_DISABLE", 0x1, device=1)
        await jtag.write("BYPASS", 0x1, device=1)
        assert(top.i_greyhound_ihp_core.fpga_dm.i_dm_jtag_tap.tap_isc_state_q.value == 0x2) # ISC Operational

        # Test if preload holds the value until test
        await jtag.write("PRELOAD", write_val, device=1)
        await jtag.write("BYPASS", 0x1, device=1)

        # Check for correct intest scan reg value, when output changes (input is set by test vector)
        await test_instr_force_run(jtag, "INTEST", write_val)
        assert(jtag.ret_val == ret_val[0])

        await jtag.write("INTEST", write_val, device=1)
        assert(jtag.ret_val == ret_val[1])

        if bsr_config&JTAG_CONFIG_BSR_EXTERNAL:
            top.i_greyhound_ihp_core.fabric_io_west_out_o.value = LogicArray("0Z0ZZ0Z00Z0ZZ0Z00Z1ZZ1Z11Z1ZZ1Z1")

        if bsr_config&JTAG_CONFIG_BSR_INTERNAL:
            top.i_greyhound_ihp_core.fabric_issue_ready_dm.value  = 0x0 # 1 bit
            top.i_greyhound_ihp_core.fabric_issue_accept_dm.value = 0x1 # 1 bit
            top.i_greyhound_ihp_core.fabric_result_valid_dm.value = 0x0 # 1 bit
            top.i_greyhound_ihp_core.fabric_result_id_dm.value    = 0x5 # 4 bit
            top.i_greyhound_ihp_core.fabric_result_rd_dm.value    = 0x16 # 5 bit
            top.i_greyhound_ihp_core.fabric_result_dm.value       = 0x89abcdef # 32 bit

        await jtag.write("INTEST", write_val, device=1)
        assert(jtag.ret_val == ret_val[2])

        if bsr_config&JTAG_CONFIG_BSR_EXTERNAL:
            top.i_greyhound_ihp_core.fabric_io_west_out_o.value = LogicArray("1Z1ZZ1Z11Z1ZZ1Z11Z1ZZ1Z11Z1ZZ1Z1")

        if bsr_config&JTAG_CONFIG_BSR_INTERNAL:
            top.i_greyhound_ihp_core.fabric_gnt_dm.value    = 0x1 # 1 bit
            top.i_greyhound_ihp_core.fabric_rvalid_dm.value = 0x0 # 1 bit
            top.i_greyhound_ihp_core.fabric_rdata_dm.value  = 0x23456789 # 32 bit

        await jtag.write("INTEST", write_val, device=1)
        assert(jtag.ret_val == ret_val[3])

        await test_instr_force_run(jtag, "EXTEST", write_val)

        await jtag.write("ISC_ENABLE", 0x1, device=1)
        await jtag.reset_fsm()

    await ClockCycles(dut.io_clock_PAD, 10)

@cocotb.test(skip=testcase!="jtag_single_step")
async def test_jtag_single_step(dut):
    """JTAG single stepping eFPGA"""
    top = getattr(dut, hdl_toplevel)
    dut.io_fetch_enable_PAD.value = 0
    
    (jtag, bsr_enabled) = await setup_for_jtag(dut, 0)

    if not bsr_enabled:
        return

    await jtag.write("JTAG_CONFIG", (JTAG_CONFIG_BSR_EXTERNAL<<1)|1, device=1)
    set_jtag_bsr_length(jtag, JTAG_CONFIG_BSR_EXTERNAL)
    
    write_val = [0x03000000_00000000, 0x00000000_00000000]
    ret_val   = [0x02000000_00555555, 0x00000000_00d55555, 0x00000000_00755555, 0x00000000_00f55555]

    await jtag.write("ISC_ENABLE", 0x1, device=1)
    await write_bitstream_jtag('../../../user_designs/designs/classic/single_stepping/single_stepping.bit', jtag)
    await jtag.write("ISC_DISABLE", 0x1, device=1)
    await jtag.write("ISC_NOOP", 0x1, device=1)
    await jtag.write("ISC_NOOP", 0x1, device=1)

    await jtag.write("INTEST", write_val[0], device=1)
    await jtag.write("INTEST", write_val[1], device=1)
    assert(jtag.ret_val == ret_val[0])

    await jtag.write("INTEST", write_val[1], device=1)
    assert(jtag.ret_val == ret_val[1])

    await jtag.write("INTEST", write_val[1], device=1)
    assert(jtag.ret_val == ret_val[2])

    await jtag.write("INTEST", write_val[1], device=1)
    assert(jtag.ret_val == ret_val[3])

    await ClockCycles(dut.io_clock_PAD, 10)

@cocotb.test(skip=testcase!="jtag_isc")
async def test_jtag_isc(dut):
    """ISC (IEEE1532) device programming, with USERCODE command support"""
    top = getattr(dut, hdl_toplevel)
    (jtag, bsr_enabled) = await setup_for_jtag(dut, 0)

    # Test USERCODE
    await jtag.read("USERCODE", device=1)
    assert(jtag.ret_val == 0x0)

    # Program device over jtag
    if not gl:
        assert(top.i_greyhound_ihp_core.fpga_dm.i_dm_jtag_tap.tap_isc_state_q.value == 0x0) # ISC Unprogrammed
    
    await jtag.write("ISC_ENABLE", 0x1, device=1)
    if not gl:
        assert(top.i_greyhound_ihp_core.fpga_dm.i_dm_jtag_tap.isc_enabled_q.value == 0b1) # ISC Accessed
    
    await write_bitstream_jtag('../../../user_designs/designs/classic/all_ones/all_ones.bit', jtag)
    
    # Finished programming
    if not gl:
        assert(top.i_greyhound_ihp_core.fpga_dm.i_dm_jtag_tap.isc_enabled_q.value == 0b1) # ISC Accessed
    
    await jtag.write("ISC_DISABLE", 0x1, device=1)
    if not gl:
        assert(top.i_greyhound_ihp_core.fpga_dm.i_dm_jtag_tap.isc_disable_completing_q.value == 0x1) # ISC Complete
    
    await jtag.write("ISC_ENABLE", 0x1, device=1)
    # Should be back in accessed state
    if not gl:
        assert(top.i_greyhound_ihp_core.fpga_dm.i_dm_jtag_tap.isc_enabled_q.value == 0b1) # ISC Accessed
    
    # Test NOOP
    await jtag.write("ISC_NOOP", 0x1, device=1)
    await jtag.write("ISC_NOOP", 0x1, device=1)
    if not gl:
        assert(top.i_greyhound_ihp_core.fpga_dm.i_dm_jtag_tap.isc_enabled_q.value == 0b1) # ISC Accessed
    
    # Test Operational
    await jtag.write("ISC_DISABLE", 0x1, device=1)
    if not gl:
        assert(top.i_greyhound_ihp_core.fpga_dm.i_dm_jtag_tap.isc_disable_completing_q.value == 0x1) # ISC Complete
    
    await jtag.write("ISC_DISABLE", 0x1, device=1)
    if not gl:
        assert(top.i_greyhound_ihp_core.fpga_dm.i_dm_jtag_tap.isc_disable_completing_q.value == 0x1) # ISC Complete
    
    await jtag.write("ISC_DISABLE", 0x1, device=1)
    if not gl:
        assert(top.i_greyhound_ihp_core.fpga_dm.i_dm_jtag_tap.isc_disable_completing_q.value == 0x1) # ISC Complete
    
    await jtag.write("BYPASS", 0x1, device=1)

    # Should be in operational state
    if not gl:
        assert(top.i_greyhound_ihp_core.fpga_dm.i_dm_jtag_tap.tap_isc_state_q.value == 0x2) # ISC Operational

    # Check program
    assert(dut.io_config_busy_PAD.value == 0)
    assert(dut.io_gpio_PAD.value == 0xFFFFFFFF)

    # Test USERCODE
    await jtag.read("USERCODE", device=1)
    assert(jtag.ret_val == 0x1)

    if not bsr_enabled:
        return

    await ClockCycles(dut.io_clock_PAD, 10)

@cocotb.test(skip=testcase!="jtag_cpu")
async def test_jtag_cpu(dut):
    """Program fabric with jtag and cpu"""
    top = getattr(dut, hdl_toplevel)
    (jtag, bsr_enabled) = await setup_for_jtag(dut)

    # Program with cpu, jtag not running but in jtag mode
    cocotb.log.info("Waiting for configuration to start.")
    await RisingEdge(dut.io_config_busy_PAD)
    cocotb.log.info("Waiting for configuration to end.")
    await FallingEdge(dut.io_config_busy_PAD)

    # Clock jtag port (to update the fpga io's)
    jtag.devices[0].idle_delay = 10
    jtag.devices[1].idle_delay = 10
    await jtag.write("BYPASS", 0x1, device=1)
    await jtag.write("BYPASS", 0x1, device=1)
    jtag.devices[0].idle_delay = 0
    jtag.devices[1].idle_delay = 0
    if not gl:
        assert(top.i_greyhound_ihp_core.fpga_dm.i_dm_jtag_tap.tap_isc_state_q.value == 0x2) # ISC Operational

    assert(dut.io_gpio_PAD.value == 0xFFFFFFFF)

    # Check if device is programmed
    await jtag.read("USERCODE", device=1)
    assert(dut.io_core_sleep_PAD.value == 0x0)
    assert(jtag.ret_val == 0x1)

    # Reprogram device (only reprogram parts as to save sim time)
    await jtag.write("ISC_ENABLE", 0x1, device=1)
    bitstream = [0x00aaff01, 0x00000002, 0x00000000, 0x00000000, 0xfab0fab1, 0x00000001,
                 0x00000000, 0xfcfc0000, 0xfcfc0000, 0xfcfc0000, 0xfcfc0000, 0xfcfc0000,
                 0xfcfc0000, 0xfcfc0000, 0xfcfc0000, 0xfcfc0000, 0xfcfc0000, 0xfcfc0000,
                 0xfcfc0000, 0xfcfc0000, 0xfcfc0000, 0xfcfc0000, 0xfcfc0000, 0x00000000,
                 0x00100000]

    for i in range(len(bitstream)):
        await jtag.write("ISC_PROGRAM", bitstream[i], device=1)

    await jtag.write("ISC_DISABLE", 0x1, device=1)
    await jtag.read("USERCODE", device=1)
    assert(dut.io_core_sleep_PAD.value == 0x0)
    assert(jtag.ret_val == 0x2)
    if not gl:
        assert(top.i_greyhound_ihp_core.fpga_dm.i_dm_jtag_tap.tap_isc_state_q.value == 0x2) # ISC Operational
    
    assert(dut.io_gpio_PAD.value == 0xFFFFFFFF)

    # Keep running in system mode until fabric is reconfigured
    # Test if isc state changes when fabric is busy
    for _ in range(8):
        await jtag.write("BYPASS", 0x1, device=1)
        await jtag.write("ISC_NOOP", 0x1, device=1)

    assert(dut.io_core_sleep_PAD.value == 0x0)

    for _ in range(2):
        await jtag.write("BYPASS", 0x1, device=1)
        await jtag.write("ISC_NOOP", 0x1, device=1)

    await jtag.read("USERCODE", device=1)
    assert(jtag.ret_val == 0x3)
    assert(dut.io_gpio_PAD.value == 0xFFFFFFFF)

    await jtag.write("JTAG_CONFIG", 0x0, device=1)
    await ClockCycles(dut.io_clock_PAD, 10)
    cocotb.log.info("JTAG interface disabled.")

    await ClockCycles(dut.io_clock_PAD, 10)

@cocotb.test(skip=testcase!="hello_world_openocd")
async def test_hello_world_openocd(dut):
    """Run the "Hello World GDB OpenOCD Debug!" program"""
    # Setup UART
    uart_source = UartSource(dut.io_ser_rx_PAD, baud=115200, bits=8)
    uart_sink = UartSink(dut.io_ser_tx_PAD, baud=115200, bits=8)

    # Static setup
    dut.io_fetch_enable_PAD.value = 1

    # Start up
    await start_up(dut)

    # Wait for UART to get clocked, OpenOCD to connect to JTAG interface and GDB to startup
    await ClockCycles(dut.io_clock_PAD, int(50000*8.5))

    # Send char
    await uart_source.write(b'A')
    
    # Read char
    data = await uart_sink.read(1)
    cocotb.log.info(data)
    assert data == b'A'

    # Wait for message
    await ClockCycles(dut.io_clock_PAD, int(50000*2.0))
    
    # Read message
    data = uart_sink.read_nowait(-1)
    cocotb.log.info(data)
    assert data == b'Hello JTAG!\n'

@cocotb.test(skip=testcase!="bitstream_upload_openocd")
async def test_bitstream_upload_openocd(dut):
    """Upload bitstream over jtag"""
    # Static setup
    dut.io_fetch_enable_PAD.value = 1

    # Start up
    await start_up(dut)

    # Wait for telnet bitstream upload (takes ~22ms sim time)
    for i in range(56):
        cocotb.log.info("Progress: %3d %%" % (int(i*1.79)))
        await ClockCycles(dut.io_clock_PAD, 50000)

    # Check result
    cocotb.log.info(dut.io_gpio_PAD.value)
    if not gl:
        assert(getattr(dut, hdl_toplevel).i_greyhound_ihp_core.fpga_dm.i_dm_jtag_tap.tap_isc_state_q.value == 0x2) # ISC Operational

    assert(dut.io_gpio_PAD.value == 0xFFFFFFFF)

def streamPrinter(stream, tag:str, run_openocd:bool=False, run_gdb:bool=False, stop_gdb:bool=False, run_telnet:bool=False, stop_printing:bool=False, out=sys.__stdout__):
    started_openocd = run_openocd
    started_gdb = run_gdb
    stopped_gdb = stop_gdb
    started_telnet = run_telnet

    openocd_ready = False
    gdb_ready = False
    telnet_ready = False

    try:
        for line in stream:
            if (stop_printing and ev_stop_printing.is_set()):
                # Do not print but still clear pipe
                continue

            if not line.strip():
                print()
            else:
                print('[' + tag + '] ' + line, end='', file=out, flush=True)
                if not openocd_ready and ("Ready for Remote Connections" in line):
                    openocd_ready = True
                
                if started_openocd and ("Attempting to accept client socket" in line):
                    # OpenOCD jtag shim is running now
                    sem_openocd.release()
                    started_openocd = False

                if started_telnet and ("Listening on port 4444 for telnet connections" in line):
                    started_telnet = False
                    telnet_ready = True

                if telnet_ready and openocd_ready:
                    # OpenOCD finished startup
                    sem_telnet.release()
                    telnet_ready = False

                if started_gdb and ("Listening on port 3333 for gdb connections" in line):
                    started_gdb = False
                    gdb_ready = True

                if gdb_ready and openocd_ready:
                    # OpenOCD finished startup
                    sem_gdb.release()
                    gdb_ready = False

                if stopped_gdb and ("Exit GDB after next command" in line):
                    # Stop GDB on next command
                    stopped_gdb = False
                    for line in stream:
                        sem_gdb.release()
                        return
    except ValueError: # Happens when Pipe is closed
        return

def run_openocd():
    """Run OpenOCD"""
    # Has to be run like this as otherwise simulator is blocked by cocotb during startup
    # Wait for msg string
    sem_openocd.acquire()

    # Start openocd
    openocd = subprocess.Popen(["openocd", "-f", "greyhound_ihp_top_openocd.cfg"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    # Start printers for logging
    threading.Thread(target=streamPrinter, args=(openocd.stdout, "OpenOCD std ", False, False, False, False, True), daemon=True).start()
    threading.Thread(target=streamPrinter, args=(openocd.stderr, "OpenOCD err ", False, testcase=="hello_world_openocd", False, testcase=="bitstream_upload_openocd", True, sys.__stderr__), daemon=True).start()

    sem_openocd.acquire()
    # GDB has dropped the connection now -- OpenOCD has to run or library blocks simulator
    ev_stop_printing.set()

    # Sim finished -- Stop OpenOCD now
    sem_openocd.acquire()
    openocd.terminate()
    openocd.stdout.close()
    openocd.stderr.close()
    openocd.wait()

def run_gdb():
    """Run GDB"""
    # Has to be run like this as otherwise simulator is blocked by cocotb during startup
    # Wait for msg string
    sem_gdb.acquire()

    # Start gdb
    riscv = os.getenv('RISCV', default='/opt/riscv')
    gdb_args = [riscv + "/bin/riscv32-unknown-elf-gdb", 
                "../../firmware/hello_world_dbg/hello_world.elf",
                "-ex", "set remotetimeout 100",
                "-ex", "tar ext :3333",
                "-ex", "set hello={ 'H', 'e', 'l', 'l', 'o', ' ', 'J', 'T', 'A', 'G', '!', '\n', 0 }",
                "-ex", "echo Exit GDB after next command\n",
                "-ex", "c"]

    gdb = subprocess.Popen(gdb_args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    # Start printers for logging
    threading.Thread(target=streamPrinter, args=(gdb.stdout, "GDB std     ", False, False, True), daemon=True).start()
    threading.Thread(target=streamPrinter, args=(gdb.stderr, "GDB err     ", False, False, False, False, False, sys.__stderr__), daemon=True).start()

    sem_gdb.acquire()
    # GDB run finished close it
    gdb.kill()
    gdb.stdout.close()
    gdb.stderr.close()
    gdb.wait()

    # GDB has exited now stop openocd
    sem_openocd.release()

def run_telnet():
    """Run Telnet"""
    # Has to be run like this as otherwise simulator is blocked by cocotb during startup
    # Wait for msg string
    sem_telnet.acquire()

    tel = telnetlib.Telnet('localhost', 4444)

    # Disable background polling
    tel.write(("poll off\r\n").encode())

    # ISC Enable
    tel.write(b"irscan greyhound.fabric 0x14\r\n")

    # ISC Program
    tel.write(b"irscan greyhound.fabric 0x16\r\n")

    # Write bitstream
    with open('../../user_designs/designs/classic/all_ones/all_ones.bit', 'br') as f:
        data = f.read(4)
        while data:
            number = int.from_bytes(data, "big")
            tel.write(b"drscan greyhound.fabric 32 %d\r\n" % (number))
            data = f.read(4)

    # ISC Disable
    tel.write(b"irscan greyhound.fabric 0x15\r\n")

    # BYPASS to activate
    tel.write(b"irscan greyhound.fabric 0x1f\r\n")

    # Reenable background polling
    tel.write(b"poll on\r\n")

    # Finished writing telnet
    sem_openocd.release()
    sem_telnet.acquire()

    # Telnet run finished
    tel.close()

if __name__ == "__main__":
    if ('openocd' in enabled and enabled['openocd']):
        # Create pipes
        cocotbstd_r, cocotbstd_w = os.pipe()
        cocotberr_r, cocotberr_w = os.pipe()
        icarusbuild_r, icarusbuild_w = os.pipe()
        icarusrun_r, icarusrun_w = os.pipe()

        # Redirect std out and err
        sys.stdout = open(cocotbstd_w, "w")
        sys.stderr = open(cocotberr_w, "w")

        cocotbstd_r_stream = open(cocotbstd_r, "r")
        cocotberr_r_stream = open(cocotberr_r, "r")
        icarusbuild_r_stream = open(icarusbuild_r, "r")
        icarusrun_r_stream = open(icarusrun_r, "r")

        # Start printers for logging
        threading.Thread(target=streamPrinter, args=(cocotbstd_r_stream  , "Cocotb std  "), daemon=True).start()
        threading.Thread(target=streamPrinter, args=(cocotberr_r_stream  , "Cocotb err  ", False, False, False, False, False, sys.__stderr__), daemon=True).start()
        threading.Thread(target=streamPrinter, args=(icarusbuild_r_stream, "Icarus build"), daemon=True).start()
        threading.Thread(target=streamPrinter, args=(icarusrun_r_stream  , "Icarus run  ", True), daemon=True).start()

        # Start wrapper for openocd
        openocd_thread = threading.Thread(target=run_openocd, daemon=True)
        openocd_thread.start()

        # Start wrapper for gdb
        if testcase=="hello_world_openocd":
            gdb_thread = threading.Thread(target=run_gdb, daemon=True)
            gdb_thread.start()

        if testcase=="bitstream_upload_openocd":
            # Start wrapper for telnet
            telnet_thread = threading.Thread(target=run_telnet, daemon=True)
            telnet_thread.start()

    includes = [testbench_path / '../../rtl/include']
    
    sources = []
    defines = {}

    if gl:
        # SCL models
        sources.append(Path(pdk_root) / pdk / "libs.ref" / scl / "verilog" / f"{scl}.v" )
        sources.append(Path(pdk_root) / pdk / "libs.ref" / scl / "verilog" / f"sg13g2_udp.v" )
        
        sources.append(testbench_path / f'../../final/nl/{hdl_toplevel}.nl.v')
        #sources.append(testbench_path / f'../../final/pnl/{hdl_toplevel}.pnl.v')
        
        sources.append(testbench_path / '../../ip/bondpad_70x70/bondpad_70x70.v')
        
        defines = {'FUNCTIONAL': True, 'UNIT_DELAY': '#0'}
    else:
        # SCL models (for the clock gate)
        sources.append(Path(pdk_root) / pdk / "libs.ref" / scl / "verilog" / f"{scl}.v" )
        sources.append(Path(pdk_root) / pdk / "libs.ref" / scl / "verilog" / f"sg13g2_udp.v" )
    
        sources.append(testbench_path / f'../../src/{hdl_toplevel}_slang.sv')
        sources.append(testbench_path / '../simlib.v')
        
        defines = {'RTL': True, 'FUNCTIONAL': True, 'UNIT_DELAY': '#0'}
    
    sources += [
        testbench_path / f'{tb_toplevel}.v',
        testbench_path / 'spiflash.v',
        testbench_path / 'spiflash_powered.v',
        testbench_path / '../../src/debug/tb/SimJTAG.sv',
        
        # SRAM models
        Path(pdk_root) / pdk / "libs.ref/sg13g2_sram/verilog/RM_IHPSG13_1P_1024x32_c2_bm_bist.v",
        Path(pdk_root) / pdk / "libs.ref/sg13g2_sram/verilog/RM_IHPSG13_1P_core_behavioral_bm_bist.v",
        
        # BRAM models
        Path(pdk_root) / pdk / "libs.ref/sg13g2_sram/verilog/RM_IHPSG13_2P_1024x16_c2_bm_bist.v",
        Path(pdk_root) / pdk / "libs.ref/sg13g2_sram/verilog/RM_IHPSG13_2P_core_behavioral_bm_bist_ideal.v",
        
        # IO Pad models
        Path(pdk_root) / pdk / "libs.ref" / "sg13g2_io" / "verilog" / "sg13g2_io.v",
        
    ]

    # Tiles

    tiles_path = Path(testbench_path / "../../ip" / "fabulous-tiles")
    primitives_path = Path(tiles_path) / "primitives"
    tile_library_path = Path(tiles_path) / "tiles" / tile_library

    extra_tiles_path = Path(testbench_path / "../../ip" / "extra-tiles")
    extra_primitives_path = Path(extra_tiles_path) / "primitives"
    extra_tile_library_path = Path(extra_tiles_path) / "tiles" / tile_library

    primitives_files = list(primitives_path.glob('**/fabulous/*.v'))
    tile_files = list(tile_library_path.glob(f'**/macro/{pdk}/fabulous/*.v'))
    
    primitives_files += list(extra_primitives_path.glob('**/fabulous/*.v'))
    tile_files += list(extra_tile_library_path.glob(f'**/macro/{pdk}/fabulous/*.v'))

    sources.extend(primitives_files)
    sources.extend(tile_files)

    # Add models pack
    sources.append(tiles_path / "models_pack.v")

    # Add custom cells
    sources.append(tiles_path / "custom.v")

    # Add FPGA fabric
    sources.append(testbench_path / f'../../fabrics/classic_fabric_greyhound/macro/{pdk}/fabulous/classic_fabric_greyhound.v')


    defines['USE_POWER_PINS'] = True
    
    if enabled["connect_flash1"]:
        defines['BITSTREAM_FLASH'] = True
    
    if enabled["dump_waveforms"]:
        defines['DUMP_WAVEFORMS'] = True

    if 'openocd' in enabled and enabled['openocd']:
        defines['SIM_JTAG_OPENOCD'] = True

    build_args = []

    if sim == 'icarus':
        build_args = ['-Winfloop', '-pfileline=1']

    if sim == 'verilator':
        build_args = ['--timing', '--trace', '--trace-fst', '--trace-structs']

    runner = get_runner(sim)
    runner.build(
        sources=sources,
        hdl_toplevel=tb_toplevel,
        defines=defines,
        always=True,
        includes=includes,
        build_args=build_args,
        log_file=icarusbuild_w if ('openocd' in enabled and enabled['openocd']) else None
    )

    plusargs = []
    if enabled["flash0_slot0"]:
        plusargs += [f'+flash0_slot0={enabled["flash0_slot0"]}']
    if enabled["flash0_slot1"]:
        plusargs += [f'+flash0_slot1={enabled["flash0_slot1"]}']
    if enabled["flash1_slot0"]:
        plusargs += [f'+flash1_slot0={enabled["flash1_slot0"]}']
    if enabled["flash1_slot1"]:
        plusargs += [f'+flash1_slot1={enabled["flash1_slot1"]}']

    if sim == 'icarus':
        plusargs += ['-fst']

    runner.test(
        hdl_toplevel=tb_toplevel,
        test_module="greyhound_ihp_top_tb,",
        plusargs=plusargs,
        waves=True,
        test_args=[f'-M{str(testbench_path / '../../src/debug/tb')}', '-mremote_bitbang'] if ('openocd' in enabled and enabled['openocd']) else [],
        extra_env = {"COCOTB_RESOLVE_X": "ZEROS"} if (('openocd' in enabled and enabled['openocd']) or ('jtag' in enabled and enabled['jtag'])) else {}, # Needed because JTAG pins are not always reserved
        log_file=icarusrun_w if ('openocd' in enabled and enabled['openocd']) else None
    )

    if 'openocd' in enabled and enabled['openocd']:
        if testcase=="bitstream_upload_openocd":
            sem_telnet.release()
            telnet_thread.join()

        if testcase=="hello_world_openocd":
            gdb_thread.join()

        sem_openocd.release()
        openocd_thread.join()
