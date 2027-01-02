# Skills used (run3)

Skills of plugin `jet-calibration`: `jet-tagging-sf` (shared), `boosted-wtop-sf`, `btag-sf-ttbar`. No other skill was
loaded. No file under `plugins/` was changed and no script needed a fix.

## Which skill guided each step

| step               | guided by                                            | used                                              | not covered by a skill                                                                            |
| ------------------ | ---------------------------------------------------- | ------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| Specification      | task prompt, the three skills                        | selections and defaults                           | did not use `analysis-spec-builder` (method and rules were given)                                 |
| Inputs, data/MC    | `jet-tagging-sf` pattern 7                           | `skim_io.load`                                    | no script makes data/MC plots or checks skim completeness: wrote `controls.py`, `check_inputs.py` |
| Working points     | `boosted-wtop-sf` pattern 1                          | `derive_wp.py --check`                            | –                                                                                                 |
| Closures           | `jet-tagging-sf` pattern 3; the two selection skills | `--closure-mode both --split-seeds 1-8`           | –                                                                                                 |
| b yield stress     | `btag-sf-ttbar`                                      | `--closure-light`                                 | no tool turns the stress files into shifts: done in `make_summary.py`                             |
| Data fits, judging | patterns 2 and 4                                     | `wtop_sf.py`, `btag_ttbar_sf.py`, `judge_bins.py` | –                                                                                                 |
| Systematics        | pattern 5                                            | `combine_shifts.py`                               | QCD injection is not in the skill (`validation/jet-calibration/inject_qcd.py`)                    |
| Plots, summary     | –                                                    | –                                                 | `hist` skill not loaded; `make_plots.py` uses matplotlib only                                     |

## What worked

- The three fit scripts ran on the full skims without changes. The self-tests passed.
- The skill numbers I could test are reproduced: the three mistag checks it lists (1.223, 1.106, 1.605%), the b M light-yield
  stress table (both rows, every bin) and the b M QCD shifts (+0.039, +0.020, at most +0.014, −0.024).
- Exit codes and the per-bin `status` made the results easy to sort; `judge_bins.py` applied the rules without hand work.
- The same-events b closure without stress returns 0.950 in every bin.

## Wrong, missing or misleading

1. **Inconsistent ratio-prior values.** `btag-sf-ttbar`, "Systematics", says `--ratio-prior (0.1, 0.4)`; `boosted-wtop-sf` says 0.05 and 0.4, and the rules of this run use 0.05 / 0.4 for both.
2. **The b non-b rule needs hand code.** The skill gives the stress and says "quote it", but `combine_shifts.py` reads neither closure files nor "the larger of two estimates". A `stress` mode would remove a place to make mistakes.
3. **The QCD systematic has no tool in the plugin.** The skill quotes its size, but the code that produces it is outside `plugins/`. It also averages over whatever halves are valid: for T 30–50 at pass fraction 0.7, 4 of 8 halves are `bad-fit`, and nothing reports that the mean is over a selected subset.
4. **The b QCD shift does not grow with the pass fraction** at low pT (M 30–50: +0.039 at 0.3, +0.008 at 0.7). The skill gives only the 0.3 case; taking one fraction would be fragile. I took the larger of the two.
5. **`method_shift` of a one-sided score test is used as if measured.** `sf_fit.measured_shift` rejects only `not-converged`. Top 1p0 480–600 prints `score test at SF 1.031: one-sided method_shift +0.002`, a value from a fit at ε = 1. It enters `lower95_total` (unless a closure bias is larger).
6. **Range shift in data is much larger than the skill suggests.** The skill reports at most 0.007 (0.011 with a wrong light yield) in closures; in data it is 0.040 (L 30–50) and −0.054 (M 300–600). The skill does say data do not describe the last bin; a data figure would help.
7. **Variations fail where the nominal is close to the boundary.** Top 0p5 600–1200 is `ok` (SF × ε = 0.95) but its mass-range, era and muon-pT fits are one-sided, so its total lacks three terms. The skill says "`null` = not tested" but not what to do with an SF whose total is then almost only the fit error. A rule (for example: do not quote) would be needed _before_ data; there was none, so it is quoted with the remark.
8. **No QCD-left-out test for W/top** is suggested, although `skim_io` drops a QCD sample there too (144 events of yield).
9. **Exit code 1 means both "bad fit" and "Python crashed".** `run_all.sh` has to look for `Traceback` and `OUT=`.
10. **Closure luminosity.** `--closure-lumi 12` works as described; p-values near 1 in most closure halves are as the skill warns, so the p-value cut is not tested by closures.
11. **Run time.** The skill says 5–10 min per b closure and about 6 min for the first b load; that matched. Each era needs its own b cache (another first load each), which the skill does not mention.

## Suggested changes

Items 1, 2, 3, 5 and 7 above. Also a short `controls` script (data/MC before fitting) in `jet-tagging-sf`, since every
measurement needs it and `skim_io` already does the work.
