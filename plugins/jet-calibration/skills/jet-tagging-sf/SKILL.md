---
name: jet-tagging-sf
description: >-
  Use when measuring a data/MC scale factor for any jet tagger in CMS with a
  pass/fail template fit, or when checking one: defining SF, efficiency and
  working point, fitting passing and failing jets simultaneously with MC
  templates and systematic nuisances, deciding which yields may float, running
  closure tests with an injected scale factor, comparing with the official
  BTV or JME correctionlib JSON (btagging, ctagging, jmar), or debugging a fit
  that returns a scale factor at its limit, is invalid, or does not recover
  an injected value.
metadata:
  summary: Shared core for jet tagging scale factors, with the pass/fail template fit, closure tests and comparison to the official BTV and JME corrections
---

# Jet tagging scale factors: the shared core

## Overview

SF = ε_data / ε_MC, for one jet flavour, one tagger cut and one pT bin. No data sample is pure, so the number of true jets
in the passing and failing samples is fitted with MC templates of a variable that separates the flavours (soft-drop mass,
a top-reconstruction discriminant). This skill holds the fit and the rules every such measurement shares. The event
selections are in `boosted-wtop-sf` (merged W and top, AK8) and `btag-sf-ttbar` (b, AK4).

## When to Use

- Fitting a tagger SF from passing and failing jets, for any flavour or tagger
- Testing that a measurement recovers a known SF before looking at data
- Comparing with, or looking up, the official BTV and JME corrections
- **Not** for muon efficiencies: use `muon-tag-and-probe`

## Key Concepts

| Term          | Meaning                                                                                                                                |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| Working point | A cut on the tagger score, named by its mistag rate. BTV: `*_wp_values`; JME: `*_WP` entries of the corrected `jmar`                   |
| Pass / fail   | Jets above / below the cut. SF moves jets from fail to pass; it never changes their total                                              |
| `mu_p`        | Yield of process p in pass + fail together, relative to simulation                                                                     |
| Floating SF   | The flavour being measured. All other flavours: SF constrained to a known value and uncertainty                                        |
| Closure       | Pseudo-data from simulation with SF = X. **Asimov** (same events): no fluctuation, so any shift is bias; **split**: independent halves |
| Closure mode  | **scale**: templates rescaled, tests the algebra. **score**: jets nearest to the cut change side, tests the shape assumption           |
| One-sided     | The fit is compatible with ε_data = 1: only a lower limit on the SF is measured                                                        |

Model: pass = Σ μ_p SF_p T_p,pass; fail = Σ μ_p (N_p − SF_p N_p,pass)/N_p,fail · T_p,fail.

## Canonical Patterns

### 1. Check the fitter

```bash
source /cvmfs/sft.cern.ch/lcg/views/LCG_109/x86_64-el9-gcc15-opt/setup.sh
python3 <skill>/scripts/sf_fit.py --selftest --toys 100      # under 1 min
# W: SF_TRUE=0.92 BIAS=-0.0018 MEAN_ERR=0.0153 PULL_MEAN=-0.13+-0.10 PULL_RMS=0.92 COVERAGE68=0.74
# ONE_SIDED_CASE: TOYS=50 FLAGGED=33 LOWER68_HOLDS=0.97 LOWER95_HOLDS=1.00
# YIELD_RATIO_CASE: TOYS=200 RMS=0.0146 MEAN_ERR_STAT=0.0141 RATIO=0.97 MEAN_ERR=0.0147
# SELFTEST=PASS
```

### 2. Fit

```python
import sf_fit                                   # scripts/ on sys.path
procs = {"W":    dict(p=.., f=.., vp=.., vf=.., sf="float",    mu="float"),
         "top":  dict(p=.., f=.., vp=.., vf=.., sf=(1.0, 0.3), mu=(1.0, 0.2), rel="W"),   # yield ratio to W, +-20%
         "rest": dict(p=.., f=.., vp=.., vf=.., sf=(1.0, 0.3), mu="float")}
systs = [dict(name="pileup", up={"W": (p, f), ...}, down={...}), ...]
r = sf_fit.fit(data_pass, data_fail, procs, systs)
r["sf"]["W"]      # value, fit error, err_stat (data statistics alone, everything refitted); both errors None if one-sided
r["status"], r["pvalue"], r["limits"], r["chi2"], r["ndf"], r["pulls"]
```

`p, f` are weighted histograms at the data luminosity and `vp, vf` the sums of w². Quote an SF only if the status is `ok` or `poor-fit` (`valid`), and only after pattern 4:

| `status`                              | Meaning                                                                                                        | Script exit code |
| ------------------------------------- | -------------------------------------------------------------------------------------------------------------- | ---------------- |
| `ok`                                  | Converged, p-value > 0.05, SF further than about half its error from ε_data = 1                                | 0                |
| `poor-fit`                            | The same with 0.01 < p ≤ 0.05: an SF, but flag it wherever it is shown                                         | 0                |
| `one-sided`                           | Compatible with ε_data = 1: errors are `null`. Quote `lower95_total` (with the shifts) or `lower95` (fit only) | 3                |
| `refused`                             | Closure only: injected SF × ε_MC ≥ 1                                                                           | 3                |
| `bad-fit`, `not-converged`, `at-zero` | Not a measurement. This code wins if both kinds occur                                                          | 1                |

The exit code is that of the **worst bin**: exit 1 does not make the other bins of the file bad. Read `status` per bin.
A closure on several halves exits 1 if a bin fails the rule of pattern 3, else 0.

### 3. Close it on independent events

Run both scripts with `--closure X --closure-mode both --split-seeds 1-8`: at least 8 random halves, pseudo-data from one half and templates from the other.
Keep the pseudo-data luminosity (`--closure-lumi`) **below** N_events σ⁻¹ of the half sample. Per bin and mode the scripts print the mean bias, its own error (spread / √n) and the mean fit error:

| Verdict  | Rule                                                                                        | Consequence                                                |
| -------- | ------------------------------------------------------------------------------------------- | ---------------------------------------------------------- |
| `pass`   | Every half has status `ok` or `poor-fit`, and \|mean bias\| < mean fit error, in both modes | None                                                       |
| `biased` | Passes, but \|mean bias\| is also more than twice its own error                             | Use the larger of \|`method_shift`\| and \|bias\| as error |
| `fail`   | Anything else                                                                               | Do not quote the bin                                       |

With many bins, about 5% of the tests are `biased` by chance; that only enlarges an error.

A data fit repeats the score test at the fitted SF, on the same events (Asimov). The shift is `method_shift`, and `err_total` = √(err² + method_shift²), for b also with `range_shift`². It is one
plausible model of how the shapes change, not a measured one. `err` stays the plain fit error.

### 4. Judge the working points of one pT bin together

They are fits to the same events, so one bad fit says that the simulation does not describe that bin. If any working point is `bad-fit`, `not-converged` or `at-zero`, quote none of that bin:

```bash
python3 <skill>/scripts/judge_bins.py --out final_W.json --closure c_5p0.json c_1p0.json c_0p5.json -- w_5p0.json w_1p0.json w_0p5.json     # one tagger, all its working points
```

It also applies the closure verdicts, and prints and writes the final table. A `poor-fit` flag is shown only on the working point that has it: mention it for the others too.

### 5. Turn variations into uncertainties

For a shift d with statistical uncertainty s the term is √(max(d² − s², 0)); add the terms in quadrature. `s` comes from `err_stat`:

| Variation                                               | d               | s                                                               |
| ------------------------------------------------------- | --------------- | --------------------------------------------------------------- |
| `same`: same events (yield prior, SF_c)                 | SF_var − SF_nom | 0                                                               |
| `nested`: overlapping samples (binning, range, muon pT) | SF_var − SF_nom | √\|σ_var² − σ_nom²\|, at least 0.1 σ_nom; or the spread of toys |
| `era`: disjoint data (`--era G`, `--era H`)             | (SF_G − SF_H)/2 | √(σ_G² + σ_H²)/2                                                |

```bash
python3 <skill>/scripts/combine_shifts.py era g.json h.json --out era.json      # or: nested nominal.json varied.json ...
```

- Two estimates of the same effect: take the larger, do not add both. Do not add a term that is already in `err_total` (`method_shift`, `range_shift`).
- **Never use a one-sided or bad fit in a significance test.** The tool then gives `null` = not tested, which is not zero: a total without that term is too small. If a variation other than the run era is
  untested, do not quote the SF. If only the run era is untested, quote it and say so.
- The `nested` formula assumes that the varied fit uses the same information. Where both fits are about equally precise its s is too small (muon pT > 30 against 55, above 400 GeV: 0.008 to 0.033, against 0.045 to 0.063 from
  60 paired toys), so the term is too large. Use toys if it matters.
- `method_shift` enters as a symmetric error, although the bias has a known sign. State the sign with the result.
- `--era` takes the data and luminosity of one era (G 7.653, H 8.740 /fb). The pileup weights stay those of the full period, so part of a G/H difference can be pileup.

### 6. Compare with the official SF

```python
import correctionlib
P = "/cvmfs/cms.cern.ch/rsync/cms-nanoAOD/jsonpog-integration/POG"
b = correctionlib.CorrectionSet.from_file(f"{P}/BTV/2016postVFP_UL/btagging.json.gz")
b["deepJet_wp_values"].evaluate("M")                               # 0.2489
b["deepJet_comb"].evaluate("central", "M", 5, 1.0, 60.0)           # syst, wp, flavour (5 b, 4 c), |eta|, pt; also "up", "down"
b["deepJet_incl"].evaluate("central", "M", 0, 1.0, 60.0)           # light jets
J = "/cvmfs/cms-griddata.cern.ch/cat/metadata/JME/Run2-2016postVFP-UL-NanoAODv9/2026-11-11"          # not the jsonpog copy, see Gotchas
j = correctionlib.CorrectionSet.from_file(f"{J}/jmar.json.gz")
j["ParticleNet_W_Nominal"].evaluate(0.5, 250.0, "nom", "1p0")      # eta, pt, nom|up|down, wp; also _W_MD, _Top_Nominal
j["ParticleNet_W_Nominal_WP"].evaluate("1p0")                      # 0.934, the tagger cut
```

`--official` of both scripts adds the official value and SF_official × ε_MC, with a warning above 1. Pull = (SF − SF_official) / √(σ² + σ_official²). Agreement only means something at the same tagger cut, era and pT bin.

### 7. Load the muon + jets skim

[scripts/skim_io.py](scripts/skim_io.py) reads the skims made by `validation/jet-calibration/condor/skim.py` of the marketplace repository. It
applies the golden JSON, sums the luminosity of the lumi sections really processed, and builds the MC weight (cross section, pileup, prefiring, muon SFs).
With `--closure` the scripts take only the luminosity from the data skims. `--cache FILE` keeps the selected events, so that repeated fits take seconds;
it is rebuilt when the skims, the options or the scripts change.

## Gotchas

- **`jmar.json.gz` copies older than 2026-11-11 are wrong for 2016.** They have the preVFP and postVFP ParticleNet SFs swapped, and up and down swapped in
  bins with asymmetric errors (JME changelog, `changes.md` beside the corrected file). The jsonpog-integration copy checked here is an old one. An agreement
  with it can be false. Use the pinned path of pattern 6.
- **A published SF can exceed 1/ε_MC.** It may come from a fit that is not bounded at efficiency 1. Such a value cannot be reproduced here: this fit stops at ε_data = 1 and gives a limit.
  Compare the limit, not a pull.
- **An error with parameters fixed is not a statistical error.** `err_stat` once kept the constrained yield ratios fixed: 0.008 for b L at 30 to 50 GeV, where toys (250, simulation) gave
  0.025. A significance built on it is false. It is now the spread when only the data fluctuate and everything is refitted; toys agree within 13% in eight bins (b L, b M, W, top).
- **The scale closure cannot see a shape bias.** It rescales the failing template, which is the assumption of the fit. In the score mode, 0.90 came back as 0.87
  (W, 1% mistag, 200 to 300 GeV) and 0.81 (W, 5% mistag), while the scale mode returned 0.900 for both.
- **SF × ε_MC must be below 1.** An injected 1.05 is impossible for a cut with ε_MC = 0.96. The scripts refuse such a bin (status `refused`).
- **One parity split can mislead.** Single halves of the W closure were up to 0.036 off when the mean of eight was within 0.007. Halves of large samples scaled to 12 /fb fluctuate less than
  Poisson: p-values near 1 are normal and do not test the p-value cut.
- **A scale closure on the same events cannot fail.** Pseudo-data from the same events as the templates returned the injected 0.90 and 0.95 exactly, while the
  split-sample closure of the same code returned 1.25 to 1.37. Always do the split closure.
- **A closure at too high a luminosity fails for no reason.** A 50k-event sample scaled to 16.4 /fb gave χ²/ndf = 405/44 and SFs at the limit: the
  weighted pseudo-data fluctuate far more than Poisson. At 2.5 /fb, below the 3.4 /fb of the half sample, the b closure gave 0.952 ± 0.012 for 0.95.
- **One huge-weight event breaks a fit that looks like a code bug.** `QCD_Pt-20_MuEnrichedPt15` left 6 events with weights of 300 to 670 in the W selection. One of
  them near the W peak gave SF = 1.62 for an injected 0.90 (χ²/ndf = 328/38, background yield × 3.9). Different starting values did not help. Use the binned
  `QCD_Pt-*_MuEnrichedPt5` samples. The lowest bins still have this problem in the b selection, so `skim_io.py` leaves out a sample with any selected
  weight above 20 and the scripts print `DROPPED_YIELD`. Test the effect: put the dropped yield back into the pseudo-data only, with a smooth shape.
- **Minuit says "not converged" but the value and χ² are fine.** Nuisances with separate linear up and down slopes have a kink at 0, which is where a closure
  fit ends up. `sf_fit` uses the smooth Combine polynomial inside ±1σ; 2 of 14 b fits were flagged before the change and 2 of 816 closure
  fits after it. If all starts reach the same χ², `sf_fit` now restarts such a fit at its minimum with small steps and accepts it only if χ² moves by less than 0.01; both
  then converged. A fit that stays flagged still fails its bin.
- **Free yields hide the SF.** With every μ_p floating, half of the W bins ended at a limit. Classes from the same process (W and top in tt̄) should be
  tied by a ratio with an uncertainty (`rel=`, 20% used here). It is a modelling assumption: vary it and quote the change.
- **SF at its upper limit means ε_data = 1**, not a large SF, and the error minuit gives there is meaningless. Quote the one-sided limit, or merge bins.
- **Don't count a variation twice.** A weight variation that changes ε_MC changes the SF definition. `sf_fit` removes the efficiency change of the
  floating flavour and keeps the shape change; report the ε_MC shift separately.
- **Cross sections of decay-filtered tt̄ and tW.** The Open Data records of `TTToSemiLeptonic` and `TTTo2L2Nu` both quote 687 pb, the total before
  the decay is chosen. Use total × branching fraction (365.4 and 88.3 pb).

- **`ValueError: f(a) and f(b) must have different signs`** from the limit scan means an old `sf_fit.py`. Repeating a scan point from another start gave another value (1 of 80 toys of a one-sided
  top bin). Scan values are now kept.

## Reference Files

- [scripts/sf_fit.py](scripts/sf_fit.py): the fit, the closure rule and the self test
- [scripts/judge_bins.py](scripts/judge_bins.py): final table of one tagger, all working points of a bin judged together
- [scripts/combine_shifts.py](scripts/combine_shifts.py): variation shifts to uncertainties, with their statistical part removed
- [scripts/skim_io.py](scripts/skim_io.py): skim loader, luminosity, MC weights and their variations

## Docs

- CMS heavy-flavour tagging at 13 TeV (methods, sections 8 and 9): <https://arxiv.org/abs/1712.07158>
- jsonpog-integration (official corrections): <https://gitlab.cern.ch/cms-nanoAOD/jsonpog-integration>
- correctionlib: <https://cms-nanoaod.github.io/correctionlib/>
- Barlow-Beeston lite: <https://arxiv.org/abs/1103.0354>
