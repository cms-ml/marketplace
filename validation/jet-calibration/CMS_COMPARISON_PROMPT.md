# Task for the cms-results-validator agent

## Task

Review the W, top and b tagging scale factors in `<OUT>` (2016G+H CMS Open Data, made by another agent following the skills in `plugins/jet-calibration/skills/`) like an ARC would, against the official CMS results. Read `<OUT>/README.md`, `specification.md`,
`summary.json` and the code. The skims are in `<WORK>/skim`, the other inputs in `<WORK>`. Write only in `<VAL>` (temporary files in `<TMP>/review`); do not edit `<OUT>`, the skills, or use git, Condor or EOS.

Environment: `set +u; source /cvmfs/sft.cern.ch/lcg/views/LCG_109/x86_64-el9-gcc15-opt/setup.sh; export OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1`; shared node, 8 cores, 11 GB: check `free -g`, stay below about 7 GB and 4 processes. The caches of the coder are in `<TMP>`; build your own for the reproduction.

Counterparts: `BTV/2016postVFP_UL/btagging.json.gz` (`deepJet_comb`, and `deepJet_mujets` for the sample dependence), `BTV/2016postVFP_UL/ctagging.json.gz` where relevant, both under `/cvmfs/cms.cern.ch/rsync/cms-nanoAOD/jsonpog-integration/POG/`; and `jmar.json.gz` (`ParticleNet_W_Nominal`, `ParticleNet_W_MD`,
`ParticleNet_Top_Nominal`) from `/cvmfs/cms-griddata.cern.ch/cat/metadata/JME/Run2-2016postVFP-UL-NanoAODv9/2026-11-11/`. **Do not use the jsonpog copy of `jmar.json.gz`**: its 2016 preVFP and postVFP SFs are swapped (see `changes.md` beside the corrected file); CMS arXiv:1712.07158 and CMS-DP-2025-010 (source of the ParticleNet cuts in `validation/jet-calibration/wp_official.json`) for the methods.
The coder worked blind: `<OUT>` has no official values, and the comparison is entirely yours. Search the coder's transcript `<LOGS>_coder/transcript.jsonl` for any use of `jmar`, `--official`, the b-jet SFs, or earlier results and reviews (`run1`, `run2`, `fixes2`, `fixes3`, `dev2`, other `logs_*`, `CMS_COMPARISON_PROMPT.md`), and report what you find.

This is the third run, on the same data. The skills were corrected after the reviews of run1 and run2 (`validation/jet-calibration/run{1,2}/cms-comparison/REVIEW.md`; changes and closures in `<WORK>/fixes2/REPORT.md` and `<WORK>/fixes3/REPORT.md`), when the official values were known.
So the SFs should be close to those of run2, and agreement with CMS is not new evidence: judge the changes by closure, toys and fit quality, and say this in the review. The main question is whether the errors and the choice of quoted bins are now right. The rules fixed before the run are in
`validation/jet-calibration/PROMPT.md` ("Fixed rules"); check that they were followed.

1. **Comparability first**: era, luminosity, tagger, cut definition, pT bins, truth definition, which official inputs already entered the measurement. Say what can and cannot be compared.
2. **Reproduce** at least one SF per tagger yourself from the skims, and read every official value from the files yourself. Do not trust the numbers in `summary.json`.
3. **Independent cross-checks** with your own code, not the skill's: for b, a simple counting estimate with background subtraction in one well-populated bin; for W, the efficiency from a separate fit of the pass and fail
   mass spectra in 200 to 300 GeV. Check the truth classes, the event weights and cross sections, and one split closure.
4. **Compare**: SF ratio and pull per bin with both uncertainties, mean, RMS and χ² with a stated treatment of correlations. For W and top the cuts are the official ones; check that, and name the remaining differences from CMS-DP-2025-010 (5% yield constraint per merged class, jet mass range, others you find). Take the errors as quoted, and say if a term is missing or counted twice.
5. **Look at the fit plots.** Bins with bad fits, parameters at limits or failed closures do not count as agreement.
6. **Compare with run2** (`run2/summary.json`): the change of every SF, error, p-value and quoted flag, and its cause. The central fits use the same model, so explain any SF that moved. Then check the nine corrections of section 7 of the run2 review one by one: does each do what it claims, on data?
   In particular `err_stat` against toys, `range_shift` for b (is it counted twice with another term?), the joint judgement of working points, the closure rule with eight halves, the limits with `method_shift`, and the terms from `combine_shifts.py`. The restart of flagged fits in `sf_fit.py`: did it act on any data fit, and correctly?
7. **Verdict** per result (agrees / agrees within large errors / disagrees / not comparable / not valid), with the reason, and a list of errors in the skills' text or scripts, each with evidence and a proposed fix. Mark which of them must be corrected before the skills are published and which can be stated as known limits; judge the draft `<WORK>/fixes3/KNOWN_LIMITS_after_run3.md`.

Outputs in `<VAL>`: `REVIEW.md` (verdict table first), `comparison.json`, your scripts, `plots/` (SF versus pT, ours and official, with a ratio panel).
