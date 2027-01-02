---
name: boosted-wtop-sf
description: >-
  Use when measuring or checking the tagging scale factor of merged W or top
  jets (AK8) in CMS data: selecting boosted semileptonic ttbar in the muon
  channel, matching AK8 jets to W and top decays in simulation, fitting the
  soft-drop mass peak in passing and failing jets, using ParticleNet W, mass
  decorrelated W or top scores from NanoAOD, deriving tagger cuts at a fixed
  QCD mistag rate, comparing with the JME jmar.json.gz ParticleNet scale
  factors, or debugging a W or top mass fit that is unstable or biased.
metadata:
  summary: Merged W and top tagging scale factors (AK8, ParticleNet) from the soft-drop mass in semileptonic ttbar
---

# Boosted W and top tagging scale factors

## Overview

In tt̄ → μν b, qq̄′ b, the muon side tags the event and the leading AK8 jet on the other side is the probe. At pT ≳ 200 GeV it often holds the whole W
(mass peak near 85 GeV), at pT ≳ 400 GeV the whole top (near 175 GeV). The soft-drop mass is fitted in jets passing and failing the tagger, with the
shared fit of the `jet-tagging-sf` skill (read that first: closure rules and fit acceptance).

## When to Use

- W or top SFs for ParticleNet (nominal or mass decorrelated) in 2016 Open Data, or another AK8 tagger with the same method
- Checking the official `ParticleNet_W_*` and `ParticleNet_Top_Nominal` SFs
- **Not** for H → bb̄ or cc̄ jets (no such peak in tt̄) or resolved W or top candidates

## Key Concepts

| Item        | Definition used                                                                                                         |
| ----------- | ----------------------------------------------------------------------------------------------------------------------- |
| Muon side   | IsoMu24 or IsoTkMu24, one tight isolated muon pT > 55 (`--mu-pt`), MET > 50, pT(μ + MET) > 100, no other lepton         |
| b jet       | AK4, pT > 30, DeepJet M, ΔR(μ) < 1.6, ΔR(AK8) > 0.8. It never touches the probe                                         |
| Probe       | Leading AK8, pT > 200 (W) or 300 (top), \|η\| < 2.4, Δφ(μ) > 2                                                          |
| Truth class | **top**: both W quarks and the b within ΔR < 0.8; **W**: both quarks, no b; **rest**: everything else, including non-tt̄ |
| Taggers     | W: `particleNet_WvsQCD`; Top: `particleNet_TvsQCD`; WMD: (Xqq + Xcc)/(Xqq + Xcc + QCD) of `particleNetMD_*`             |
| pT bins     | W 200, 300, 400, 800; top 300, 400, 480, 600, 1200 (those of `jmar`)                                                    |

## Canonical Patterns

### 1. Get the tagger cut

`jmar.json.gz` names working points by QCD mistag rate (`5p0` = 5%). The corrected release holds the cuts as `ParticleNet_*_WP`; the nine 2016 postVFP cuts there equal
those of CMS-DP-2025-010 (slide 4; score > cut, UL NanoAODv9):

| Tagger | Mistag | 2016 preVFP | 2016 postVFP | 2017  | 2018  |
| ------ | ------ | ----------- | ------------ | ----- | ----- |
| Top    | 1.0%   | 0.490       | 0.495        | 0.581 | 0.580 |
| Top    | 0.5%   | 0.738       | 0.733        | 0.801 | 0.800 |
| Top    | 0.1%   | 0.957       | 0.958        | 0.970 | 0.970 |
| W      | 5.0%   | 0.677       | 0.668        | 0.709 | 0.700 |
| W      | 1.0%   | 0.935       | 0.934        | 0.944 | 0.940 |
| W      | 0.5%   | 0.974       | 0.974        | 0.978 | 0.980 |
| WMD    | 2.5%   | 0.637       | 0.642        | 0.579 | 0.590 |
| WMD    | 1.0%   | 0.845       | 0.842        | 0.810 | 0.820 |
| WMD    | 0.5%   | 0.910       | 0.907        | 0.891 | 0.900 |

The mistag rate is defined for AK8 QCD jets with 400 < pT < 600 GeV: tagged / all, without a mass window, except WMD, which requires 65 < mSD < 105 GeV in
the numerator only. For another tagger, derive the cut in QCD simulation, and test your setup with `--check` on the numbers above:

```bash
python3 <skill>/scripts/qcd_jets.py --input root://eospublic.cern.ch//eos/opendata/cms/mc/.../QCD_HT500to700_.../<file>.root --output qcd_ht500_1.npz
python3 <skill>/scripts/derive_wp.py --dir <npz dir> --xsec xsec.json --check cuts.json --out wp.json     # 21 files, 10 M jets
# CHECK W    1p0: cut 0.934 mistag 1.223 +- 0.011 %     (nominal 1.0)
# CHECK WMD  1p0: cut 0.842 mistag 1.106 +- 0.012 %     (nominal 1.0)
# CHECK Top  1p0: cut 0.495 mistag 1.605 +- 0.012 %     (nominal 1.0)
```

### 2. Closure, then data

```bash
A="--skims <dir> --samples samples.json --golden golden.json --lumi-csv pp_2016lumibyls.csv"
python3 <skill>/scripts/wtop_sf.py $A --tagger W --cut 0.934 --wp-name 1p0 --closure 0.9 --closure-mode both --split-seeds 1-8 --closure-lumi 12 --cache w.npz --out c_1p0.json   # 3 min
python3 <skill>/scripts/wtop_sf.py $A --tagger W --cut 0.934 --wp-name 1p0 --out w_1p0.json --plots plots/      # then judge_bins.py with all working points
# W pt 200-300: N pass/fail ... SF ... +- ... (stat ...) chi2/ndf ... p ... status ok method_shift ... err_total ...
```

`--official` adds the official SF of the working point `--wp-name` from the corrected JME release (path in the script); use it only after your own result is final. `--ratio-prior` sets the uncertainty of the W : top yield ratio (default 0.2; 0 lets both float).
Look at every fit plot: the W and top peaks must be described in pass **and** fail.

### 3. Systematics

In the fit: pileup, muon SF, prefiring, ISR, FSR, QCD scales, top pT reweighting, jet energy scale (JME total), jet mass scale ±2% and resolution ±10%. To be varied by
hand: `--mu-pt 30`, `--ratio-prior 0.05` (closest to CMS-DP-2025-010: 5% per merged class) and 0.4, the matching radius, the mass range (`--mrange 60 200`), the run era (`--era G`, `H`), and the tt̄ generator if a second sample is used. Turn the shifts into
uncertainties with `combine_shifts.py` (`jet-tagging-sf`, pattern 5): ratio prior `same`, muon pT and mass range `nested`, era `era`.

## Gotchas

- **Do not read `jmar.json.gz` from jsonpog-integration for 2016.** Copies older than 2026-11-11 have the preVFP and postVFP ParticleNet SFs swapped. `--official` reads
  `/cvmfs/cms-griddata.cern.ch/cat/metadata/JME/Run2-2016postVFP-UL-NanoAODv9/2026-11-11/jmar.json.gz`.
- **The fit assumes that the mass shapes in pass and fail do not depend on the SF.** If the lowest-score passing jets fail instead (`--closure-mode score`), an injected
  0.90 comes back shifted, on the same events, by:

  | Tagger | Shift per working point, lowest to highest pT bin                                                             |
  | ------ | ------------------------------------------------------------------------------------------------------------- |
  | W      | 5p0: −0.095, −0.037, −0.013; 1p0: −0.032, −0.024, −0.024; 0p5: −0.018, −0.016, −0.018                         |
  | WMD    | At most −0.010 at every working point                                                                         |
  | Top    | 1p0: −0.038, −0.035, −0.018, −0.010; 0p5: −0.030, −0.025, −0.011, −0.001; 0p1: −0.016, −0.007, −0.012, −0.002 |

  W 5p0 at 200 to 300 GeV fails the closure rule: mean bias −0.109 with a fit error of 0.060 (eight random halves). Data fits add the shift to `err_total`.

- **Loose cuts may give no SF, only a limit.** ε_MC is 0.85 to 0.93 for W 5p0, 0.91 to 0.96 for Top 1p0 and 0.86 to 0.94 for Top 0p5, so SFs near or above 1 end at ε_data = 1
  (status `one-sided`). Injecting 1.02 into W 5p0 at 200 to 300 GeV gave no SF, but a 95% lower limit of 0.91.

- **The mistag definition changes the cut a lot.** The 1% W cut is 0.934 (official, 400 < pT < 600), but 0.967 for jets with pT > 200 and 0.994 inside a
  65 to 105 GeV mass window. Comparing an SF measured at one of these with the official SF is wrong. Use the table above.
- **The top mistag rate depends on the b content of the QCD sample.** At the official 1% cut the HT-binned Madgraph QCD gives 1.6%, and 1.2% without jets that contain
  b hadrons (4.5% of the jets). The W rates change by about 1% of their value. Take the official cut; do not retune it to your QCD sample.
- **Only about half of the jets in the mass window are merged.** 51% of tt̄ jets with 65 < mSD < 105 are merged W, and 51% with 105 < mSD < 210 and
  pT > 400 are merged top. Counting in a window is not an efficiency.
- **300 to 400 GeV is not a merged-top bin.** Most tops there are not contained in R = 0.8; the bin has large errors in every test.
- **Nominal ParticleNet scores depend on the jet mass**, so the passing background peaks under the signal. Take the background shape from simulation separately
  in pass and fail; never extrapolate it from fail to pass.
- **Low statistics give SFs at the limit.** With 2.5 /fb, the closures gave 0.87 ± 0.06 (W) and 0.85 ± 0.07 (top) for an injected 0.90, and 3 of 14 bins were unusable.
- **Near ε_data = 1 the variations cannot be tested.** In the 2016G+H data Top 0p5 at 600 to 1200 GeV had an SF, but its mass range, muon pT and run era fits were all one-sided, so its total error was
  little more than the fit error. Do not quote such a bin (`jet-tagging-sf`, pattern 5).
- **The truth definition of the official SFs was not verified.** Here a jet is merged if the quarks are within ΔR < 0.8. A difference from the official SF can come from this definition, the
  mass range or the bound at ε_data = 1, and only one tt̄ generator was used.
- **Reads from eospublic time out** (`Operation expired`), and a job that hides it writes too few jets. `qcd_jets.py` retries and fails loudly.

## Reference Files

- [scripts/wtop_sf.py](scripts/wtop_sf.py): selection, truth classes, fit, closure, plots, official comparison
- [scripts/qcd_jets.py](scripts/qcd_jets.py): QCD AK8 jets for the working points
- [scripts/derive_wp.py](scripts/derive_wp.py): cuts at fixed mistag rates, for several definitions

## Docs

- Official method, cuts and scale factors, CMS-DP-2025-010: <https://cds.cern.ch/search?p=CMS-DP-2025-010>
- CMS W and top tagging performance: <https://arxiv.org/abs/2004.08262>
- ParticleNet: <https://arxiv.org/abs/1902.08570>
- jsonpog-integration (JME `jmar.json.gz`): <https://gitlab.cern.ch/cms-nanoAOD/jsonpog-integration>
