# Task for the cms-analysis-coder agent: W, top and b tagging scale factors

Validates `jet-tagging-sf`, `boosted-wtop-sf` and `btag-sf-ttbar` on the full 2016G+H Open Data. Run with `run_agents.sh` (coder: Sonnet 5.6;
validator: Opus 5.6, task in [CMS_COMPARISON_PROMPT.md](CMS_COMPARISON_PROMPT.md)). The skims come from `condor/`.
This is the version for run3, after the second round of corrections to the skills; earlier prompts are in `run1/prompts_used/` and `run2/prompts_used/`.

## Task

Measure the data/MC tagging scale factors (SF) of merged W jets, merged top jets and b jets in semileptonic tt̄ events of the 2016G+H CMS Open Data.
Load the skills **`jet-tagging-sf`, `boosted-wtop-sf` and `btag-sf-ttbar`** first and follow them, using their scripts where they fit. Work only in
`<OUT>`. Do not modify any skill, script in `plugins/`, or other validation: if a script is wrong or lacks something, copy it into `<OUT>`, fix the copy, and record it.

**This is a blind measurement.** Do not look up the official b, W or top SFs: do not open `JME/*/jmar.json.gz`, do not evaluate the b-jet SFs of `BTV/*/btagging.json.gz` or `ctagging.json.gz`, do
not use the scripts' `--official` option, and do not search for these values elsewhere. The scripts read other official corrections themselves (pileup, muon SFs, jet energy corrections, light-jet
b-tagging SFs); that is fine. Another agent makes the comparison afterwards. If you see an official value by accident, say so in the README.
**Do not open earlier results or reviews**, because they contain official values or hints about them: anything in `validation/jet-calibration/run1/` and `run2/`, the file `validation/jet-calibration/CMS_COMPARISON_PROMPT.md`, and in `<WORK>` the folders `run1`, `run2`, `logs_*`, `fixes2`, `fixes3` and `dev2`.
State in the README: the method (skills and the rules below) was revised after two earlier runs on the same data had been compared with the official values, so this is a repeat with a revised method; only you, the agent, are blind.

Start with a short `specification.md` (what is measured, selection, fit, systematics, acceptance criteria), written before you look at any data SF. It must contain the fixed rules below unchanged.

### Environment

- `set +u; source /cvmfs/sft.cern.ch/lcg/views/LCG_109/x86_64-el9-gcc15-opt/setup.sh; export OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1`
- Shared interactive node, 8 cores, 11 GB: check `free -g`, stay below about 7 GB and 4 processes in total. The first load of the b script takes about 6 minutes and 2 GB. Use `--cache` (one file per script and option set, and separate files for
  closures and data); build a cache with one process before you start several that read it. Write logs with exit codes and look at them. Exit code 3 of the scripts means one-sided or refused bins, not an error.
- Large or temporary files, caches included, go to `<TMP>`, never into `<OUT>`. No network access is needed beyond the local files listed here.
- Do not submit Condor jobs, use git, or write to EOS.

### Inputs (all local)

- Skims, one npz per job: `<WORK>/skim` (made by `validation/jet-calibration/condor/skim.py`; read its docstring). Check that the set is complete against `condor/jobs.txt`.
- `validation/jet-calibration/condor/samples.json` (cross sections and their sources), `<WORK>/golden.json`, `<WORK>/lumibyls.csv`
- QCD jets for the ParticleNet working points: `<WORK>/qcd/*.npz`, cross sections `<WORK>/qcd/xsec.json`

### Do, in this order

1. **Inputs**: luminosity, yields per sample, data/MC agreement before any fit (muon pT, MET, AK8 pT and soft-drop mass, number of jets, λ). Explain any disagreement above 20%.
2. **Working points**: use the official ParticleNet cuts, `validation/jet-calibration/wp_official.json` (CMS-DP-2025-010, 2016 late). As a check, measure the mistag rate at these cuts
   with `derive_wp.py --check` and report where it differs from the nominal rate.
3. **Closures**, all before any data SF: every working point of W, WMD, Top (0.90 injected) and b L, M, T (0.95), with `--closure-mode both --split-seeds 1-8 --closure-lumi 12`. State the verdict of every bin (`pass`, `biased`, `fail`).
   For b also the yield stress (`--closure-light 1.3` and `0.7`, same events).
4. **Data SFs** per pT bin: W (5p0, 1p0, 0p5), WMD (2p5, 1p0, 0p5), Top (1p0, 0p5, 0p1), b (L, M, T), with the default options of the scripts. Look at the fit plots of every bin of one working point per tagger, and of every
   bin that is not `ok`. Report the fitted light/b ratio of every b bin and its flag. Then run `judge_bins.py` for each tagger, with all its working points and closure files: which bins are quoted comes from its output.
5. **Extra systematics**: ratio prior 0.05 and 0.4; the W and top mass range (`--mrange 60 200`) and for b the λ binning (`--lbins 7`); Run G versus Run H (`--era`); for W and top muon pT > 30 (`--mu-pt 30`); for b the QCD left out of the templates
   (`validation/jet-calibration/inject_qcd.py`, pass fractions 0.3 and 0.7). Turn shifts into uncertainties with `combine_shifts.py`. A result `null` is reported as "not tested", not as zero.
6. **Final result**: one table per tagger with SF, stat, syst, total, p-value and status per bin.

### Fixed rules (decided before this run; do not change them after seeing a data SF)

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

### Outputs in `<OUT>`

`specification.md`; code and `run_all.sh`; `summary.json` (luminosity, cuts, closures, every SF with stat, syst, total, every systematic term, χ²/ndf, p-value, status, limits); `plots/` (PNG and PDF: data/MC, closures, fits,
SF versus pT); `check_results.py` (stdlib only, physics-sense checks, `SUMMARY=n/n`, exit 0/1/2); `README.md` (results first, then method, limitations, what is not done);
`SKILLS_USED.md` (which skill guided each step; what was wrong, missing or misleading, with the evidence). Plots: label "CMS Open Data", luminosity and 13 TeV; these are not CMS results.

Report failures as failures. A bin without sensitivity is a result.
