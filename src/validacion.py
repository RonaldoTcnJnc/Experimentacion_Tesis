import pandas as pd


ORIGINAL_COLUMNS = [
    "origen", "naturalezadelpersonal", "generico", "especifico", "lugarocurrencia",
    "resultadoocurrencia", "consecuencia", "formapatrullaje", "turno", "medioutilizado",
    "tipovia", "direccion", "estado", "id_dist", "fechaalerta", "modalidad",
    "estadoocurrencia", "x", "y",
]


def validate(df, district_id="080105", quantization=0.001):
    """Filtra registros según reglas documentadas y conserva trazabilidad completa.

    El resultado mantiene una fila por registro de entrada; el campo ``estado``
    identifica si el registro fue procesado y ``motivo`` explica cualquier exclusión.
    ``quantization`` representa la precisión geográfica esperada en grados.
    """
    out = df.copy()
    out["fila"] = range(1, len(out) + 1)
    out["estado"] = "procesada"
    out["motivo"] = ""

    def exclude(mask, motivo):
        pending = mask & out["estado"].eq("procesada")
        out.loc[pending, ["estado", "motivo"]] = ["excluida", motivo]

    available = [c for c in ORIGINAL_COLUMNS if c in out.columns]
    exclude(out.duplicated(subset=available, keep="first"), "duplicado exacto")
    exclude(out["fecha"].isna(), "fecha inválida")
    exclude(out["turno"].isna(), "turno faltante")
    exclude(out["especifico"].isna(), "categoría faltante")
    exclude(out["x"].isna() | out["y"].isna(), "coordenada faltante")

    out["id_dist_normalizado"] = out["id_dist"].astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(6)
    exclude(out["id_dist_normalizado"] != district_id, "fuera del distrito")

    scale = 1.0 / quantization
    quantized = (
        ((out["x"] * scale).round() / scale).eq(out["x"])
        & ((out["y"] * scale).round() / scale).eq(out["y"])
    )
    exclude(~quantized, "coordenada sin cuantización")

    processed = out[out["estado"] == "procesada"].copy()
    return out, processed
