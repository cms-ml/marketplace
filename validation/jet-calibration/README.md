# b, W and top jet tagging scale factors on Open Data (validation of `jet-calibration`)

Goal: use the three skills of the `jet-calibration` plugin end to end on 2016G+H CMS Open Data (16.39 /fb, 13 TeV): measure data/MC scale factors (SF) of
DeepJet b tagging and ParticleNet W and top tagging from semileptonic tt̄ in the muon channel, and find what the skills get wrong or leave out.
These are Open Data results, **not CMS results**.

![Workflow of the three runs](flowchart.png)

## How it was done

1. Skim SingleMuon data and the simulation with Condor ([condor/](condor)).
2. A coder agent (Sonnet 5.6) follows [PROMPT.md](PROMPT.md) and the skills. It does not see any official b, W or top SF.
3. A validator agent (Opus 5.6) follows [CMS_COMPARISON_PROMPT.md](CMS_COMPARISON_PROMPT.md): it repeats the fits, cross-checks them with its own code and compares with the official SFs.
4. The skills are corrected, the closure tests are repeated on simulation, and the next run starts.

[run3/](run3) is the third and last run. Start with [run3/README.md](run3/README.md) for the result tables; every number is in `run3/summary.json`.

**The three runs use the same data, and the method was corrected after the first two had been compared with the official values.** Only the coder agent was blind, so agreement in run3 is not independent evidence.

## Result of run3

Of 51 bins (tagger, working point, pT): 40 SFs, 7 lower limits at 95% CL, 4 not quoted. Examples, with total errors:

| Jet | Working point | pT (GeV) | SF            |
| --- | ------------- | -------- | ------------- |
| W   | 1p0           | 200–300  | 0.992 ± 0.071 |
| WMD | 1p0           | 200–300  | 0.876 ± 0.044 |
| top | 0p1           | 480–600  | 1.039 ± 0.053 |
| b   | M             | 70–100   | 0.993 ± 0.028 |
| b   | M             | 140–200  | 0.983 ± 0.018 |

"1p0" is the cut with a nominal 1% QCD mistag rate; WMD is the mass-decorrelated W tagger.

- **Closure** on simulation: 39 bins pass, 11 pass with a small bias that is added to the error, 1 fails (W 5p0 at 200–300 GeV, not quoted).
- **Validator:** repeated all 51 fits exactly and found no quoted SF in disagreement with CMS. Most tests are not precise. The W 1p0 SFs are low in all three pT bins, which is not explained.
  The level of agreement in every bin and a summary of the review are in [run3/cms-agreement/](run3/cms-agreement/README.md).

## Known problems of these results

- **b below 70 GeV is biased high.** Low-pT QCD is missing in the templates; with it, the M SF falls by 0.04 (30–50 GeV) and 0.02 (50–70 GeV). The tables hold this as a symmetric error.
- **b at 100–140 GeV is not quoted:** the simulation does not describe the data there.
- **Top 0p5 at 600–1200 GeV should not be used.** Three of its variations could not be tested, so its error is too small. The rule that would have excluded it was added to the skills after this run.
- Only one tt̄ generator; the non-b yield is not constrained by data.

After run3 the validator's seven corrections were made in the skills: one crash in the limit scan, and text. On the inputs of run3, the corrected fit gives the same SF and status in all 51 bins, and the same limits within 0.00001.

## Not in this directory

- **The official SF values and the full comparison.** The correction repositories of BTV and JME need a CERN login. With access, `CMS_COMPARISON_PROMPT.md` or the option `--official` of the scripts reproduces it.
- The first two runs, which are superseded. Both prompts mention them.
- Skims and caches (`work/`, about 19 GB).

## Run it again

```bash
cd validation/jet-calibration/condor && python3 make_jobs.py --help      # job lists; then the lpc-condor skill and job.jdl
cd .. && RUN=run4 ./run_agents.sh both                                   # coder, then validator, inside tmux
bash run3/run_all.sh                                                     # only the analysis of run3, about 2.5 h on 8 cores
python3 run3/check_results.py                                            # SUMMARY=17/17
```

## References

- CMS heavy-flavour tagging at 13 TeV: [arXiv:1712.07158](https://arxiv.org/abs/1712.07158) (b method, section 8.4)
- ParticleNet cuts ([wp_official.json](wp_official.json)): CMS-DP-2025-010
- Data and simulation: CMS Open Data, 2016 UL NanoAODv9; the records are in `condor/xsec_records.json` and `condor/samples*.json`
