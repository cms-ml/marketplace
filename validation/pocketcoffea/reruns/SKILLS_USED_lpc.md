<!-- Report written by the agent of the independent lpc rerun (Dec 2026), copied as is. See ../README.md, "Independent reruns". Its own check script counted 15 checks; the validation's check_results.py gives 14/14. -->

# Skills used: PocketCoffea Z→μμ validation on cmslpc

Run headless on a cmslpc login node (FNAL LPC, EL9) in December 2026, inside
`pocketcoffea:lxplus-el9-latest` (PocketCoffea 0.9.13). Skill: `cms:pocketcoffea` (SKILL.md and all three
references read in full before starting).

**PocketCoffea repository docs read: none.** Where the skill did not cover cmslpc, I read the installed framework
source inside the image (`pocket_coffea/executors/executors_lpc.py`, `executors_manual_jobs.py`,
`scripts/check_jobs.py`, `lib/leptons.py`, `lib/cut_functions.py`, `lib/scale_factors.py`,
`parameters/*.yaml`, `utils/plot_utils.py`). Each of these is listed below with the reason.

## Result

All steps completed. `summary.json` written, `python3 check_results.py` → `SUMMARY=15/15`.

| Quantity                      | Data      | MC (DY)   |
| ----------------------------- | --------- | --------- |
| initial                       | 9 457 915 | 2 857 158 |
| skim                          | 6 243 518 | 619 630   |
| presel                        | 327 105   | 314 107   |
| zwindow                       | 281 502   | 278 504   |
| ⟨m_μμ⟩ in zwindow [GeV]       | 90.66     | 90.71     |
| zwindow / baseline (weighted) | 0.9112    | 0.9111    |

Futures vs merged condor: cutflows identical, all histograms equal within `rtol=1e-5`, `sum_genweights`
differs by 8e-8 relative (float32, as the skill says). Condor: 2 jobs, 2 done in the second submission; the first
submission failed on both jobs because of two framework bugs (below), so I removed it and resubmitted with a
patched launcher. `recreated` is 0 because `check-jobs --recreate` cannot be used with `condor@lpc`.

## Step → skill section

| Step                        | Skill section that guided it                                                                              | Worked?                                  |
| --------------------------- | --------------------------------------------------------------------------------------------------------- | ---------------------------------------- |
| Image, `--version`          | running.md §1 ("Check with `pocket-coffea --version true`")                                               | yes                                      |
| Fileset JSON by hand        | config.md §2 (Open Data JSON example, `nevents`, `isMC` as string, no `dataset` key)                      | yes, copied the layout directly          |
| Parameters                  | config.md §3 (`object_preselection.Muon` keys `pt`/`eta`/`iso`/`id`, `HLT_triggers: {year: {PD: [...]}}`) | yes                                      |
| Skim / presel / categories  | SKILL.md Key Concepts table + Gotchas ("Put triggers (`get_HLTsel`) in `skim`"), config.md §4             | yes                                      |
| Workflow                    | extending.md §1 (`lepton_selection`, `count_objects` → `nMuonGood`)                                       | yes                                      |
| Weights / variations        | config.md §5–6, Gotcha "A weight gives Up/Down only if it is also listed in `variations["weights"]`"      | yes, all 7 variations present            |
| Histograms                  | config.md §7 (`HistConf`/`Axis`, `pos=0`, `count_hist`)                                                   | yes                                      |
| `--test`, futures           | SKILL.md "Test and inspect", running.md §2                                                                | yes                                      |
| Grid proxy                  | running.md §1 (`ignore-grid-certificate: true`)                                                           | local yes; condor@lpc **no** (see 2, 3)  |
| condor@lpc submission       | running.md §3–4 (written for `condor@lxplus`)                                                             | **needed source reading + workarounds**  |
| Monitoring                  | running.md §4 (`check-jobs`)                                                                              | **no**: unsupported for `condor@lpc` (5) |
| Merge                       | running.md §4/§6 (`merge-outputs -jc <jobs_dir>`, merge raw job outputs once)                             | yes                                      |
| Reading outputs, comparison | running.md §5 (output dict layout; data has no `variation` axis; float32 `sum_genweights`)                | yes, all accurate                        |
| Plots                       | running.md §7 (`make-plots -i ... --cfg parameters_dump.yaml`, `cms_label`, `rescale_samples`)            | yes                                      |

## Where the skill was wrong, unclear or missing something

### 1. condor@lpc is not covered; everything condor is lxplus-specific (missing)

> "The local, `futures` and `condor@lxplus` workflow (run, `check-jobs`, `merge-outputs -jc`, `make-plots`) was run
> end to end on lxplus"

> "## 4. Condor manual jobs (`condor@lxplus`)"

`condor@lpc` is only listed by name in running.md §3. Its jobs dir layout differs from the one the skill describes
("Jobs dir has `configurator_jobs.pkl`, `fileset_job_<i>.json`, ..."): `condor@lpc` writes `config_job_<i>.pkl`,
`job_<i>.sub`, `jobs_all.sub`, `jobs_config.yaml`, `job.sh`, and the per-job `.coffea` is copied by `xrdcp` from the
worker (or transferred back by HTCondor when `-o` is not on EOS). Its run options (`eos-prefix`,
`host-path-prefix`, `extra-input-files`) are not mentioned. "Keep the jobs dir on AFS" does not apply (no AFS at
LPC): a `/uscms_data` (nobackup) jobs dir worked, because HTCondor transfers the inputs. No Kerberos `<user>.cc` was
created in the jobs dir at LPC.

### 2. `ignore-grid-certificate: true` crashes `condor@lpc` submission (framework bug, not in skill)

```text
File ".../executors/executors_lpc.py", line 412, in submit_jobs
    env_extras_list=get_worker_env(self.run_options,self.x509_path,"condor")
AttributeError: 'ExecutorFactoryCondorLPC' object has no attribute 'x509_path'
```

`ExecutorFactoryManualABC.setup_proxyfile()` returns early when `ignore-grid-certificate` is true, so `x509_path`
is never set, but `ExecutorFactoryCondorLPC.submit_jobs()` uses it (also in `transfer_input_files`). Workaround in
`lpc_condor_run.py`: set it to an empty placeholder file in the jobs dir.

### 3. The skill's claim that manual condor jobs inherit `ignore-grid-certificate` is false for condor@lpc (wrong)

> "the manual condor executors also pass it to the jobs (`jobs_dir/inner_run_options.yaml`)"

`condor@lpc`'s `job.sh` runs `pocket-coffea run --cfg $2 -o output --executor iterative --chunksize $3` with no
`-ro`, and no `inner_run_options.yaml` is written. Both jobs of the first submission (cluster 5215649, logs in
`logs/condor_attempt1_logs/`) failed with:

```text
Exception: VOMS proxy expirend or non-existing: please run `voms-proxy-init -voms cms -rfc --valid 168:0`
```

Workaround in `lpc_condor_run.py`: write `inner_run_options.yaml` (`ignore-grid-certificate: true`), add it to
`transfer_input_files` and pass `-ro inner_run_options.yaml` in `job.sh`. Second submission: both jobs succeeded.

### 4. Default `eos-prefix` doubles `/eos/uscms` in the output path (framework bug, not in skill)

With `-o /eos/uscms/store/user/$USER/...` the job copied to
`root://cmseos.fnal.gov//eos/uscms/eos/uscms/store/user/$USER/...`: the default
`eos-prefix: root://cmseos.fnal.gov//eos/uscms` is prepended to the whole `/eos/uscms/...` path. Fix: set
`eos-prefix: "root://cmseos.fnal.gov/"` in the run options (`run_options_condor.yaml`). Found by reading `job.sh`
before the jobs ran.

### 5. `check-jobs` does not work for condor@lpc (wrong / missing)

> "Monitor and resubmit with `check-jobs`"

> "Resubmit with `pocket-coffea check-jobs -j <jobs_dir> --recreate auto`"

```text
Error: This jobs directory predates the consolidated check-jobs format.
Please resubmit it with the current PocketCoffea version.
```

The message is misleading: the jobs dir was made by the same version. `scripts/check_jobs.py` accepts only
`condor@lxplus` and `condor@rubin`. On top of that, LPC workers cannot write the jobs dir, so the status flags stay
`job_<i>.idle` forever (`job.sh` guards the writes with `[ -w "$JOBDIR" ]`). I monitored with `condor_q <cluster>`
(polling every 60–120 s), the job `.out` files ("Job successful"), the `.log` return values and the presence of
`output_job_<i>.coffea` on EOS. On cmslpc, `condor_rm` needs `-name <schedd>` (from `condor_q -af GlobalJobId`).
The skill should say which executors `check-jobs` supports and how to monitor/resubmit others.

### 6. HTCondor inside the image fails on cmslpc (wrong for LPC)

> "`condor_submit`/`condor_q` work inside the `lxplus-el9` images (tested on lxplus, Dec 2026)."

On cmslpc, inside the image:

```text
[FATAL] - Could not fetch schedd mapping data
Error "/usr/bin/myschedd.sh |": command terminated with exit code 1280
```

The image ships the lxplus HTCondor config. Fix: bind the host config and the FS_REMOTE auth dir:
`-B /etc/condor -B /usr/local/bin/cmslpc-local-conf.py -B /storage/local/data1/condor -B /uscmst1b_scratch`
(see `pc.sh`). Without `/uscmst1b_scratch` the error is
`AUTHENTICATE:1004:Failed to authenticate using FS_REMOTE`. The `apptainer shell -B /afs ... -B /run/user/$(id -u)`
command in running.md §1 is lxplus-only as well.

### 7. Default muon iso SF does not match the requested isolation (missing)

The task's isolation is `pfRelIso04_all < 0.15` (tight), but the default `sf_mu_iso` for `2016_PostVFP` is
`NUM_LooseRelIso_DEN_TightIDandIPCut` (loose, 0.25) in `parameters/lepton_scale_factors.yaml`. I kept the default
(the task only asks for `sf_mu_iso`) but a physics analysis should override
`lepton_scale_factors.muon_sf.sf_name.<year>.iso` to `NUM_TightRelIso_DEN_TightIDandIPCut`. The skill does not
mention that the SF key names must match the object selection, nor that the muon SFs read the collection named in
`lepton_scale_factors.muon_sf.collection` (default `MuonGood`, so the workflow must use that name). Source read:
`lib/scale_factors.py`, `parameters/lepton_scale_factors.yaml`.

### 8. MC normalisation vs partial data (unclear)

> "MC histograms are already normalized (`genWeight * lumi * XS / sum_genweights`), with the luminosity of the
> full year from the parameters, not of the processed data files."

Correct and useful, but the skill does not say what to do for a data/MC plot on a subset of data. The default plot
(`plots/lumi_full_year/`) has MC ~35× above data and an empty ratio panel. I added
`params/plotting_normalised.yaml` with `rescale_samples: {DYJetsToLL: 0.02831}` (data/MC yield in `zwindow`) for
`plots/norm_to_data_zwindow/`; the luminosity label still prints `L = 16.98/fb` there. Source read:
`utils/plot_utils.py` to confirm the `rescale_samples` key format.

### 9. Minor

- `cms_label` was taken from `plotting_style` merged into the config parameters (in `parameters_dump.yaml`); the
  skill only mentions the `-op` YAML ("The text next to the CMS logo comes from `plotting_style.cms_label` in the
  `-op` YAML"). Both work.
- `get_HLTsel` reads `HLT_triggers` with paths without the `HLT_` prefix, as the skill says; no default
  `HLT_triggers` or `object_preselection` exists, which the skill implies but could state.
- The default condor@lpc `queue: workday` sets `+JobFlavour`, which is an lxplus concept; harmless at LPC.

## Outputs (not in the repository)

`/eos/uscms/store/user/$USER/cms-marketplace-tests/pocketcoffea/`: `condor/output_job_{0,1}.coffea`,
`condor/output_merged.coffea`, `futures/output_all.coffea`, `test/output_all.coffea`, `condor_jobs/` (jobs dir).
