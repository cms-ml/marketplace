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
- Plots in [plots/](plots/), labelled "Open Data, Private work". PocketCoffea normalises MC to the full-year
  luminosity from the parameters; [plotting_override.yaml](plotting_override.yaml) rescales it to the luminosity of
  the 6 files (490.388 pb⁻¹, from brilcalc in [validation/nanoaod-skimming](../nanoaod-skimming)) with
  `rescale_samples`. Data/MC in the Z window is 0.981 (with pileup and muon ID/iso scale factors). The plots shown
  are from a `condor@lpc` run of the cmslpc rerun's config with the fixed PocketCoffea (no workaround), which
  has the same cutflow up to the preselection difference noted below.

## Skill corrections from this validation

The run found 15 problems (details and quotes in [SKILLS_USED.md](SKILLS_USED.md)). The skill now covers: the
`-latest` image and `worker-image`, the `-B /run/user/$(id -u)` bind for EOS access in the container,
`ignore-grid-certificate` and the fact that `condor@lxplus` does not pass it to the jobs (workaround with
`dry-run` and `inner_run_options.yaml`), the jobs dir on AFS (lxplus refuses condor logs on EOS), the Kerberos
cache in the jobs dir, the hand-written fileset JSON format, the muon preselection keys, `--version true`, the real
cutflow layout, data histograms without a `variation` axis, `--test` = 2 files, `plotting_style.cms_label`,
the float32 `sum_genweights` tolerance and `merge-outputs -jc <jobs dir>`.
The missing propagation of `ignore-grid-certificate` to condor jobs was a PocketCoffea bug, fixed in PocketCoffea
(`fix(executors): forward ignore-grid-certificate to manual condor jobs`); this run used a manual workaround that
is not needed with the current `-latest` image (the lxplus rerun below needed none).

## Rerun

On lxplus, from this directory: `run_futures.sh`, `run_condor.sh`, `pocket-coffea check-jobs --once`,
`merge-outputs -jc`, `make-plots -op plotting_override.yaml`, `python3 make_summary.py`, `python3 check_results.py`.

## Independent reruns (Dec 2026)

[PROMPT.md](PROMPT.md) was given again to a fresh agent (Opus 5.5, only the `cms` plugin, no web access, none of the
outputs above), once on lxplus with `condor@lxplus` and once on cmslpc with `condor@lpc` (only the site lines of the
prompt changed). Both runs pass `check_results.py` with 14/14, and `futures` and condor agree in both.
The agents' reports are in [reruns/](reruns/).

| Quantity                 | This validation   | lxplus rerun      | cmslpc rerun      |
| ------------------------ | ----------------- | ----------------- | ----------------- |
| after skim (data / MC)   | 6243518 / 619630  | 6243518 / 619630  | 6243518 / 619630  |
| preselection (data / MC) | 327056 / 314095   | 327105 / 314107   | 327105 / 314107   |
| Z window (data / MC)     | 281486 / 278495   | 281486 / 278495   | 281502 / 278504   |
| mean m_mumu (data / MC)  | 90.66 / 90.71 GeV | 90.66 / 90.71 GeV | 90.66 / 90.71 GeV |

The preselection (and the cmslpc Z-window count) differ because the agents wrote slightly different cuts. The
lxplus rerun needed no workaround. The cmslpc rerun found what the skill did not cover there: the HTCondor config binds for the image, and
three `condor@lpc` bugs in PocketCoffea 0.9.13 to 0.10.0 (`ignore-grid-certificate` crashes at submit and does not
reach the jobs, and the default `eos-prefix` doubles `/eos/uscms`). These are fixed in PocketCoffea
(`fix(executors): condor@lpc with ignore-grid-certificate and EOS output`) and the skill now covers `condor@lpc`.
The reruns also added four points to the skill: match the muon isolation scale factor to the isolation cut (the
default is the Loose WP), `check-jobs --once`, the condor log names, and a 1-2 event tolerance per histogram bin.
