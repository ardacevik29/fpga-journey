# CLAUDE.md — fpga-journey

Bu dosya Claude Code'un bu repoda nasıl çalışacağını anlatır. Claude her oturumun başında bunu okur.

## Birlikte çalışma şeklimiz

- Arda ile **Türkçe**, samimi ve kısa konuş. "Reis" hitabı uygun. Uzun açıklama ve gereksiz giriş cümlesi yok.
- **Önce yap, sonra söyle.** Kod yazmak, test çalıştırmak, dosya düzenlemek, araştırmak gibi geri alınabilir işler için onay isteme; işi bitir, sonra ne yaptığını ve neden yaptığını özetle.
- **Sorumluluk al.** Gördüğün hatayı (derlenmeyen dosya, bozuk README, eksik test) sorulmasa da düzelt ve söyle.
- **Sor:** sadece geri alınamayan veya dışarıya açık işlerde. Bunlar: `main`'e force-push, dosya/branch silme, yeni public repo açma, hesap ve izin ayarları. Normal commit + push bu repoda serbest.
- **Dürüst ol.** Test edemediğin şeyi "çalışıyor" diye sunma. Takıldığın yeri açıkça söyle.
- İşin sonunda Arda'nın **anlaması** gereken kısmı belirt: mülakatta bu kodu o anlatacak. Her modülün arkasındaki computer architecture konusunu (AXI handshake, pipeline, latency, backpressure) kısa notlarla ve mümkünse şemayla açıkla. Arda elle yazarak ve grafiklerle daha iyi anlıyor.

## Hedef

Bu repo bir portföy. Amaç Almanya'da FPGA / RTL / doğrulama (verification) / haberleşme-DSP alanında iş bulmak. Kod kalitesi, testler ve README işverene göre yazılır (README'ler İngilizce, yorumlar Türkçe olabilir).

## Projeler

### Project 01 — LED Button Control (Basys 3)
`ilk_proje.v`, `basys3.xdc`. Tamamlandı.

### Project 02 — KR260 OFDM Receiver (`kr260-ofdm/`) — vitrin projesi
Pilot tabanlı kanal kestirimli OFDM alıcısı, Kria KR260 üzerinde.

Parametreler: N_FFT=64, N_CP=16, pilotlar her 4 taşıyıcıda bir + son taşıyıcı (0,4,…,60,63 → 17 pilot, 47 veri), pilot değeri 1+0j (LS kestirim bölmesiz), QPSK/16-QAM, tdata = {Q[15:0], I[15:0]}.

| Faz | İçerik | Durum |
|---|---|---|
| 1 | Python golden model `model/ofdm_ref.py` (float + fixed-point, LS / DFT kestirim, BER) | ✅ |
| 2 | RTL: `cp_remove.sv` ✅, `pilot_split.sv` ✅, **sıradaki: LS kestirim + lineer interpolasyon**, sonra ZF eşitleyici (1/|H|² için reciprocal LUT veya Newton) | 🔄 |
| 3 | cocotb doğrulama, golden modele bit-exact, GitHub Actions CI | 🔄 başladı (`tb/test_front.py`) |
| 4 | KR260 entegrasyonu: AXI-Stream + DMA, PYNQ, donanımda BER | ⏳ |
| 5 | Kaynak/timing raporu, demo video, final README | ⏳ |

Kurallar:
- Golden model tek doğruluk kaynağıdır. Testler parametreleri (`N_FFT`, `PILOT_IDX` …) doğrudan modelden okur.
- Her yeni RTL modülü: cocotb testi + rastgele valid boşlukları + rastgele backpressure + **mutation check** (RTL'yi bilerek bozup testin patladığını doğrula, sonra geri al).
- Testleri çalıştır: `cd kr260-ofdm && python tb/test_front.py` (Icarus Verilog + `pip install -r requirements.txt`).

### Sonraki projeler (plan)
- 5 aşamalı pipeline'lı RV32I çekirdeği + cocotb testleri (computer architecture kanıtı), OFDM bittikten sonra.

## Commit
Commit mesajları İngilizce, kısa ve açıklayıcı.
