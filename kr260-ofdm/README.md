# KR260 OFDM Receiver with Pilot-Based Channel Estimation

An OFDM baseband receiver implemented on the AMD/Xilinx **Kria KR260**, developed from a bit-accurate Python golden model through RTL, cocotb verification and on-hardware BER measurement.

## Status

| Phase | Content | Status |
|---|---|---|
| 1 | Python reference model (float + fixed-point), BER analysis | ✅ done |
| 2 | RTL: CP removal ✅, pilot extraction ✅, LS estimation, interpolation, ZF equalizer | 🔄 in progress |
| 3 | cocotb verification, bit-exact vs. golden model, CI | 🔄 started |
| 4 | KR260 integration (AXI-Stream + DMA, PYNQ), on-hardware BER | ⏳ planned |
| 5 | Resource/timing report, demo video | ⏳ planned |

## System parameters

- 64-point FFT, 16-sample cyclic prefix
- Comb-type pilots every 4th subcarrier (+ edge pilot), pilot value `1+0j`
- QPSK / 16-QAM
- Channel: 5-tap exponential-PDP Rayleigh + AWGN
- Estimators: LS + linear interpolation, DFT-based (tap truncation), perfect CSI as bound

## Phase 1 results

![BER](docs/img/ber_ofdm.png)

- **Fixed-point (12-bit ADC, 16-bit FFT/equalizer) closely tracks floating point** → chosen word lengths are safe for RTL.
- **LS + linear interpolation shows an error floor at high SNR**; DFT-based estimation removes it and approaches perfect CSI.
- **Pilot = 1** makes LS estimation division-free in hardware (`H_p = Y_p`); the only division left is in ZF equalization (reciprocal LUT / Newton–Raphson).

## Phase 2 — RTL blocks

| Block | Function | Verification |
|---|---|---|
| `rtl/cp_remove.sv` | Drops the 16-sample CP from each 80-sample symbol (AXI-Stream, `tlast` per symbol) | `tb/test_front.py`: 20 symbols, random valid gaps + backpressure, bit-exact vs. model |
| `rtl/pilot_split.sv` | Splits 64 FFT bins into pilot (17) and data (47) streams with subcarrier index in `tuser` | same, pilot layout read directly from the golden model |

Mutation-checked: changing the CP length or the pilot layout in RTL makes the tests fail.

```bash
pip install -r requirements.txt   # + Icarus Verilog
python tb/test_front.py
```

## Repository layout

```
model/   Python golden model (float + fixed-point)
rtl/     SystemVerilog sources
tb/      cocotb testbenches
hw/      Vivado block design, PYNQ notebooks
docs/    figures and design notes
```

## Run the model

```bash
pip install -r requirements.txt
python model/ofdm_ref.py      # writes ber_ofdm.png
```

## Author

Arda Çevik, Electronics & Communication Engineering, İzmir Institute of Technology (İYTE)
