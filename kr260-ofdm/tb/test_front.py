"""
cocotb testleri: cp_remove ve pilot_split.

Beklenen çıktılar golden model'den (model/ofdm_ref.py) alınır:
N_FFT, N_CP, PILOT_IDX, DATA_IDX doğrudan oradan okunur, yani RTL ile model
arasında parametre uyuşmazlığı olursa test patlar.

Rastgele valid boşlukları ve rastgele ready (backpressure) ile çalışır.

Çalıştırma:  python tb/test_front.py      (Icarus Verilog + cocotb gerekir)
"""
import os
import random
import sys
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, ReadOnly

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "model"))
import ofdm_ref as golden  # noqa: E402

DW = 16
N_SYM = 20


def pack(i, q):
    return ((q & 0xFFFF) << DW) | (i & 0xFFFF)


def rand_sample():
    return pack(random.randint(-32768, 32767), random.randint(-32768, 32767))


async def reset(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.rst_n.value = 0
    dut.s_tvalid.value = 0
    await RisingEdge(dut.clk)
    await RisingEdge(dut.clk)
    dut.rst_n.value = 1


async def drive(dut, samples, p_valid=0.8):
    for s in samples:
        while random.random() > p_valid:              # rastgele boşluk
            dut.s_tvalid.value = 0
            await RisingEdge(dut.clk)
        dut.s_tdata.value = s
        dut.s_tvalid.value = 1
        while True:
            await RisingEdge(dut.clk)
            if dut.s_tready.value:
                break
    dut.s_tvalid.value = 0


async def ready_toggler(clk, sig, p_ready=0.7):
    while True:
        sig.value = int(random.random() < p_ready)
        await RisingEdge(clk)


async def monitor(dut, prefix, out):
    valid = getattr(dut, f"{prefix}_tvalid")
    ready = getattr(dut, f"{prefix}_tready")
    data = getattr(dut, f"{prefix}_tdata")
    last = getattr(dut, f"{prefix}_tlast")
    user = getattr(dut, f"{prefix}_tuser", None)
    while True:
        await RisingEdge(dut.clk)
        await ReadOnly()
        if valid.value and ready.value:
            out.append((int(data.value), int(last.value), int(user.value) if user is not None else None))


@cocotb.test()
async def test_cp_remove(dut):
    random.seed(1)
    await reset(dut)
    L = golden.N_FFT + golden.N_CP
    tx = [rand_sample() for _ in range(N_SYM * L)]
    expected = []
    for s in range(N_SYM):
        sym = tx[s * L:(s + 1) * L]
        expected += sym[golden.N_CP:]

    got = []
    cocotb.start_soon(ready_toggler(dut.clk, dut.m_tready))
    cocotb.start_soon(monitor(dut, "m", got))
    await drive(dut, tx)
    for _ in range(50):
        await RisingEdge(dut.clk)

    assert len(got) == len(expected), f"{len(got)} örnek geldi, {len(expected)} bekleniyordu"
    assert [g[0] for g in got] == expected, "veri uyuşmuyor"
    lasts = [i for i, g in enumerate(got) if g[1]]
    assert lasts == [i * golden.N_FFT + golden.N_FFT - 1 for i in range(N_SYM)], "tlast konumu yanlış"
    dut._log.info(f"cp_remove OK: {N_SYM} sembol, {len(got)} örnek, golden model ile birebir")


@cocotb.test()
async def test_pilot_split(dut):
    random.seed(2)
    await reset(dut)
    N = golden.N_FFT
    rx = [rand_sample() for _ in range(N_SYM * N)]
    exp_p, exp_d = [], []
    for s in range(N_SYM):
        sym = rx[s * N:(s + 1) * N]
        exp_p += [(sym[k], k) for k in golden.PILOT_IDX]
        exp_d += [(sym[k], k) for k in golden.DATA_IDX]

    got_p, got_d = [], []
    dut.s_tlast.value = 0
    cocotb.start_soon(ready_toggler(dut.clk, dut.p_tready, 0.6))
    cocotb.start_soon(ready_toggler(dut.clk, dut.d_tready, 0.8))
    cocotb.start_soon(monitor(dut, "p", got_p))
    cocotb.start_soon(monitor(dut, "d", got_d))
    await drive(dut, rx)
    for _ in range(50):
        await RisingEdge(dut.clk)

    assert [(g[0], g[2]) for g in got_p] == [(int(a), int(b)) for a, b in exp_p], "pilot akışı uyuşmuyor"
    assert [(g[0], g[2]) for g in got_d] == [(int(a), int(b)) for a, b in exp_d], "veri akışı uyuşmuyor"
    np_, nd = len(golden.PILOT_IDX), len(golden.DATA_IDX)
    assert [i for i, g in enumerate(got_p) if g[1]] == [i * np_ + np_ - 1 for i in range(N_SYM)]
    assert [i for i, g in enumerate(got_d) if g[1]] == [i * nd + nd - 1 for i in range(N_SYM)]
    dut._log.info(f"pilot_split OK: {np_} pilot + {nd} veri / sembol, golden model ile birebir")


def run():
    from cocotb_tools.runner import get_runner
    rtl = ROOT / "rtl"
    for top, test in [("cp_remove", "test_cp_remove"), ("pilot_split", "test_pilot_split")]:
        r = get_runner(os.getenv("SIM", "icarus"))
        r.build(sources=[rtl / f"{top}.sv"], hdl_toplevel=top, build_dir=ROOT / "sim_build" / top,
                build_args=["-g2012"], always=True)
        r.test(hdl_toplevel=top, test_module="test_front", test_dir=Path(__file__).parent,
               testcase=test, build_dir=ROOT / "sim_build" / top)


if __name__ == "__main__":
    run()
