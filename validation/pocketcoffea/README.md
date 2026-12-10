# Validation: `cms:pocketcoffea`

**Status: validated** (`cms/pocketcoffea`), Dec 2026. `python3 check_results.py` → `SUMMARY=14/14`.
The task in [PROMPT.md](PROMPT.md) was run by a Claude agent (Opus 5.5) with no other context, reading only the
skill files. What it found missing in the skill is in [SKILLS_USED.md](SKILLS_USED.md); those points are now in the
skill.

## Goal

Exercise the `pocketcoffea` skill end to end on CMS Open Data: write a PocketCoffea analysis (config, workflow,
parameters, fileset), run it locally (`futures`) and as HTCondor manual jobs (`condor@lxplus`, `check-jobs`,
`merge-outputs -jc`), plot it with `make-plots`, and check the Z→μμ peak and the requested weight variations.

The inputs and the muon selection are the same as [validation/nanoaod-skimming](../nanoaod-skimming)
(2016G SingleMuon and DYJetsToLL_M-50, 2016 UL NanoAODv9, 3 files each), so its event counts can be compared.

## How the skill was tested before this validation

The skill's API names, options and CLI flags were checked against the PocketCoffea source (version 0.9.13, git
`e1d4b551`). Three test prompts (a ttbar dilepton config, a data-driven fake-factor weight, recovery of failed
condor jobs) were run by agents with and without the skill, with access to the PocketCoffea source. Both
configurations passed all checks; the runs found three corrections that are now in the skill (shape variations take
calibrator names, data histograms get only `nominal`, the merged condor output is `output_merged.coffea`).

## Differences from a full analysis

No muon trigger scale factors, no rochester corrections, DY only (no ttbar or diboson background), data normalised
to the luminosity in the PocketCoffea parameters for the full year. The checks therefore compare shapes and
fractions, not absolute yields.

## How it was run

- The agent ran on a laptop and executed every PocketCoffea, apptainer and condor command on one lxplus node over
  ssh (Kerberos login, `aklog` before each command). The validation directory is on AFS, so the agent wrote its
  files directly; `.coffea` outputs and the condor jobs dir were kept on EOS, not in the repository.
- Image `pocketcoffea:lxplus-el9-latest` (PocketCoffea 0.9.13), also used as `worker-image` for the condor jobs.
- Two instructions were given by the supervisor during the run, because the skill did not have them yet:
  use the `-latest` image (not `-stable`), and set `ignore-grid-certificate: true` (Open Data needs no grid proxy).
  Both are in the skill now.

## Results

| Quantity                      | Data (SingleMuon 2016G, 3 files) | MC (DYJetsToLL_M-50, 3 files) |
| ----------------------------- | -------------------------------- | ----------------------------- |
| initial events                | 9457915                          | 2857158                       |
| after skim                    | 6243518                          | 619630                        |
| after preselection            | 327056                           | 314095                        |
| in Z window (81-101 GeV)      | 281486                           | 278495                        |
| mean m_mumu in Z window       | 90.66 GeV                        | 90.71 GeV                     |
| weighted fraction in Z window | 0.861                            | 0.887                         |

- `futures` (83 chunks, about 75 s) and `condor@lxplus` (2 jobs, both done at the first try, merged with
  `merge-outputs -jc`) give identical cutflows and histogram sums; `sum_genweights` agrees to 1.2e-7 (float32).
- The MC histograms carry the requested `pileup`, `sf_mu_id`, `sf_mu_iso` Up/Down variations.
- Plots in [plots/](plots/), labelled "Open Data, Private work". MC is normalised to the full-year luminosity from
  the parameters while data is 3 files, so only shapes and fractions are compared.

## Skill corrections from this validation

The run found 15 problems (details and quotes in [SKILLS_USED.md](SKILLS_USED.md)). The skill now covers: the
`-latest` image and `worker-image`, the `-B /run/user/$(id -u)` bind for EOS access in the container,
`ignore-grid-certificate` and the fact that `condor@lxplus` does not pass it to the jobs (workaround with
`dry-run` and `inner_run_options.yaml`), the jobs dir on AFS (lxplus refuses condor logs on EOS), the Kerberos
cache in the jobs dir, the hand-written fileset JSON format, the muon preselection keys, `--version true`, the real
cutflow layout, data histograms without a `variation` axis, `--test` = 2 files, `plotting_style.cms_label`,
the float32 `sum_genweights` tolerance and `merge-outputs -jc <jobs dir>`.
The missing propagation of `ignore-grid-certificate` to condor jobs is a PocketCoffea bug, fixed in PocketCoffea (`fix(executors): forward ignore-grid-certificate to manual condor
jobs`); this run used the manual workaround below, which is not needed once the fix is in the image.

## Rerun

On lxplus, from this directory: `run_futures.sh`, then `DRY=1 run_condor.sh`, add `ignore-grid-certificate: true`
to `condor_jobs/job/inner_run_options.yaml`, `condor_submit jobs_all.sub` in that dir, `pocket-coffea check-jobs`,
`merge-outputs -jc`, `make-plots`, `python3 make_summary.py`, `python3 check_results.py`.
