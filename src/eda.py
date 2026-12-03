import numpy as np
import pandas as pd
from scipy import stats


TYPE_MAP = {
    "PRESUNTAS ACTIVIDADES CONTRA LA VIDA EL CUERPO Y LA SALUD": "Vida/cuerpo/salud",
    "PRESUNTAS ACTIVIDADES CONTRA EL PATRIMONIO": "Patrimonio",
    "PRESUNTAS ACTIVIDADES CONTRA LA SEG. PUB.": "Seguridad pública",
    "PRESUNTA ACTIVIDAD CONTRA LA TRANQUILIDAD PUB.": "Tranquilidad pública",
    "PRE. ACTIV. AMBIENTALES": "Ambientales",
    "PRESUNTA ACTIVIDAD CONTRA LA LIBERTAD": "Libertad",
    "PRE. ACTIV.CONTRA LA SALUD PUB.": "Salud pública",
    "PRESUNTAS ACTIV. CONTRA LA ADM. PUB.": "Administración pública",
}


def preparar(df):
    out = df.copy()
    out["mes"] = out["fecha"].dt.month
    out["dia_semana"] = out["fecha"].dt.day_of_week
    out["turno_ordinal"] = out["turno"].map({"MAÑANA": 1, "TARDE": 2, "NOCHE": 3})
    out["tipo_actividad"] = out["especifico"].map(TYPE_MAP)
    out["tipo"] = out["tipo_actividad"]
    out["dia_mes"] = out["fecha"].dt.day
    return out


def cramers_v(a, b):
    table = pd.crosstab(a, b)
    if table.size == 0:
        return np.nan
    chi2 = stats.chi2_contingency(table, correction=False)[0]
    n = table.values.sum()
    if n == 0:
        return np.nan
    phi2 = max(0, chi2 / n - (table.shape[0] - 1) * (table.shape[1] - 1) / (n - 1))
    r = table.shape[0] - (table.shape[0] - 1) ** 2 / (n - 1)
    k = table.shape[1] - (table.shape[1] - 1) ** 2 / (n - 1)
    denominator = min(k - 1, r - 1)
    return np.sqrt(phi2 / denominator) if denominator > 0 else np.nan


def resumen(df):
    data = preparar(df)
    tablas = {}

    tablas["mes"] = data.groupby("mes").size().rename("registros").rename_axis("mes").reset_index()
    diarios = data.set_index("fecha").resample("D").size().rename("registros").reset_index()
    diarios["media_movil_7d"] = diarios["registros"].rolling(7, center=True, min_periods=1).mean()
    diarios["dia_semana"] = diarios["fecha"].dt.day_of_week
    diarios["mes"] = diarios["fecha"].dt.month
    tablas["diario"] = diarios

    tablas["vacios_columna"] = data.isna().sum().rename("nulos").rename_axis("columna").reset_index()
    tablas["coordenadas_repetidas"] = (
        data.groupby(["x", "y"])
        .size()
        .rename("registros")
        .reset_index()
        .sort_values("registros", ascending=False)
    )

    originales = [
        c for c in [
            "origen", "naturalezadelpersonal", "generico", "especifico", "lugarocurrencia",
            "resultadoocurrencia", "consecuencia", "formapatrullaje", "turno", "medioutilizado",
            "tipovia", "direccion", "estado", "id_dist", "fechaalerta", "modalidad",
            "estadoocurrencia", "x", "y",
        ] if c in data.columns
    ]
    tablas["calidad"] = pd.DataFrame({
        "filas": [len(data)],
        "columnas": [len(data.columns)],
        "filas_duplicadas": [int(data.duplicated(subset=originales).sum())],
        "ubicaciones_distintas": [int(data.groupby(["x", "y"]).ngroups)],
        "dias_sin_registro": [int((diarios["registros"] == 0).sum())],
    })

    tablas["categorias"] = (
        data["tipo_actividad"].fillna("Sin dato").value_counts().rename("registros").rename_axis("categoria").reset_index()
    )

    columnas = [
        ("tipo_actividad", "tipo"), ("turno", "turno"), ("origen", "origen"),
        ("consecuencia", "consecuencia"), ("formapatrullaje", "forma_patrullaje"),
        ("lugarocurrencia", "lugar"), ("naturalezadelpersonal", "personal"),
    ]
    for source, name in columnas:
        tablas[name] = data[source].fillna("Sin dato").value_counts().rename("registros").rename_axis(source).reset_index()

    numericas = data[["x", "y", "mes", "dia_semana", "dia_mes", "turno_ordinal", "sev"]].copy()
    numericas.columns = ["Longitud", "Latitud", "Mes", "Dia_semana", "Dia_mes", "Turno", "Severidad"]
    tablas["correlacion_pearson"] = numericas.corr(method="pearson")
    tablas["correlacion_spearman"] = numericas.corr(method="spearman")

    categoricas = data[["tipo_actividad", "turno", "origen", "lugarocurrencia", "consecuencia", "formapatrullaje", "naturalezadelpersonal", "tipovia", "mes", "dia_semana"]].copy()
    categoricas.columns = ["Tipo", "Turno", "Origen", "Lugar", "Consecuencia", "Patrullaje", "Personal", "Tipo_via", "Mes", "Dia_semana"]
    categoricas = categoricas.fillna("Sin dato").astype(str)
    names = list(categoricas.columns)
    matrix = pd.DataFrame(index=names, columns=names, dtype=float)
    for a in names:
        for b in names:
            matrix.loc[a, b] = 1.0 if a == b else cramers_v(categoricas[a], categoricas[b])
    tablas["cramer"] = matrix

    calendario = pd.date_range("2025-01-01", data["fecha"].max())
    matriz_tipo = pd.crosstab(data["fecha"], data["tipo_actividad"]).reindex(calendario, fill_value=0)
    matriz_tipo["TOTAL"] = matriz_tipo.sum(axis=1)
    tablas["conteo_diario_tipo"] = matriz_tipo.reset_index(names="fecha")

    tablas["dia_turno"] = pd.crosstab(data["dia_semana"], data["turno"]).reset_index()
    tablas["tipo_turno"] = pd.crosstab(data["tipo_actividad"], data["turno"], normalize="index").reset_index()

    conteos = data.groupby(["mes", "tipo_actividad"]).size().rename("registros").reset_index()
    tablas["tipo_mes"] = conteos

    dias_por_mes = data.groupby("mes")["fecha"].apply(lambda s: s.dt.date.nunique()).rename("dias_observados")
    tasa_mensual = data.groupby("mes").size().rename("registros")
    tablas["tasa_mensual"] = (tasa_mensual / dias_por_mes).rename("registros_por_dia").reset_index()

    conteo_diario = diarios.set_index("fecha")["registros"]
    q1, q3 = conteo_diario.quantile([0.25, 0.75])
    limite = q3 + 1.5 * (q3 - q1)
    tablas["boxplot_diario"] = pd.DataFrame({
        "q1": [q1], "q3": [q3], "limite_superior": [limite],
        "dias_atipicos": [int((conteo_diario > limite).sum())],
        "promedio": [conteo_diario.mean()], "mediana": [conteo_diario.median()],
        "maximo": [conteo_diario.max()],
    })
    tablas["dias_atipicos"] = conteo_diario[conteo_diario > limite].rename("registros").reset_index()

    tablas["casos_por_dia_semana"] = data.groupby("dia_semana").size().rename("registros").rename_axis("dia_semana").reset_index()
    tablas["personal_tipo_porcentaje"] = (
        pd.crosstab(data["naturalezadelpersonal"], data["tipo_actividad"], normalize="index") * 100
    ).round(1).reset_index()

    matriz = tablas["conteo_diario_tipo"].set_index("fecha").drop(columns=["TOTAL"])
    pares = []
    for i, a in enumerate(matriz.columns):
        for b in matriz.columns[i + 1:]:
            pearson_r, pearson_p = stats.pearsonr(matriz[a], matriz[b])
            spearman_r, spearman_p = stats.spearmanr(matriz[a], matriz[b])
            pares.append((a, b, pearson_r, pearson_p, spearman_r, spearman_p))
    tablas["pares_correlacion_tipo"] = pd.DataFrame(
        pares, columns=["tipo_a", "tipo_b", "pearson_r", "pearson_p", "spearman_r", "spearman_p"]
    ).sort_values("spearman_r", key=lambda s: s.abs(), ascending=False)

    tablas["columnas_constantes"] = pd.DataFrame({
        "columna": [c for c in data.columns if data[c].nunique(dropna=False) <= 1]
    })

    return tablas
