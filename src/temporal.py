import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency


def holm_adjust(p_values):
    p_values = np.asarray(p_values, dtype=float)
    order = np.argsort(p_values)
    adjusted = np.empty_like(p_values)
    running = 0.0
    m = len(p_values)
    for rank, index in enumerate(order):
        value = (m - rank) * p_values[index]
        running = max(running, value)
        adjusted[index] = min(1.0, running)
    return adjusted


def homogeneity(df, labels):
    d = df.copy()
    d["grupo"] = labels
    rows = []

    for group in sorted(set(labels) - {-1}):
        d["grupo_actual"] = np.where(d["grupo"] == group, f"Grupo {group}", "Resto")
        for variable in ["turno", "dia_semana", "mes"]:
            if variable not in d or d[variable].isna().all():
                continue
            table = pd.crosstab(d["grupo_actual"], d[variable], dropna=False)
            if table.shape[1] < 2:
                continue
            chi, p, dof, expected = chi2_contingency(table)
            n = table.to_numpy().sum()
            r, c = table.shape
            v = (chi / (n * max(1, min(r - 1, c - 1)))) ** 0.5
            rows.append({"grupo": int(group), "variable": variable,
                         "chi2": chi, "p": p, "p_holm": np.nan,
                         "dof": dof, "V_cramer": v,
                         "porcentaje_esperadas_menor_5": float((expected < 5).mean() * 100)})

    result = pd.DataFrame(rows)
    if not result.empty:
        for variable in ["turno", "dia_semana", "mes"]:
            mask = result["variable"] == variable
            if mask.any():
                result.loc[mask, "p_holm"] = holm_adjust(result.loc[mask, "p"])
    return result
