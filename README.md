# 🚗 Kasko Sigortası: Hasar Riski ve Hasar Tutarı
### Sentetik veriyle uçtan uca sınıflandırma ve regresyon (aktüeryal sıklık × şiddet yaklaşımı)

> ⚠️ **Bu projedeki tüm veriler SENTETİKTİR (simülasyon).** Veriler `veri_uretici.py` ile sabit seed (42) kullanılarak üretilmiştir. Hiçbir sigorta şirketinin, poliçe sahibinin ya da hasar dosyasının verisi değildir. Değişkenler arası ilişkiler; genç ve deneyimsiz sürücü riski, yıllık km, hasarsızlık kademesi, premium araç onarım maliyeti, hava yastığı ve yetkili servis farkı gibi kasko sigortacılığında bilinen mekanizmaları *taklit eder*. Katsayılar kalibre edilmemiştir.

**Aktüeryal çerçeve:** Kasko primi kabaca *hasar sıklığı × hasar şiddeti* ile belirlenir. Bu proje iki parçayı ayrı ayrı modeller:

| Görev | Veri | Hedef | Aktüeryal karşılığı | Satır |
|---|---|---|---|---|
| **Sınıflandırma** | `kasko_hasar_siniflandirma.csv` | `hasar_durumu`: Hasarsız / Küçük hasar / Büyük hasar | Sıklık (+ şiddet sınıfı) | 8.000 poliçe |
| **Regresyon** | `kasko_hasar_tutari_tahmin.csv` | `hasar_tutari_tl`: hasar tutarı (2025 fiyatlarıyla TL). Grup: il, zaman: 2021–2025 | Şiddet (severity) | 6.000 hasar dosyası |

---

## 📁 Dosyalar
```
├── README.md
├── veri_uretici.py                                ← sentetik veri üretici (seed'li, yorumlu)
├── zorluk_testi.py                                ← verinin zorluk seviyesini doğrulayan hızlı test
├── veri/
│   ├── kasko_hasar_siniflandirma.csv
│   ├── kasko_hasar_tutari_tahmin.csv
│   └── zorluk_testi_sonuc.txt
├── VERI_KARTI_kasko_hasar_siniflandirma.md        ← Kaggle veri kartı
├── VERI_KARTI_kasko_hasar_tutari_tahmin.md        ← Kaggle veri kartı
├── notebooks/
│   ├── 01_kasko_hasar_siniflandirma.ipynb
│   └── 02_kasko_hasar_tutari_regresyon.ipynb
└── ornek_ciktilar/KAGGLE/                         ← Kaggle tam çalıştırma çıktıları
    ├── ciktilar_siniflandirma.zip
    └── ciktilar_regresyon.zip
```
Notebook'lar çalışınca tüm tablo ve grafikleri, `summary.json`, `00_MANIFEST.md` ve rapor için hazır `REPORT_PROMPT.md` dosyasını tek bir ZIP'te toplar. Eğitilmiş model ZIP'in dışına kaydedilir.

---

## 🚀 Kaggle'da çalıştırma (Konya projesiyle aynı adımlar)
1. **Datasets → New Dataset:** iki CSV'yi yükle. Açıklama kısmına veri kartlarının içeriğini yapıştır, lisans olarak CC BY 4.0 seç.
2. Veri setinin sayfasında **Code → New Notebook**, ardından **File → Import Notebook** ile notebook'u yükle.
3. **Save Version → Save & Run All (Commit)**. Tam çalıştırma Kaggle CPU'sunda yaklaşık 25 dk (sınıflandırma) ve 15 dk (regresyon) sürdü. Kaggle aynı anda tek arka plan çalıştırmasına izin verdiği için notebook'ları sırayla çalıştırın.
4. Versiyon sayfasında **Output** sekmesinden `ciktilar_*.zip` dosyasını **⬇** simgesiyle indir.

---

## 🔁 Tekrar üretilebilirlik
```bash
python veri_uretici.py --seed 42 --out veri/
python zorluk_testi.py veri
```

---

## 📊 Sonuçlar
### Zorluk doğrulaması (`zorluk_testi.py`, veri üretiminden hemen sonra, 5 katlı CV)
| Görev | Doğrusal model | RandomForest | HistGradientBoosting |
|---|---|---|---|
| Sınıflandırma (F1-macro) | LogReg 0,653 | 0,700 | 0,735 |
| Regresyon (R²) | Ridge 0,625 | 0,810 | 0,826 |

### Kaggle tam çalıştırma
Ortam: Kaggle, Python 3.13, scikit-learn 1.6.1, XGBoost + LightGBM + CatBoost dahil, `FAST_MODE=False`, 5 katlı CV. Bütün sayılar `ornek_ciktilar/KAGGLE/` içindeki `summary.json` ve CSV'lerden alınmıştır.

#### Sınıflandırma: hasar durumu (18 model)
**Nihai model: CatBoost (ayarlı)**. CV F1-macro 0,743; seçim CV skoruna göre yapıldı.

| Test ölçütü | Değer |
|---|---|
| **F1-macro** / F1-weighted | **0,746** / 0,830 |
| Accuracy / Balanced accuracy | 0,837 / 0,718 |
| Cohen κ / MCC | 0,641 / 0,646 |
| ROC-AUC (OvR macro) / Log loss | 0,934 / 0,396 |

| Sınıf | Precision | Recall | F1 |
|---|---|---|---|
| Hasarsız | 0,873 | 0,946 | 0,908 |
| Küçük hasar | 0,726 | 0,609 | 0,662 |
| Büyük hasar | 0,755 | 0,600 | 0,669 |

- **CV sıralaması (F1-macro):** CatBoost 0,742 › XGBoost 0,737 › GradientBoosting 0,736 › LightGBM 0,728 › HistGB 0,724 › … › LogisticRegression 0,647 › … › Dummy 0,270.
- **Friedman testi:** χ² = 82,4, p ≈ 1,4·10⁻¹⁰.
- **En önemli değişkenler (permütasyon):** yıllık km, il, otopark, motor gücü, araç değeri.
- **Fiyatlama açısından kritik bulgu:** Hataların %40'ı küçük hasarlı poliçeleri "Hasarsız" sanmaktan geliyor. Büyük hasarlı poliçelerin 46'sı (%24) da "Hasarsız" tahmin edildi. Bu, riskin düşük fiyatlanması anlamına gelir; eşik ayarı ya da maliyet duyarlı öğrenme ile azaltılabilir.

#### Regresyon: hasar tutarı (19 model)
**Nihai model: CatBoost (ayarlı)**. CV R² 0,858.

| Test ölçütü | Değer |
|---|---|
| **R²** / düzeltilmiş R² | **0,816** / 0,808 |
| MAE / RMSE / MedAE | 23.308 TL / 56.076 TL / 9.872 TL |
| MAPE / sMAPE | %30,6 / %28,0 |

- **CV sıralaması (R²):** CatBoost 0,858 › XGBoost 0,847 › GradientBoosting 0,837 › LightGBM 0,828 › HistGB 0,820 › RandomForest 0,802 › … › Ridge 0,623 › … › Dummy −0,002 › **SVR −0,099**.
- **En önemli değişkenler:** tahmini çarpışma hızı, hava yastığı, araç değeri, hasar türü, hasar bölgesi.
- **MedAE (9.872 TL) ile RMSE (56.076 TL) arasındaki büyük fark:** Tipik bir dosyada hata küçük, ama birkaç büyük hasarda hata çok büyük. Sağa çarpık hasar dağılımının tipik sonucu.
- **SVR neden negatif R² aldı?** Hedef ölçeklenmeden (TL cinsinden, 2.500–1,9 milyon aralığında) verildiği için SVR'nin varsayılan `epsilon` ve `C` değerleri anlamsız kaldı. Hedefi log'a çevirmek ya da ölçeklemek gerekir; notebook'taki tartışma sorularından biri bu.

**Doğrulama stratejisi deneyi (HistGB, R²):**

| Strateji | R² |
|---|---|
| Rastgele KFold (shuffle=True) | 0,820 |
| KFold (shuffle=False, zaman blokları) | 0,827 |
| **TimeSeriesSplit** (geçmişle eğit, gelecekte test et) | **0,800** |
| **GroupKFold** (görülmemiş il) | **0,809** |

> Konya projesinin aksine burada yeni ile ve gelecek döneme genelleme kaybı küçük (~0,01–0,02). Tutarlar enflasyona göre düzeltildiği ve il etkileri onarım maliyetinin küçük bir parçası olduğu için model yer ve zamandan büyük ölçüde bağımsız öğreniyor.

---

## 🧭 Notebook içeriği
1. **CONFIG** (dosya, hedef, atılacak sütunlar, tarih ve grup sütunları, seed, test oranı, CV kat sayısı, birincil ölçüt, FAST_MODE)
2. `/kaggle/input` altında CSV'yi otomatik bulma
3. **EDA:** değişken özeti, eksik değerler, dağılımlar, hedef dağılımı, Spearman korelasyonu, Cramér's V ve η², etkileşim ısı haritası, zaman ve grup yapısı
4. **Ön işleme:** `Pipeline` + `ColumnTransformer` ve sızıntı deneyi
5. **Bölme stratejileri:** hold-out, stratified, KFold, Repeated KFold, ShuffleSplit, 10 seed etkisi, test oranı etkisi. Regresyonda ayrıca `shuffle=False`, **GroupKFold (il)** ve **TimeSeriesSplit**
6. **15+ model** (Dummy, GLM benzeri doğrusal modeller, NB/LDA/QDA, KNN, DT, RF, ET, AdaBoost, GB, HistGB, SVM/SVR, MLP, XGBoost, LightGBM, CatBoost)
7. Aynı CV katlarında çoklu ölçüt ve süre, **Friedman** ve **eşleştirilmiş t-testi** (Nadeau–Bengio düzeltmeli)
8. Eğitim ve test karşılaştırmasıyla aşırı öğrenme kontrolü
9. **Hiperparametre ayarı:** validation curve, GridSearchCV, en iyi 3 model için RandomizedSearchCV
10. **Nihai model CV skoruna göre seçilir.** Tüm sınıflandırma ve regresyon ölçütleri, ROC/PR eğrileri, artık analizi, öğrenme eğrisi
11. Permütasyon önemi, model önemi, hata analizi (il, yıl, hasar türü, segment)
12. ZIP paketleme · 13. Tartışma soruları (saf risk primi, Gamma/Tweedie GLM, IBNR, fiyatlamada adalet)

## 📜 Lisans
Veri: **CC BY 4.0** · Kod: **MIT**
