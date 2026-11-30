`timescale 1ns / 1ps
// pilot_split.sv
// FFT çıkışındaki N_FFT alt taşıyıcıyı pilot ve veri akışlarına ayırır.
// Pilot yerleşimi golden model ile aynı: her PILOT_STEP'te bir + son taşıyıcı
// (N_FFT=64, PILOT_STEP=4 -> 0,4,...,60,63 : 17 pilot, 47 veri).
//
// Her iki çıkışta da sembolün son elemanında tlast=1.
// Çıkışlara ayrıca alt taşıyıcı indeksi (tuser) verilir; interpolasyon
// bloğu bunu kullanacak.

module pilot_split #(
    parameter int N_FFT      = 64,
    parameter int PILOT_STEP = 4,
    parameter int DW         = 16
) (
    input  logic            clk,
    input  logic            rst_n,

    input  logic [2*DW-1:0] s_tdata,
    input  logic            s_tvalid,
    output logic            s_tready,
    input  logic            s_tlast,       // bilgi amaçlı; sayaç senkronu için kullanılmıyor

    // pilot çıkışı
    output logic [2*DW-1:0]          p_tdata,
    output logic [$clog2(N_FFT)-1:0] p_tuser,
    output logic                     p_tvalid,
    input  logic                     p_tready,
    output logic                     p_tlast,

    // veri çıkışı
    output logic [2*DW-1:0]          d_tdata,
    output logic [$clog2(N_FFT)-1:0] d_tuser,
    output logic                     d_tvalid,
    input  logic                     d_tready,
    output logic                     d_tlast
);
    localparam int IW = $clog2(N_FFT);
    localparam int LAST_DATA = N_FFT - 2;   // son taşıyıcı pilot olduğu için

    logic [IW-1:0] k;                       // alt taşıyıcı indeksi
    logic          is_pilot;

    assign is_pilot = (k[$clog2(PILOT_STEP)-1:0] == '0) || (k == IW'(N_FFT - 1));

    assign s_tready = is_pilot ? p_tready : d_tready;

    assign p_tdata  = s_tdata;
    assign p_tuser  = k;
    assign p_tvalid = s_tvalid &&  is_pilot;
    assign p_tlast  = (k == IW'(N_FFT - 1));

    assign d_tdata  = s_tdata;
    assign d_tuser  = k;
    assign d_tvalid = s_tvalid && !is_pilot;
    assign d_tlast  = (k == IW'(LAST_DATA));

    always_ff @(posedge clk) begin
        if (!rst_n)
            k <= '0;
        else if (s_tvalid && s_tready)
            k <= k + 1'b1;                  // N_FFT 2'nin kuvveti -> doğal sarma
    end

    // synthesis translate_off
    initial assert ((N_FFT & (N_FFT - 1)) == 0) else $fatal(1, "N_FFT 2'nin kuvveti olmalı");
    initial assert ((PILOT_STEP & (PILOT_STEP - 1)) == 0) else $fatal(1, "PILOT_STEP 2'nin kuvveti olmalı");
    // synthesis translate_on
endmodule
