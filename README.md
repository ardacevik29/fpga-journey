# FPGA Journey 🚀

Electronics & Communications Engineering student
learning FPGA design for low-latency systems.

## Goal
Build FPGA-based network interface card (NIC) 
for high-frequency trading applications.

## Tools
- Boards: Digilent Basys 3 (Artix-7 XC7A35T), AMD Kria KR260 (Zynq UltraScale+)
- IDE: AMD Vivado 2026.1
- Languages: Verilog / SystemVerilog, Python (golden models, cocotb)

## Projects

### Project 01 — LED Button Control
**Description:** Basic input/output. Center button controls LED.  
**Concepts:** Port mapping, XDC constraints, bitstream generation  
**Status:** ✅ Complete

### Project 02 — [KR260 OFDM Receiver](kr260-ofdm/)
**Description:** OFDM baseband receiver with pilot-based channel estimation (LS, DFT-based) and ZF equalization, from a bit-accurate Python golden model to RTL, cocotb verification and on-hardware BER on the Kria KR260.  
**Concepts:** OFDM, channel estimation, fixed-point design, AXI-Stream, verification  
**Status:** 🔄 Phase 1/5 — golden model + BER analysis done
