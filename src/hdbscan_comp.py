import numpy as np
from sklearn.cluster import HDBSCAN
from sklearn.metrics import adjusted_rand_score


def compare(df, dbscan_labels, eps_meters, min_cluster_sizes):
    X = np.radians(df[["y", "x"]].to_numpy())
    rows = []
    hlabels = {}
    for mcs in min_cluster_sizes:
        # copy=False fija la semántica entre ejecuciones y evita una futura
        # variación silenciosa en el valor predeterminado de scikit-learn.
        model = HDBSCAN(min_cluster_size=mcs, metric="haversine", copy=False)
        labels = model.fit_predict(X)
        n_groups = len(set(labels) - {-1})
        noise = np.mean(labels == -1) * 100
        ari = adjusted_rand_score(dbscan_labels, labels)
        hlabels[mcs] = labels
        rows.append({"min_cluster_size": mcs, "n_grupos": n_groups, "ruido_pct": noise,
                     "ARI_vs_dbscan": ari, "eps_m": eps_meters})
    import pandas as pd
    table = pd.DataFrame(rows)
    return table, hlabels
