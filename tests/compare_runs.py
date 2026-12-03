#!/usr/bin/env python3
"""Compara los artefactos científicos de dos ejecuciones independientes.

Excluye deliberadamente tiempos y metadatos temporales; compara tablas CSV,
manifest de datos, parámetros y etiquetas NumPy que sí forman el resultado.
"""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def csv_hashes(run: Path) -> dict[str, str]:
    return {
        file.relative_to(run).as_posix(): sha256(file)
        for file in sorted((run / "tablas").glob("*.csv"))
        if file.name != "tiempo_por_etapa.csv"
    }


def comparable_manifest(run: Path) -> dict:
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    for key in ("run_id", "created_at_utc", "duration_seconds", "stage_duration_seconds"):
        manifest.pop(key, None)
    return manifest


def main(first: str, second: str) -> None:
    first_run = Path(first).resolve()
    second_run = Path(second).resolve()

    first_tables = csv_hashes(first_run)
    second_tables = csv_hashes(second_run)
    if first_tables != second_tables:
        changed = sorted((set(first_tables) | set(second_tables)) - set(first_tables).intersection(second_tables))
        raise SystemExit("Las tablas CSV difieren entre ejecuciones: " + ", ".join(changed))

    first_labels = np.load(first_run / "logs" / "dbscan_labels.npy")
    second_labels = np.load(second_run / "logs" / "dbscan_labels.npy")
    if not np.array_equal(first_labels, second_labels):
        raise SystemExit("Las etiquetas DBSCAN difieren entre ejecuciones")

    first_manifest = comparable_manifest(first_run)
    second_manifest = comparable_manifest(second_run)
    if first_manifest != second_manifest:
        raise SystemExit("Los parámetros, datos o entorno registrado difieren")

    print("Reproducibilidad confirmada: tablas, etiquetas y manifiestos coinciden")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Uso: compare_runs.py DIRECTORIO_A DIRECTORIO_B")
    main(sys.argv[1], sys.argv[2])
