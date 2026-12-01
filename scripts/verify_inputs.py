"""Verify exact inputs without executing them."""
from config import REPO, REPO_COMMIT, require_bee, verify_file, GENERATOR_HASH, VIDEO_HASH
import subprocess

commit = subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "HEAD"], text=True).strip()
if commit != REPO_COMMIT:
    raise ValueError(f"Unexpected repository commit: {commit}; expected {REPO_COMMIT}")
hashes = {
    "tools/ae_wiggle.py": GENERATOR_HASH,
    "tools/search_wiggle.py": "2a53782293fc232a256e20746522b3afeef156449b7ec3e5145e4ae5dd72239b",
    "tools/fit_wiggle.py": "c7d446c08b67253a49419ed9c7e6bc0b378fe1ed4533f3eff51eca9754fbb54c",
    "tools/measure_shake.py": "89c6f503d0789232a9862d1e80effbf8c7edb216e6254ed15c89b40b74e34921",
    "data/measured_shake.csv": "193333b11f35ad24b137adbea94c87f676ead442824a0a76e6b06103e655d60a",
    "videos/drone.mp4": VIDEO_HASH,
}
print("Verified Adobe binary:", require_bee())
for rel, expected in hashes.items():
    print("Verified:", verify_file(REPO / rel, expected))
print("Verified repository commit:", commit)
