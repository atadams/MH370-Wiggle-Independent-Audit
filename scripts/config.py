"""Input-path settings for the public reproduction; no numerical operations."""
import hashlib
import os
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
REPO = Path(os.environ.get("AUDIT_REPO", ROOT.parent / "MH370x-Camera-Shake")).expanduser().resolve()
OUT = Path(os.environ.get("AUDIT_OUT", ROOT / "reproduced")).expanduser().resolve()
OUT.mkdir(parents=True, exist_ok=True)

BEE_HASH = "994fe3efc304511d348f041a97cb8a8c27fadf7a9563887dfb2a73c0ffe768e0"
VIDEO_HASH = "f11499cc30c23b6ab3cc3284bf601597c16f243e828b55d93a039fbecc07d251"
GENERATOR_HASH = "d7a068673c7c3736e5a50320ec9897f4ebdc2c450c74000e7313bd57e6a62692"
REPO_COMMIT = "772f0417bbdc0182844fda07528cb559417386e1"

def verify_file(path, expected):
    path = Path(path)
    with path.open("rb") as f:
        digest = hashlib.sha256()
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
        actual = digest.hexdigest()
    if actual != expected:
        raise ValueError(f"SHA-256 mismatch for {path}\nExpected {expected}\nActual   {actual}")
    return path

def require_bee():
    value = os.environ.get("AUDIT_BEE")
    if not value:
        raise RuntimeError("Set AUDIT_BEE to the historical BEE.dylib path (see docs/REPRODUCE.md).")
    return verify_file(Path(value).expanduser().resolve(), BEE_HASH)
