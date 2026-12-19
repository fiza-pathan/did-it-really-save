"""Download the Reduced A11y-CUA dataset (no video/audio) at a pinned revision.

Usage (from the project root):
    .venv\\Scripts\\python.exe scripts\\download_data.py

Writes to data/raw/Reduced-A11y-CUA/. The per-tab HTML page dumps (*.html, ~0.9 GB)
are skipped: the project uses only accessibility-tree text, event logs and metadata.
"""
from pathlib import Path

from huggingface_hub import snapshot_download

REPO_ID = "berkeley-hci/Reduced-A11y-CUA"
REVISION = "26ee1103f74436cb7051543ba65d0c57902c0eb6"  # commit of 2026-08-05
OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "raw" / "Reduced-A11y-CUA"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = snapshot_download(
        repo_id=REPO_ID,
        repo_type="dataset",
        revision=REVISION,
        local_dir=OUT_DIR,
        ignore_patterns=["*.html"],
        max_workers=8,
    )
    print("downloaded to", path)


if __name__ == "__main__":
    main()
