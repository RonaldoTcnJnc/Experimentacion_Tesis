import pandas as pd

MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}


def parse_spanish_date(value):
    try:
        text = str(value).strip().lower().replace(" ", "")
        month_name, rest = text.rsplit(" ", 1) if " " in text else (None, None)
    except Exception:
        return pd.NaT
    import re
    m = re.match(r"([A-Za-záéíóú]+)\s+(\d{1,2}),\s*(\d{4})", str(value).strip(), re.I)
    if not m:
        return pd.NaT
    month = MONTHS.get(m.group(1).lower())
    if month is None:
        return pd.NaT
    try:
        return pd.Timestamp(year=int(m.group(3)), month=month, day=int(m.group(2)))
    except Exception:
        return pd.NaT


def ingest(path):
    df = pd.read_csv(path, sep=";", encoding="utf-8-sig")
    df["fecha"] = df["fechaalerta"].map(parse_spanish_date)
    df["x"] = pd.to_numeric(df["x"].astype(str).str.replace(',', '.', regex=False).str.strip(), errors="coerce")
    df["y"] = pd.to_numeric(df["y"].astype(str).str.replace(',', '.', regex=False).str.strip(), errors="coerce")
    return df
