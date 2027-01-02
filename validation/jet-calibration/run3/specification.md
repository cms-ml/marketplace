# Specification: W, top and b tagging scale factors, 2016G+H CMS Open Data (run3)

Written before any data scale factor (SF) was looked at. Blind: no official b, W or top SF is read
(`jmar.json.gz` not opened; `btagging.json.gz` / `ctagging.json.gz` b SFs not evaluated; no `--official`).
Skills followed: `jet-tagging-sf`, `boosted-wtop-sf`, `btag-sf-ttbar` (plugin `jet-calibration`), their scripts unchanged.

## 1. What is measured

SF = eff(data) / eff(simulation) for one jet class, one tagger cut and one pT bin, from a simultaneous
pass/fail template fit (`sf_fit.py`).

| Tagger | Jet             | Score                   | Working points (cut)                  | pT bins (GeV)                       |
| ------ | --------------- | ----------------------- | ------------------------------------- | ----------------------------------- |
| W      | AK8, merged W   | ParticleNet WvsQCD      | 5p0 (0.668), 1p0 (0.934), 0p5 (0.974) | 200, 300, 400, 800                  |
| WMD    | AK8, merged W   | (Xqq+Xcc)/(Xqq+Xcc+QCD) | 2p5 (0.642), 1p0 (0.842), 0p5 (0.907) | 200, 300, 400, 800                  |
| Top    | AK8, merged top | ParticleNet TvsQCD      | 1p0 (0.495), 0p5 (0.733), 0p1 (0.958) | 300, 400, 480, 600, 1200            |
| b      | AK4, b          | DeepJet b               | L (0.0480), M (0.2489), T (0.6377)    | 30, 50, 70, 100, 140, 200, 300, 600 |

W/top cuts: official ParticleNet values for 2016 postVFP (CMS-DP-2025-010), from `../wp_official.json`.

## 2. Inputs

- Data: `Run2016G` and `Run2016H` `SingleMuon` NanoAODv9 skims, golden JSON, luminosity from `lumibyls.csv` over the processed lumi sections.
- Simulation: the 2016 postVFP NanoAODv9 samples and cross sections of `../condor/samples.json`.
- QCD AK8 jets (mistag check only): `work/qcd/`.

## 3. Selection (as in the scripts)

Common: IsoMu24 or IsoTkMu24, exactly one tight isolated muon, no other lepton. Units GeV.

- **W/top**: muon pT > 55, MET > 50, pT(mu+MET) > 100; b-tagged (DeepJet M) AK4 jet, pT > 30, dR(mu) < 1.6,
  dR(AK8) > 0.8; probe = leading AK8, |eta| < 2.4, |dphi(mu)| > 2, pT > 200 (W) or 300 (top).
  Truth classes: top (b q q' within 0.8), W (q q', no b), rest.
- **b**: muon pT > 30, mT > 40, 4 or 5 AK4 jets pT > 30, |eta| < 2.4 (after JER smearing); jets assigned by
  masses only (lambda); tag = b_had passes DeepJet T with both W-candidate jets failing M; probe = b_lep,
  no requirement on its own tag. Truth = probe hadron flavour.

## 4. Fit

- W/top: soft-drop mass, 50 to 220 GeV. Measured class floats; the other merged class and "rest" have SF = 1 +- 0.3;
  yield ratio of the other merged class to the measured one constrained to 20%.
- b: lambda, 14 bins 0 to 14 (overflow in the last). SF_b floats; SF_c = 1 +- 0.3; SF_light from `deepJet_incl`
  (allowed input); non-b/b yield ratios constrained to 20% (c: 30%).
- Nuisances in the fit: pileup, muon SF, prefiring, ISR, FSR, QCD scales, top pT, jet energy scale;
  W/top also jet mass scale and resolution; b also JER.

## 5. Order of work

1. Inputs: luminosity, yields, data/MC before any fit. Disagreement above 20% must be explained.
2. Working points: mistag rate at the official cuts (`derive_wp.py --check`).
3. Closures, before any data SF: every working point, W/WMD/Top with 0.90 injected, b with 0.95,
   `--closure-mode both --split-seeds 1-8 --closure-lumi 12`; verdict per bin. b also `--closure-light 1.3` and `0.7` (same events).
4. Data SFs with default options; look at fit plots (all bins of one working point per tagger and every bin not `ok`);
   report light/b and its flag; `judge_bins.py` per tagger with all working points and closures.
5. Extra systematics (section 7). 6. Final tables.

## 6. Fixed rules (decided before this run; not changed after seeing a data SF)

- What is quoted follows `judge_bins.py`: an SF needs status `ok` or `poor-fit` (flagged in every table) and closure verdict `pass` or `biased`. If one working point of a pT bin is `bad-fit`, `not-converged` or `at-zero`, no working point of that bin is quoted. The fitted values
  of bins that are not quoted go into `summary.json` with `quoted: false`.
- Status `one-sided`: quote the 95% lower limit that contains the shifts (`lower95_total`), not an SF. The step-5 terms are not in it; say so.
- **W 5p0 at 200 to 300 GeV is not quoted**, neither as SF nor as limit: its score closure fails.
- Bins: those of the scripts. Merge only on closure results, never on data results.
- The error starts from `err_total` (fit error, `method_shift`, for b also `range_shift`; for a `biased` bin the larger of |`method_shift`| and the closure bias, as `judge_bins.py` does). Do not add these terms again. Add the step-5 terms in quadrature.
- b: keep the 20% ratio prior. The non-b yield uncertainty is the larger of (a) the largest |shift| of the ±30% light-yield stress and (b) the largest |shift| of the ratio prior 0.05 and 0.4 in data. These are two estimates of one effect: do not add both.
  Report both.
- The statistical error is `err_stat` of the scripts. Use it, never `err`, for the significance of a difference between run eras.
- Any further change after seeing a data SF is listed in the README with the reason and the result before the change.

## 7. Systematics added after the fit

| Term                                                                     | W, WMD, Top | b                                                            | `combine_shifts.py` kind               |
| ------------------------------------------------------------------------ | ----------- | ------------------------------------------------------------ | -------------------------------------- |
| Yield-ratio prior 0.05 / 0.4                                             | yes         | part of the non-b yield term (section 6)                     | same                                   |
| Light yield +-30% (closure, same events)                                 | –           | part of the non-b yield term                                 | shift = SF - injected                  |
| Fit range `--mrange 60 200`                                              | yes         | –                                                            | nested                                 |
| lambda binning `--lbins 7`                                               | –           | yes                                                          | nested                                 |
| Run G versus Run H                                                       | yes         | yes                                                          | era                                    |
| Muon pT > 30                                                             | yes         | –                                                            | nested                                 |
| QCD left out of the templates (`inject_qcd.py`, pass fraction 0.3 / 0.7) | –           | yes, shift of the mean over 8 halves against pass fraction 0 | same events: term = largest abs(shift) |

A term that cannot be computed (a fit in it is not `ok`/`poor-fit`) is `null`, reported as "not tested", never as zero.
The total then lacks that term and the table says so.

total = sqrt(err_total(judge_bins)^2 + sum of the terms above^2).

## 8. Acceptance criteria

- Inputs: all skim jobs of `../condor/jobs.txt` present; every dropped or missing sample listed.
- Fitter: `sf_fit.py --selftest` and `combine_shifts.py --selftest` pass.
- A bin is a measurement only if it passes section 6. A bin without sensitivity is reported as such.
- Outputs: `summary.json`, `plots/` (PNG and PDF; "CMS Open Data", luminosity, 13 TeV), `check_results.py`, `README.md`, `SKILLS_USED.md`, `run_all.sh`.

## 9. Blindness

The method (skills and the rules of section 6) was revised after two earlier runs on the same data had been compared
with the official values, so this is a repeat with a revised method; only the agent doing this run is blind.
Earlier results and reviews are not opened.
