module single_stepping (
    input  wire sys_clk,
    input  wire rst,
    
    output wire [11:0] c
);

    reg [11:0] ctr1;

    // Reset before enable
    always @(posedge sys_clk) begin
        if (rst) begin
            ctr1 <= '0;
        end else begin
            ctr1 <= ctr1 + 1'b1;
        end
    end

    assign c = ctr1;

endmodule