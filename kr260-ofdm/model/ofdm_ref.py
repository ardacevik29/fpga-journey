"""
OFDM alıcı referans modeli (Faz 1) — KR260 OFDM projesi için "golden model".

Zincir: bitler -> QPSK/16QAM -> pilot ekleme -> IFFT -> CP ekleme
        -> çok yollu kanal + AWGN
        -> CP kaldırma -> FFT -> LS kanal kestirimi (pilotlarda)
        -> lineer interpolasyon -> ZF eşitleme -> demodülasyon -> BER

Ayrıca: aynı alıcının sabit noktalı (fixed-point) sürümü; FPGA'daki bit
genişliklerini seçmek ve HDL'yi bit-exact doğrulamak (cocotb) için kullanılacak.
"""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

N_FFT = 64            # alt taşıyıcı sayısı
N_CP = 16             # cyclic prefix uzunluğu
PILOT_STEP = 4        # her 4 taşıyıcıda bir pilot (comb-type)
PILOT_IDX = np.append(np.arange(0, N_FFT, PILOT_STEP), N_FFT - 1)  # kenara da pilot: ekstrapolasyon yok
DATA_IDX = np.setdiff1d(np.arange(N_FFT), PILOT_IDX)
PILOT_VAL = 1 + 0j    # bilinen pilot sembolü -> LS = Y/X = Y (FPGA'da bölme yok!)

rng = np.random.default_rng(0)


# ---------- modülasyon ----------
def qam_map(bits, M):
    k = int(np.log2(M))
    b = bits.reshape(-1, k)
    if M == 4:
        sym = (1 - 2 * b[:, 0]) + 1j * (1 - 2 * b[:, 1])
        return sym / np.sqrt(2)
    if M == 16:
        gray = {(0, 0): -3, (0, 1): -1, (1, 1): 1, (1, 0): 3}
        i = np.array([gray[(x, y)] for x, y in b[:, :2]])
        q = np.array([gray[(x, y)] for x, y in b[:, 2:]])
        return (i + 1j * q) / np.sqrt(10)
    raise ValueError


def qam_demap(sym, M):
    if M == 4:
        return np.column_stack([sym.real < 0, sym.imag < 0]).astype(int).ravel()
    if M == 16:
        s = sym * np.sqrt(10)
        def d(x):
            return np.column_stack([x > 0, np.abs(x) < 2]).astype(int)
        return np.column_stack([d(s.real), d(s.imag)]).ravel()
    raise ValueError


# ---------- verici / kanal ----------
def tx(data_syms):
    X = np.zeros(N_FFT, complex)
    X[PILOT_IDX] = PILOT_VAL
    X[DATA_IDX] = data_syms
    x = np.fft.ifft(X) * np.sqrt(N_FFT)
    return np.concatenate([x[-N_CP:], x]), X


def channel(x, snr_db, h):
    y = np.convolve(x, h)[: len(x)]
    p = np.mean(np.abs(x) ** 2)
    n0 = p / 10 ** (snr_db / 10)
    return y + np.sqrt(n0 / 2) * (rng.standard_normal(len(y)) + 1j * rng.standard_normal(len(y)))


def random_channel(L=5):
    pdp = np.exp(-np.arange(L) / 2.0)
    pdp /= pdp.sum()
    return np.sqrt(pdp / 2) * (rng.standard_normal(L) + 1j * rng.standard_normal(L))


# ---------- alıcı (float) ----------
def rx(y, perfect_H=None, dft=False):
    Y = np.fft.fft(y[N_CP:N_CP + N_FFT]) / np.sqrt(N_FFT)
    if perfect_H is not None:
        H = perfect_H
    elif dft:
        # DFT tabanlı: düzgün aralıklı 16 pilot -> IFFT -> ilk N_CP/4 tap'i tut
        # (kanal CP'den kısa varsayımı) -> 64'e sıfır doldur -> FFT
        u = np.arange(0, N_FFT, PILOT_STEP)
        h_est = np.fft.ifft(Y[u] / PILOT_VAL)
        h_est[N_CP // PILOT_STEP * 2:] = 0      # 8 tap: gürültüyü kes
        h64 = np.zeros(N_FFT, complex)
        h64[: len(u)] = h_est
        H = np.fft.fft(h64)                     # gürültüsüz durumda gerçek H ile ~1e-16 eşleşiyor
    else:
        Hp = Y[PILOT_IDX] / PILOT_VAL                     # LS kestirim
        # pilotlar arası lineer interpolasyon
        H = np.interp(np.arange(N_FFT), PILOT_IDX, Hp.real) + 1j * np.interp(np.arange(N_FFT), PILOT_IDX, Hp.imag)
    return Y[DATA_IDX] / H[DATA_IDX]                      # ZF eşitleme


# ---------- alıcı (fixed-point) ----------
def quant(x, frac_bits, total_bits):
    """İşaretli Q formatı: yuvarla + doyur. Re/Im ayrı ayrı."""
    lim = 2 ** (total_bits - 1)
    def q(v):
        return np.clip(np.round(v * 2 ** frac_bits), -lim, lim - 1) / 2 ** frac_bits
    return q(x.real) + 1j * q(x.imag)


def rx_fixed(y, adc_bits=12, fft_bits=16, eq_bits=16):
    y = quant(y, adc_bits - 3, adc_bits)                     # ADC / AXI-Stream girişi
    Y = np.fft.fft(y[N_CP:N_CP + N_FFT]) / np.sqrt(N_FFT)
    Y = quant(Y, fft_bits - 4, fft_bits)                      # FFT çıkışı
    Hp = Y[PILOT_IDX]                                         # pilot=1 -> bölme yok
    H = np.interp(np.arange(N_FFT), PILOT_IDX, Hp.real) + 1j * np.interp(np.arange(N_FFT), PILOT_IDX, Hp.imag)
    H = quant(H, fft_bits - 4, fft_bits)
    # ZF: Y/H = Y*conj(H)/|H|^2  -> FPGA'da 1/|H|^2 için reciprocal LUT/Newton
    inv = quant(1 / np.maximum(np.abs(H) ** 2, 2 ** -(eq_bits - 4)), eq_bits - 6, eq_bits)
    return quant(Y[DATA_IDX] * np.conj(H[DATA_IDX]) * inv[DATA_IDX], eq_bits - 4, eq_bits)


# ---------- BER simülasyonu ----------
def ber_curve(M, snrs, n_sym=2000, mode="ls"):
    k = int(np.log2(M))
    out = []
    for snr in snrs:
        err = tot = 0
        for _ in range(n_sym):
            bits = rng.integers(0, 2, len(DATA_IDX) * k)
            x, _ = tx(qam_map(bits, M))
            h = random_channel()
            y = channel(x, snr, h)
            if mode == "perfect":
                H = np.fft.fft(h, N_FFT)
                s = rx(y, perfect_H=H)
            elif mode == "dft":
                s = rx(y, dft=True)
            elif mode == "fixed":
                s = rx_fixed(y)
            else:
                s = rx(y)
            b_hat = qam_demap(s, M)
            err += np.sum(b_hat != bits)
            tot += len(bits)
        out.append(max(err / tot, 1e-6))
    return np.array(out)


if __name__ == "__main__":
    snrs = np.arange(0, 31, 3)
    fig, ax = plt.subplots(figsize=(7, 5))
    for M, c in [(4, "tab:blue"), (16, "tab:red")]:
        name = "QPSK" if M == 4 else "16-QAM"
        ax.semilogy(snrs, ber_curve(M, snrs, mode="perfect"), "--", color=c, label=f"{name} – mükemmel CSI")
        ax.semilogy(snrs, ber_curve(M, snrs, mode="ls"), "o-", color=c, label=f"{name} – LS + interp (float)")
        ax.semilogy(snrs, ber_curve(M, snrs, mode="fixed"), "x:", color=c, label=f"{name} – LS (fixed-point)")
        ax.semilogy(snrs, ber_curve(M, snrs, mode="dft"), "s-.", color=c, alpha=0.6, label=f"{name} – DFT tabanlı (float)")
    ax.set_xlabel("SNR (dB)")
    ax.set_ylabel("BER")
    ax.set_title("OFDM 64-FFT, CP=16, 5-tap Rayleigh – referans model")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig("ber_ofdm.png", dpi=150)
    print("ber_ofdm.png kaydedildi")
