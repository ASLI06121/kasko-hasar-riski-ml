# -*- coding: utf-8 -*-
"""
veri_uretici.py
===============================================================================
Türkiye Kasko Sigortası – Hasar Riski ve Hasar Tutarı  |  SENTETİK (SİMÜLASYON) VERİ
===============================================================================

ÖNEMLİ: Bu dosyanın ürettiği veriler GERÇEK DEĞİLDİR. Hiçbir sigorta şirketinin,
poliçe sahibinin ya da hasar dosyasının verisi değildir. Değişkenler arası ilişkiler
kasko sigortacılığında bilinen mekanizmaları TAKLİT eder (genç/deneyimsiz sürücü
riski, yıllık km ile maruziyet, hasarsızlık kademesi, ticari kullanım, büyükşehir
trafiği, premium araçların yüksek parça/işçilik maliyeti, hava yastığı açılması,
yetkili servis ve orijinal parça farkı vb.). Katsayılar kalibre EDİLMEMİŞTİR.

Aktüeryal çerçeve: Prim = Hasar SIKLIĞI x Hasar ŞİDDETİ. Bu proje ikisini ayrı ele alır:
  1) kasko_hasar_siniflandirma.csv  -> SINIFLANDIRMA (poliçe bazında, sıklık + şiddet sınıfı)
       Y = hasar_durumu  {Hasarsız, Küçük hasar, Büyük hasar}
  2) kasko_hasar_tutari_tahmin.csv  -> TAHMİN / regresyon (hasar dosyası bazında, şiddet)
       Y = hasar_tutari_tl  (2025 fiyatlarıyla, TÜFE düzeltmeli, TL)
       Grup yapısı: il  |  Zaman boyutu: hasar_tarihi (2021–2025)

Hedefler: doğrusal etkiler + eşik etkileri + etkileşimler + rastgele gürültü.

Kullanım:
    python veri_uretici.py                 # seed=42, ./ klasörüne yazar
    python veri_uretici.py --seed 7 --out veri/
"""
import argparse
import os

import numpy as np
import pandas as pd

VARSAYILAN_SEED = 42
N_SINIF = 8000
N_REG = 6000

ILLER = ["İstanbul", "Ankara", "İzmir", "Bursa", "Antalya", "Kocaeli",
         "Konya", "Adana", "Gaziantep", "Kayseri", "Trabzon", "Erzurum"]
IL_OLASILIK = np.array([0.24, 0.12, 0.10, 0.07, 0.07, 0.06, 0.06, 0.06, 0.06, 0.05, 0.05, 0.06])
IL_OLASILIK = IL_OLASILIK / IL_OLASILIK.sum()
# Gizli il etkileri (senaryo gereği): trafik yoğunluğu -> sıklık, işçilik/parça fiyatı -> şiddet
IL_SIKLIK = {"İstanbul": 0.55, "Ankara": 0.25, "İzmir": 0.30, "Bursa": 0.15, "Antalya": 0.20,
             "Kocaeli": 0.25, "Konya": -0.15, "Adana": 0.10, "Gaziantep": 0.05, "Kayseri": -0.20,
             "Trabzon": -0.10, "Erzurum": -0.30}
IL_SIDDET = {"İstanbul": 0.12, "Ankara": 0.06, "İzmir": 0.08, "Bursa": 0.02, "Antalya": 0.05,
             "Kocaeli": 0.03, "Konya": -0.06, "Adana": -0.02, "Gaziantep": -0.05, "Kayseri": -0.07,
             "Trabzon": -0.04, "Erzurum": 0.04}

SEGMENTLER = ["Ekonomi", "Orta", "Premium", "Hafif ticari"]
SEG_DEGER = {"Ekonomi": 900_000, "Orta": 1_500_000, "Premium": 3_500_000, "Hafif ticari": 1_300_000}
SEG_HP = {"Ekonomi": 95, "Orta": 130, "Premium": 220, "Hafif ticari": 110}


def _std(x):
    x = np.asarray(x, dtype=float)
    return (x - np.nanmean(x)) / np.nanstd(x)


def _eksik_ekle(df, sutun, oran, rng):
    idx = rng.choice(df.index, size=int(round(len(df) * oran)), replace=False)
    df.loc[idx, sutun] = np.nan


def _arac_bilgileri(n, rng):
    """Segment, yaş, değer, motor gücü, yakıt, vites – birbirine bağlı üretilir."""
    seg = rng.choice(SEGMENTLER, n, p=[0.38, 0.32, 0.14, 0.16])
    yas = np.clip(rng.gamma(2.0, 3.2, n).round(), 0, 25).astype(int)
    deger = (pd.Series(seg).map(SEG_DEGER).to_numpy() * np.exp(-0.085 * yas)
             * rng.lognormal(0, 0.25, n)).round(-3)
    hp = np.clip(pd.Series(seg).map(SEG_HP).to_numpy() * rng.lognormal(0, 0.18, n), 60, 450).round()
    yakit = rng.choice(["Benzin", "Dizel", "LPG", "Hibrit", "Elektrik"], n, p=[0.42, 0.36, 0.10, 0.08, 0.04])
    vites = np.where(rng.random(n) < 0.35 + 0.4 * (seg == "Premium") - 0.15 * (yas > 10), "Otomatik", "Manuel")
    return seg, yas, deger, hp, yakit, vites


# =============================================================================
# 1) SINIFLANDIRMA: POLİÇE BAZINDA HASAR DURUMU
# =============================================================================
def uret_siniflandirma(n=N_SINIF, seed=VARSAYILAN_SEED, gurultu_s=0.40, gurultu_d=0.40):
    rng = np.random.default_rng(seed)
    df = pd.DataFrame()
    df["police_no"] = [f"KS-{i:06d}" for i in rng.permutation(n) + 300000]
    bas = pd.to_datetime("2022-01-01") + pd.to_timedelta(rng.integers(0, 365 * 3, n), unit="D")
    df["police_baslangic_tarihi"] = bas
    df["il"] = rng.choice(ILLER, n, p=IL_OLASILIK)

    # --- Sürücü ---
    yas = np.clip(rng.normal(42, 13, n), 18, 82).round().astype(int)
    df["surucu_yasi"] = yas
    df["ehliyet_suresi_yil"] = np.clip(np.round((yas - 18) * rng.uniform(0.55, 1.0, n)), 0, 60).astype(int)
    df["gecmis_hasar_sayisi_3yil"] = rng.poisson(0.35 + 0.25 * (yas < 25), n)
    # Hasarsızlık kademesi (0–7): deneyim arttıkça yükselir, geçmiş hasar düşürür
    kad = np.clip(np.round(df["ehliyet_suresi_yil"] / 3 - 1.5 * df["gecmis_hasar_sayisi_3yil"]
                           + rng.normal(0, 1.0, n)), 0, 7).astype(int)
    df["hasarsizlik_kademesi"] = kad

    # --- Araç ---
    seg, ayas, deger, hp, yakit, vites = _arac_bilgileri(n, rng)
    df["arac_segmenti"] = seg
    df["arac_yasi"] = ayas
    df["arac_degeri_tl"] = deger
    df["motor_gucu_hp"] = hp
    df["yakit_tipi"] = yakit
    df["vites"] = vites

    # --- Kullanım ve poliçe ---
    ticari_p = np.where(seg == "Hafif ticari", 0.75, 0.08)
    df["kullanim_amaci"] = np.where(rng.random(n) < ticari_p, "Ticari", "Özel")
    df["yillik_km"] = np.clip(rng.lognormal(np.log(15000), 0.5, n) * np.where(df["kullanim_amaci"] == "Ticari", 2.0, 1.0),
                              2000, 120000).round(-2)
    df["otopark"] = rng.choice(["Kapalı otopark", "Açık otopark", "Sokak"], n, p=[0.35, 0.25, 0.40])
    df["teminat_tipi"] = rng.choice(["Dar", "Genişletilmiş", "Tam"], n, p=[0.20, 0.45, 0.35])
    df["muafiyet_tl"] = rng.choice([0, 5000, 10000, 20000], n, p=[0.45, 0.25, 0.20, 0.10])
    df["odeme_sekli"] = rng.choice(["Peşin", "Taksitli"], n, p=[0.35, 0.65])
    df["satis_kanali"] = rng.choice(["Acente", "Banka", "Online"], n, p=[0.55, 0.25, 0.20])

    # -------------------------------------------------------------------------
    # SIKLIK skoru (hasar olur mu?)
    # -------------------------------------------------------------------------
    km = np.log(df["yillik_km"])
    s = (
        0.20 * _std(km)                                         # doğrusal: maruziyet
        - 0.18 * _std(kad)                                      # doğrusal: hasarsızlık
        + 0.20 * df["gecmis_hasar_sayisi_3yil"]
        + df["il"].map(IL_SIKLIK)
        + df["otopark"].map({"Kapalı otopark": -0.15, "Açık otopark": 0.0, "Sokak": 0.20})
        + df["teminat_tipi"].map({"Dar": -0.35, "Genişletilmiş": 0.0, "Tam": 0.20})
        - 0.000012 * df["muafiyet_tl"]                          # yüksek muafiyet -> küçük hasar bildirilmez
        # eşik etkileri
        + 0.85 * (yas < 25) + 0.35 * (yas >= 72)                # genç / ileri yaş
        + 0.55 * (df["ehliyet_suresi_yil"] < 2)                 # acemi sürücü
        + 0.60 * (df["yillik_km"] > 30000)                      # yüksek km eşiği
        + 0.45 * (kad == 0)                                     # hiç indirimi yok
        # etkileşimler
        + 0.70 * ((yas < 27) & (hp > 160))                      # genç + güçlü araç
        + 0.55 * ((df["kullanim_amaci"] == "Ticari") & (df["il"] == "İstanbul"))
        + 0.35 * ((df["otopark"] == "Sokak") & df["il"].isin(["İstanbul", "Ankara", "İzmir"]))
    ).to_numpy(dtype=float) + rng.normal(0, gurultu_s, n)

    # ŞİDDET skoru (hasar olursa büyük mü?)
    d = (
        0.30 * _std(np.log(deger))
        + 0.25 * _std(hp)
        - 0.15 * _std(ayas)
        + 0.70 * (df["yillik_km"] > 40000)                      # otoyol / uzun yol
        + 0.55 * ((yas < 25) & (hp > 140))
        + 0.40 * (df["arac_segmenti"] == "Premium")
        + df["teminat_tipi"].map({"Dar": -0.5, "Genişletilmiş": 0.0, "Tam": 0.25})
        + 0.30 * (df["il"].isin(["Erzurum", "Trabzon", "Kayseri"]))   # kış koşulları
    ).to_numpy(dtype=float) + rng.normal(0, gurultu_d, n)

    hasarli = s > np.quantile(s, 0.68)                           # ~%32 hasar bildirimi
    esik_d = np.quantile(d[hasarli], 0.62)                       # hasarlıların ~%38'i büyük
    df["hasar_durumu"] = np.where(~hasarli, "Hasarsız", np.where(d > esik_d, "Büyük hasar", "Küçük hasar"))

    # --- Kusurlar ---
    ayk = rng.choice(n, 10, replace=False)
    df.loc[ayk[:4], "yillik_km"] = [950000, 880000, 1200000, 999999]      # fazladan sıfır
    df.loc[ayk[4:7], "surucu_yasi"] = [118, 105, 99]                        # giriş hatası
    df.loc[ayk[7:10], "arac_degeri_tl"] = [45_000_000, 38_000_000, 52_000_000]
    for sutun, oran in [("yillik_km", 0.04), ("ehliyet_suresi_yil", 0.03), ("otopark", 0.05),
                        ("motor_gucu_hp", 0.025), ("satis_kanali", 0.02)]:
        _eksik_ekle(df, sutun, oran, rng)

    df = df.sample(frac=1, random_state=seed).reset_index(drop=True)
    df["police_baslangic_tarihi"] = df["police_baslangic_tarihi"].dt.strftime("%Y-%m-%d")
    return df


# =============================================================================
# 2) REGRESYON: HASAR DOSYASI BAZINDA HASAR TUTARI
# =============================================================================
def uret_regresyon(n=N_REG, seed=VARSAYILAN_SEED, gurultu=0.28):
    rng = np.random.default_rng(seed + 1)
    df = pd.DataFrame()
    df["hasar_dosya_no"] = [f"HD-{i:06d}" for i in rng.permutation(n) + 500000]
    tarih = pd.to_datetime("2021-01-01") + pd.to_timedelta(np.sort(rng.integers(0, 365 * 5, n)), unit="D")
    df["hasar_tarihi"] = tarih
    df["il"] = rng.choice(ILLER, n, p=IL_OLASILIK)

    seg, ayas, deger, hp, yakit, vites = _arac_bilgileri(n, rng)
    df["arac_segmenti"] = seg
    df["arac_yasi"] = ayas
    df["arac_degeri_tl"] = deger
    df["motor_gucu_hp"] = hp
    df["yakit_tipi"] = yakit
    df["surucu_yasi"] = np.clip(rng.normal(41, 13, n), 18, 82).round().astype(int)

    df["hasar_turu"] = rng.choice(["Çarpışma", "Park hasarı", "Cam kırılması", "Doğal afet", "Hırsızlık (parça)"],
                                  n, p=[0.55, 0.18, 0.12, 0.07, 0.08])
    carp = df["hasar_turu"] == "Çarpışma"
    df["yol_tipi"] = np.where(carp, rng.choice(["Şehir içi", "Otoyol", "Kırsal yol"], n, p=[0.6, 0.25, 0.15]), "Şehir içi")
    hiz = np.where(df["yol_tipi"] == "Otoyol", rng.normal(85, 22, n),
                   np.where(df["yol_tipi"] == "Kırsal yol", rng.normal(65, 20, n), rng.normal(35, 14, n)))
    df["tahmini_carpisma_hizi_kmh"] = np.where(carp, np.clip(hiz, 5, 160), np.where(df["hasar_turu"] == "Park hasarı", 5, 0)).round()
    df["hasar_bolgesi"] = np.where(df["hasar_turu"] == "Cam kırılması", "Cam",
                                   rng.choice(["Ön", "Arka", "Yan", "Çoklu bölge"], n, p=[0.38, 0.27, 0.22, 0.13]))
    hava_p = 1 / (1 + np.exp(-(df["tahmini_carpisma_hizi_kmh"] - 55) / 8))
    df["hava_yastigi_acildi"] = np.where(carp & (rng.random(n) < hava_p) & df["hasar_bolgesi"].isin(["Ön", "Çoklu bölge"]), "Evet", "Hayır")
    df["gece_kazasi"] = np.where(rng.random(n) < 0.22, "Evet", "Hayır")
    df["servis_tipi"] = np.where(rng.random(n) < 0.45 + 0.35 * (ayas <= 3) - 0.2 * (ayas > 10), "Yetkili servis", "Özel servis")
    df["parca_tipi"] = np.where(rng.random(n) < np.where(df["servis_tipi"] == "Yetkili servis", 0.85, 0.35), "Orijinal", "Eşdeğer")
    df["muafiyet_tl"] = rng.choice([0, 5000, 10000, 20000], n, p=[0.45, 0.25, 0.20, 0.10])

    # -------------------------------------------------------------------------
    # HASAR TUTARI (log ölçekte toplanır, sonra exp)
    # -------------------------------------------------------------------------
    turu = df["hasar_turu"]
    log_y = (
        10.25
        + 0.45 * np.log(deger / 1_200_000)                                  # araç değeri (doğrusal, log)
        + turu.map({"Çarpışma": 0.35, "Park hasarı": -0.55, "Cam kırılması": -0.75,
                    "Doğal afet": 0.30, "Hırsızlık (parça)": 0.05}).to_numpy()
        + df["hasar_bolgesi"].map({"Ön": 0.15, "Arka": 0.0, "Yan": 0.05, "Çoklu bölge": 0.45, "Cam": 0.0}).to_numpy()
        + df["il"].map(IL_SIDDET).to_numpy()
        # eşik: hızın etkisi 50 km/s üstünde sertleşir
        + 0.004 * df["tahmini_carpisma_hizi_kmh"] + 0.018 * np.clip(df["tahmini_carpisma_hizi_kmh"] - 50, 0, None)
        + 0.55 * (df["hava_yastigi_acildi"] == "Evet")
        + 0.22 * (df["servis_tipi"] == "Yetkili servis")
        + 0.18 * (df["parca_tipi"] == "Orijinal")
        # etkileşimler
        + 0.30 * ((df["arac_segmenti"] == "Premium") & (df["servis_tipi"] == "Yetkili servis"))
        + 0.35 * ((df["yakit_tipi"].isin(["Elektrik", "Hibrit"])) & df["hasar_bolgesi"].isin(["Ön", "Çoklu bölge"]))  # batarya/sensör
        + 0.25 * ((df["gece_kazasi"] == "Evet") & (df["yol_tipi"] == "Kırsal yol"))
        - 0.10 * np.clip(ayas - 12, 0, None) / 5                              # eski araç: ekonomik onarım
        + 0.02 * (tarih.year - 2021)                                         # reel parça fiyatı artışı (hafif)
    )
    log_y = log_y + rng.normal(0, gurultu, n)
    tutar = np.exp(log_y)
    tutar = np.minimum(tutar, deger * 0.75)                                   # pert sınırı (kabaca)
    df["hasar_tutari_tl"] = np.maximum(tutar - 0 * df["muafiyet_tl"], 1500).round(-1)

    ayk = rng.choice(n, 9, replace=False)
    df.loc[ayk[:3], "arac_degeri_tl"] = [61_000_000, 48_500_000, 72_000_000]
    df.loc[ayk[3:6], "tahmini_carpisma_hizi_kmh"] = [420, 390, 510]
    df.loc[ayk[6:9], "surucu_yasi"] = [121, 7, 110]
    for sutun, oran in [("motor_gucu_hp", 0.03), ("tahmini_carpisma_hizi_kmh", 0.04), ("servis_tipi", 0.025),
                        ("gece_kazasi", 0.05), ("surucu_yasi", 0.02)]:
        _eksik_ekle(df, sutun, oran, rng)

    df["hasar_tarihi"] = df["hasar_tarihi"].dt.strftime("%Y-%m-%d")
    return df


def main():
    ap = argparse.ArgumentParser(description="Kasko hasar sentetik veri üretici")
    ap.add_argument("--seed", type=int, default=VARSAYILAN_SEED)
    ap.add_argument("--out", type=str, default=".")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    d1, d2 = uret_siniflandirma(seed=a.seed), uret_regresyon(seed=a.seed)
    p1 = os.path.join(a.out, "kasko_hasar_siniflandirma.csv")
    p2 = os.path.join(a.out, "kasko_hasar_tutari_tahmin.csv")
    d1.to_csv(p1, index=False, encoding="utf-8")
    d2.to_csv(p2, index=False, encoding="utf-8")
    print(f"[OK] {p1}: {d1.shape}")
    print(d1["hasar_durumu"].value_counts(normalize=True).round(3).to_string())
    print(f"[OK] {p2}: {d2.shape}")
    print(d2["hasar_tutari_tl"].describe().round(0).to_string())


if __name__ == "__main__":
    main()
