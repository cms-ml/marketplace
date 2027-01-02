# b, merged W and merged top tagging scale factors, 2016G+H CMS Open Data (run3)

**These are not CMS results.** Private work on CMS Open Data, 13 TeV, 16.39 fb⁻¹ (Run G 7.65, Run H 8.74), semileptonic tt̄, muon channel.

**Blindness.** The method (skills and the fixed rules of `specification.md`) was revised after two earlier runs on the same
data had been compared with the official values, so this is a repeat with a revised method; only I, the agent, am blind.
I did not open `jmar.json.gz`, did not evaluate b SFs of `btagging.json.gz`/`ctagging.json.gz`, did not use `--official`,
and did not open the earlier runs or reviews. I saw no official b, W or top SF. No comparison with official values is made here.

## Results

Of 51 (tagger, working point, pT) bins: **40 scale factors, 7 lower limits, 4 not quoted** (W 5p0 200–300 GeV by the fixed
rule; b 100–140 GeV at L, M, T because the L fit is bad, χ²/ndf = 50.7/26, p = 0.003).
`syst` = √(total² − stat²). Limits are at 95% CL and do **not** contain the step-5 systematics.

Read these before using a number:

- **b at 30–50 GeV depends on the non-b yield assumption.** The 5% ratio prior moves M and T by −0.061 and −0.068 from the nominal 20%; the light/b ratio is pulled to 1.20 and 1.24 (flagged).
- **Some totals are incomplete** because a variation fit became one-sided ("not tested" in the remarks). The worst is Top 0p5 600–1200: mass range, Run G/H and muon pT are all untested, so its ±0.087 is little more than the fit error.
- Top at the loose working points mostly gives limits only: the simulated efficiency is 0.86–0.96 and in the limit bins the data are compatible with 1.
- The plots are `plots/sf_vs_pt_*`; every number and every term is in `summary.json`.

### W

| WP  | pT (GeV) | SF               | stat  | syst  | total | χ²/ndf  | p     | status    | closure | remarks                                                                   |
| --- | -------- | ---------------- | ----- | ----- | ----- | ------- | ----- | --------- | ------- | ------------------------------------------------------------------------- |
| 5p0 | 200–300  | not quoted       | -     | -     | -     | 45.5/36 | 0.133 | one-sided | fail    | fixed rule: W 5p0 200-300 GeV is not quoted (score closure fails)         |
| 1p0 | 200–300  | 0.992            | 0.053 | 0.047 | 0.071 | 37.5/36 | 0.399 | ok        | biased  | closure bias; bias used as method shift                                   |
| 0p5 | 200–300  | 0.896            | 0.044 | 0.031 | 0.054 | 35.5/36 | 0.492 | ok        | pass    |                                                                           |
| 5p0 | 300–400  | > 0.926 (95% CL) | -     | -     | -     | 28.3/45 | 0.975 | one-sided | biased  | closure bias; bias used as method shift; limit: step-5 terms not included |
| 1p0 | 300–400  | 0.958            | 0.059 | 0.046 | 0.074 | 32.5/44 | 0.900 | ok        | biased  | closure bias; bias used as method shift                                   |
| 0p5 | 300–400  | 0.905            | 0.051 | 0.037 | 0.063 | 32.1/43 | 0.889 | ok        | biased  | closure bias; bias used as method shift                                   |
| 5p0 | 400–800  | > 0.892 (95% CL) | -     | -     | -     | 29.9/47 | 0.975 | one-sided | pass    | limit: step-5 terms not included                                          |
| 1p0 | 400–800  | 0.993            | 0.099 | 0.111 | 0.149 | 37.3/46 | 0.816 | ok        | biased  | closure bias                                                              |
| 0p5 | 400–800  | 0.917            | 0.090 | 0.057 | 0.107 | 45.8/44 | 0.398 | ok        | pass    |                                                                           |

### WMD

| WP  | pT (GeV) | SF    | stat  | syst  | total | χ²/ndf  | p     | status | closure | remarks                                 |
| --- | -------- | ----- | ----- | ----- | ----- | ------- | ----- | ------ | ------- | --------------------------------------- |
| 2p5 | 200–300  | 0.906 | 0.031 | 0.020 | 0.037 | 30.5/35 | 0.686 | ok     | pass    |                                         |
| 1p0 | 200–300  | 0.876 | 0.035 | 0.026 | 0.044 | 30.7/34 | 0.631 | ok     | pass    |                                         |
| 0p5 | 200–300  | 0.858 | 0.039 | 0.038 | 0.054 | 27.7/34 | 0.767 | ok     | pass    |                                         |
| 2p5 | 300–400  | 0.945 | 0.045 | 0.017 | 0.048 | 30.9/45 | 0.946 | ok     | pass    |                                         |
| 1p0 | 300–400  | 0.890 | 0.047 | 0.018 | 0.050 | 38.8/44 | 0.694 | ok     | pass    |                                         |
| 0p5 | 300–400  | 0.871 | 0.049 | 0.019 | 0.053 | 33.1/44 | 0.884 | ok     | pass    |                                         |
| 2p5 | 400–800  | 0.981 | 0.083 | 0.046 | 0.095 | 23.9/47 | 0.998 | ok     | biased  | closure bias; bias used as method shift |
| 1p0 | 400–800  | 0.911 | 0.080 | 0.071 | 0.107 | 27.0/47 | 0.992 | ok     | pass    |                                         |
| 0p5 | 400–800  | 0.856 | 0.083 | 0.045 | 0.094 | 24.0/47 | 0.998 | ok     | pass    |                                         |

### Top

| WP  | pT (GeV) | SF               | stat  | syst  | total | χ²/ndf  | p     | status    | closure | remarks                                                                   |
| --- | -------- | ---------------- | ----- | ----- | ----- | ------- | ----- | --------- | ------- | ------------------------------------------------------------------------- |
| 1p0 | 300–400  | > 0.904 (95% CL) | -     | -     | -     | 43.5/44 | 0.493 | one-sided | pass    | limit: step-5 terms not included                                          |
| 0p5 | 300–400  | > 0.967 (95% CL) | -     | -     | -     | 33.4/44 | 0.878 | one-sided | pass    | limit: step-5 terms not included                                          |
| 0p1 | 300–400  | 1.056            | 0.100 | 0.078 | 0.127 | 39.8/42 | 0.567 | ok        | pass    |                                                                           |
| 1p0 | 400–480  | 0.978            | 0.052 | 0.036 | 0.063 | 36.3/46 | 0.846 | ok        | biased  | closure bias; bias used as method shift; not tested: run_era              |
| 0p5 | 400–480  | 0.944            | 0.049 | 0.036 | 0.061 | 30.1/46 | 0.966 | ok        | biased  | closure bias; bias used as method shift; not tested: run_era              |
| 0p1 | 400–480  | 0.964            | 0.053 | 0.056 | 0.077 | 34.5/44 | 0.846 | ok        | pass    |                                                                           |
| 1p0 | 480–600  | > 0.985 (95% CL) | -     | -     | -     | 41.3/46 | 0.668 | one-sided | pass    | limit: step-5 terms not included                                          |
| 0p5 | 480–600  | > 0.995 (95% CL) | -     | -     | -     | 39.5/45 | 0.702 | one-sided | pass    | limit: step-5 terms not included                                          |
| 0p1 | 480–600  | 1.039            | 0.048 | 0.022 | 0.053 | 37.9/43 | 0.691 | ok        | pass    |                                                                           |
| 1p0 | 600–1200 | > 0.875 (95% CL) | -     | -     | -     | 45.4/46 | 0.496 | one-sided | biased  | closure bias; bias used as method shift; limit: step-5 terms not included |
| 0p5 | 600–1200 | 1.017            | 0.087 | 0.001 | 0.087 | 45.7/45 | 0.443 | ok        | pass    | not tested: mass_range, run_era, muon_pt                                  |
| 0p1 | 600–1200 | 0.995            | 0.096 | 0.073 | 0.120 | 43.9/42 | 0.392 | ok        | biased  | closure bias; bias used as method shift; not tested: run_era              |

### b

| WP  | pT (GeV) | SF         | stat  | syst  | total | χ²/ndf  | p     | status   | closure | remarks                                  |
| --- | -------- | ---------- | ----- | ----- | ----- | ------- | ----- | -------- | ------- | ---------------------------------------- |
| L   | 30–50    | 1.050      | 0.032 | 0.073 | 0.080 | 39.2/26 | 0.047 | poor-fit | pass    | poor fit                                 |
| M   | 30–50    | 1.051      | 0.032 | 0.079 | 0.085 | 22.8/26 | 0.642 | ok       | pass    | light/b pulled                           |
| T   | 30–50    | 1.032      | 0.032 | 0.082 | 0.088 | 19.7/26 | 0.805 | ok       | pass    | light/b pulled                           |
| L   | 50–70    | 1.031      | 0.019 | 0.032 | 0.037 | 26.6/26 | 0.432 | ok       | pass    |                                          |
| M   | 50–70    | 1.023      | 0.019 | 0.045 | 0.049 | 25.5/26 | 0.489 | ok       | pass    |                                          |
| T   | 50–70    | 1.010      | 0.021 | 0.042 | 0.047 | 20.5/26 | 0.768 | ok       | pass    |                                          |
| L   | 70–100   | 1.007      | 0.012 | 0.029 | 0.031 | 37.1/26 | 0.074 | ok       | pass    |                                          |
| M   | 70–100   | 0.993      | 0.013 | 0.024 | 0.028 | 21.4/26 | 0.720 | ok       | pass    |                                          |
| T   | 70–100   | 0.974      | 0.015 | 0.025 | 0.029 | 11.9/26 | 0.992 | ok       | pass    |                                          |
| L   | 100–140  | not quoted | -     | -     | -     | 50.7/26 | 0.003 | bad-fit  | pass    | bad fit in this bin: L bad-fit           |
| M   | 100–140  | not quoted | -     | -     | -     | 44.5/26 | 0.013 | poor-fit | pass    | bad fit in this bin: L bad-fit; poor fit |
| T   | 100–140  | not quoted | -     | -     | -     | 44.9/26 | 0.012 | poor-fit | pass    | bad fit in this bin: L bad-fit; poor fit |
| L   | 140–200  | 1.003      | 0.011 | 0.011 | 0.016 | 21.3/26 | 0.728 | ok       | biased  | closure bias; bias used as method shift  |
| M   | 140–200  | 0.983      | 0.014 | 0.011 | 0.018 | 20.8/26 | 0.750 | ok       | pass    |                                          |
| T   | 140–200  | 0.948      | 0.016 | 0.016 | 0.023 | 27.3/26 | 0.394 | ok       | pass    |                                          |
| L   | 200–300  | 0.986      | 0.019 | 0.019 | 0.027 | 21.7/26 | 0.705 | ok       | pass    |                                          |
| M   | 200–300  | 0.982      | 0.023 | 0.020 | 0.030 | 16.3/26 | 0.928 | ok       | pass    |                                          |
| T   | 200–300  | 1.013      | 0.028 | 0.028 | 0.040 | 22.2/26 | 0.680 | ok       | pass    |                                          |
| L   | 300–600  | 1.033      | 0.057 | 0.066 | 0.087 | 24.9/25 | 0.470 | ok       | pass    | not tested: lambda_binning, run_era      |
| M   | 300–600  | 0.968      | 0.074 | 0.096 | 0.121 | 24.1/25 | 0.516 | ok       | pass    |                                          |
| T   | 300–600  | 0.884      | 0.083 | 0.089 | 0.122 | 28.0/24 | 0.259 | ok       | pass    |                                          |

### b: details per bin (both non-b estimates, QCD term, fitted light/b)

| WP  | pT (GeV) | fitted SF          | (a) light ±30% | (b) ratio prior | non-b term used | λ binning | Run G/H | QCD left out | range_shift | light/b     | flag |
| --- | -------- | ------------------ | -------------- | --------------- | --------------- | --------- | ------- | ------------ | ----------- | ----------- | ---- |
| L   | 30–50    | 1.050              | 0.026          | 0.033           | 0.033           | 0.017     | 0.000   | 0.043        | 0.040       | 1.14 ± 0.11 |      |
| M   | 30–50    | 1.051              | 0.032          | 0.061           | 0.061           | 0.000     | 0.000   | 0.039        | 0.012       | 1.20 ± 0.11 | FLAG |
| T   | 30–50    | 1.032              | 0.034          | 0.068           | 0.068           | 0.009     | 0.000   | 0.031        | 0.008       | 1.24 ± 0.11 | FLAG |
| L   | 50–70    | 1.031              | 0.013          | 0.012           | 0.013           | 0.000     | 0.004   | 0.024        | 0.012       | 1.09 ± 0.08 |      |
| M   | 50–70    | 1.023              | 0.014          | 0.034           | 0.034           | 0.007     | 0.000   | 0.020        | 0.015       | 1.19 ± 0.08 |      |
| T   | 50–70    | 1.010              | 0.015          | 0.030           | 0.030           | 0.007     | 0.000   | 0.019        | 0.016       | 1.17 ± 0.09 |      |
| L   | 70–100   | 1.007              | 0.007          | 0.004           | 0.007           | 0.003     | 0.000   | 0.008        | 0.026       | 1.04 ± 0.07 |      |
| M   | 70–100   | 0.993              | 0.008          | 0.013           | 0.013           | 0.001     | 0.000   | 0.009        | 0.017       | 1.10 ± 0.07 |      |
| T   | 70–100   | 0.974              | 0.009          | 0.019           | 0.019           | 0.000     | 0.000   | 0.012        | 0.009       | 1.15 ± 0.08 |      |
| L   | 100–140  | 1.004 (not quoted) | 0.005          | -               | 0.005           | -         | -       | 0.005        | -0.011      | 1.00 ± 0.08 |      |
| M   | 100–140  | 0.991 (not quoted) | 0.006          | 0.003           | 0.006           | 0.003     | 0.000   | 0.005        | -0.022      | 1.03 ± 0.08 |      |
| T   | 100–140  | 0.986 (not quoted) | 0.007          | 0.001           | 0.007           | 0.003     | 0.008   | 0.006        | -0.025      | 1.08 ± 0.09 |      |
| L   | 140–200  | 1.003              | 0.006          | 0.001           | 0.006           | 0.001     | 0.000   | 0.003        | 0.002       | 1.02 ± 0.09 |      |
| M   | 140–200  | 0.983              | 0.007          | 0.004           | 0.007           | 0.000     | 0.000   | 0.006        | -0.000      | 1.05 ± 0.09 |      |
| T   | 140–200  | 0.948              | 0.008          | 0.008           | 0.008           | 0.003     | 0.000   | 0.011        | -0.002      | 1.09 ± 0.11 |      |
| L   | 200–300  | 0.986              | 0.008          | 0.007           | 0.008           | 0.000     | 0.000   | 0.015        | 0.005       | 0.90 ± 0.11 |      |
| M   | 200–300  | 0.982              | 0.011          | 0.003           | 0.011           | 0.000     | 0.000   | 0.014        | 0.002       | 0.96 ± 0.12 |      |
| T   | 200–300  | 1.013              | 0.014          | 0.002           | 0.014           | 0.000     | 0.009   | 0.020        | -0.002      | 0.97 ± 0.12 |      |
| L   | 300–600  | 1.033              | 0.037          | 0.018           | 0.037           | -         | -       | 0.024        | -0.032      | 0.91 ± 0.15 |      |
| M   | 300–600  | 0.968              | 0.050          | 0.016           | 0.050           | 0.000     | 0.039   | 0.024        | -0.054      | 0.93 ± 0.15 |      |
| T   | 300–600  | 0.884              | 0.061          | 0.008           | 0.061           | 0.000     | 0.000   | 0.022        | -0.040      | 0.97 ± 0.17 |      |

### Step-5 terms, W / WMD / Top, quoted SFs

| tagger | WP  | pT (GeV) | ratio prior | mass range | Run G/H    | muon pT    | method shift used |
| ------ | --- | -------- | ----------- | ---------- | ---------- | ---------- | ----------------- |
| W      | 1p0 | 200–300  | 0.000       | 0.004      | 0.000      | 0.023      | 0.034             |
| W      | 0p5 | 200–300  | 0.000       | 0.000      | 0.000      | 0.000      | -0.018            |
| W      | 1p0 | 300–400  | 0.014       | 0.000      | 0.000      | 0.022      | 0.021             |
| W      | 0p5 | 300–400  | 0.006       | 0.000      | 0.000      | 0.000      | 0.023             |
| W      | 1p0 | 400–800  | 0.037       | 0.014      | 0.000      | 0.076      | -0.025            |
| W      | 0p5 | 400–800  | 0.011       | 0.000      | 0.000      | 0.000      | -0.017            |
| WMD    | 2p5 | 200–300  | 0.000       | 0.000      | 0.000      | 0.017      | -0.002            |
| WMD    | 1p0 | 200–300  | 0.000       | 0.000      | 0.000      | 0.022      | -0.007            |
| WMD    | 0p5 | 200–300  | 0.000       | 0.000      | 0.000      | 0.035      | -0.008            |
| WMD    | 2p5 | 300–400  | 0.004       | 0.000      | 0.000      | 0.000      | -0.005            |
| WMD    | 1p0 | 300–400  | 0.001       | 0.000      | 0.000      | 0.000      | -0.006            |
| WMD    | 0p5 | 300–400  | 0.000       | 0.000      | 0.000      | 0.000      | -0.004            |
| WMD    | 2p5 | 400–800  | 0.015       | 0.000      | 0.000      | 0.000      | 0.017             |
| WMD    | 1p0 | 400–800  | 0.019       | 0.000      | 0.000      | 0.058      | 0.002             |
| WMD    | 0p5 | 400–800  | 0.017       | 0.000      | 0.000      | 0.023      | -0.007            |
| Top    | 0p1 | 300–400  | 0.007       | 0.000      | 0.040      | 0.018      | 0.004             |
| Top    | 1p0 | 400–480  | 0.006       | 0.016      | not tested | 0.000      | 0.029             |
| Top    | 0p5 | 400–480  | 0.004       | 0.018      | not tested | 0.000      | 0.027             |
| Top    | 0p1 | 400–480  | 0.001       | 0.000      | 0.054      | 0.000      | -0.003            |
| Top    | 0p1 | 480–600  | 0.006       | 0.000      | 0.000      | 0.000      | 0.004             |
| Top    | 0p5 | 600–1200 | 0.000       | not tested | not tested | not tested | 0.001             |
| Top    | 0p1 | 600–1200 | 0.000       | 0.000      | not tested | 0.072      | 0.008             |

## Method

Skills `jet-tagging-sf`, `boosted-wtop-sf`, `btag-sf-ttbar` and their scripts, **unchanged** (no script needed a fix).
Selection, fit, systematics and the fixed rules: `specification.md`. Code written here: `controls.py` (data/MC before any
fit), `check_inputs.py`, `make_summary.py` (rules and quadrature sum), `make_plots.py`, `check_results.py`, `run_all.sh`.
The QCD injection uses `../inject_qcd.py` unchanged.

total = √(err_total of `judge_bins.py`² + Σ step-5 terms²). err_total holds the fit error, `method_shift` (or the closure
bias if larger, for `biased` bins) and for b `range_shift`.

## Checks

**Inputs.** All 202 skim jobs of `condor/jobs.txt` present, with the same file lists (`results/check_inputs.log`).
`sf_fit.py` and `combine_shifts.py` self-tests pass.

**Data/MC before any fit** (`controls.json`, `plots/datamc_*`):

| selection              | data  | simulation | data/MC | bins off by more than 20%             |
| ---------------------- | ----- | ---------- | ------- | ------------------------------------- |
| boosted (AK8 pT > 200) | 44193 | 44265      | 0.998   | muon pT 345–355 GeV only: 0.74 ± 0.14 |
| b (tag + assignment)   | 70935 | 72545      | 0.978   | none                                  |

The one outlying bin is 1.9 standard errors from 1 in a sparse tail; I treat it as a fluctuation. λ, MET, AK8 pT, soft-drop mass and jet
multiplicity agree within 20% in every bin with at least 25 data events.

**Left out of the templates** (a selected weight above 20): boosted `qcdmu_120` (yield 144); b `qcdmu_50`, `qcdmu_80`,
`qcdmu_120` (yield 1188 of about 73700). For b this is covered by the QCD injection. For W/top it is **not** tested.
`wjets_incl` stays in the b templates with 3 events of weight up to 19.

**Working points** (`results/wp_check.log`). Mistag rate in QCD (400 < pT < 600 GeV) at the official cuts:

| tagger | nominal (%)   | measured (%)       |
| ------ | ------------- | ------------------ |
| W      | 5 / 1 / 0.5   | 5.71 / 1.22 / 0.48 |
| WMD    | 2.5 / 1 / 0.5 | 2.85 / 1.11 / 0.58 |
| Top    | 1 / 0.5 / 0.1 | 1.61 / 0.83 / 0.18 |

Most rates are above nominal, Top by 60–76%. The statistical errors are about 0.01 points or less, so these are real differences between this QCD
sample and the one used for the official cuts (the skill attributes much of the top difference to b content; I did not test that). The official cuts are used.

**Closures** (before any data SF; 8 random halves, 12 fb⁻¹, both modes; `plots/closure_*`):

- **fail**: W 5p0 200–300 GeV only (score mode: bias −0.109, mean fit error 0.060).
- **biased** (bias enters the error): W 5p0 300–400; W 1p0 all three bins; W 0p5 300–400; WMD 2p5 400–800; Top 1p0 400–480 and 600–1200; Top 0p5 400–480; Top 0p1 600–1200; b L 140–200. Largest bias to cover 0.036.
- **pass**: all other bins.
- b light-yield stress on the same events (factor 1.0 returns 0.950 in every bin): with ×1.3 the M shift is −0.032 (30–50) to −0.006, and −0.050 at 300–600; with ×0.7 it is +0.018, +0.004 and +0.049.

**Data fits.** I looked at the fit plots of all bins of W 1p0, WMD 1p0, Top 0p1 and b M, and of every bin that is not `ok`
(`plots/fits/`). The mass peaks are described in pass and fail. In b 100–140 GeV the fail category is high in the λ overflow
bin and low around λ = 8–12; without the overflow bin p rises to 0.054 (L), 0.21 (M), 0.15 (T). That bin is not quoted.

**Run G versus H.** No difference is larger than 1.4 standard errors (`err_stat`), over all bins and working points where both fits are valid.

## Limitations

- One tt̄ generator (Powheg+Pythia8). No generator or parton-shower variation beyond the ISR/FSR weights. Closures use the same simulation for templates and pseudo-data, so they cannot reveal mismodelling.
- The λ shapes in data are imperfect (b 100–140 above; `range_shift` in data reaches 0.054, larger than the 0.011 the skill reports for simulation).
- Yield-ratio constraints (20%) are modelling assumptions.
- QCD injection, b T 30–50, pass fraction 0.7: 4 of 8 halves are bad fits, so that shift (+0.001) uses the surviving 4. The term used (0.031) comes from fraction 0.3.
- Score tests of some one-sided bins are themselves one-sided (Top 480–600 at 1p0 and 0p5, Top 1p0 600–1200), so their `method_shift` is from a fit at a boundary and may be too small. The Top 1p0 600–1200 limit uses the closure bias instead, which is larger.
- No correlations between bins or working points are provided.

## Not done

- No comparison with official values (another agent does it).
- No tt̄ generator, truth-matching radius, b tag working point, 4-jet-only or W-veto variations (listed in the skills, not in this run's step 5).
- No HEPData record; no light- or c-jet SFs.

## Changes after seeing a data SF

None to the analysis, the rules or any quoted number. Two bookkeeping edits: `check_results.py` expected 78 bins where
there are 51 (the count was wrong, and the check failed until fixed); the closure plot legend was moved because it hid a point. The detail tables of `results/tables.md` were added to `make_summary.py`.

## Reproduce

```bash
cd validation/jet-calibration/run3
bash run_all.sh                 # selftest inputs wp closures data systematics final; about 2.5 h on 8 shared cores
NPROC=2 bash run_all.sh closures    # one stage
python3 check_results.py        # stdlib only; prints SUMMARY=17/17
```

Environment: `LCG_109/x86_64-el9-gcc15-opt` (Python 3.13.11, numpy 2.2.6, scipy 1.16.3, iminuit 2.31.1, correctionlib 2.6.4,
matplotlib 3.10.8), set by `run_all.sh`. Caches and logs: `../work/run3/` (3.7 GB). Inputs: `../work/skim`, `../work/qcd`,
`../work/golden.json`, `../work/lumibyls.csv`.
