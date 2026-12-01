# Independent audit of Mick West's After Effects wiggle() reconstruction

**Date:** December 1, 2026  
**Scope:** historical macOS After Effects 12.2.1x5 numerical code, the repository generator, parameter search, and first 240 frames of the supplied IR video.  
**Repository:** `/Volumes/Barney/OpenSourceProjects/MH370x-Camera-Shake`  
**Commit:** `772f0417bbdc0182844fda07528cb559417386e1`  
**Installer:** `/Volumes/Barney/Users/aadams/Downloads/AdobeAfterEffects12AllTrial-290114014417`

## Executive finding

The evidence supports the numerical fidelity of West's historical generator very strongly. I independently located the original Adobe machine code, executed its original noise routine and the numerical block of its wiggle dispatcher, and compared them with the unmodified Python implementation. All 26,000 in-range three-coordinate noise outputs, 19,500 wiggle component outputs, 24,582 gradient components and 8,194 permutation entries were exactly equal as numerical values. Noise and wiggle output bit patterns were also identical in the sampled in-range cases. No video-derived adjustment is needed to obtain the results.

The matching search and subsequent motion fit are distinct stages. The search does use target measurements and the fit explicitly optimizes coefficients against motion; this is legitimate model selection and estimation, but it gives rise to multiple-testing and identifiability limitations. Using an independently measured edge-registration series, a separate first-half search recovered the same settings; the original Adobe numerical routines predicted the withheld half especially well at 24 fps with an approximately quarter-frame sampling offset.

This is evidence that the particular motion contains a very close match to historical Adobe wiggle noise. It is **not** a determination of the video’s authenticity, the origin of all its imagery, the workflow that produced it, the actual expression amplitudes in degrees, or a unique underlying camera rig.

## 1. Evidence and provenance

The app bundle's Info.plist reports version 12.2. The executable itself contains `12.2.1x5`. The launcher is a 64-bit Intel Mach-O; the relevant expression implementation is in its bundled `Contents/Frameworks/BEE.dylib`, not in AddGrain or another effect plug-in.

| Item | SHA-256 |
|---|---|
| Adobe After Effects CC.app/Contents/MacOS/After Effects | d9360b11609560bb5e85ddf72617e3cbf04632991b21402077de6b994dfe18cd |
| Contents/Frameworks/BEE.dylib | 994fe3efc304511d348f041a97cb8a8c27fadf7a9563887dfb2a73c0ffe768e0 |
| tools/ae_wiggle.py | d7a068673c7c3736e5a50320ec9897f4ebdc2c450c74000e7313bd57e6a62692 |
| tools/search_wiggle.py | 2a53782293fc232a256e20746522b3afeef156449b7ec3e5145e4ae5dd72239b |
| tools/fit_wiggle.py | c7d446c08b67253a49419ed9c7e6bc0b378fe1ed4533f3eff51eca9754fbb54c |
| tools/measure_shake.py | 89c6f503d0789232a9862d1e80effbf8c7edb216e6254ed15c89b40b74e34921 |
| data/measured_shake.csv | 193333b11f35ad24b137adbea94c87f676ead442824a0a76e6b06103e655d60a |
| videos/drone.mp4 | f11499cc30c23b6ab3cc3284bf601597c16f243e828b55d93a039fbecc07d251 |

The library contains an embedded code signature. I recomputed SHA-1 for all 1,937 signed 4,096-byte code pages: zero mismatches. OpenSSL verified the CMS signature against the embedded code directory with chain validation disabled. The certificate identifies Developer ID Application: Adobe Systems, Inc. (JQ525L2MZD), issued by Apple's Developer ID Certification Authority; the signed signingTime attribute is 2014-01-29 05:27 UTC. Current macOS `codesign --verify` reports `CSSMERR_TP_NOT_TRUSTED`, so I do not claim a currently valid trust chain or independent trusted timestamp. This is strong integrity evidence for the supplied historical binary; no external chain of custody for the download is established here.

The repo had one pre-existing untracked `.python-version`. No tracked changes were made. All outputs were written outside the repo and installer.

## 2. Independent static examination of Adobe's original code

I obtained symbol addresses using `nm -n` and disassembled relevant ranges with Apple's LLVM objdump. The significant addresses below are virtual addresses relative to the dylib image, not process ASLR addresses.

| Operation | Adobe evidence in BEE.dylib | West's implementation |
|---|---|---|
| Initial pseudorandom state | 0x563840: 0x496347CD | START = 0x496347CD |
| LCG recurrence | 0xcf0f0–0xcf139: multiply 0x41C64E6D and add 0x3039 | multiply 1103515245, add 12345, modulo 2^32 |
| Gradient table size | 0xcf156: compare with 0x1000 | 4,096 |
| Gradient coordinate construction | 0xcf102–0xcf150: mask 0x1fff, subtract 4096; 0xcf123, 0xcf161, 0xcf178 convert zero-extended 32-bit result as 64-bit integer | same, including unsigned wrap for negative values |
| Normalization | 0x373fa8: 1/4096; 0xcf18c–0xcf198 sqrt and division | same |
| Permutation shuffle | 0xcf1ba–0xcf1f8: iterate from 4095 down to 1, choose index with mask 0xfff, continuing same state | same |
| Repeat/padding | 0xcf210–0xcf24e copies 4098 entries | same 8194 entries |
| Noise coordinate offset | 0x36de58: 65536; 0xcf267 and subsequent signed 32-bit truncations | offset and truncation |
| Interpolation | 0x373fb0 = -2; 0x36dec8 = 3; cubic smoothstep, dot products, trilinear interpolation | same |
| Output scaling | 0xcf567 multiplies by 3 | 3.0 |
| Layer/seed factors | 0x374008 = 0.5123; 0x374010 = 0.3373 | same |
| Property and dimension divisors | 0x374018 = 7.3923; 0x374020 = 2.5271 | same |
| Coordinate offsets | 0x374028 = 0.17312; 0x374030 = 0.47512; 0x374038 = 0.761234 | same |
| Octaves | 0xebf70–0xebfe5: multiply contribution by amplitude, multiply amplitude by amp_mult, double time coordinate, repeat while octaves exceeds iteration count | same for 0 < octaves <= 10 |

The unusual unsigned conversion is especially important. The historical code explicitly zero-extends the masked, subtracted 32-bit integers before converting them to double. This produces very large positive gradient coordinates when the nominal signed result would be negative. West did not invent this quirk to improve the match: it is present in the signed historical executable itself.

The dispatcher is `BEEp_CPropertyDispatcher::wiggle` at 0xeb050. Its numerical block at 0xebe23–0xec007 constructs:

- a = property_code / 7.3923 + 0.17312
- b = dimension / 2.5271 + seed * 0.3373 + 0.47512
- c = frequency * (time + 0.761234) + seed * 0.5123

It swaps c into the coordinate for the dimension (0, 1, or 2) and adds successive noise contributions to the base value. West's generator returns the offset rather than base-plus-offset. Adobe calls its stream-path-to-seed function at 0xebe71 and its noise routine at 0xebf86.

I also examined `BEEp_DowngradeStreamPath` (0xb98e0), which delegates fixed properties to `BEEp_DowngradeFixedStrmType` (0xb7f20). The latter constructs a mapping of named stream symbols and integers. The original symbols and immediate stores independently support the important property labels:

| Stream | Store address | Code |
|---|---:|---:|
| Anchor point | 0xb8076 | 2 |
| Position | 0xb8146 | 3 |
| Scale | 0xb8216 | 4 |
| Rotate Z | 0xb82e6 | 5 |
| Opacity | 0xb83b6 | 6 |
| Rotate X | 0xb86f6 | 10 |
| Rotate Y | 0xb87c6 | 11 |
| Orientation | 0xb8896 | 28 |
| Zoom | 0xb8966 | 12 |

The dispatcher obtains the default seed from `BEE_LayerIndex` (0x157fa0); the index is a zero-based vector offset (0x15806b–0x158074). The dispatcher can replace this with a supplied expression seed; the numerical test below supplies the resolved seed directly. I did not recreate the original scripting-engine and layer-object context end to end. A cross-reference scan found the specific table/initialization state references within the noise routine itself rather than a separately identified video-dependent caller.

## 3. Direct execution and independent numerical tests

The Mac can run Intel code through Rosetta. I built a small Intel C/assembly runner that maps the original dylib's __TEXT and __DATA into a private process image. For noise, it directly calls the original `BEEp_Noise3` at 0xcf0b0; that routine has no external calls. It initializes its own original tables. I then read the generated tables from that same image.

For wiggle, the harness enters the original dispatcher numerical block at 0xebe23 with a synthetic stack frame containing a base value of zero, independently generated seed, resolved stream/property code, rational time, frequency, amplitude, octaves and amplitude multiplier. Two context boundaries in the private image are redirected: the stream-path lookup returns the supplied numeric property code, and the dispatcher continuation returns to the harness. The arithmetic and call to original noise remain the original machine instructions. The installer and repository files are untouched. This deliberately does not claim a complete GUI/API execution.

Independent input generator: NumPy PCG64 with fixed seed 0x7D36A9E2, chosen for this audit, not derived from video data. The numeric script does not read the measured CSV or the video. Tests:

- 20,000 XYZ triples uniform on [-2000, 2000].
- 3,000 triples around integer boundaries (including exactly integral coordinates).
- 3,000 XYZ triples uniform on [-10^8, 10^8], within Adobe's signed 32-bit conversion range.
- 6,500 independent wiggle input tuples: raw property codes 1–255, integer and fractional seeds approximately -100 to +100.75, signed rational times, frequencies 0.13–28.7, signed amplitudes up to 70, integer and fractional octaves from 0.3 to 10, and signed amplitude multipliers. Three components per tuple.
- 20 extreme XYZ triples outside the conversion range as a separate stress test.

| Comparison | Values | Exactly equal | Maximum absolute error |
|---|---:|---:|---:|
| Gradient components (including repeated/padded table) | 24,582 | 24,582 | 0 |
| Permutation entries (including repeated/padded table) | 8,194 | 8,194 | 0 |
| Uniform coordinates | 20,000 | 20,000 | 0 |
| Grid boundary coordinates | 3,000 | 3,000 | 0 |
| Large in-range coordinates | 3,000 | 3,000 | 0 |
| Wiggle components, three dimensions | 19,500 | 19,500 | 0 |
| Extreme out-of-range coordinates | 20 | 0 | 8.27 × 10^97 |

For all 45,500 in-range noise/wiggle outputs, IEEE double bit patterns also matched upon reading the CSV outputs. All in-range errors (mean, RMSE and maximum) were zero. The repeated table sizes are not independent random observations; they are included to demonstrate full table replication.

Actual discrepancies:

- Adobe uses signed 32-bit coordinate conversion; West uses NumPy int64. At extreme coordinates beyond the signed 32-bit range, results diverge wildly. These are not remotely representative of the fitted video's coordinate range.
- Adobe's block yields zero added motion for octaves <= 0 (verified by executing it); its argument handling caps octaves at 10 (0xeb725 compares against the double 10 at 0x36d4e8). The current Python implementation instead rejects both out-of-range cases. This is a real API fidelity difference, disclosed in its source; not relevant to the one-octave match.
- The wrapper uses already resolved property codes and rational time. Full expression coercion, time quantization, layer nesting, property-specific constraints and arbitrary stream paths were not exercised through an actual After Effects project. Python accepts raw seconds rather than modeling the entire host time handling.
- I did not independently obtain the historical Windows executable in this task or validate the modern noise variant against an actual modern Adobe binary. Do not generalize the exact-equality result beyond the tested historical Mac binary and numerical domain.

## 4. Examination for target contamination

I inspected the generator, measurement, search and fit source. The current generator contains a deterministic recurrence, arithmetic, tables and a version switch. The generation path (tables -> noise3 -> wiggle) does not read files, import video measurements, refer to the target frame numbers, or select special behavior based on the fitting parameters.

The generator selftest has hardcoded expected eight-frame sequences for both versions and a fixed example with the winning seed/frequency/start; those are circular as a validation of independent provenance, but **not inputs to generation**. The repo's earlier commit (`a175630`) and current commit differ in this generator only by the octave-range guard. The other code, docs, and audit outputs contain target-specific quantities openly: the video itself, the measurement CSV, known winning settings, stored expected results and plots. Their existence does not show dependence of the mathematical generator on the target.

The most important test is not a textual search for suspicious data: the original Adobe machine code independently produces precisely the same tables and output across unconnected inputs. A video-derived alteration of the mathematical algorithm is contradicted by this result. The study cannot establish the author's private intentions, prove there was no informal tuning of measurement or search choices before publication, or audit unprovided earlier experiments.

## 5. Parameter search

### Reproduction of West's full search

I decoded the supplied 1280 × 720 video independently via the repo measurement tool and regenerated the 240-row CSV. All three reported motion columns matched the committed CSV at its published precision (maximum difference 0.0000 px for wing, nose, robust nose). This rules out a substituted motion table in the audited copy, but does not by itself establish the adequacy of the edge extraction.

The full unmodified search (6 properties, 200 seeds, 25 frequency choices, 5 frame rates, 2 component choices, and all integer starts over the first nominal noise cycle) ran to completion. 150,000 candidate settings, 300,000 component settings, **4,337,388,000 start windows per measured axis** were scored.

| Direction | Top candidate | Pearson r |
|---|---|---:|
| Wing/up-down | X Rotation, seed 1, 12 Hz, 23.976, dim 0, start 36 | +0.976 |
| Nose/left-right | Y Rotation, seed 2, 13 Hz, 23.976, dim 0, start 36 | −0.912 |

Repository-reported largest non-"relative" candidate correlations (reproduced): 0.474 and 0.496. The grouping heuristic labels a candidate relative if both its frequency/fps ratio and seed are sufficiently close irrespective of its property, start or observed correlation; it is not a rigorous familywise probability statistic. Several alternative nearby properties and timing aliases achieve high correlations. The scalar-property dimension-1 hypotheses also are not physical scalar expression components, although the winners are dimension 0.

### Independent measurement and independently written search

I used a different image measurement, with the wing and nose regions selected from the first decoded frame before calculating their wiggle correlations. For each vertical wing profile and horizontal nose profile, the positive edge gradient was normalized and registered to the first frame's local derivative template over ±8 pixels. Integer peaks were refined with a three-point parabolic estimate; the per-profile shifts were aggregated by the median. Unlike West's half-brightness crossings and line regressions, this is a local gradient-template registration. The two methods share the underlying image edges, so they are not statistically independent observations of separate physical events.

The search used only the first 120 frames, independently constructed correlation scoring, and a grid of 9 property codes including position/anchor/opacity, seeds 0–4, frequencies 2–30 Hz (integer), five fps choices and the appropriate scalar/vector dimensions. It used the generator already validated against Adobe (not the repo's search code), with one octave at amplitude 1. Each component was searched over the first nominal period's integer starts. 12,325 component settings and 138,622,335 start windows per target.

| Direction | Winning candidate | Training r (0–119) | Held-out r (120–239; no new search) |
|---|---|---:|---:|
| Wing | property 10, seed 1, 12 Hz, 23.976, dim 0, start 36 | +0.978709 | +0.954643 |
| Nose | property 11, seed 2, 13 Hz, 23.976, dim 0, start 36 | −0.800089 | −0.846656 |

The independent metric is less favorable for the nose than West's robust edge measurement, but the same settings and same start still win. In this search, independently phase-randomized controls (16 per direction, preserve the amplitude spectrum of the detrended first-half series) gave absolute maximum training correlations across the identical grid of 0.556–0.641 (median 0.585). None reached either observed maximum. This is a descriptive control, not a calibrated universal probability of coincidence: only 32 surrogates and a restricted grid, and phase randomization does not include every plausible real motion or processing null.

I applied the identical restricted grid to the repository's modern variant as a comparator (not independently authenticated against a modern binary). Its maxima were |r| = 0.601 wing and 0.602 nose, with holdout r = −0.019 and +0.089 respectively. This is notably unlike the tested historical generator.

## 6. Fitting and held-out prediction using Adobe itself

The original repo fit separately estimates the amplitude of both candidate wiggles in each motion direction and a quadratic drift. Its full-series 2014 fits were r = 0.98856 wing (97.72% of detrended variance; residual SD 0.1423 px) and r = 0.93952 nose (88.27%; residual SD 0.2282 px). The robust nose fit was r = 0.9730. These are in-sample fits, not proofs of camera geometry.

I then used only original Adobe machine-code wiggle values, with property, seed, freq and start fixed at the two recovered settings. I tested a common sampling phase from -0.50 to +0.50 frame in 0.01 increments, and fit the two amplitude coefficients plus a constant drift in first differences in **training steps within frames 0–119**. I evaluated the unchanged fitted model on steps within frames 120–239, with no fit to those test steps. I repeated the test separately at 24000/1001 fps and 24 fps.

| Measurement | Timeline fps | Train-selected phase | Held-out wing RMSE (px/step) | Held-out nose RMSE (px/step) | Held-out step r wing/nose |
|---|---:|---:|---:|---:|---:|
| Independent registration | 23.976 | +0.16 | 0.2410 | 0.2582 | 0.9750 / 0.9473 |
| Independent registration | 24.000 | +0.26 | **0.1281** | **0.1630** | **0.9929 / 0.9799** |
| Recomputed repo threshold edges | 23.976 | +0.16 | 0.2181 | 0.2210 | 0.9786 / 0.9526 |
| Recomputed repo threshold edges | 24.000 | +0.25 | **0.0725** | **0.1062** | **0.9976 / 0.9900** |
| Recomputed repo wing + robust nose | 23.976 | +0.16 | 0.2181 | 0.2282 | 0.9786 / 0.9544 |
| Recomputed repo wing + robust nose | 24.000 | +0.25 | **0.0725** | **0.1274** | **0.9976 / 0.9860** |

A constant-step predictor fitted on the training steps has held-out RMSE 1.0728 px/step (wing) and 0.8057 (nose) on the independent registration. Thus the strong fit is not merely to the slow mean trend or simple zero-motion baseline. The original Adobe values predict subpixel frame-to-frame motion not used to estimate phase or coefficients. The clock test supports 24 fps with approximately quarter-frame timing, not a unique 23.976 fps timeline.

The held-out split is an independent computational check within the same already-studied clip, not a completely untouched external test set. The study benefits from known candidate space and an already known first-10-second interval. Neither this fit nor the repo fit renders the full project with a physically constrained camera model, models every projection/motion-blur effect, or identifies literal camera angles and scene geometry.

## 7. Methodological limitations and alternative explanations

1. **Algorithm vs discovery.** A deterministic algorithm may be faithfully reconstructed even if a subsequent search is motivated by the video. That is what the evidence here supports: the generator is authentic to this historical Adobe binary, while parameters are discovered from the video.
2. **Look-elsewhere and selection effects.** Billions of highly dependent start windows were considered. Neither the raw r values nor maximum-correlation comparisons directly yield a reliable universal p-value. The chosen interval and grid cannot be treated as preregistered; the holdout and phase-randomized controls reduce, but do not eliminate, selection concerns.
3. **Nonuniqueness.** Nearby properties, seeds, frequency/fps ratios, repeated noise cycles and fractional times can give related solutions. Integer start 36 is the best on the reported grids, not proof of a unique absolute start time. The underlying signal is periodic over 4096 noise units, not generally a perfectly repeating integer-frame sample sequence.
4. **Fitting freedom.** The cross-axis mixing coefficients and drift terms are legitimate nuisance parameters but not independently validated camera projection. Amplitudes are in edge-motion pixels per unit wiggle, not directly degrees. The very good out-of-sample step prediction is important because it limits what those freely fitted coefficients can explain by overfitting.
5. **Measurement.** The edges move less than a pixel RMS and compression, blur, scene elements and threshold selection can affect the readings. West's robust nose measure and my gradient-registration results differ in absolute fit quality, although both recover the same settings and clock preference.
6. **Stabilization.** Estimating and removing real camera motion is a different operation from generating these specific deterministic offsets. Stabilization or later editing could alter or introduce a motion signal, including via an Adobe expression or a mathematically equivalent sequence. Simply labeling the observation "stabilization" does not explain why independent historical Adobe values predict the two measured series; a concrete alternative mechanism should be tested against the same held-out prediction and pixel data.
7. **Scope.** The analysis concerns the opening segment and these two edge measures, not the authenticity of the whole IR video, the alleged event, or other video features.

## Conclusion

**Historical mathematical reconstruction:** independently verified to exact numerical equality for the tested in-range inputs; limited by documented/identified API and extreme-coordinate differences.

**Video-derived manipulation of the generator:** no evidence in the audited implementation; strong contradictory evidence from signed historical code and thousands of unrelated numerical inputs.

**Search and motion fit:** reproducible; same first-half winners under an independently implemented search and an alternative measurement; strong withheld second-half prediction from original binary routines. Target-influenced parameter selection is explicit, but distinct from fabricating a generator.

**Inference:** the opening motion measurements are extraordinarily well explained by the historical wiggle waveforms, especially with the 24 fps, quarter-frame sampling model. The result is much stronger than an assertion based solely on visual similarity. It does not establish a unique camera configuration or settle whether and how the video was captured, edited, stabilized or synthesized.

## Reproducibility

See the accompanying audit evidence archive for the C/assembly harness, independent Python scripts, raw comparison CSVs, generated edge measurements, search logs and JSON, and fit results. The full 300,000-row repository search result is included. The signed Adobe binary and video are not redistributed; the scripts refer to the exact local files named above.
