MAKEFILE_DIR := $(shell dirname $(realpath $(firstword $(MAKEFILE_LIST))))

RUN_TAG = $(shell ls runs/ -1 | tail -n 1)
TOP = greyhound_ihp_top

PDK_ROOT ?= $(MAKEFILE_DIR)/IHP-Open-PDK
PDK ?= ihp-sg13g2
PDK_COMMIT ?= 22f2a25f1734796de3debbbf29cf697cbbc54081

CORE_FILES =
# PACKAGES
CORE_FILES += src/soc/soc_pkg.sv
CORE_FILES += src/soc/cf_math_pkg.sv
CORE_FILES += ip/cv32e40x/rtl/include/cv32e40x_pkg.sv
CORE_FILES += ip/obi/src/obi_pkg.sv
CORE_FILES += ip/riscv-dbg/src/dm_pkg.sv
# RTL_OBI
CORE_FILES += ip/obi/src/obi_intf.sv
CORE_FILES += ip/obi/src/obi_mux.sv
CORE_FILES += ip/obi/src/obi_demux.sv
CORE_FILES += ip/obi/src/obi_err_sbr.sv
CORE_FILES += ip/obi/src/obi_sram_shim.sv
# RTL_COMMON
CORE_FILES += ip/common_cells/src/fifo_v3.sv
CORE_FILES += ip/common_cells/src/rr_arb_tree.sv
CORE_FILES += ip/common_cells/src/delta_counter.sv
CORE_FILES += ip/common_cells/src/lzc.sv
CORE_FILES += ip/common_cells/src/deprecated/fifo_v2.sv
# Core and SoC
CORE_FILES += ip/cv32e40x/rtl/*.sv
CORE_FILES += src/soc/greyhound_soc.sv
CORE_FILES += src/soc/dummy_extension.sv
CORE_FILES += src/soc/fabric_extension.sv
CORE_FILES += src/soc/obi2ahbm_adapter.sv
CORE_FILES += src/soc/cv32e40x_clock_gate.sv
# QSPI XiP
CORE_FILES += ip/EF_QSPI_XIP_CTRL/hdl/rtl/EF_QSPI_XIP_CTRL.v
CORE_FILES += ip/EF_QSPI_XIP_CTRL/hdl/rtl/DMC.v
CORE_FILES += ip/EF_QSPI_XIP_CTRL/hdl/rtl/bus_wrappers/EF_QSPI_XIP_CTRL_AHBL.v
# QSPI PSRAM
CORE_FILES += ip/EF_PSRAM_CTRL/hdl/rtl/EF_PSRAM_CTRL.v
CORE_FILES += ip/EF_PSRAM_CTRL/hdl/rtl/bus_wrapper/EF_PSRAM_CTRL_AHBL.v
# UART
CORE_FILES += ip/EF_UART/hdl/rtl/EF_UART.v
CORE_FILES += ip/EF_UART/hdl/rtl/bus_wrappers/EF_UART_AHBL.v
# Util
CORE_FILES += ip/EF_IP_UTIL/hdl/ef_util_lib.v
# Debug
CORE_FILES += src/debug/soc_dmi_jtag.sv
CORE_FILES += src/debug/soc_dmi_jtag_tap.sv
CORE_FILES += ip/riscv-dbg/src/dm_obi_top.sv
CORE_FILES += ip/riscv-dbg/src/dm_top.sv
CORE_FILES += ip/riscv-dbg/src/dm_csrs.sv
CORE_FILES += ip/riscv-dbg/src/dm_sba.sv
CORE_FILES += ip/riscv-dbg/src/dm_mem.sv
CORE_FILES += ip/riscv-dbg/debug_rom/debug_rom.sv
CORE_FILES += ip/riscv-dbg/debug_rom/debug_rom_one_scratch.sv

CHIP_FILES = $(CORE_FILES)
# Chip
CHIP_FILES += src/greyhound_ihp_top.sv
CHIP_FILES += src/greyhound_ihp_core.sv
# Fabric Debug
CHIP_FILES += src/debug/fpga_dm_jtag_tap.sv
CHIP_FILES += src/debug/fpga_dm.sv
CHIP_FILES += src/debug/fpga_boundary_cell_inout.sv
CHIP_FILES += src/debug/fpga_boundary_cell_output.sv
CHIP_FILES += src/debug/fpga_boundary_cell_input.sv
# Fabric Wrapper
CHIP_FILES += src/fabric/fabric_wrapper.sv
# Fabric Config
CHIP_FILES += ip/fabric_config/controller_io_interface.sv
CHIP_FILES += ip/fabric_config/fabric_config.sv
CHIP_FILES += ip/fabric_config/fabric_spi_controller.sv
CHIP_FILES += ip/fabric_config/fabric_spi_receiver.sv

.DEFAULT_GOAL := help

$(PDK_ROOT)/$(PDK):
	ciel enable $(PDK_COMMIT) --pdk-root $(PDK_ROOT) --pdk-family $(PDK)

help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-20s %s\n", $$1, $$2}'
.PHONY: help

clone-pdk: $(PDK_ROOT)/$(PDK) ## Clone the ihp-sg13g2 PDK variant via ciel
.PHONY: clone-pdk

clean-tiles:
	$(MAKE) -C ip/fabulous-tiles clean
	$(MAKE) -C ip/extra-tiles clean
	rm -f build_tiles.lock
.PHONY: clean-tiles

build-tiles:
	$(MAKE) -C ip/fabulous-tiles all
	$(MAKE) -C ip/extra-tiles all
.PHONY: build-tiles

build_tiles.lock: ip/fabulous-tiles/Makefile ip/extra-tiles/Makefile
	$(MAKE) build-tiles
	touch $@

# Get the fabric names
FABRICS :=  $(patsubst fabrics/%,%,$(wildcard fabrics/*)) 

clean-fabric:
	rm -rf $(foreach fabric,$(FABRICS),fabrics/$(fabric)/macro fabrics/$(fabric)/runs)
	rm -f build_fabric.lock
.PHONY: clean-fabric

build-fabric: $(FABRICS)
.PHONY: build-fabric

build_fabric.lock: $(addsuffix /config.yaml,$(addprefix fabrics/,$(FABRICS))) $(addsuffix /constraints.pcf,$(addprefix fabrics/,$(FABRICS))) $(addsuffix /classic_fabric_greyhound.csv,$(addprefix fabrics/,$(FABRICS)))
	$(MAKE) build-fabric
	touch $@

convert-slang: clone-pdk build_tiles.lock build_fabric.lock src/debug/tb/remote_bitbang.vpi
	PDK_ROOT=$(PDK_ROOT) PDK=$(PDK) SLANG_FILES="$(CORE_FILES)" TOP=greyhound_soc OUTFILE=src/soc/greyhound_soc_slang.sv yosys -m slang yosys.tcl
	PDK_ROOT=$(PDK_ROOT) PDK=$(PDK) SLANG_FILES="$(CHIP_FILES)" TOP=$(TOP) OUTFILE=src/$(TOP)_slang.sv yosys -m slang yosys.tcl
.PHONY: convert-slang

src/debug/tb/remote_bitbang.vpi: ip/riscv-dbg/tb/remote_bitbang/remote_bitbang.c src/debug/tb/sim_jtag_wrapper.c
	mkdir -p $(@D)
	cd $(@D) && iverilog-vpi ../../../ip/riscv-dbg/tb/remote_bitbang/remote_bitbang.c sim_jtag_wrapper.c --name=remote_bitbang

# Fabric

FABRICS_OPENROAD := $(addsuffix -openroad,$(FABRICS))
FABRICS_KLAYOUT := $(addsuffix -klayout,$(FABRICS))
FABRICS_COPY := $(addsuffix -copy,$(FABRICS))

all: convert-slang
.PHONY: all

$(FABRICS):
	librelane --pdk ${PDK} fabrics/$@/config.yaml --save-views-to fabrics/$@/macro/${PDK}/
.PHONY: $(FABRICS)

$(FABRICS_OPENROAD):
	librelane --pdk ${PDK} fabrics/$(subst -openroad,,$@)/config.yaml --last-run --flow OpenInOpenROAD
.PHONY: $(FABRICS_OPENROAD)

$(FABRICS_KLAYOUT):
	librelane --pdk ${PDK} fabrics/$(subst -klayout,,$@)/config.yaml --last-run --flow OpenInKLayout
.PHONY: $(FABRICS_KLAYOUT)

# Implementation

LIBRELANE_OPTS = --pdk ${PDK} --pdk-root ${PDK_ROOT} --manual-pdk

all: librelane ## Build the project (runs LibreLane)
.PHONY: all

librelane: $(PDK_ROOT)/$(PDK) ## Run LibreLane to implement Greyhound
	librelane librelane/config.yaml ${LIBRELANE_OPTS} --save-views-to final/
.PHONY: librelane

librelane-nodrc: $(PDK_ROOT)/$(PDK) ## Run LibreLane without DRC
	librelane librelane/config.yaml ${LIBRELANE_OPTS} --save-views-to final/ --skip KLayout.DRC --skip Magic.DRC
.PHONY: librelane-nodrc

librelane-ci: $(PDK_ROOT)/$(PDK) ## Run LibreLane without DRC
	librelane librelane/config.yaml ${LIBRELANE_OPTS} --save-views-to final/ --skip KLayout.DRC --skip Magic.DRC --skip KLayout.Density --condensed
.PHONY: librelane-ci

librelane-klayoutdrc: $(PDK_ROOT)/$(PDK) ## Run LibreLane without magic DRC
	librelane librelane/config.yaml ${LIBRELANE_OPTS} --save-views-to final/ --skip Magic.DRC
.PHONY: librelane-klayoutdrc

librelane-magicdrc: $(PDK_ROOT)/$(PDK) ## Run LibreLane without KLayout DRC
	librelane librelane/config.yaml ${LIBRELANE_OPTS} --save-views-to final/ --skip KLayout.DRC
.PHONY: librelane-magicdrc

librelane-openroad: $(PDK_ROOT)/$(PDK) ## Open the last run in OpenROAD
	librelane librelane/config.yaml ${LIBRELANE_OPTS} --last-run --flow OpenInOpenROAD
.PHONY: librelane-openroad

librelane-klayout: $(PDK_ROOT)/$(PDK) ## Open the last run in KLayout
	librelane librelane/config.yaml ${LIBRELANE_OPTS} --last-run --flow OpenInKLayout
.PHONY: librelane-klayout

# Simulations

sim-fabric: ## Run fabric RTL simulation with cocotb
	cd tb/classic_fabric_greyhound; PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 fabric_tb.py
.PHONY: sim

sim-fabric-gl: $(PDK_ROOT)/$(PDK) ## Run fabric gate-level simulation with cocotb
	cd tb/classic_fabric_greyhound; GL=1 PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 fabric_tb.py
.PHONY: sim-gl

sim-fabric-view: ## View fabric simulation waveforms in GTKWave
	gtkwave tb/classic_fabric_greyhound/sim_build/fabric_tb.fst
.PHONY: sim-view


sim-soc: ## Run SoC RTL simulation with cocotb
	cd tb/greyhound_soc_tb; TESTCASE=hello_world PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_soc_tb.py
	cd tb/greyhound_soc_tb; TESTCASE=custom_instruction PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_soc_tb.py
	cd tb/greyhound_soc_tb; TESTCASE=hello_world_openocd PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_soc_tb.py
.PHONY: sim

sim-soc-gl: $(PDK_ROOT)/$(PDK) ## Run SoC gate-level simulation with cocotb
	cd tb/greyhound_soc_tb; GL=1 TESTCASE=hello_world PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_soc_tb.py
	cd tb/greyhound_soc_tb; GL=1 TESTCASE=custom_instruction PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_soc_tb.py
	cd tb/greyhound_soc_tb; GL=1 TESTCASE=hello_world_openocd PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_soc_tb.py
.PHONY: sim-gl

sim-soc-view: ## View SoC simulation waveforms in GTKWave
	gtkwave tb/greyhound_soc_tb/sim_build/greyhound_soc_tb.fst
.PHONY: sim-view


sim-chip: ## Run chip RTL simulation with cocotb
	cd tb/greyhound_ihp_top_tb; TESTCASE=hello_world PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; TESTCASE=fpga_all_ones PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; TESTCASE=fpga_all_zeros PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; TESTCASE=cpu_trigger_fpga PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; TESTCASE=custom_instruction PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; TESTCASE=fpga_peripheral PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; TESTCASE=fpga_peripheral_sram PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; TESTCASE=fpga_irq PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; TESTCASE=fpga_blinky PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; TESTCASE=jtag_enable PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; TESTCASE=jtag_enable_cpu PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; TESTCASE=jtag_sample PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; TESTCASE=jtag_extest PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; TESTCASE=jtag_intest PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; TESTCASE=jtag_isc PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; TESTCASE=jtag_single_step PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; TESTCASE=jtag_cpu PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; TESTCASE=hello_world_openocd PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; TESTCASE=bitstream_upload_openocd PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
.PHONY: sim

# jtag_sample and jtag_intest are skipped in GL test due to setting internal vals in the TC
# Verified working all non UART using GL tests excludes commented ones
sim-chip-gl: $(PDK_ROOT)/$(PDK) ## Run chip gate-level simulation with cocotb
# 	cd tb/greyhound_ihp_top_tb; GL=1 TESTCASE=hello_world PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; GL=1 TESTCASE=fpga_all_ones PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; GL=1 TESTCASE=fpga_all_zeros PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; GL=1 TESTCASE=cpu_trigger_fpga PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
# 	cd tb/greyhound_ihp_top_tb; GL=1 TESTCASE=custom_instruction PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
# 	cd tb/greyhound_ihp_top_tb; GL=1 TESTCASE=fpga_peripheral PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
# 	cd tb/greyhound_ihp_top_tb; GL=1 TESTCASE=fpga_peripheral_sram PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
# 	cd tb/greyhound_ihp_top_tb; GL=1 TESTCASE=fpga_irq PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; GL=1 TESTCASE=fpga_blinky PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; GL=1 TESTCASE=jtag_enable PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; GL=1 TESTCASE=jtag_enable_cpu PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; GL=1 TESTCASE=jtag_extest PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; GL=1 TESTCASE=jtag_single_step PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; GL=1 TESTCASE=jtag_isc PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
	cd tb/greyhound_ihp_top_tb; GL=1 TESTCASE=jtag_cpu PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
# 	cd tb/greyhound_ihp_top_tb; GL=1 TESTCASE=hello_world_openocd PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
# 	cd tb/greyhound_ihp_top_tb; GL=1 TESTCASE=bitstream_upload_openocd PDK_ROOT=${PDK_ROOT} PDK=${PDK} python3 greyhound_ihp_top_tb.py
.PHONY: sim-gl

sim-chip-view: ## View chip simulation waveforms in GTKWave
	gtkwave tb/greyhound_ihp_top_tb/sim_build/greyhound_ihp_top_tb.fst
.PHONY: sim-view

tapeout: librelane
.PHONY: tapeout

clean: clean-tiles clean-fabric
	rm -rf librelane/runs
.PHONY: clean
