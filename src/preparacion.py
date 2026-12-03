import pandas as pd


TYPE_MAP = {
    "PRESUNTAS ACTIVIDADES CONTRA LA VIDA EL CUERPO Y LA SALUD": "Vida/cuerpo/salud",
    "PRESUNTAS ACTIVIDADES CONTRA EL PATRIMONIO": "Patrimonio",
    "PRESUNTAS ACTIVIDADES CONTRA LA SEG. PUB.": "Seg. pública",
    "PRESUNTA ACTIVIDAD CONTRA LA TRANQUILIDAD PUB.": "Tranquilidad púb.",
    "PRE. ACTIV. AMBIENTALES": "Ambientales",
    "PRESUNTA ACTIVIDAD CONTRA LA LIBERTAD": "Libertad",
    "PRE. ACTIV.CONTRA LA SALUD PUB.": "Salud púb.",
    "PRESUNTAS ACTIV. CONTRA LA ADM. PUB.": "Adm. pública",
}

SEVERITY_MAP = {
    "NINGUNO": 0,
    "ACCIONES DISUASIVAS - PREVENTIVAS": 0,
    "PAZ Y ORDEN": 1,
    "DESORDEN": 1,
    "OCUPACIÓN ESPACIOS PÚBLICOS": 1,
    "MATERIALES": 2,
    "PSICOLÓGICOS": 3,
    "FÍSICO - LESIONES": 4,
    "MUERTE": 5,
}


def labels(df):
    out = df.copy()
    out["tipo"] = out["especifico"].map(TYPE_MAP)
    out["tipo_actividad"] = out["tipo"]
    out["mes"] = out["fecha"].dt.month
    out["dia_mes"] = out["fecha"].dt.day
    out["dia_semana"] = out["fecha"].dt.day_of_week
    out["turno_ord"] = out["turno"].map({"MAÑANA": 1, "TARDE": 2, "NOCHE": 3})
    out["turno_ordinal"] = out["turno_ord"]
    out["sev"] = out["consecuencia"].map(SEVERITY_MAP)
    return out
