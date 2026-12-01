# Reproduce the audit

The numeric runner is specific to the **exact historical macOS x86-64 BEE.dylib** identified in the report. It uses fixed image-relative addresses. Do not run it against any different binary. The runner does not install After Effects, modify the supplied executable, or interact with its licensing. Its two in-memory context redirects are described in the report.

## 1. Obtain the source inputs

- Download the historical Adobe After Effects 12.2.1x5 Mac installer from [MacUpdate's old-version page](https://adobe-after-effects.macupdate.com/app/mac/3151/adobe-after-effects/old-versions) and extract its assets. The original audit used the `AdobeAfterEffects12AllTrial-290114014417` package.
- Locate the following file within the extracted package:

  `Assets1/universal/Professional/Adobe After Effects CC.app/Contents/Frameworks/BEE.dylib`

- Obtain West's repository and use the exact audited commit (a detached checkout is fine):

```sh
git clone https://github.com/MickWest/MH370x-Camera-Shake.git
git -C MH370x-Camera-Shake checkout 772f0417bbdc0182844fda07528cb559417386e1
```

The expected SHA-256 of BEE.dylib is:

```text
994fe3efc304511d348f041a97cb8a8c27fadf7a9563887dfb2a73c0ffe768e0
```

The video expected in West's checkout, `videos/drone.mp4`, has SHA-256:

```text
f11499cc30c23b6ab3cc3284bf601597c16f243e828b55d93a039fbecc07d251
```

All other input hashes are in [the audit report](AUDIT.md).

## 2. Set up the environment

Prerequisites: macOS on Apple Silicon with Rosetta (or an x86-64 Mac), Xcode Command Line Tools, Python 3.10 or later, NumPy, and FFmpeg/ffprobe on PATH. The original audit used Python 3.15.2, NumPy 2.5.5 and FFmpeg 9.1. Different decoders or numerical libraries may cause small differences in the video-measurement or fitting results; the original binary comparisons remain independently checkable.

From the root of this repository:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

export AUDIT_REPO="/absolute/path/to/MH370x-Camera-Shake"
export AUDIT_BEE="/absolute/path/to/BEE.dylib"
```

## 3. Run the audit

```sh
./run_audit.sh
```

This verifies the source hashes and runs the numerical tests, independent image registration, West's measurement tool, independent restricted search with 32 null controls, modern-generator comparator, direct Adobe held-out fit, and West's fit. A complete 200-seed original repository search is optional:

```sh
AUDIT_FULL_SEARCH=1 ./run_audit.sh
```

The results are written to `reproduced/` (override with `AUDIT_OUT`). The files under `results/` remain unchanged. Select an alternate Python executable via `AUDIT_PYTHON` if necessary. The scripts use environment variables rather than absolute machine-specific paths.

## 4. Inspect the original instructions

The following uses the original file, not a disassembly from West's repository:

```sh
shasum -a 256 "$AUDIT_BEE"
nm -n "$AUDIT_BEE" | c++filt | grep -E 'BEEp_Noise3|BEEp_CPropertyDispatcher::wiggle|BEEp_DowngradeFixedStrmType|BEE_LayerIndex'
O="$(xcrun --find llvm-objdump)"
"$O" -d --start-address=0xcf0b0 --stop-address=0xcf580 "$AUDIT_BEE"
"$O" -d --start-address=0xebe23 --stop-address=0xec008 "$AUDIT_BEE"
"$O" -d --start-address=0xb7f20 --stop-address=0xb98e0 "$AUDIT_BEE"
```

The numerical test harness is compiled as Intel code, so Rosetta must be available on Apple Silicon. It maps the original numerical code and data into a private process image; the disk file is never changed. The two context boundary redirects are not changes to the noise or wiggle arithmetic.

The independent search ranks candidates using the training data only. Its next-half correlations are recorded for each winning training start but are not used to rank candidates. The direct fit uses the original executable instructions, not West's Python generator.

## 5. Compare results

Consult [the preserved results](../results/README.md) and [the audit report](AUDIT.md). The raw numerical comparisons show each independently selected input alongside the two observed outputs. Note the deliberate extreme-int32 stress test and the documented limits of the dispatcher-block execution.
