// SPDX-FileCopyrightText: © 2025 Stefan Huwar <stefan.huwar@gmail.com>
// SPDX-License-Identifier: Apache-2.0

// IO cell in accordance to IEEE1149.1 Figure 11-38, adjusted for non gated clk and tap device used here
module fpga_boundary_cell_inout #(
    parameter int unsigned Length = 1
) (
    input  logic clk_i,
    input  logic jclk_rising_i,
    input  logic jclk_falling_i,
    input  logic trst_n_sync_i,
    input  logic tclear_i,
    // Gated clk
    input  logic capture_bsr_select_i,
    input  logic shift_bsr_select_i,
    input  logic update_bsr_select_i,
    // System logic connection
    input  logic [Length-1:0] output_enable_i,
    input  logic [Length-1:0] output_data_i,
    output logic [Length-1:0] input_data_o,
    // Mode configuration
    input  logic mode2_i,
    input  logic mode5_i,
    input  logic mode6_i,
    input  logic highZ_i,
    // Daisy chain connection
    input  logic td_i,
    output logic td_o,
    // System pin connection
    input  logic [Length-1:0] pin_i,
    output logic [Length-1:0] pin_o,
    output logic [Length-1:0] enable_pin_o
);
    logic [Length-1:0] output_enable, output_enable_q, pino_d;
    logic [Length-1:0] tdo_d, tdo_q, tdo;
    logic [Length-1:0] pino_g11_d, pino_g11_q;
    logic [Length-1:0] pino_en, input_data;

    // Control cell
    assign enable_pin_o  = (mode6_i && ~highZ_i) ? output_enable : '0;
    assign output_enable = mode5_i ? output_enable_q : output_enable_i;
    assign td_o          = tdo_q[Length-1];

    // Combined input/output cell
    assign pino_d       = mode5_i ? input_data : output_data_i;
    assign pin_o        = highZ_i ? '0 : pino_d;
    assign pino_en      = output_enable & {Length{~mode5_i}};
    assign input_data_o = mode2_i ? input_data : pin_i;

    if (Length > 1) assign tdo = {tdo_q[Length-2:0], td_i};
    else            assign tdo = td_i;

    always_comb begin
        pino_g11_d = (pino_en & pin_o) | (~pino_en & input_data_o);
        tdo_d = output_enable;

        if (shift_bsr_select_i) begin
            pino_g11_d = tdo;
            tdo_d = pino_g11_q;
        end
    end

    // Boundary regs
    always_ff @(posedge clk_i) begin
        if (!trst_n_sync_i) begin
            pino_g11_q <= '0;
            tdo_q      <= '0;
        end
        else if (jclk_rising_i) begin
            if (tclear_i) begin
                pino_g11_q <= '0;
                tdo_q      <= '0;
            end
            else if (shift_bsr_select_i | capture_bsr_select_i) begin
                pino_g11_q <= pino_g11_d;
                tdo_q      <= tdo_d;
            end
        end
    end

    always_ff @(posedge clk_i) begin
        if (!trst_n_sync_i) begin
            output_enable_q <= '0;
            input_data      <= '0;
        end
        else if (jclk_falling_i) begin
            if (tclear_i) begin
                output_enable_q <= '0;
                input_data      <= '0;
            end
            else if (update_bsr_select_i) begin
                output_enable_q <= tdo_q;
                input_data      <= pino_g11_q;
            end
        end
    end
endmodule