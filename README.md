# EEE311 Analog Fonksiyon Üreteci

Kare, üçgen ve sinüs dalgası üreten, tamamen analog parçalarla (op-amp, diyot, zener) kurulmuş bir fonksiyon üreteci.

| Özellik | Değer |
|---|---|
| Frekans | 100 Hz – 100 kHz (3 kademe + pot) |
| Genlik | 50 mVpp – 5 Vpp (×1 / ×0.1 kademe + pot) |
| Çıkış direnci | 100 Ω |
| Besleme | ±12 V |
| Sinüs THD | %1.3 (1 kHz), %6.8 (100 kHz) |

## Bloklar
1. **Kare + üçgen:** U1 (LM318) Schmitt tetikleyici + zener sınırlayıcı (2× 1N750), U2A (TL084) entegratör.
2. **Frekans ayarı:** Rmin 4.7k + RV1 100k pot, SW1 ile C1/C2/C3 (56n / 5.6n / 560p).
3. **Sinüs:** Rs1 + RV3 trimpot + Rp bölücü, 1N4148 diyot çifti, U2B (×5.7).
4. **Çıkış:** U2D kare tamponu, SW2 dalga seçici, RV2 genlik potu, SW3 ×1/×0.1, U2C (×1.22), Rout 100 Ω.

f = R2 / (4 · R1 · (Rmin + RV1) · C)

## PCB
- 130 × 95 mm, 2 katman, tamamen delikli (THT) parçalar, 4× M3 montaj deliği
- Yollar Freerouting v2.6.0 ile otomatik çizildi (0.4 mm hat, 4 via); alt katmanda GND bakır alanı
- KiCad DRC: 0 hata, 0 bağlanmamış pad; şema ile birebir eşleşiyor

![PCB](docs/pcb_3d_ust.png)

## Klasörler
- `fonksiyon_ureteci.kicad_sch` / `.kicad_pcb`: KiCad 10 şeması ve PCB
- `fonksiyon_ureteci_gerber.zip` ve `gerber/`: üretici için Gerber ve delik dosyaları
- `ltspice/`: LTspice simülasyonu (gerçek parça modelleriyle)
- `docs/`: şemanın PDF'i, PCB görüntüleri, malzeme listesi (CSV)
- `scripts/`: şemayı ve PCB'yi üreten Python betikleri

## Anahtarlar (DIP switch)
| Anahtar | Tip | Kullanım |
|---|---|---|
| SW1 KADEME | 4'lü DIP | Sadece biri ON: 1 = 56n (90 Hz–2 kHz), 2 = 5.6n (0.9–20 kHz), 3 = 560p (9–137 kHz) |
| SW2 DALGA | 4'lü DIP | Sadece biri ON: 1 = kare, 2 = üçgen, 3 = sinüs |
| SW3 GENLİK | 2'li DIP | 1 = ×1, 2 = ×0.1 |

Rw1–Rw3 (470 Ω), SW2'de yanlışlıkla iki anahtar birden açılırsa op-amp çıkışlarını korur.

## Notlar
- 560 pF kapasitör NP0/C0G seramik, 56 nF ve 5.6 nF kapasitörler film (MKT) olmalı.
- Test yükü (10 kΩ ∥ 100 pF) kartta yok; ölçüm sırasında çıkışa (J2) dışarıdan bağlanır.
