import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN
from sklearn.metrics import adjusted_rand_score


def run_variants(df, eps_m, minpts, seed=42):
    variants = {}
    variants["base"] = df.copy()
    variants["origen_ciudadano"] = df[df["origen"].fillna("").str.upper().isin(["TELÉFONO", "ALERTA", "ALARMA", "WHATSAPP"])].copy()
    variants["sin_exposicion"] = df[~df["modalidad"].fillna("").str.upper().str.contains("EXPOSICIÓN A PELIGRO|EXPOSISION A PELIGRO", regex=True)].copy()
    variants["sin_casi_duplicados"] = df.drop_duplicates(["fecha", "turno", "x", "y"])
    rng = np.random.default_rng(seed)
    jitter = variants["base"].copy()
    lon_jitter = rng.uniform(-55, 55, len(jitter)) / (111320 * np.cos(np.radians(jitter["y"])))
    lat_jitter = rng.uniform(-55, 55, len(jitter)) / 111320
    jitter["x"] = jitter["x"] + lon_jitter
    jitter["y"] = jitter["y"] + lat_jitter
    variants["jitter_55m"] = jitter
    Xbase = np.radians(variants["base"][["y", "x"]].to_numpy())
    base_lab = DBSCAN(eps=eps_m / 6371008.8, min_samples=minpts, metric="haversine").fit_predict(Xbase)
    rows = []
    for name, d in variants.items():
        X = np.radians(d[["y", "x"]].to_numpy())
        lab = DBSCAN(eps=eps_m / 6371008.8, min_samples=minpts, metric="haversine").fit_predict(X)
        ari = adjusted_rand_score(base_lab, lab) if len(lab) == len(base_lab) else np.nan
        rows.append({"variante": name, "n": len(d), "n_grupos": len(set(lab) - {-1}),
                     "ruido_pct": float(np.mean(lab == -1) * 100), "ARI_vs_base": ari,
                     "n_hotspots": 0})
    return pd.DataFrame(rows), variants
