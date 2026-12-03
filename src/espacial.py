import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN
from sklearn.metrics import adjusted_rand_score, silhouette_score


def dbscan_grid(df, eps_meters, minpts_grid, earth_radius=6371008.8):
    X = np.radians(df[["y", "x"]].to_numpy())
    assignments = {}
    rows = []
    prev_by_eps = {}
    for eps in eps_meters:
        eps_rad = eps / earth_radius
        prev = None
        for minpts in minpts_grid:
            labels = DBSCAN(eps=eps_rad, min_samples=minpts, metric="haversine").fit_predict(X)
            n_groups = len(set(labels) - {-1})
            noise = np.mean(labels == -1) * 100
            sizes = pd.Series(labels[labels >= 0]).value_counts()
            max_size = int(sizes.max()) if len(sizes) else 0
            sil = np.nan
            if n_groups >= 2:
                try:
                    sil = silhouette_score(X[labels >= 0], labels[labels >= 0], metric="haversine")
                except Exception:
                    pass
            ari_neighbor = np.nan
            if prev is not None:
                ari_neighbor = adjusted_rand_score(prev, labels)
            key = (eps, minpts)
            assignments[key] = labels
            rows.append({"eps_m": eps, "minpts": minpts, "n_grupos": n_groups, "ruido_pct": noise,
                         "tamano_grupo_max": max_size, "diametro_max_m": np.nan,
                         "silueta": sil, "ARI_vecino": ari_neighbor})
            prev = labels
    table = pd.DataFrame(rows)
    eligible = table[(table.n_grupos >= 2) & (table.ruido_pct < 60) &
                     (table.tamano_grupo_max <= 0.25 * len(df))]
    if eligible.empty:
        selected = table.sort_values(["n_grupos", "ruido_pct"], ascending=[False, True]).iloc[0]
    else:
        eligible = eligible.copy()
        eligible["estabilidad"] = eligible["ARI_vecino"].fillna(0)
        selected = eligible.sort_values("estabilidad", ascending=False).iloc[0]
    key = (int(selected.eps_m), int(selected.minpts))
    return table, key, assignments[key]
