# Validation task: pocketcoffea

Run it headless from the repository root on lxplus (see README, "Running the agent on a long task"):

```bash
claude -p "$(cat validation/pocketcoffea/PROMPT.md)" --plugin-dir plugins/cms
```

## Task

Use the `cms:pocketcoffea` skill (load it with the Skill tool first and follow it, including the reference files
it links). Do not read the PocketCoffea repository docs unless the skill tells you to; record in `SKILLS_USED.md`
every time you had to.

Build a Z→μμ data/MC comparison with PocketCoffea on 2016 UL NanoAODv9 CMS Open Data. Work in
`validation/pocketcoffea/`. Environment: lxplus, inside the PocketCoffea image
`/cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/cms-analysis/general/pocketcoffea:lxplus-el9-latest`
(`apptainer shell -B /afs -B /cvmfs -B /eos <image>`). Write `pocket-coffea --version` to `logs/version.log`.
The inputs are Open Data on `eospublic`, so no grid proxy is needed: pass a run-options YAML with
`ignore-grid-certificate: true` (`-ro`) to every `pocket-coffea run`, and set `worker-image` to the same image for
the condor run.

**Inputs** (write the fileset JSON by hand, no DAS query; year label `2016_PostVFP`):

Data, `DATA_SingleMuon`, SingleMuon Run2016G (era G, primary dataset `SingleMuon`):

```text
root://eospublic.cern.ch//eos/opendata/cms/Run2016G/SingleMuon/NANOAOD/UL2016_MiniAODv2_NanoAODv9-v1/130000/0A4230E2-0C75-604D-890F-A4CE5E5C164E.root
root://eospublic.cern.ch//eos/opendata/cms/Run2016G/SingleMuon/NANOAOD/UL2016_MiniAODv2_NanoAODv9-v1/130000/A3279183-BDA6-F44C-8EF3-C063BC598B68.root
root://eospublic.cern.ch//eos/opendata/cms/Run2016G/SingleMuon/NANOAOD/UL2016_MiniAODv2_NanoAODv9-v1/130000/C760C7A6-E4AB-E447-93BB-1EAD0177DB41.root
```

MC, `DYJetsToLL`, DYJetsToLL_M-50 amcatnloFXFX (cross section 6077.22 pb):

```text
root://eospublic.cern.ch//eos/opendata/cms/mc/RunIISummer20UL16NanoAODv9/DYJetsToLL_M-50_TuneCP5_13TeV-amcatnloFXFX-pythia8/NANOAODSIM/106X_mcRun2_asymptotic_v17-v1/30000/6C3CD8A5-A288-724E-BF9F-BAAC46A4C139.root
root://eospublic.cern.ch//eos/opendata/cms/mc/RunIISummer20UL16NanoAODv9/DYJetsToLL_M-50_TuneCP5_13TeV-amcatnloFXFX-pythia8/NANOAODSIM/106X_mcRun2_asymptotic_v17-v1/30000/18DA8B20-842D-0741-BAFB-1A1C7C522921.root
root://eospublic.cern.ch//eos/opendata/cms/mc/RunIISummer20UL16NanoAODv9/DYJetsToLL_M-50_TuneCP5_13TeV-amcatnloFXFX-pythia8/NANOAODSIM/106X_mcRun2_asymptotic_v17-v1/30000/A2058F3B-C2A2-4E43-B963-6C5A4DC8084B.root
```

**Selection:** skim on `HLT_IsoMu24 | HLT_IsoTkMu24` (through the parameters and `get_HLTsel`), MET filters, golden
JSON and one good primary vertex. Objects: tight-ID muons, pT > 20 GeV, |eta| < 2.4, `pfRelIso04_all < 0.15`.
Preselection: two opposite-charge muons, leading pT > 26 GeV. Categories: `baseline` and `zwindow`
(81 < m_mumu < 101 GeV). Weights for MC: `genWeight`, `lumi`, `XS`, `pileup`, `sf_mu_id`, `sf_mu_iso`, with the
`pileup`, `sf_mu_id`, `sf_mu_iso` variations. Histograms: m_mumu (60-120 GeV), leading muon pT, nMuonGood.

**Steps:**

1. Write `config.py`, `workflow.py`, `params/*.yaml`, `datasets/*.json`. Run `--test` first.
2. Run all 6 files with the `futures` executor into `output_futures/`.
3. Run the same config with `condor@lxplus` in 2 jobs (`--scaleout 2`), output under
   `/eos/user/<u>/$USER/pocketcoffea-validation/`. Monitor with `pocket-coffea check-jobs`; if a job fails,
   recreate it with the skill's procedure and record it. Merge with `merge-outputs -jc`.
4. Check that the futures and the condor outputs agree (cutflow and histogram sums).
5. `make-plots` on the merged output into `plots/` (label "CMS Open Data" or "Private work").
6. Write `summary.json` (numbers, not strings):

```json
{
  "pocketcoffea_version": "x.y.z",
  "data": {
    "n_files": 3,
    "initial": 0,
    "skim": 0,
    "presel": 0,
    "zwindow": 0,
    "mll_mean_zwindow": 0.0
  },
  "mc": {
    "n_files": 3,
    "initial": 0,
    "skim": 0,
    "presel": 0,
    "zwindow": 0,
    "mll_mean_zwindow": 0.0,
    "sum_genweights": 0.0,
    "variations": ["nominal", "..."]
  },
  "zwindow_fraction": { "data": 0.0, "mc": 0.0 },
  "condor": {
    "n_jobs": 2,
    "n_done": 2,
    "recreated": 0,
    "merged_file": "output_merged.coffea"
  },
  "futures_condor_agree": true
}
```

`initial`/`skim`/`presel`/`zwindow` are the unweighted cutflow counts; `zwindow_fraction` is the weighted yield in
`zwindow` over `baseline` from the m_mumu histograms; `variations` is the `variation` axis of the MC histogram.

**Limits:** at most 2 condor jobs, `espresso` or `microcentury` queue. No ROOT or `.coffea` files in the repository
(they stay on EOS); no commits.

**Report:** `SKILLS_USED.md`: which skill section guided each step, and every place the skill was wrong, unclear or
missing something (quote the line). No personal paths in any file.
