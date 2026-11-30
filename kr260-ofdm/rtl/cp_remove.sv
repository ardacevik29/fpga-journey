`timescale 1ns / 1ps
// cp_remove.sv
// OFDM cyclic prefix kaldırma bloğu (AXI-Stream).
// Her OFDM sembolü N_CP + N_FFT örnekten oluşur; ilk N_CP örnek atılır,
// kalan N_FFT örnek çıkışa aktarılır. Sembolün son örneğinde m_tlast=1.
//
// tdata formatı: {Q[DW-1:0], I[DW-1:0]}  (işaretli, 2'ye tümleyen)
// Backpressure: CP örnekleri her zaman kabul edilir (atıldıkları için),
// veri örneklerinde s_tready = m_tready.

module cp_remove #(
    parameter int N_FFT = 64,
    parameter int N_CP  = 16,
    parameter int DW    = 16              // I ve Q bileşen genişliği
) (
    input  logic            clk,
    input  logic            rst_n,

    // giriş (zaman domeni örnekleri)
    input  logic [2*DW-1:0] s_tdata,
    input  logic            s_tvalid,
    output logic            s_tready,

    // çıkış (FFT'ye gidecek örnekler)
    output logic [2*DW-1:0] m_tdata,
    output logic            m_tvalid,
    input  logic            m_tready,
    output logic            m_tlast
);
    localparam int SYM_LEN = N_FFT + N_CP;
    localparam int CW      = $clog2(SYM_LEN);

    logic [CW-1:0] cnt;                    // sembol içi örnek sayacı
    logic          in_cp;

    assign in_cp    = (cnt < N_CP);
    assign s_tready = in_cp ? 1'b1 : m_tready;
    assign m_tdata  = s_tdata;
    assign m_tvalid = s_tvalid && !in_cp;
    assign m_tlast  = (cnt == SYM_LEN - 1);

    always_ff @(posedge clk) begin
        if (!rst_n)
            cnt <= '0;
        else if (s_tvalid && s_tready)
            cnt <= (cnt == SYM_LEN - 1) ? '0 : cnt + 1'b1;
    end
endmodule
