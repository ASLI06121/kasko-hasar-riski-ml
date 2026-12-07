# Türkiye Kasko Hasar Dosyaları: Hasar Tutarı (Sentetik Veri)

> ⚠️ **BU VERİ SETİ SENTETİKTİR (SİMÜLASYON).** Tüm satırlar `veri_uretici.py` tarafından sabit seed (42) ile üretilmiştir. Hiçbir sigorta şirketinin hasar dosyası **değildir**. Hasar tutarı fonksiyonu gerçek mekanizmaları *taklit eder*, ancak kalibre edilmemiştir.

## 1. Problem tanımı
Aktüeryada **hasar şiddeti (severity)** modeli, bir hasar gerçekleştiğinde ne kadar ödeme yapılacağını tahmin eder. Bu veri setinde görev, bir kasko hasar dosyasının **tutarını** araç, kaza ve onarım bilgilerinden tahmin etmektir.

- **Görev:** Regresyon
- **Hedef:** `hasar_tutari_tl` (2025 fiyatlarıyla, TÜFE düzeltmeli, TL)
- **Grup yapısı:** `il` (12 il). GroupKFold ile "yeni ile genelleme" test edilebilir.
- **Zaman boyutu:** `hasar_tarihi` (2021–2025). Dosya tarihe göre sıralıdır, bu yüzden TimeSeriesSplit doğrudan uygulanabilir.
- **Önerilen birincil ölçüt:** R² (yardımcı ölçütler: MAE, RMSE, MedAE)

## 2. Veri nasıl üretildi?
Tutar log ölçekte toplanıp üstel fonksiyonla TL'ye çevrildi. Bu yüzden dağılım sigortacılıkta olduğu gibi **sağa çarpıktır** (çarpıklık ≈ 4,6).

| Bileşen | Mekanizma |
|---|---|
| Araç değeri | log-doğrusal: değerli araçta parça ve işçilik pahalı |
| Hasar türü ve bölgesi | Çarpışma ve çoklu bölge pahalı; cam ve park hasarı ucuz |
| Çarpışma hızı | **Eşik:** 50 km/s üstünde etki sertleşir |
| Hava yastığı | Açıldıysa tutar belirgin artar |
| Servis ve parça | Yetkili servis ve orijinal parça daha pahalı |
| **Etkileşimler** | Premium × yetkili servis; elektrikli/hibrit × ön hasar (batarya/sensör); gece × kırsal yol |
| Diğer | İl fiyat farkları, eski araçta ekonomik onarım, hafif reel fiyat trendi |
| Gürültü | log ölçekte N(0; 0,28) |
| Sınır | Tutar en fazla araç değerinin %75'i (kabaca pert sınırı) |

Hedef hesaplandıktan **sonra** aykırı değerler ve rastgele eksik değerler eklendi.

**Veri sızıntısı yok:** Ödenen tutar, pert kararı, rücu gibi hasar sonrasında ortaya çıkan bilgiler bilerek konmamıştır.

## 3. Boyut
**6.000 satır × 19 sütun** (1 ID + 1 tarih + 16 özellik + 1 hedef)

## 4. Değişken sözlüğü
| Sütun | Tür | Açıklama | Birim / Değerler | Eksik |
|---|---|---|---|---|
| `hasar_dosya_no` | ID | Hasar dosyası numarası (modelde **kullanılmamalı**) | HD-xxxxxx | – |
| `hasar_tarihi` | Tarih | Hasar tarihi | 2021–2025 | – |
| `il` | Kategorik (grup) | Hasarın gerçekleştiği il | 12 il | – |
| `arac_segmenti` | Kategorik | Araç segmenti | Ekonomi / Orta / Premium / Hafif ticari | – |
| `arac_yasi` | Sayısal | Araç yaşı | yıl | – |
| `arac_degeri_tl` | Sayısal | Kasko değeri (aykırı değerler var) | TL | – |
| `motor_gucu_hp` | Sayısal | Motor gücü | HP | %3,0 |
| `yakit_tipi` | Kategorik | Yakıt tipi | 5 tip | – |
| `surucu_yasi` | Sayısal | Sürücü yaşı (aykırı değerler var) | yıl | %2,0 |
| `hasar_turu` | Kategorik | Hasar türü | Çarpışma / Park hasarı / Cam kırılması / Doğal afet / Hırsızlık (parça) | – |
| `yol_tipi` | Kategorik | Kazanın olduğu yol | Şehir içi / Otoyol / Kırsal yol | – |
| `tahmini_carpisma_hizi_kmh` | Sayısal | Ekspertiz tahmini çarpışma hızı (aykırı değerler var) | km/s | %4,0 |
| `hasar_bolgesi` | Kategorik | Araçtaki hasar bölgesi | Ön / Arka / Yan / Çoklu bölge / Cam | – |
| `hava_yastigi_acildi` | Kategorik | Hava yastığı açıldı mı | Evet / Hayır | – |
| `gece_kazasi` | Kategorik | Gece mi oldu | Evet / Hayır | %5,0 |
| `servis_tipi` | Kategorik | Onarım yeri | Yetkili servis / Özel servis | %2,5 |
| `parca_tipi` | Kategorik | Parça tipi | Orijinal / Eşdeğer | – |
| `muafiyet_tl` | Sayısal | Poliçe muafiyeti | TL | – |
| **`hasar_tutari_tl`** | **Hedef** | Hasar tutarı (2025 fiyatlarıyla) | TL | – |

## 5. Hedef dağılımı
| İstatistik | Değer (TL) |
|---|---|
| Ortalama | 88.439 |
| Standart sapma | 125.934 |
| Min / Q1 / Medyan / Q3 / Max | 2.540 / 25.000 / 48.660 / 92.575 / 1.876.110 |

İl başına 305 ile 1.391 arasında hasar dosyası vardır.

## 6. Zorluk (üretim sonrası doğrulama, 5 katlı karışık KFold, R²)
| Model | R² |
|---|---|
| Ridge | 0,625 ± 0,020 |
| RandomForest | 0,810 ± 0,016 |
| HistGradientBoosting | 0,826 ± 0,016 |

## 7. Bu değişkenler gerçekte nereden toplanabilir?
- **Hasar ihbar ve ekspertiz raporları:** hasar türü, bölgesi, tahmini hız, hava yastığı, yol tipi
- **Anlaşmalı servis ağı ve parça kayıtları:** servis tipi, parça tipi
- **TSB kasko değer listesi ve ruhsat:** araç değeri, segment, yaş, motor gücü
- **TÜİK TÜFE:** enflasyon düzeltmesi
- **Poliçe sistemi:** muafiyet

## 8. Lisans önerisi
Veri için **CC BY 4.0**, üretici kod için **MIT**.

## 9. Tekrar üretme
```bash
python veri_uretici.py --seed 42 --out .
```
