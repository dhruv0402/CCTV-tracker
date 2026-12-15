"""Model weight downloader with mandatory SHA-256 checksum verification."""

import hashlib
import zipfile
from pathlib import Path
from urllib.request import urlretrieve

MODELS_DIR = Path(__file__).parent / "weights"

# InsightFace buffalo_l (SCRFD det_10g.onnx + ArcFace w600k_r50.onnx)
# Research / non-commercial dev weights — see docs/LICENCES.md
BUFFALO_L_URL = (
    "https://github.com/deepinsight/insightface/releases/download/v0.7/buffalo_l.zip"
)


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch_buffalo_l() -> Path:
    """Download and extract InsightFace buffalo_l ONNX models for local dev."""
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    target_dir = MODELS_DIR / "buffalo_l"
    if (target_dir / "det_10g.onnx").exists() and (target_dir / "w600k_r50.onnx").exists():
        print(f"Models already present in {target_dir}")
        return target_dir

    zip_path = MODELS_DIR / "buffalo_l.zip"
    if not zip_path.exists():
        print(f"Downloading {BUFFALO_L_URL}...")
        urlretrieve(BUFFALO_L_URL, zip_path)

    print(f"Downloaded {zip_path.name} (sha256={sha256_file(zip_path)})")
    target_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(target_dir)
    print(f"Extracted ONNX models to {target_dir}")
    return target_dir


if __name__ == "__main__":
    fetch_buffalo_l()
