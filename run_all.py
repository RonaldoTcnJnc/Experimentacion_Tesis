#!/usr/bin/env python3
"""Punto de entrada reproducible de la prueba de concepto.

Este script fija variables de entorno antes de importar NumPy/SciPy, controla
todas las entradas aleatorias y genera identificadores de ejecución opcionales.
"""

import argparse
import os
import sys

# Debe ejecutarse antes de importar NumPy, SciPy o BLAS para evitar diferencias
# de ejecución debidas a hilos de cómputo y al hash interno de Python.
_DETERMINISTIC_MARKER = "SIPCOP_DETERMINISTIC_RUN"
if os.environ.get(_DETERMINISTIC_MARKER) != "1":
    deterministic_env = os.environ.copy()
    deterministic_env.update({
        _DETERMINISTIC_MARKER: "1",
        "PYTHONHASHSEED": "42",
        "OMP_NUM_THREADS": "1",
        "OPENBLAS_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
        "NUMEXPR_NUM_THREADS": "1",
        "VECLIB_MAXIMUM_THREADS": "1",
    })
    os.execvpe(sys.executable, [sys.executable, *sys.argv], deterministic_env)

import json
import importlib
import platform
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import yaml

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.ingesta import ingest
from src.validacion import validate
from src.preparacion import labels
from src.eda import resumen
from src.espacial import dbscan_grid
from src.hdbscan_comp import compare as hdbscan_compare
from src.nulos import monte_carlo
from src.temporal import homogeneity
from src.sensibilidad import run_variants
from src.evaluacion import requirements_matrix
from src.utils import sha256_file, seed_all, csv_and_tex
from src.graficos import finalizar, save, FUENTE
from src.descarga import ensure_dataset


def export(df, name, out):
    base = out / "tablas" / name
    base.parent.mkdir(parents=True, exist_ok=True)
    csv_and_tex(df, Path(str(base) + ".csv"), Path(str(base) + ".tex"))


def library_versions():
    names = ["numpy", "pandas", "scipy", "sklearn", "matplotlib", "yaml", "shapely", "geopandas"]
    result = {}
    for name in names:
        try:
            mod = importlib.import_module(name)
            result[name] = getattr(mod, "__version__", "instalada")
        except Exception:
            result[name] = "no disponible"
    return result


def git_revision():
    """Obtiene el commit local sin impedir ejecuciones desde un ZIP."""
    try:
        return subprocess.run(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "sin-repositorio"


def environment_summary():
    """Registra implementación y plataforma para diagnóstico de exactitud."""
    return {
        "python": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        help="Directorio base para resultados (por defecto, 'results' en el directorio del script)",
        default=str(ROOT / "results"),
    )
    parser.add_argument(
        "--seed",
        type=int,
        help="Semilla para la generación de números aleatorios (por defecto, usar la semilla en config.yaml)",
    )
    parser.add_argument(
        "--run-id",
        help="Identificador estable del directorio de resultados",
    )
    args = parser.parse_args()

    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    raw_path, downloaded = ensure_dataset(
        ROOT,
        cfg["raw_csv"],
        cfg["drive"]["file_id"],
        cfg["drive"].get("expected_sha256"),
    )
    print("Dataset preparado:", raw_path)
    print("Descargado desde Drive:", "sí" if downloaded else "no; ya existía localmente")

    seed = args.seed if args.seed is not None else cfg["seed"]
    seed_all(seed)
    run_id = args.run_id or datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    out = Path(args.output).expanduser().resolve() / run_id
    if out.exists():
        raise RuntimeError(f"El directorio de salida ya existe: {out}")

    (out / "tablas").mkdir(parents=True)
    (out / "figuras").mkdir(parents=True)
    (out / "logs").mkdir(parents=True)

    timings = {}
    start_total = time.time()

    t = time.time(); df = ingest(raw_path); timings["ingesta"] = time.time()-t
    t = time.time(); trazabilidad, processed = validate(
        df,
        cfg["district_id"],
        cfg["geographic"].get("quantization_degrees", 0.001),
    ); timings["validacion"] = time.time()-t
    processed = labels(processed)
    processed["dia_semana"] = processed["fecha"].dt.day_of_week

    tabla_estado = trazabilidad.groupby(["estado", "motivo"], dropna=False).size().rename("filas").reset_index()
    export(tabla_estado, "estado_filas", out)
    export(trazabilidad[["fila", "estado", "motivo"]], "trazabilidad_filas", out)

    t = time.time(); eda = resumen(processed); timings["EDA"] = time.time()-t
    export(eda["mes"], "registros_por_mes", out)
    export(eda["diario"], "serie_diaria", out)
    export(eda["vacios_columna"], "vacios_por_columna", out)
    export(eda["coordenadas_repetidas"].head(10), "coordenadas_mas_repetidas", out)

    # EDA básica: gráfico mensual y serie diaria
    fig, ax = plt.subplots(figsize=(9,5))
    ax.bar(eda["mes"]["mes"], eda["mes"]["registros"])
    ax.tick_params(axis="x", rotation=45)
    finalizar(fig, ax, "Registros por mes", "Mes", "Número de registros")
    save(fig, out / "figuras" / "01_registros_por_mes.png", out / "figuras" / "01_registros_por_mes.pdf")

    fig, ax = plt.subplots(figsize=(10,5))
    ax.plot(eda["diario"]["fecha"], eda["diario"]["registros"], alpha=.35, label="Diario")
    ax.plot(eda["diario"]["fecha"], eda["diario"]["media_movil_7d"], linewidth=2, label="Media móvil 7 días")
    ax.legend()
    finalizar(fig, ax, "Serie diaria de registros", "Fecha", "Registros")
    save(fig, out / "figuras" / "02_serie_diaria.png", out / "figuras" / "02_serie_diaria.pdf")

    # Distribuciones categóricas
    fig, axes = plt.subplots(2, 3, figsize=(15,9))
    categorical = [("turno","Turno"), ("origen","Origen"), ("naturalezadelpersonal","Naturaleza del personal"),
                   ("formapatrullaje","Forma de patrullaje")]
    for ax, (col,title) in zip(axes.flat, categorical):
        counts = processed[col].fillna("Sin dato").value_counts().head(10)
        ax.barh(counts.index.astype(str)[::-1], counts.values[::-1])
        ax.set_title(title)
    fig.delaxes(axes.flat[-1]); fig.delaxes(axes.flat[-2])
    finalizar(fig, None, "Distribución de variables categóricas")
    save(fig, out / "figuras" / "03_variables_categoricas.png", out / "figuras" / "03_variables_categoricas.pdf")

    # Mapa/densidad aproximado y sin domicilios
    fig, ax = plt.subplots(figsize=(8,7))
    ax.scatter(processed["x"], processed["y"], s=10, alpha=.30)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("Longitud"); ax.set_ylabel("Latitud")
    ax.set_title("Distribución espacial de registros")
    ax.text(.02,.02, "Polígono aproximado: casco convexo de los puntos", transform=ax.transAxes, fontsize=8)
    save(fig, out / "figuras" / "04_mapa_puntos.png", out / "figuras" / "04_mapa_puntos.pdf")

    t = time.time(); db_table, db_key, db_labels = dbscan_grid(processed, cfg["clustering"]["eps_meters"], cfg["clustering"]["minpts"], cfg["clustering"]["earth_radius_m"]); timings["DBSCAN"] = time.time()-t
    export(db_table, "dbscan_configuraciones", out)
    np.save(out / "logs" / "dbscan_labels.npy", db_labels)

    fig, ax = plt.subplots(figsize=(8,7))
    for lab in sorted(set(db_labels)):
        mask = db_labels == lab
        color = "0.65" if lab == -1 else None
        ax.scatter(processed.loc[mask,"x"], processed.loc[mask,"y"], s=12, alpha=.55, c=color, label="Ruido" if lab==-1 else f"Grupo {lab}")
    ax.set_xlabel("Longitud"); ax.set_ylabel("Latitud"); ax.legend(fontsize=7, ncol=2)
    ax.set_title(f"Configuración DBSCAN {db_key[0]} m / MinPts {db_key[1]}")
    ax.text(.02,.02, "Polígono aproximado: casco convexo", transform=ax.transAxes, fontsize=8)
    save(fig, out / "figuras" / "05_dbscan_grupos.png", out / "figuras" / "05_dbscan_grupos.pdf")

    t = time.time(); hdb_table, hlabels = hdbscan_compare(processed, db_labels, db_key[0], cfg["clustering"]["hdbscan_min_cluster"]); timings["HDBSCAN"] = time.time()-t
    export(hdb_table, "hdbscan_comparacion", out)

    t = time.time(); mc_table, mc_max_csr, mc_max_kernel, mc_labels = monte_carlo(processed, db_key[0], db_key[1], cfg["monte_carlo"]["simulations"], seed); timings["Monte_Carlo"] = time.time()-t
    export(mc_table, "monte_carlo_grupos", out)

    fig, ax = plt.subplots(figsize=(10,5))
    ax.hist(mc_max_csr, bins=20, alpha=.55, label="Mayor grupo — CSR")
    ax.hist(mc_max_kernel, bins=20, alpha=.55, label="Mayor grupo — KDE")
    for _, row in mc_table.iterrows():
        ax.axvline(row["tamano"], linestyle="--", linewidth=1, label=f"Grupo observado {int(row['grupo'])}: {int(row['tamano'])}")
    ax.set_xlabel("Tamaño del mayor grupo"); ax.set_ylabel("Frecuencia")
    ax.legend(fontsize=7)
    finalizar(fig, ax, "Contraste Monte Carlo: CSR y densidad kernel")
    save(fig, out / "figuras" / "06_monte_carlo.png", out / "figuras" / "06_monte_carlo.pdf")

    fig, ax = plt.subplots(figsize=(8,7))
    for lab in sorted(set(mc_labels)):
        mask = mc_labels == lab
        row = mc_table[mc_table["grupo"] == lab]
        if len(row) and bool(row.iloc[0]["hotspot_csr"]):
            ax.scatter(processed.loc[mask,"x"], processed.loc[mask,"y"], s=18, label=f"Significativo CSR {lab}")
        else:
            ax.scatter(processed.loc[mask,"x"], processed.loc[mask,"y"], s=12, c="0.65", label=f"No significativo CSR {lab}" if lab>=0 else "Ruido")
    ax.set_xlabel("Longitud"); ax.set_ylabel("Latitud")
    ax.legend(fontsize=7)
    finalizar(fig, ax, "Mapa de concentraciones bajo contraste Monte Carlo CSR")
    save(fig, out / "figuras" / "07_mapa_concentraciones.png", out / "figuras" / "07_mapa_concentraciones.pdf")

    t = time.time(); temporal_table = homogeneity(processed, mc_labels); timings["temporal"] = time.time()-t
    export(temporal_table, "temporal_hotspots", out)

    t = time.time(); sensitivity_table, variants = run_variants(processed, db_key[0], db_key[1], seed); timings["sensibilidad"] = time.time()-t
    export(sensitivity_table, "sensibilidad_variantes", out)

    fig, ax = plt.subplots(figsize=(9,5))
    ax.bar(sensitivity_table["variante"], sensitivity_table["n_grupos"])
    ax.tick_params(axis="x", rotation=35)
    finalizar(fig, ax, "Número de grupos por variante", "Variante", "Número de grupos")
    save(fig, out / "figuras" / "08_sensibilidad.png", out / "figuras" / "08_sensibilidad.pdf")

    req = requirements_matrix(); export(req, "matriz_requisitos", out)

    timing_table = pd.DataFrame([(k, round(v,4)) for k,v in timings.items()], columns=["etapa","segundos"])
    export(timing_table, "tiempo_por_etapa", out)

    fig, ax = plt.subplots(figsize=(9,5))
    ax.barh(timing_table["etapa"], timing_table["segundos"])
    finalizar(fig, ax, "Tiempo por etapa", "Segundos", "Etapa")
    save(fig, out / "figuras" / "09_tiempos.png", out / "figuras" / "09_tiempos.pdf")

    timing_table.to_csv(out / "tablas" / "tiempo_por_etapa.csv", index=False)

    # Diagrama de flujo principal: entrada, etapas científicas y productos.
    fig, ax = plt.subplots(figsize=(15, 5))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    stages = [
        ("1", "Ingesta", "CSV SIPCOP"),
        ("2", "Validación", "Filtrado y trazabilidad"),
        ("3", "Preparación", "Variables derivadas"),
        ("4", "Clustering", "DBSCAN + HDBSCAN"),
        ("5", "Monte Carlo", "Hotspots"),
        ("6", "Análisis temporal", "Chi-cuadrado"),
        ("7", "Sensibilidad", "5 variantes"),
        ("8", "Salidas", "Tablas, mapas y\nmanifiesto"),
    ]

    xs = np.linspace(0.055, 0.945, len(stages))
    box_width = 0.105
    box_y = 0.40

    for index, ((number, title, detail), x) in enumerate(zip(stages, xs)):
        ax.text(
            x, box_y, f"{number}\n{title}\n{detail}",
            ha="center", va="center", fontsize=8.5,
            linespacing=1.25,
            bbox=dict(boxstyle="round,pad=0.012,rounding_size=0.012", fc="#e8f1f8", ec="#356789", lw=1.4),
            transform=ax.transAxes,
        )

        if index < len(stages) - 1:
            ax.annotate(
                "",
                xy=(xs[index + 1] - box_width / 2 - 0.008, box_y),
                xytext=(x + box_width / 2 + 0.008, box_y),
                xycoords="axes fraction",
                arrowprops=dict(arrowstyle="-|>", lw=1.8, color="#356789", shrinkA=0, shrinkB=0),
            )

    ax.text(0.055, 0.80, "ENTRADA", ha="center", va="center", fontsize=9, fontweight="bold", color="#356789")
    ax.annotate("", xy=(0.055, 0.70), xytext=(0.055, 0.78), xycoords="axes fraction",
                arrowprops=dict(arrowstyle="-|>", lw=1.4, color="#356789"))
    ax.text(0.945, 0.80, "RESULTADOS", ha="center", va="center", fontsize=9, fontweight="bold", color="#356789")
    ax.annotate("", xy=(0.945, 0.78), xytext=(0.945, 0.70), xycoords="axes fraction",
                arrowprops=dict(arrowstyle="-|>", lw=1.4, color="#356789"))

    finalizar(fig, ax, "Flujo reproducible de la experimentación", fuente=True)
    save(fig, out / "figuras" / "10_flujo_reproducible.png", out / "figuras" / "10_flujo_reproducible.pdf")

    n_hotspots_csr = int(mc_table["hotspot_csr"].sum())
    n_hotspots_kernel = int(mc_table["hotspot_kernel"].sum())
    processed_pct = len(processed) / len(trazabilidad) * 100
    resumen_md = f"""# Resumen de experimentación

- Filas recibidas: {len(trazabilidad)}
- Filas procesadas: {len(processed)} ({processed_pct:.2f} %) 
- Filas excluidas: {len(trazabilidad)-len(processed)}
- Configuración DBSCAN seleccionada: ε={db_key[0]} m, MinPts={db_key[1]}
- Grupos DBSCAN: {len(set(db_labels)-{-1})}
- Porcentaje de ruido: {100*np.mean(db_labels==-1):.2f} %
- Grupos Monte Carlo: {len(mc_table)}
- Hotspots significativos bajo p < 0.05 (CSR): {n_hotspots_csr}
- Hotspots significativos bajo p < 0.05 (KDE): {n_hotspots_kernel}
- Variantes de sensibilidad: {len(sensitivity_table)}

Los resultados son válidos solo para el extracto disponible. No establecen causalidad ni prueban que un lugar sea peligroso.

**Nota:** el polígono real no se encontró; se utilizó el casco convexo aproximado de los puntos.
"""
    (out / "resumen.md").write_text(resumen_md, encoding="utf-8")

    manifest = {
        "schema_version": 1,
        "run_id": run_id,
        "git_revision": git_revision(),
        "seed": seed,
        "seed_source": "argumento --seed" if args.seed is not None else "config.yaml",
        "parameters": cfg,
        "environment": environment_summary(),
        "csv_sha256": sha256_file(raw_path),
        "dataset_source": "google_drive",
        "drive_file_id": cfg["drive"]["file_id"],
        "dataset_downloaded_this_run": downloaded,
        "library_versions": library_versions(),
        "created_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "duration_seconds": round(time.time()-start_total,4),
        "stage_duration_seconds": timings,
        "polygon": "aproximado: casco convexo de los puntos",
        "rows": {"received": len(trazabilidad), "processed": len(processed), "excluded": len(trazabilidad)-len(processed)},
    }
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
