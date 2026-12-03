import hashlib
import platform
import sys
from pathlib import Path

import numpy as np


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def seed_all(seed):
    np.random.seed(seed)


def haversine_m(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2.0) ** 2
    return 6371008.8 * 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))


def csv_and_tex(df, csv_path, tex_path=None):
    df.to_csv(csv_path, index=False)
    if tex_path:
        tex = df.to_latex(index=False, escape=True, column_format="l" * len(df.columns), caption=None, label=None)
        tex_path.write_text(tex, encoding="utf-8")


def runtime_summary():
    return {"python": sys.version.split()[0], "platform": platform.platform()}
