# Skills used: pocketcoffea validation (Z→μμ, 2016 UL NanoAODv9 Open Data)

Skill: `cms:pocketcoffea` (`SKILL.md`, `references/config.md`, `references/running.md`, `references/extending.md`),
read as files. All PocketCoffea commands ran on lxplus inside
`/cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/cms-analysis/general/pocketcoffea:lxplus-el9-latest`
(PocketCoffea 0.9.13). Paths below are relative to this directory; `$USER` is the CERN user.

## Supervisor instructions not in the skill

1. **Use the `lxplus-el9-latest` image, and set `worker-image` to the same path** for `condor@lxplus`.
   The skill says only `-stable` (`references/running.md` §1: "the PocketCoffea apptainer image
   `.../pocketcoffea:lxplus-el9-stable`"). The executor default `worker-image` is `-latest`, so with the skill's
   image the submit side and the workers run different code. They differ a lot although both report `0.9.13`:
   the `-stable` image has no `self.events_metadata`, uses per-job `config_job_<i>.pkl` (no
   `configurator_jobs.pkl` / `fileset_job_<i>.json`), and its `Configurator` sets `isMC` only when the metadata
   is the string `"True"`. The skill describes the `-latest` code (git `e1d4b551`). The first test and futures
   runs were made with `-stable` and then repeated with `-latest`; only the `-latest` results are used.
   The skill did **not** mention this.
2. **No grid proxy for Open Data: `ignore-grid-certificate: true` in a run-options YAML, passed with `-ro`.**
   The skill says only that a proxy is needed ("Full-config tests and real runs read remote NanoAOD: they need a
   grid proxy"). Without a proxy every `pocket-coffea run` stops with
   `VOMS proxy expirend or non-existing`. Files: `run_options.yaml` (test, futures), `run_options_condor.yaml`
   (condor). The skill did **not** mention `ignore-grid-certificate`.

## Which skill section guided each step

| Step                                   | Skill section                                                                                           | Result                                                              |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------- |
| `config.py`, `custom_cut_functions.py` | SKILL.md "Canonical Patterns"; config.md §1 Skeleton, §4 Cuts, §5 Weights, §6 Variations, §7 Histograms | worked; skim `get_nPVgood(1), eventFlags, goldenJson, get_HLTsel()` |
| `params/*.yaml`                        | config.md §3 (object_preselection, `HLT_triggers: {year: {PD: [...]}}`)                                 | worked after reading `lepton_selection` source for the Muon keys    |
| `workflow.py`                          | extending.md §1 Custom workflow, §3 Object helpers (`lepton_selection`, `get_dilepton`)                 | worked                                                              |
| `datasets/*.json` (by hand)            | config.md §2 (only the _definition_ format is shown)                                                    | needed the source, see below                                        |
| `--test`                               | SKILL.md "Test and inspect"; running.md §2                                                              | worked after the dataset and proxy fixes                            |
| futures run                            | running.md §2/§3 (`-e futures -s 8`)                                                                    | worked, 83 chunks in ~75 s                                          |
| condor run                             | running.md §4 (`-e condor@lxplus -s 2`, `queue`, `worker-image`, `dry-run`)                             | needed 2 manual fixes, see below                                    |
| `check-jobs`                           | running.md §4 (`check-jobs -j <jobs_dir>`, `-d`)                                                        | worked (`--once -d`)                                                |
| merge                                  | running.md §4/§6 (`merge-outputs -jc <jobs_dir>`)                                                       | see "Condor" below                                                  |
| reading output                         | running.md §5 Output format                                                                             | partly wrong, see below                                             |
| plots                                  | running.md §7 (`make-plots -inp ... -i ... -op ...`)                                                    | worked; label from `plotting_style.cms_label`                       |

## Where the skill was wrong, unclear or missing something

1. **Image.** running.md §1: "the PocketCoffea apptainer image `.../pocketcoffea:lxplus-el9-stable`". The skill
   was checked against the `-latest` code; `-stable` differs (see supervisor point 1). Needed: name `-latest`,
   or say that the skill matches `-latest` and that `worker-image` must be the same image.
2. **EOS inside the image.** running.md §1: "`apptainer shell -B /afs -B /cvmfs -B /eos <image>`". With these
   binds `/eos/user/...` is not readable or writable inside the image on lxplus
   (`PermissionError` / `mkdir: Permission denied`). Needed: also `-B /run/user/$(id -u)` (the Kerberos cache
   `KRB5CCNAME=FILE:/run/user/<uid>/krb5cc` is not visible in the container otherwise).
3. **No proxy option.** SKILL.md: "Full-config tests and real runs read remote NanoAOD: they need a grid proxy".
   Missing: `ignore-grid-certificate: true` (run options) for open data / local files.
4. **`ignore-grid-certificate` is not forwarded to the condor job.** Not in the skill. The inner run on the worker
   reads only `inner_run_options.yaml`, whose whitelist is `skip-bad-files, tree-reduction, xrootd-timeout`, so the
   inner `pocket-coffea run` would ask for a proxy and fail. Done: prepared the jobs with `dry-run: true`, added
   `ignore-grid-certificate: true` to `condor_jobs/job/inner_run_options.yaml` by hand, created
   `job_<i>.idle` and ran `condor_submit jobs_all.sub` (as the executor does). This is a framework gap.
5. **Jobs dir on EOS is refused by lxplus HTCondor.** running.md §4 does not say where the jobs dir goes; by
   default it is `<outputdir>/job`. With `-o /eos/...` the `.sub` has `Log`/`Output`/`Error` under `/eos`, which the
   CERN HTCondor service refuses ("EOS Submission is not currently supported by the HTCondor Service",
   batchdocs). Needed: `jobs-dir: <AFS path>` in the run options and `-o /eos/...` for the outputs (the job
   copies `output_job_<i>.coffea` with `xrdcp` to `root://eosuser.cern.ch/`).
6. **Hand-written fileset JSON.** config.md §2 shows only the dataset _definition_ for `build-datasets`. Missing
   the _built_ format: `{"<dataset>": {"files": [...], "metadata": {"sample", "year", "isMC", "xsec" (MC),
"era" and "primaryDataset" (data), "nevents"}}}`. `metadata.dataset` is reserved by coffea
   (`ValueError: Reserved word "dataset"`). `nevents` is required by the condor splitting. Safest: `isMC` as the
   string `"True"`/`"False"` (the `-stable` `Configurator` compares with `"True"`; a JSON `true` there gives
   `KeyError: 'DYJetsToLL'` in `define_histograms`). Found by reading `utils/configurator.py`,
   `utils/dataset.py` and `executors/executors_manual_jobs.py` in the image.
7. **Muon preselection keys.** config.md §3: "`object_preselection.yaml` (pt/eta/id/iso per object, used by
   `lepton_selection`...)". Missing the exact keys: for Muon `pt`, `eta`, `iso` (cut on `pfRelIso04_all`), `id`
   (name of a boolean NanoAOD branch, e.g. `tightId`). Read `lib/leptons.py::lepton_selection`.
8. **`pocket-coffea --version`.** Not in the skill; the PROMPT asks for it. It needs a value:
   `pocket-coffea --version true` (`-v, --version BOOLEAN`); bare `--version` fails with
   "Option '--version' requires an argument".
9. **Cutflow format.** running.md §5: "`cutflow["initial"|"skim"|"presel"][dataset]` = event count". Wrong for
   `presel`: it is `cutflow["presel"][dataset][variation]` (e.g. `{"nominal": 327056}`); categories are
   `cutflow[cat][dataset][sample][variation]`.
10. **Data histograms.** running.md §5: "Data histograms have no `variation` axis entries beyond `nominal`".
    Wrong: data histograms have **no `variation` axis at all** (axes `cat`, `<var>`), so
    `h[{"variation": "nominal"}]` raises `KeyError` on data.
11. **`--test` limits.** SKILL.md: "`--test` ... iterative, 1 file per dataset". The run table shows
    `limit-files 2`.
12. **Plot label.** running.md §7 lists style keys but not how to set the experiment label. Needed:
    `plotting_style.cms_label: "<text>"` (otherwise "Preliminary"); found in `utils/plot_utils.py`.
13. **Condor commands inside the image.** Not in the skill. Found: `condor_q` and `condor_submit` work inside the
    `-latest` image on lxplus (HTCondor 24.9 in the image, 25.0 on the host); the submission was made from inside
    the image.

14. **Kerberos credential file copied into the jobs dir.** Not in the skill. After the jobs ended, the jobs dir
    held `<user>.cc` (the credential cache sent with `MY.SendCredential = True`) next to `job_attempt_0.out`.
    It was deleted. Needed: a warning not to keep the jobs dir in a repository.
15. **`sum_genweights` is float32.** Not in the skill. Futures `4.85488e10` vs condor `4.85487944e10`
    (relative 1.2e-7, from chunk order). The histograms (already divided by it) agree to 1e-6, cutflows exactly.
    Compare `sum_genweights` with a relative tolerance, not `==`.
16. **`merge-outputs -jc`.** running.md §4: "`merge-outputs -jc output_dir/job` (writes
    `output_dir/output_merged.coffea` by default". Correct: `merge-outputs -jc <jobs_dir>` with the jobs dir on
    AFS wrote `output_merged.coffea` in the EOS output dir (read from `jobs_config.yaml`). The `--help` text
    says "Job configuration file", which is unclear; the jobs dir works.

## What ran, and where

- `make_datasets.py` (in the image): reads the event counts with uproot and writes `datasets/*.json`.
- `--test` (`-lc 1`, iterative): output on EOS `pocketcoffea-validation/output_test/`.
- Futures (`run_futures.sh`, `-e futures -s 8`, 6 files, 83 chunks, ~75 s): output on EOS
  `/eos/user/<u>/$USER/pocketcoffea-validation/output_futures/output_all.coffea` (not in this directory, because
  `.coffea` files must not be here).
- Condor (`run_condor.sh` with `DRY=1`, then by hand: add `ignore-grid-certificate: true` to
  `inner_run_options.yaml`, `touch job_0.idle job_1.idle`, `condor_submit jobs_all.sub` from inside the image):
  2 jobs, queue `microcentury`, both `.done` at the first try (2.7 and 3.3 min of processing), 0 recreated.
  `pocket-coffea check-jobs -j condor_jobs/job --once` printed "All jobs are completed".
  `pocket-coffea merge-outputs -jc condor_jobs/job` wrote `output_condor/output_merged.coffea` on EOS.
  After the merge the jobs dir was moved from AFS to EOS `pocketcoffea-validation/condor_jobs/`.
- `make_summary.py`: futures vs condor: cutflows identical, all histogram sums equal (rtol 1e-6),
  `sum_genweights` equal to 1.2e-7 -> `futures_condor_agree: true`. Writes `summary.json`.
- `make-plots -inp <EOS output_condor> -o plots -op plotting_override.yaml`: 6 PNG files in `plots/`.
  MC is normalised to the full 2016_PostVFP luminosity in the default parameters (16.98/fb), and data is only
  3 files, so the absolute data/MC ratio is not meaningful (see README); the fractions agree (0.861 vs 0.887).

## Times I read PocketCoffea sources or docs (outside the skill)

All from the installed package inside the image (`.../site-packages/pocket_coffea`), plus one CERN batch page:

- `lib/leptons.py` (`lepton_selection`, `get_dilepton`), `lib/cut_functions.py` (`get_HLTsel`),
  `lib/triggers.py` (trigger dict format) — object and trigger parameters.
- `parameters/lepton_scale_factors.yaml`, `lumi.yaml`, `nano_version.yaml` — check that 2016_PostVFP muon SFs,
  golden JSON and pileup defaults exist.
- `scripts/config_template.py` (the `make-config` template) — parameters layout.
- `utils/configurator.py` (`load_datasets`, `variations_config`), `utils/dataset.py` — fileset JSON format.
- `executors/executors_base.py`, `utils/network.py` — proxy check, `ignore-grid-certificate`.
- `executors/executors_manual_jobs.py`, `executors/executors_lxplus.py` — splitting needs `nevents`, inner
  run-options whitelist, jobs dir, submission.
- `parameters/executor_options_defaults.yaml`, `parameters/plotting_style.yaml`, `utils/plot_utils.py`.
- <https://batchdocs.web.cern.ch/troubleshooting/eos.html> — EOS paths in HTCondor submit files.
