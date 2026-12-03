from pathlib import Path
import shutil
import hashlib
import sys


GOOGLE_DRIVE_URL = "https://drive.google.com/uc?id={file_id}"


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ensure_dataset(root, relative_path, file_id, expected_sha256=None):
    """Descarga el CSV desde Google Drive solo cuando no existe localmente."""
    destination = root / relative_path
    destination.parent.mkdir(parents=True, exist_ok=True)

    if destination.is_file():
        if expected_sha256:
            file_hash = sha256_file(destination)
            if file_hash != expected_sha256:
                raise RuntimeError(
                    f"La copia local tiene hash {file_hash}, pero se esperaba {expected_sha256}"
                )
        return destination, False

    try:
        import gdown
    except ImportError as exc:
        raise RuntimeError(
            "Falta gdown. Instala las dependencias con: python -m pip install -r requirements.txt"
        ) from exc

    url = GOOGLE_DRIVE_URL.format(file_id=file_id)
    temporary = destination.with_suffix(destination.suffix + ".download")

    downloaded = gdown.download(url=url, output=str(temporary), quiet=False)
    if downloaded is None:
        raise RuntimeError("No fue posible descargar el dataset desde Google Drive")

    downloaded_path = Path(downloaded)
    if not downloaded_path.is_file() or downloaded_path.stat().st_size == 0:
        raise RuntimeError("La descarga quedó vacía o no se encontró")

    # Validación de integridad
    if expected_sha256:
        file_hash = sha256_file(downloaded_path)
        if file_hash != expected_sha256:
            raise RuntimeError(f"El hash del archivo descargado ({file_hash}) no coincide con el esperado ({expected_sha256})")

    shutil.move(str(downloaded_path), str(destination))
    return destination, True
