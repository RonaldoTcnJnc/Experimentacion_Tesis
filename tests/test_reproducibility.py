import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.utils import sha256_file


def test_hash_cambia_si_cambia_el_archivo(tmp_path):
    a = tmp_path / "a.csv"
    b = tmp_path / "b.csv"
    a.write_text("a", encoding="utf-8")
    b.write_text("b", encoding="utf-8")
    assert sha256_file(a) != sha256_file(b)


def test_semilla_numpy_reproducible():
    np.random.seed(42)
    a = np.random.random(10)
    np.random.seed(42)
    b = np.random.random(10)
    assert np.array_equal(a, b)
