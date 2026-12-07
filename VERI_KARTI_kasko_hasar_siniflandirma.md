# Türkiye Kasko Poliçeleri: Hasar Durumu (Sentetik Veri)

> ⚠️ **BU VERİ SETİ SENTETİKTİR (SİMÜLASYON).** Tüm satırlar `veri_uretici.py` tarafından sabit seed (42) ile üretilmiştir. Hiçbir sigorta şirketinin, poliçe sahibinin ya da hasar dosyasının verisi **değildir**. Değişkenler arası ilişkiler kasko sigortacılığında bilinen mekanizmaları *taklit eder*, ancak katsayılar kalibre edilmemiştir.

## 1. Problem tanımı
Kasko primi kabaca **hasar sıklığı × hasar şiddeti** ile belirlenir. Bu veri setinde görev, bir poliçenin poliçe yılı içindeki **hasar durumunu** sürücü, araç, kullanım ve poliçe bilgilerinden tahmin etmektir. Hedef hem sıklığı (hasar oldu mu?) hem şiddeti (olduysa büyük mü?) birlikte taşır.

- **Görev:** Çok sınıflı sınıflandırma
- **Hedef:** `hasar_durumu` ∈ {`Hasarsız`, `Küçük hasar`, `Büyük hasar`}
- **Önerilen birincil ölçüt:** F1-macro (sınıflar dengesiz)

## 2. Veri nasıl üretildi?
1. Sürücü, araç ve poliçe değişkenleri birbirine bağlı üretildi. Örneğin ehliyet süresi yaşa bağlı; hasarsızlık kademesi deneyimle artıp geçmiş hasarla düşüyor; ticari kullanım hafif ticari araçlarda yoğun ve yıllık km'yi artırıyor.
2. İki gizli skor hesaplandı:
   - **Sıklık skoru:** zayıf doğrusal etkiler (log km, hasarsızlık kademesi, geçmiş hasar, il, otopark, teminat, muafiyet) + **eşikler** (25 yaş altı, 72 yaş üstü, 2 yıldan az ehliyet, 30.000 km üstü, sıfır kademe) + **etkileşimler** (genç sürücü × 160+ HP, ticari × İstanbul, sokakta park × büyükşehir) + gürültü N(0; 0,4)
   - **Şiddet skoru:** araç değeri, motor gücü, araç yaşı, 40.000+ km, genç × güçlü araç, premium segment, teminat tipi, kış koşulları olan iller + gürültü N(0; 0,4)
3. Sıklık skorunun en üst %32'si "hasarlı" sayıldı. Hasarlıların şiddet skoru en yüksek %38'i "Büyük hasar", geri kalanı "Küçük hasar" oldu.
4. Hedef hesaplandıktan **sonra** aykırı değerler (giriş hataları) ve rastgele eksik değerler (MCAR) eklendi.

**Veri sızıntısı yok:** Prim tutarı, hasar ihbar bilgisi gibi hedefi ele veren sütunlar bilerek konmamıştır. **Cinsiyet** değişkeni, fiyatlamada ayrımcılık tartışmaları nedeniyle bilerek kullanılmamıştır.

## 3. Boyut
**8.000 satır × 21 sütun** (1 ID + 1 tarih + 18 özellik + 1 hedef)

## 4. Değişken sözlüğü
| Sütun | Tür | Açıklama | Birim / Değerler | Eksik |
|---|---|---|---|---|
| `police_no` | ID | Poliçe numarası (modelde **kullanılmamalı**) | KS-xxxxxx | – |
| `police_baslangic_tarihi` | Tarih | Poliçe başlangıcı | 2022–2024 | – |
| `il` | Kategorik | Poliçenin ili | 12 il | – |
| `surucu_yasi` | Sayısal | Sürücü yaşı (aykırı değerler var) | yıl | – |
| `ehliyet_suresi_yil` | Sayısal | Ehliyet süresi | yıl | %3,0 |
| `gecmis_hasar_sayisi_3yil` | Sayısal (sayım) | Son 3 yıldaki hasar sayısı | adet | – |
| `hasarsizlik_kademesi` | Sayısal (sıralı) | Hasarsızlık indirimi kademesi | 0–7 | – |
| `arac_segmenti` | Kategorik | Araç segmenti | Ekonomi / Orta / Premium / Hafif ticari | – |
| `arac_yasi` | Sayısal | Araç yaşı | yıl | – |
| `arac_degeri_tl` | Sayısal | Kasko değeri (aykırı değerler var) | TL | – |
| `motor_gucu_hp` | Sayısal | Motor gücü | HP | %2,5 |
| `yakit_tipi` | Kategorik | Yakıt tipi | Benzin / Dizel / LPG / Hibrit / Elektrik | – |
| `vites` | Kategorik | Vites tipi | Manuel / Otomatik | – |
| `kullanim_amaci` | Kategorik | Kullanım amacı | Özel / Ticari | – |
| `yillik_km` | Sayısal | Beyan edilen yıllık km (aykırı değerler var) | km | %4,0 |
| `otopark` | Kategorik | Gece park yeri | Kapalı otopark / Açık otopark / Sokak | %5,0 |
| `teminat_tipi` | Kategorik | Teminat kapsamı | Dar / Genişletilmiş / Tam | – |
| `muafiyet_tl` | Sayısal | Muafiyet tutarı | 0 / 5.000 / 10.000 / 20.000 TL | – |
| `odeme_sekli` | Kategorik | Prim ödeme şekli | Peşin / Taksitli | – |
| `satis_kanali` | Kategorik | Satış kanalı | Acente / Banka / Online | %2,0 |
| **`hasar_durumu`** | **Hedef** | Poliçe yılındaki hasar durumu | Hasarsız / Küçük hasar / Büyük hasar | – |

## 5. Hedef dağılımı
| Sınıf | Adet | Oran |
|---|---|---|
| Hasarsız | 5.440 | %68,0 |
| Küçük hasar | 1.587 | %19,8 |
| Büyük hasar | 973 | %12,2 |

## 6. Zorluk (üretim sonrası doğrulama, 5 katlı tabakalı CV, F1-macro)
| Model | F1-macro |
|---|---|
| LogisticRegression | 0,653 ± 0,015 |
| RandomForest | 0,700 ± 0,006 |
| HistGradientBoosting | 0,735 ± 0,014 |

## 7. Bu değişkenler gerçekte nereden toplanabilir?
- **Sigorta şirketinin poliçe sistemi:** teminat, muafiyet, ödeme şekli, satış kanalı, hasarsızlık kademesi
- **SBM (Sigorta Bilgi ve Gözetim Merkezi):** geçmiş hasar kayıtları ve hasarsızlık indirimi bilgisi
- **TSB kasko değer listesi:** araç değeri
- **Ruhsat ve araç bilgileri:** segment, yaş, motor gücü, yakıt, vites
- **Poliçe başvuru formu:** yıllık km, otopark, kullanım amacı, sürücü bilgileri

## 8. Lisans önerisi
Veri için **CC BY 4.0**, üretici kod için **MIT**. Veri sentetik olduğu için kişisel veri yoktur.

## 9. Tekrar üretme
```bash
python veri_uretici.py --seed 42 --out .
```
