# Review of run3 and comparison with CMS

Summary of the validator agent's review (Opus 5.6). Official values, ratios and pulls are left out on purpose: the BTV and JME correction repositories need a CERN login. Private work on CMS Open Data, not a CMS result.

![Agreement per bin](agreement.png)

σ combines our total error with the official one. W and top are compared with the corrected JME `jmar` file (release 2026-11-11), b with `deepJet_comb`; tagger cuts, pT bins and detector period match.

## Verdict

| Jet                  | Result                                                                                                          |
| -------------------- | --------------------------------------------------------------------------------------------------------------- |
| W                    | No disagreement, but all six SFs are below CMS. At 1% mistag this is not explained                              |
| W, mass decorrelated | Agrees within large errors. CMS falls with pT, ours does not                                                    |
| top                  | Agrees within large errors. Top 0p5 at 600–1200 GeV does not count: three error terms are missing               |
| b                    | Agrees within large errors, but 16 of 18 SFs are above CMS. L at 30–50 GeV does not count (poor fit, p = 0.047) |

Of 40 SFs, 31 are within 1σ and 9 between 1 and 2σ. All 7 limits are compatible with CMS. **This is not independent evidence:** the method was corrected on the same data after two comparisons with CMS, the data probably overlap with
those of CMS, and working points of one jet type share events.

## What the validator checked

- **Blindness:** the coder's transcript shows no use of an official b, W or top SF or of an earlier run.
- **Reproduction:** the skill scripts, run again from the skims, give all 51 bins exactly.
- **Own code:** the same luminosity (16.393 /fb) and the same number of selected data events. A separate fit of passing and failing jets also gives a low W SF: 0.984 ± 0.057 at 1% mistag, 200–300 GeV, where the coder has 0.992 ± 0.071.
- **Errors:** the statistical error agrees with toys in 18 bins (ratio 0.91 to 1.21).
- **b background:** with the left-out low-pT QCD in the templates, the b SFs below 70 GeV fall by 0.02 to 0.05.

## Errors it found in the skills

All seven were corrected after run3, in the last commit that changes the skills:

1. The limit scan could crash (`brentq`, 1 of 80 toys in one top bin).
2. No rule for a variation that could not be tested; it counted as zero.
3. The bias of the b SFs from the missing QCD was called an uncertainty, without its sign.
4. The QCD and non-b yield terms overlap, and the QCD tool was not mentioned.
5. The b fit-range shift was given for simulation only; it is larger in data.
6. The two selection skills used different values for the yield-ratio variation.
7. The text on fits flagged as not converged was out of date.

`plot_agreement.py` makes the chart from the validator's `comparison.json`, which is not in the repository.
