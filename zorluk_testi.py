# -*- coding: utf-8 -*-
"""Üretilen SENTETİK verinin zorluk seviyesini hızlıca doğrular (5-katlı CV).
Doğrusal model vs. ağaç/boosting modelleri karşılaştırılır."""
import sys, warnings
import numpy as np, pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.ensemble import (HistGradientBoostingClassifier, HistGradientBoostingRegressor,
                              RandomForestClassifier, RandomForestRegressor)
from sklearn.model_selection import cross_val_score, StratifiedKFold, KFold
warnings.filterwarnings("ignore")
klasor = sys.argv[1] if len(sys.argv) > 1 else "veri"


def hazirla(df, tarih_sutunlari, at):
    df = df.copy()
    for c in tarih_sutunlari:
        t = pd.to_datetime(df[c])
        df[c + "_yil"] = t.dt.year
        df[c + "_gun"] = t.dt.dayofyear
    df = df.drop(columns=tarih_sutunlari + at)
    for c in df.columns:
        if not pd.api.types.is_numeric_dtype(df[c]):
            df[c] = df[c].astype(object).where(df[c].notna(), np.nan)
    return df


def on_isleme(X):
    num = [c for c in X.columns if pd.api.types.is_numeric_dtype(X[c])]
    cat = [c for c in X.columns if c not in num]
    try:
        ohe = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    except TypeError:
        ohe = OneHotEncoder(handle_unknown="ignore", sparse=False)
    return ColumnTransformer([
        ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num),
        ("cat", Pipeline([("imp", SimpleImputer(strategy="most_frequent")), ("ohe", ohe)]), cat)])


# ---- Sınıflandırma
d = pd.read_csv(f"{klasor}/kasko_hasar_siniflandirma.csv")
y = d["hasar_durumu"]; X = hazirla(d.drop(columns=["hasar_durumu"]), ["police_baslangic_tarihi"], ["police_no"])
cv = StratifiedKFold(5, shuffle=True, random_state=42)
print("SINIFLANDIRMA (F1-macro, 5-kat CV)")
for ad, m in [("LogisticRegression", LogisticRegression(max_iter=3000)),
              ("RandomForest", RandomForestClassifier(300, n_jobs=-1, random_state=42)),
              ("HistGradientBoosting", HistGradientBoostingClassifier(learning_rate=0.05, max_iter=400, random_state=42))]:
    s = cross_val_score(Pipeline([("pre", on_isleme(X)), ("m", m)]), X, y, cv=cv, scoring="f1_macro", n_jobs=1)
    print(f"  {ad:22s} {s.mean():.4f} ± {s.std():.4f}")

# ---- Regresyon
d = pd.read_csv(f"{klasor}/kasko_hasar_tutari_tahmin.csv")
y = d["hasar_tutari_tl"]; X = hazirla(d.drop(columns=["hasar_tutari_tl"]), ["hasar_tarihi"], ["hasar_dosya_no"])
cv = KFold(5, shuffle=True, random_state=42)
print("REGRESYON (R², 5-kat CV)")
for ad, m in [("Ridge", Ridge()),
              ("RandomForest", RandomForestRegressor(300, n_jobs=-1, random_state=42)),
              ("HistGradientBoosting", HistGradientBoostingRegressor(learning_rate=0.05, max_iter=600, random_state=42))]:
    s = cross_val_score(Pipeline([("pre", on_isleme(X)), ("m", m)]), X, y, cv=cv, scoring="r2", n_jobs=1)
    print(f"  {ad:22s} {s.mean():.4f} ± {s.std():.4f}")
