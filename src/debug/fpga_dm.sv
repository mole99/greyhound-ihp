// SPDX-FileCopyrightText: © 2025 Stefan Huwar <stefan.huwar@gmail.com>
// SPDX-License-Identifier: Apache-2.0

module fpga_dm import soc_pkg::*; #(
    parameter FABRIC_NUM_IO_WEST = 32
)(
    input  logic        clk_i,
    input  logic        rst_ni,
    // Muxed and gated clk to use; As EX- and INTEST are supported
    output logic        clk_o,

    // JTAG tap
    input  logic        jclk_rising_i,
    input  logic        jclk_falling_i,
    input  logic        tms_i,
    input  logic        trst_n_sync_i,
    input  logic        td_i,
    output logic        td_o,

    // Functions
    // ISC_PROGRAM
    output logic [31:0] jtag_bitstream_o,
    output logic        jtag_bitstream_valid_o,
    input  logic        fabric_busy_i,
    input  logic        fabric_configured_i,
    input  logic        fabric_bitstream_valid_i,
    input  logic [31:0] fabric_bitstream_data_i,

    // USERCODE
    output logic [31:0] usercode_o,

    // JTAG config
    output logic [2:0]  jtag_config_read_cpu_o,
    input  logic        jtag_config_valid_cpu_i,
    input  logic [2:0]  jtag_config_write_cpu_i,

    // Boundary scan registers
    // GPIOs
    // to boundary
    input  logic [FABRIC_NUM_IO_WEST-1:0] fabric_pin_i,
    output logic [FABRIC_NUM_IO_WEST-1:0] fabric_pin_o,
    output logic [FABRIC_NUM_IO_WEST-1:0] fabric_enable_pin_o,
    // from fpga
    input  logic [FABRIC_NUM_IO_WEST-1:0] fabric_output_enable_i,
    input  logic [FABRIC_NUM_IO_WEST-1:0] fabric_output_data_i,
    output logic [FABRIC_NUM_IO_WEST-1:0] fabric_input_data_o,
    // CPU_IRQ
    // to cpu
    output [3:0] fabric_irq_o,
    // from fpga
    input  [3:0] fabric_irq_i,
    // CUSTOM_INSTRUCTION
    // to cpu
    output logic        fabric_issue_ready_o,
    output logic        fabric_issue_accept_o,
    input  logic        fabric_issue_valid_i,
    input  logic [31:0] fabric_issue_instr_i,
    input  logic [31:0] fabric_issue_op0_i,
    input  logic [31:0] fabric_issue_op1_i,
    input  logic [3 :0] fabric_issue_id_i,
    output logic        fabric_result_valid_o,
    output logic [3 :0] fabric_result_id_o,
    output logic [4 :0] fabric_result_rd_o,
    output logic [31:0] fabric_result_o,
    // from fpga
    input  logic        fabric_issue_ready_i,
    input  logic        fabric_issue_accept_i,
    output logic        fabric_issue_valid_o,
    output logic [31:0] fabric_issue_instr_o,
    output logic [31:0] fabric_issue_op0_o,
    output logic [31:0] fabric_issue_op1_o,
    output logic [3 :0] fabric_issue_id_o,
    input  logic        fabric_result_valid_i,
    input  logic [3 :0] fabric_result_id_i,
    input  logic [4 :0] fabric_result_rd_i,
    input  logic [31:0] fabric_result_i,
    // OBI_PERIPHERAL
    // to cpu
    input  logic        fabric_obi_req_i,
    input  logic        fabric_obi_we_i,
    input  logic [3 :0] fabric_obi_be_i,
    input  logic [23:0] fabric_obi_addr_i,
    input  logic [31:0] fabric_obi_wdata_i,
    output logic        fabric_obi_gnt_o,
    output logic        fabric_obi_rvalid_o,
    output logic [31:0] fabric_obi_rdata_o,
    // from fpga
    output logic        fabric_obi_req_o,
    output logic        fabric_obi_we_o,
    output logic [3 :0] fabric_obi_be_o,
    output logic [23:0] fabric_obi_addr_o,
    output logic [31:0] fabric_obi_wdata_o,
    input  logic        fabric_obi_gnt_i,
    input  logic        fabric_obi_rvalid_i,
    input  logic [31:0] fabric_obi_rdata_i
);
    localparam logic [31:0] BITFILE_START = 32'h00AAFF01;

    logic clk_enable;

    if (EnableBSR) begin
        // Gate the input clock with the enable signal to create an intest clk
        sg13g2_lgcp_1 i_clk_gate (
            .CLK      ( clk_i      ),
            .GATE     ( clk_enable ),
            .GCLK     ( clk_o      )
        );
    end
    else begin // TODO correct clk tree gen
        assign clk_o = clk_i;
    end

    // JTAG config select bsr & enable jtag interface
    logic [2:0] jtag_config_q, jtag_config_read_tap, jtag_config_write_tap;
    logic jtag_config_valid_tap;
    // ISC Program
    logic isc_ext_prog, isc_ext_conf;
    // USERCODE
    logic [31:0] usercode_q; //, usercode_tap;
    logic        usercode_valid_q;
    // Boundary scan registers
    logic dm_clear;
    logic mode1, mode2, mode5, mode6, highZ;
    logic boundary_scan_tdi, boundary_scan_tdo;
    logic capture_bsr_select, shift_bsr_select, update_bsr_select;

    // ----------------
    // TAP
    // ----------------
    fpga_dm_jtag_tap #(
        .IdcodeValue ( GreyhoundJtagIdCodeFPGA )
    ) i_dm_jtag_tap (
        // JTAG tap
        .clk_i,
        .jclk_rising_i,
        .jclk_falling_i,
        .tms_i,
        .trst_n_sync_i,
        .td_i,
        .td_o,
        // Boundary scan registers
        .mode1_o              ( mode1              ),
        .mode2_o              ( mode2              ),
        .mode5_o              ( mode5              ),
        .mode6_o              ( mode6              ),
        .isc_highZ_o          ( highZ              ),
        .boundary_scan_o      ( boundary_scan_tdo  ),
        .boundary_scan_i      ( boundary_scan_tdi  ),
        .capture_bsr_select_o ( capture_bsr_select ),
        .shift_bsr_select_o   ( shift_bsr_select   ),
        .update_bsr_select_o  ( update_bsr_select  ),
        .testmode_clk_pulse_o ( clk_enable         ),
        .dm_rst_o             ( dm_clear           ),
        // Control if jtag interface is enabled
        .config_valid_tap_o ( jtag_config_valid_tap ),
        .config_write_tap_o ( jtag_config_write_tap ),
        .config_read_tap_i  ( jtag_config_read_tap  ),       
        // Usercode
        // .usercode_i     ( usercode_tap ),
        .usercode_i        ( usercode_o ),
        // Jtag programming data
        .isc_pdata_valid_o ( jtag_bitstream_valid_o ),
        .isc_pdata_o       ( jtag_bitstream_o       ),
        .isc_ext_prog_i    ( isc_ext_prog           ),
        .isc_ext_conf_i    ( isc_ext_conf           )
    );

    // ----------------
    // USERCODE
    // ----------------
    always_ff @(posedge clk_i, negedge rst_ni) begin
        if (!rst_ni) begin
            usercode_q       <= '0;
            usercode_valid_q <= 1'b0;
            // usercode_tap     <= '0;
            usercode_o       <= '0;
        end else begin
            // usercode_tap <= usercode_q; // Pipeline usercode to prevent hold violations
            usercode_o   <= usercode_q;

            if (usercode_valid_q && fabric_bitstream_valid_i) begin
                usercode_q <= fabric_bitstream_data_i;
                usercode_valid_q <= 1'b0;
            end

            if (fabric_bitstream_valid_i && (fabric_bitstream_data_i == BITFILE_START)) begin
                usercode_valid_q <= 1'b1;
            end
        end
    end

    // ----------------
    // JTAG config ([Internal, External, Enable])
    // ----------------
    always_ff @(posedge clk_i) begin
        if (!trst_n_sync_i) begin
            jtag_config_q <= '0;
        end else begin
            if (jtag_config_valid_tap) begin
                jtag_config_q <= jtag_config_write_tap;
            end

            if (jtag_config_valid_cpu_i) begin
                jtag_config_q <= jtag_config_write_cpu_i;
            end
        end
    end
    assign jtag_config_read_cpu_o = jtag_config_q;
    assign jtag_config_read_tap   = jtag_config_q;

    // ----------------
    // PROGRAM
    // ----------------
    // fabric_configured_i and fabric_busy_i as single pulse
    logic [2:0] isc_ext_prog_d;
    logic [2:0] isc_ext_conf_d;
    always_ff @(posedge clk_i) begin
        if (!trst_n_sync_i) begin
            isc_ext_prog_d <= '0;
            isc_ext_conf_d <= '0;
        end
        else begin
            isc_ext_prog_d <= {isc_ext_prog_d[1:0], fabric_busy_i};
            isc_ext_conf_d <= {isc_ext_conf_d[1:0], fabric_configured_i}; 
        end
    end
    assign isc_ext_prog = ~isc_ext_prog_d[2] & isc_ext_prog_d[1];
    assign isc_ext_conf = ~isc_ext_conf_d[2] & isc_ext_conf_d[1];

    // ----------------
    // Boundary scan registers
    // ----------------
    // Layout: 64 bit west io (as io + control pair) (0...31), 4 bit cpu irq (0...3), 
    //         103 bit custom instruction (fabric_issue_valid_i, fabric_issue_instr_i, fabric_issue_op0_i, fabric_issue_op1_i, fabric_issue_id_i, 
    //                                     fabric_issue_ready_o, fabric_issue_accept_o, fabric_result_valid_o, fabric_result_id_o, fabric_result_rd_o, fabric_result_o),
    //         96 bit obi interface (fabric_obi_req_i, fabric_obi_we_i, fabric_obi_be_i, fabric_obi_addr_i, fabric_obi_wdata_i,
    //                               fabric_obi_gnt_o, fabric_obi_rvalid_o, fabric_obi_rdata_o)
    // West IO (64 bit)
    logic boundary_scan_io_west_td [FABRIC_NUM_IO_WEST:0];
    logic mode2_external, mode5_external, mode6_external, highZ_external, mode1_internal, mode2_internal, highZ_internal;
    logic         boundary_scan_irq_td [4:0];
    logic         boundary_scan_custom_instr_in_td [101:0];
    logic [100:0] boundary_scan_custom_instr_in_packed [1:0];
    logic         boundary_scan_custom_instr_out_td [44:0];
    logic [43:0]  boundary_scan_custom_instr_out_packed [1:0];
    logic         boundary_scan_obi_periph_in_td [62:0];
    logic [61:0]  boundary_scan_obi_periph_in_packed [1:0];
    logic         boundary_scan_obi_periph_out_td [34:0];
    logic [33:0]  boundary_scan_obi_periph_out_packed [1:0];
    logic         boundary_scan_bypass;
    
    if (EnableBSR) begin
        always_comb begin : BSR_IN_MUX
            case (jtag_config_q[2:1])
                External: begin
                    boundary_scan_io_west_td[0] = boundary_scan_tdo;
                    boundary_scan_irq_td[0]     = '0;
                end
                Internal: begin
                    boundary_scan_io_west_td[0] = '0;
                    boundary_scan_irq_td[0]     = boundary_scan_tdo;
                end
                (External|Internal): begin
                    boundary_scan_io_west_td[0] = boundary_scan_tdo;
                    boundary_scan_irq_td[0]     = boundary_scan_io_west_td[FABRIC_NUM_IO_WEST];
                end
                default: begin
                    boundary_scan_io_west_td[0] = '0;
                    boundary_scan_irq_td[0]     = '0;
                end
            endcase
        end

        // West IO
        assign mode2_external = mode2 &&  (jtag_config_q[2:1] inside {External, (External|Internal)});
        assign mode5_external = mode5 &&  (jtag_config_q[2:1] inside {External, (External|Internal)});
        assign mode6_external = mode6 || !(jtag_config_q[2:1] inside {External, (External|Internal)});
        assign highZ_external = highZ &&  (jtag_config_q[2:1] inside {External, (External|Internal)});

        for (genvar i = 0; i<FABRIC_NUM_IO_WEST; i++) begin : BSR_IO_WEST
            fpga_boundary_cell_inout fpga_boundary_cell_io_west (
                .clk_i,
                .jclk_rising_i,
                .jclk_falling_i,
                .trst_n_sync_i,
                .tclear_i ( dm_clear ),
                // Gated clk signals
                .capture_bsr_select_i ( capture_bsr_select ),
                .shift_bsr_select_i   ( shift_bsr_select   ),
                .update_bsr_select_i  ( update_bsr_select  ),
                // System logic connection
                .output_enable_i ( fabric_output_enable_i[i] ),
                .output_data_i   ( fabric_output_data_i[i]   ),
                .input_data_o    ( fabric_input_data_o[i]    ),
                // Mode configuration
                .mode2_i ( mode2_external ),
                .mode5_i ( mode5_external ),
                .mode6_i ( mode6_external ),
                .highZ_i ( highZ_external ),
                // Daisy chain connection
                .td_i ( boundary_scan_io_west_td[i]   ),
                .td_o ( boundary_scan_io_west_td[i+1] ),
                // System pin connection
                .pin_i        ( fabric_pin_i[i]        ),
                .pin_o        ( fabric_pin_o[i]        ),
                .enable_pin_o ( fabric_enable_pin_o[i] )
            );
        end

        // CPU_IRQ (4 bit)
        assign mode1_internal = mode1 && (jtag_config_q[2:1] inside {Internal, (External|Internal)});
        assign mode2_internal = mode2 && (jtag_config_q[2:1] inside {Internal, (External|Internal)});
        assign highZ_internal = highZ && (jtag_config_q[2:1] inside {Internal, (External|Internal)});

        for (genvar i = 0; i<4; i++) begin : BSR_CPU_IRQ
            fpga_boundary_cell_output fpga_boundary_cell_out_irq (
                .clk_i,
                .jclk_rising_i,
                .jclk_falling_i,
                .trst_n_sync_i,
                .tclear_i ( dm_clear ),
                // Gated clk signals
                .capture_bsr_select_i ( capture_bsr_select ),
                .shift_bsr_select_i   ( shift_bsr_select   ),
                .update_bsr_select_i  ( update_bsr_select  ),
                // System logic connection
                .output_data_i ( fabric_irq_i[i] ),
                // Mode configuration
                .mode1_i ( mode1_internal ),
                .highZ_i ( highZ_internal ),
                // Daisy chain connection
                .td_i ( boundary_scan_irq_td[i]   ),
                .td_o ( boundary_scan_irq_td[i+1] ),
                // System pin connection
                .pin_o ( fabric_irq_o[i] )
            );
        end

        // CUSTOM_INSTRUCTION (145 bit)
        // Pack and unpack instruction input
        assign boundary_scan_custom_instr_in_packed[0] = {fabric_issue_valid_i, fabric_issue_instr_i, fabric_issue_op0_i, fabric_issue_op1_i, fabric_issue_id_i};
        assign {fabric_issue_valid_o, fabric_issue_instr_o, fabric_issue_op0_o, fabric_issue_op1_o, fabric_issue_id_o} = boundary_scan_custom_instr_in_packed[1];
        assign boundary_scan_custom_instr_in_td[0] = boundary_scan_irq_td[4];
        for (genvar i = 0; i<101; i++) begin : BSR_CUSTOM_INSTRUCTION_INPUT
            fpga_boundary_cell_input fpga_boundary_cell_in_custom_instruction (
                .clk_i,
                .jclk_rising_i,
                .jclk_falling_i,
                .trst_n_sync_i,
                .tclear_i ( dm_clear ),
                // Gated clk signals
                .capture_bsr_select_i ( capture_bsr_select ),
                .shift_bsr_select_i   ( shift_bsr_select   ),
                .update_bsr_select_i  ( update_bsr_select  ),
                // System logic connection
                .input_data_o ( boundary_scan_custom_instr_in_packed[1][i] ),
                // Mode configuration
                .mode2_i ( mode2_internal ),
                // Daisy chain connection
                .td_i ( boundary_scan_custom_instr_in_td[i]   ),
                .td_o ( boundary_scan_custom_instr_in_td[i+1] ),
                // System pin connection
                .pin_i ( boundary_scan_custom_instr_in_packed[0][i] )
            );
        end

        // Pack and unpack instruction output
        assign boundary_scan_custom_instr_out_packed[0] = {fabric_issue_ready_i, fabric_issue_accept_i, fabric_result_valid_i, fabric_result_id_i, fabric_result_rd_i, fabric_result_i};
        assign {fabric_issue_ready_o, fabric_issue_accept_o, fabric_result_valid_o, fabric_result_id_o, fabric_result_rd_o, fabric_result_o} = boundary_scan_custom_instr_out_packed[1];
        assign boundary_scan_custom_instr_out_td[0] = boundary_scan_custom_instr_in_td[101];
        for (genvar i = 0; i<44; i++) begin : BSR_CUSTOM_INSTRUCTION_OUTPUT
            fpga_boundary_cell_output fpga_boundary_cell_out_custom_instruction (
                .clk_i,
                .jclk_rising_i,
                .jclk_falling_i,
                .trst_n_sync_i,
                .tclear_i ( dm_clear ),
                // Gated clk signals
                .capture_bsr_select_i ( capture_bsr_select ),
                .shift_bsr_select_i   ( shift_bsr_select   ),
                .update_bsr_select_i  ( update_bsr_select  ),
                // System logic connection
                .output_data_i ( boundary_scan_custom_instr_out_packed[0][i] ),
                // Mode configuration
                .mode1_i ( mode1_internal ),
                .highZ_i ( highZ_internal ),
                // Daisy chain connection
                .td_i ( boundary_scan_custom_instr_out_td[i]   ),
                .td_o ( boundary_scan_custom_instr_out_td[i+1] ),
                // System pin connection
                .pin_o ( boundary_scan_custom_instr_out_packed[1][i] )
            );
        end

        // OBI_PERIPHERAL (96 bit)
        // Pack and unpack instruction input
        assign boundary_scan_obi_periph_in_packed[0] = {fabric_obi_req_i, fabric_obi_we_i, fabric_obi_be_i, fabric_obi_addr_i, fabric_obi_wdata_i};
        assign {fabric_obi_req_o, fabric_obi_we_o, fabric_obi_be_o, fabric_obi_addr_o, fabric_obi_wdata_o} = boundary_scan_obi_periph_in_packed[1];
        assign boundary_scan_obi_periph_in_td[0] = boundary_scan_custom_instr_out_td[44];
        for (genvar i = 0; i<62; i++) begin : BSR_OBI_PERIPHERAL_INPUT
            fpga_boundary_cell_input fpga_boundary_cell_in_custom_instruction (
                .clk_i,
                .jclk_rising_i,
                .jclk_falling_i,
                .trst_n_sync_i,
                .tclear_i ( dm_clear ),
                // Gated clk signals
                .capture_bsr_select_i ( capture_bsr_select ),
                .shift_bsr_select_i   ( shift_bsr_select   ),
                .update_bsr_select_i  ( update_bsr_select  ),
                // System logic connection
                .input_data_o ( boundary_scan_obi_periph_in_packed[1][i] ),
                // Mode configuration
                .mode2_i ( mode2_internal ),
                // Daisy chain connection
                .td_i ( boundary_scan_obi_periph_in_td[i]   ),
                .td_o ( boundary_scan_obi_periph_in_td[i+1] ),
                // System pin connection
                .pin_i ( boundary_scan_obi_periph_in_packed[0][i] )
            );
        end

        // Pack and unpack instruction output
        assign boundary_scan_obi_periph_out_packed[0] = {fabric_obi_gnt_i, fabric_obi_rvalid_i, fabric_obi_rdata_i};
        assign {fabric_obi_gnt_o, fabric_obi_rvalid_o, fabric_obi_rdata_o} = boundary_scan_obi_periph_out_packed[1];
        assign boundary_scan_obi_periph_out_td[0] = boundary_scan_obi_periph_in_td[62];
        for (genvar i = 0; i<34; i++) begin : BSR_OBI_PERIPHERAL_OUTPUT
            fpga_boundary_cell_output fpga_boundary_cell_out_custom_instruction (
                .clk_i,
                .jclk_rising_i,
                .jclk_falling_i,
                .trst_n_sync_i,
                .tclear_i ( dm_clear ),
                // Gated clk signals
                .capture_bsr_select_i ( capture_bsr_select ),
                .shift_bsr_select_i   ( shift_bsr_select   ),
                .update_bsr_select_i  ( update_bsr_select  ),
                // System logic connection
                .output_data_i ( boundary_scan_obi_periph_out_packed[0][i] ),
                // Mode configuration
                .mode1_i ( mode1_internal ),
                .highZ_i ( highZ_internal ),
                // Daisy chain connection
                .td_i ( boundary_scan_obi_periph_out_td[i]   ),
                .td_o ( boundary_scan_obi_periph_out_td[i+1] ),
                // System pin connection
                .pin_o ( boundary_scan_obi_periph_out_packed[1][i] )
            );
        end

        always_ff @(posedge clk_i) begin : BSR_OFF
            if (!trst_n_sync_i) begin
                boundary_scan_bypass <= '0;
            end else begin
                if (jclk_rising_i) begin
                    boundary_scan_bypass <= boundary_scan_tdo;
                end
            end
        end

        always_comb begin : BSR_OUT_MUX
            case (jtag_config_q[2:1])
                External:            boundary_scan_tdi = boundary_scan_io_west_td[FABRIC_NUM_IO_WEST];
                Internal:            boundary_scan_tdi = boundary_scan_obi_periph_out_td[34];
                (External|Internal): boundary_scan_tdi = boundary_scan_obi_periph_out_td[34];
                default:             boundary_scan_tdi = boundary_scan_bypass;
            endcase
        end
    end
    else begin
        // West IO
        assign fabric_enable_pin_o = fabric_output_enable_i;
        assign fabric_pin_o        = fabric_output_data_i;
        assign fabric_input_data_o = fabric_pin_i;

        // CPU_IRQ
        assign fabric_irq_o = fabric_irq_i;

        // CUSTOM_INSTRUCTION
        assign fabric_issue_valid_o  = fabric_issue_valid_i;
        assign fabric_issue_instr_o  = fabric_issue_instr_i;
        assign fabric_issue_op0_o    = fabric_issue_op0_i;
        assign fabric_issue_op1_o    = fabric_issue_op1_i;
        assign fabric_issue_id_o     = fabric_issue_id_i;
        assign fabric_issue_ready_o  = fabric_issue_ready_i;
        assign fabric_issue_accept_o = fabric_issue_accept_i;
        assign fabric_result_valid_o = fabric_result_valid_i;
        assign fabric_result_id_o    = fabric_result_id_i;
        assign fabric_result_rd_o    = fabric_result_rd_i;
        assign fabric_result_o       = fabric_result_i;

        // OBI_PERIPHERAL
        assign fabric_obi_req_o    = fabric_obi_req_i;
        assign fabric_obi_we_o     = fabric_obi_we_i;
        assign fabric_obi_be_o     = fabric_obi_be_i;
        assign fabric_obi_addr_o   = fabric_obi_addr_i;
        assign fabric_obi_wdata_o  = fabric_obi_wdata_i;
        assign fabric_obi_gnt_o    = fabric_obi_gnt_i;
        assign fabric_obi_rvalid_o = fabric_obi_rvalid_i;
        assign fabric_obi_rdata_o  = fabric_obi_rdata_i;

        // BSR
        assign boundary_scan_tdi = '0;
    end

endmodule
