# Independent audit of the After Effects wiggle() reconstruction

**Independent numerical verification of Mick West's reconstruction of Adobe After Effects 12.2.1x5, and replication of the camera-shake analysis.**

Tony Adams directed this audit on December 1, 2026, and an OpenAI agent carried it out. Its objective was to test whether the historical numerical generator faithfully reproduces Adobe's original code or was influenced by the target IR video. The prompt explicitly required an independent assessment, including counterevidence and limitations.

## Main finding

Adobe’s original noise routine and the arithmetic block of its `wiggle()` dispatcher, run outside After Effects from the historical Mac library `BEE.dylib`, matched West’s unmodified Python implementation exactly for **26,000 in-range noise samples and 19,500 wiggle-component samples**. Every element of the gradient and permutation tables also matched.

| Independent comparison | Values | Exactly equal |
|---|---:|---:|
| Gradient table (including padding) | 24,582 | 24,582 |
| Permutation table (including padding) | 8,194 | 8,194 |
| In-range noise samples | 26,000 | 26,000 |
| Wiggle component outputs | 19,500 | 19,500 |

The extreme out-of-range stress test did find discrepancies; the report also identifies API differences in octave limits and scope. Neither changes the relevant one-octave results.

A separate image-registration and parameter-search method recovered the same wiggle parameters. With amplitudes and sampling phase fitted using only the first half, Adobe's original code predicted held-out frame-to-frame edge motion at 24 fps with correlations of 0.993 (vertical) and 0.980 (horizontal).

**This is evidence about the numerical generator and the measured motion, not a conclusion about the authenticity of the entire video.**

## Methods and scope

West’s repository already contained an earlier AI audit. The parameter search and fit were run with West’s reported settings known. This audit measured the same wing and nose edges using a different image-registration method. The second half was held out of this audit’s fit. West had already analyzed those frames.

The numerical test ran Adobe’s noise routine and the arithmetic block of its `wiggle()` dispatcher outside After Effects. The harness supplied the property code, seed, time, and other inputs. See [section 3 of the audit report](docs/AUDIT.md#3-direct-execution-and-independent-numerical-tests).

## Examine the evidence

- [Full audit report](docs/AUDIT.md) — methods, binary offsets, provenance, actual results, and limitations.
- [Exact original ChatGPT audit prompt](docs/PROMPT.md) — the instructions supplied before the audit.
- [Reproduction guide](docs/REPRODUCE.md) — obtain the source inputs, verify their hashes, and run the tests.
- [Published numerical results](results/README.md) — raw per-input outputs, independent measurements, searches, fits and logs.
- [Source code](scripts/) — original numerical harness and independent Python analysis, with portable paths and input-integrity checks added for public reproduction.

The files under `results/` are the original audit outputs; additional runs are written under `reproduced/` by default. The audit report is preserved from the original session (its reference to the evidence archive refers to the same material now organized in this repository).

## Source material

- Historical Adobe After Effects installer: [MacUpdate — Adobe After Effects old versions](https://adobe-after-effects.macupdate.com/app/mac/3151/adobe-after-effects/old-versions). The downloaded app bundle reports 12.2; its executable contains version 12.2.1x5.
- Mick West's [MH370x-Camera-Shake](https://github.com/MickWest/MH370x-Camera-Shake), pinned to commit [772f0417bbdc0182844fda07528cb559417386e1](https://github.com/MickWest/MH370x-Camera-Shake/tree/772f0417bbdc0182844fda07528cb559417386e1).

Neither the Adobe installer nor the video is redistributed here. Reviewers obtain their own copies from the identified sources and compare SHA-256 hashes before executing the harness. The original repository was not modified.

## Review independently

The intent is to make the audit reproducible without trusting ChatGPT, West, or the author. Start with the raw numerical comparison and the C/assembly harness; examine the parameter search and fitting as separate stages. The report addresses limitations in each stage.
