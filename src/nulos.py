import numpy as np
import pandas as pd
from scipy.stats import gaussian_kde
from sklearn.cluster import DBSCAN

EARTH_RADIUS_M = 6371008.8


def dbscan_labels(df, eps_m, minpts):
    X = np.radians(df[["y", "x"]].to_numpy())
    return DBSCAN(eps=eps_m / EARTH_RADIUS_M, min_samples=minpts,
                  metric="haversine").fit_predict(X)


def kernel_points(df, n, rng, kde=None):
    lon = df["x"].to_numpy()
    lat = df["y"].to_numpy()
    if kde is None:
        kde = gaussian_kde(np.vstack([lon, lat]))

    # Muestreo directo de la distribución kernel: evita aproximaciones
    # de rechazo y reconstrucciones innecesarias dentro de Monte Carlo.
    points = kde.resample(n, seed=rng).T
    return points[:, 0], points[:, 1]


def monte_carlo(df, eps_m, minpts, n_sim=999, seed=42):
    real_labels = dbscan_labels(df, eps_m, minpts)
    real_sizes = pd.Series(real_labels[real_labels >= 0]).value_counts()
    rng = np.random.default_rng(seed)
    kde = gaussian_kde(np.vstack([df["x"].to_numpy(), df["y"].to_numpy()]))

    max_csr = []
    max_kernel = []
    for _ in range(n_sim):
        lon_csr = rng.uniform(df["x"].min(), df["x"].max(), len(df))
        lat_csr = rng.uniform(df["y"].min(), df["y"].max(), len(df))
        sim_csr = pd.DataFrame({"x": lon_csr, "y": lat_csr})
        lab_csr = dbscan_labels(sim_csr, eps_m, minpts)
        sizes_csr = pd.Series(lab_csr[lab_csr >= 0]).value_counts()
        max_csr.append(int(sizes_csr.max()) if len(sizes_csr) else 0)

        lon_kernel, lat_kernel = kernel_points(df, len(df), rng, kde)
        sim_kernel = pd.DataFrame({"x": lon_kernel, "y": lat_kernel})
        lab_kernel = dbscan_labels(sim_kernel, eps_m, minpts)
        sizes_kernel = pd.Series(lab_kernel[lab_kernel >= 0]).value_counts()
        max_kernel.append(int(sizes_kernel.max()) if len(sizes_kernel) else 0)

    rows = []
    for label, size in real_sizes.items():
        p_csr = (1 + sum(v >= int(size) for v in max_csr)) / (1 + n_sim)
        p_kernel = (1 + sum(v >= int(size) for v in max_kernel)) / (1 + n_sim)
        rows.append({
            "grupo": int(label),
            "tamano": int(size),
            "p_csr": p_csr,
            "p_kernel": p_kernel,
            "hotspot_csr": bool(p_csr < 0.05),
            "hotspot_kernel": bool(p_kernel < 0.05),
        })

    columns = ["grupo", "tamano", "p_csr", "p_kernel", "hotspot_csr", "hotspot_kernel"]
    return pd.DataFrame(rows, columns=columns), np.array(max_csr), np.array(max_kernel), real_labels
