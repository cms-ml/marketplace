<!-- Report written by the agent of the independent lxplus rerun (Dec 2026), copied as is. See ../README.md, "Independent reruns". -->

# Skills used: pocketcoffea validation

Agent run on lxplus (PocketCoffea 0.9.13, image `pocketcoffea:lxplus-el9-latest`, Dec 2026). One skill was loaded:
`cms:pocketcoffea` (`SKILL.md` plus `references/config.md`, `references/running.md` and `references/extending.md`).
The PocketCoffea repository docs (`docs/*.md`) were **not** read. Where the skill left something open, the agent
read the **installed package source** in the image (`/usr/local/lib/python3.11/site-packages/pocket_coffea/`). Each
of those reads is listed below under "Source reads".

## Step by step

| Step                       | Skill section that guided it                                                                                       | Outcome                                                                                                |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------ |
| Environment, version       | `running.md` §1 (image, `pocket-coffea --version true`)                                                            | worked; `logs/version.log`                                                                             |
| Fileset JSON by hand       | `config.md` §2 "Without DAS (CMS Open Data…)" example                                                              | used as is (`isMC` strings, `nevents`, no `dataset` key); worked first time                            |
| Parameters                 | `config.md` §3 (object_preselection keys `pt`, `eta`, `iso`, `id`; `triggers.yaml` format)                         | worked                                                                                                 |
| Skim / presel / categories | SKILL.md Key Concepts table, Gotcha "Skim cuts on derived collections fail", `config.md` §4                        | triggers in `skim` via `get_HLTsel()`; custom `Cut`s with `**kwargs`; worked                           |
| Workflow                   | `extending.md` §1 and §3 (`lepton_selection`, `get_dilepton`, `count_objects`)                                     | worked first time                                                                                      |
| Weights / variations       | `config.md` §5, §6; Gotcha "A weight gives Up/Down only if it is also listed in `variations["weights"]`"           | 7 variations as expected                                                                               |
| Calibrators                | `config.md` §9 "Pass `calibrators=[]` for no corrections"                                                          | worked                                                                                                 |
| Histograms                 | `config.md` §7 (`HistConf`, `Axis(pos=0)`, `count_hist`)                                                           | worked                                                                                                 |
| cloudpickle                | Gotcha "Workers cannot import a local module"                                                                      | registered both modules; condor workers ran fine                                                       |
| `--test`                   | SKILL.md "Test and inspect", `running.md` §2                                                                       | passed on the first try (2 files per dataset, 1 chunk)                                                 |
| Grid proxy                 | Gotcha "VOMS proxy expirend…", `running.md` §1 `ignore-grid-certificate: true`                                     | no proxy needed, also on condor (`inner_run_options.yaml`)                                             |
| Reading output             | `running.md` §5 (dict layout, data hists have no `variation` axis)                                                 | correct; `inspect_output.py`                                                                           |
| futures run                | `running.md` §2, §3                                                                                                | 12.3 M events in 1.6 min with 4 workers                                                                |
| condor@lxplus              | `running.md` §4 (`--scaleout`, `worker-image`, `queue`, jobs dir on AFS)                                           | 2 jobs, both done in about 8 min, none failed, no recreation needed                                    |
| Monitoring                 | `running.md` §4 `check-jobs`                                                                                       | see findings 2 and 3                                                                                   |
| Kerberos cache             | Gotcha "The jobs dir holds a Kerberos cache `<user>.cc`"                                                           | correct: the file was there and was deleted after the jobs                                             |
| Merge                      | Gotcha "Histograms scaled twice", `running.md` §4/§6 `merge-outputs -jc <jobs_dir>`                                | wrote `output_merged.coffea` in the output dir, as stated                                              |
| futures vs condor          | `running.md` §5 "`sum_genweights` is float32: compare … with a relative tolerance"                                 | agree; see finding 5 (histogram bins)                                                                  |
| Plots                      | `running.md` §7 (`make-plots -inp`, `-op` with `plotting_style.cms_label`)                                         | worked; label "CMS Open Data"                                                                          |
| Normalisation of the plots | `running.md` §5 "MC histograms are already normalized… with the luminosity of the full year"; §7 `rescale_samples` | this explained why the data sit at about 3 % of the MC; extra plots with `rescale_samples` (finding 6) |

## Findings: wrong, unclear or missing in the skill

1. **Muon isolation SF working point is not tied to the isolation cut (missing).** `config.md` §1 lists
   `"sf_mu_iso"` in the weights, and §3 says `iso` = "cut on `pfRelIso04_all`", but nothing says that the default SF
   is the _loose_ one. The installed `parameters/lepton_scale_factors.yaml` has, for `2016_PostVFP`,
   `iso: NUM_LooseRelIso_DEN_TightIDandIPCut` (pfRelIso04 < 0.25), while this task cuts at 0.15 (tight WP). Override
   it in a user YAML (`lepton_scale_factors.muon_sf.sf_name.<year>.iso: NUM_TightRelIso_DEN_TightIDandIPCut`, see
   `params/muon_sf.yaml`; that key exists in the 2016 PostVFP muon JSON, and the run worked). Suggest a gotcha:
   "Muon ID/iso SFs come from `lepton_scale_factors.muon_sf.sf_name`; make the working points match your
   `object_preselection.Muon` cuts."

2. **Jobs dir name (incomplete).** `running.md` §4: "By default it is `<outputdir>/job`" (and the gotcha "the jobs
   dir defaults to `<outputdir>/job`"). With `job-name: zmumu_pr17` in the run options the jobs dir was
   `<outputdir>/zmumu_pr17`; `ls <outputdir>/job` failed. The skill should say the jobs dir is `<outputdir>/<job-name>`
   (default `job`). The default without `job-name` was not tested here.

3. **`check-jobs` without `--once` is an interactive watcher (missing).** The skill shows
   `pocket-coffea check-jobs -j output_dir/job  # watch`. `check-jobs --help` also offers `--once` ("Run one
   monitoring pass"), which is what an unattended agent or a script needs; without it the command keeps running a
   rich TUI. The agent polled the `job_<i>.{idle,running,done}` flags in the jobs dir every 2.5 min (they did
   update without `check-jobs` running), then ran `check-jobs -j <jobs_dir> -d --once` (`logs/check_jobs.log`).
   Suggest adding `--once` to the command list.

4. **Condor log file names (wrong).** `running.md` §9: "Condor job logs: `jobs_dir/logs/job_<i>.out`". The files
   were `logs/job_<ClusterId>.<i>.out` and `logs/job_<ClusterId>.log` (e.g. `job_21282170.0.out`).

5. **futures vs condor histogram comparison (missing).** `running.md` §5 only warns about `sum_genweights`
   (float32). Cutflows and histogram totals were identical, but single m_μμ bins differed by ±1–2 events (largest
   difference 1.2e-5 of the total): events at a bin edge migrate when the float32 kinematics run on the different
   CPUs of the condor workers. An exact per-bin comparison therefore fails. `compare_outputs.py` requires an exact
   cutflow, totals within 1e-6 and per-bin differences below 1e-4 of the total. It compares slices by name
   (`h[{"cat": c, "variation": v}]`); in this run the category order was the same in both files.

6. **Normalisation when processing a subset of the data (partly covered).** The skill correctly says the MC is
   normalised to the full-year luminosity, not to the processed data, so with 3 data files the data/MC ratio was
   about 0.03. It does not say how to make a sensible plot in that case. `rescale_samples: {DYJetsToLL: <factor>}` in
   the `-op` YAML worked (`plots/mc_scaled_to_data/`), but the "L = 16.98/fb" label stays at the full-year value.
   Alternatives would be overriding the `lumi` parameters with the luminosity of the processed runs (needs
   brilcalc, not done) or `make-plots --compare`.

7. **`pocket-coffea --version` (unclear, minor).** `running.md` §1: "Check with `pocket-coffea --version true` (the
   flag needs a value)". That works, but it prints the ASCII banner before `PocketCoffea version: 0.9.13`. The
   form without a value was not tried.

8. **Default calibrators for Run 2 (unclear, not tested).** SKILL.md says the default sequence includes
   `MuonsCalibrator`, and `config.md` §9 says the Run2 Rochester calibrator is in `calibrators/legacy/`. It is not
   clear whether the default sequence works on 2016 UL muons. This run used `calibrators=[]`, so it was not
   checked.

## Source reads (instead of docs)

- `lib/leptons.py` (`lepton_selection`, `get_dilepton`): to confirm the `Muon` cut keys (`iso` on
  `pfRelIso04_all`, `id` as a branch name) and the `get_dilepton(electrons, muons)` signature. `config.md` §3 was
  correct; only the signature of `get_dilepton` is not in the skill.
- `lib/cut_functions.py` (`get_HLTsel`): to check how data/MC triggers are taken from `HLT_triggers`. Consistent
  with `config.md` §2/§3.
- `parameters/event_flags.yaml`, `parameters/lepton_scale_factors.yaml`: to check that `2016_PostVFP` has MET
  filters and muon SF names (led to finding 1).
- `utils/plot_utils.py` (`rescale_samples`): to check the format of `rescale_samples` (a `{sample: factor}` map).
  The skill names the key but not its format.
- `pocket-coffea check-jobs --help`: finding 3.

## Not exercised

Failed-job recreation (`check-jobs --recreate auto`) was not needed: both jobs succeeded on the first try
(`recreated: 0`). Shape variations, subsamples, columns and datacards are not part of this task.
