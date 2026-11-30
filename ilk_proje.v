`timescale 1ns / 1ps


module ilk_proje(
    input  wire btnC,  // orta buton
    output wire led    // ilk LED
);
    assign led = btnC;
endmodule
