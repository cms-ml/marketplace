---
name: btag-sf-ttbar
description: >-
  Use when measuring or checking b-jet tagging efficiencies or data/MC scale
  factors (DeepJet, AK4) with top quark pairs in CMS: selecting
  semileptonic ttbar in the muon channel, assigning jets to the top decays
  without using the b tagger, tagging one b jet and probing the other,
  fitting the reconstruction discriminant in passing and failing probes,
  constraining c and light jets, comparing with the BTV btagging.json.gz
  (deepJet_comb) or ctagging.json.gz (TnP), or debugging b-tag scale factors
  that are at a limit, unstable or biased by the event selection.
metadata:
  summary: b-jet tagging scale factors (AK4, DeepJet) from semileptonic ttbar with top reconstruction and tag and probe
---

# b tagging scale factors from tt̄

## Overview

Each tt̄ → μν b, qq̄′ b event has two b jets. The jets are assigned to the decay by masses only. The hadronic-side b must be tightly tagged (the
**tag**); the leptonic-side b is the **probe**, whose tag is not looked at. About 60% of probes are real b jets; the rest are removed by fitting the
reconstruction discriminant λ in passing and failing probes with the shared fit of the `jet-tagging-sf` skill (read that first).

## When to Use

- DeepJet L, M or T b-jet SFs in bins of pT, on 2016 Open Data or with the same method elsewhere
- Checking `deepJet_comb` SFs in tt̄-like events
- **Not** for light-jet mistag rates (negative tags; not in NanoAODv9), c jets, or AK8 subjets

## Key Concepts

| Item       | Definition used                                                                                                                        |
| ---------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| Selection  | IsoMu24 or IsoTkMu24, one tight isolated muon pT > 30, mT > 40, no other lepton, 4 or 5 jets pT > 30, \|η\| < 2.4 (after JER smearing) |
| Assignment | Smallest λ = ½((m_qq − 80)/12)² + ½((m_qqb − m_qq − 85)/15)² + leptonic term in m(μ, b), over all permutations                         |
| Tag        | b_had passes DeepJet T (0.6377), and both W-candidate jets fail M (0.2489)                                                             |
| Probe      | b_lep. Truth class = its `hadronFlavour` (5 b, 4 c, 0 light)                                                                           |
| JER        | Simulated jets are smeared (hybrid method) before the selection; jets and events are selected again for each JES and JER variation     |
| Fit        | SF_b floats; SF_c = 1 ± 0.3; SF_light from `deepJet_incl`; non-b/b yield ratio constrained (`--ratio-prior`, default 20%)              |

## Canonical Patterns

```bash
A="--skims <dir> --samples samples.json --golden golden.json --lumi-csv pp_2016lumibyls.csv"
python3 <skill>/scripts/btag_ttbar_sf.py $A --wp M --closure 0.95 --closure-mode both --split-seeds 1-8 --closure-lumi 12 --cache b.npz --out c_M.json     # 5 to 10 min
python3 <skill>/scripts/btag_ttbar_sf.py $A --wp M --closure 0.95 --closure-light 1.3 --closure-lumi 12 --cache b.npz --out s.json      # and 0.7: yield stress
python3 <skill>/scripts/btag_ttbar_sf.py $A --wp M --out b_M.json --plots plots/                                            # and L, T
# b M pt 100-140: N pass/fail ... eff_mc 0.813 SF ... +- ... (stat ...) chi2/ndf ... p ... status ok light/b ... of simulation ... method_shift ... range_shift ... err_total ...
```

Run the split closure first and apply the closure rule of `jet-tagging-sf`; then judge L, M and T of each bin together (`judge_bins.py`). The first load takes about 6 minutes and 2 GB; `--cache` makes the next loads take seconds.
`LIGHT-RATIO-FLAG` (`light_ratio_flag`) marks a bin whose fitted light/b differs from 1 by more than its prior width (20%): its SF_b depends on the prior, so show the flag with the result.
No flag is no proof: with 30% more light jets in the pseudo-data it was silent at 30 to 50 GeV in 5 of 6 tests, where the bias is largest below 300 GeV.
`--official` adds the `deepJet_comb` value of each bin; use it only after your own result is final.

Systematics in the fit: pileup, muon SF, prefiring, ISR, FSR, QCD scales, top pT, jet energy scale and resolution (selection and assignment are redone). Added by the script to `err_total`: `method_shift` and `range_shift`, the shift when the λ overflow bin is left out. To be varied by hand:
`--ratio-prior` (0.05, 0.4), the λ binning (`--lbins 7`; `--lbins N MAX --no-overflow` changes the range), the run era (`--era G`, `H`), the tag working point, 4 jets only, the W-jet veto, and the
tt̄ generator if a second sample is used. Turn the shifts into uncertainties with `combine_shifts.py` (`jet-tagging-sf`, pattern 5).

## Gotchas

- **Never use the probe's tag in the selection or the assignment.** "At least two b tags", or choosing the b jets by score, forces ε toward 1.
- **Without a veto on the W-candidate jets only 47% of probes are b jets.** The second b is often taken as a W jet. Requiring both W candidates to fail
  DeepJet M raises this to 60–64%.
- **Low-pT QCD cannot be a template.** After the tag, QCD_Pt-50To80, 80To120 and 120To170 have about 20 simulated events for a yield of about 1190 (1.6% of the sample) and moved
  SF_b by up to 0.14. They are left out. Putting that yield back with a smooth shape (30% of it in passing probes) shifts the M SF by +0.039 (30 to 50 GeV), +0.020 (50 to 70 GeV),
  at most +0.014 up to 300 GeV and −0.024 above: quote the shift as an uncertainty, or estimate QCD from non-isolated muons. The tool is `validation/jet-calibration/inject_qcd.py`
  of the marketplace repository; check how many halves gave a usable fit.
- **Without that QCD the SFs below 70 GeV are biased high.** With it in the light template, the M SF in 2016G+H data fell from 1.051 to 1.008 (30 to 50 GeV) and from 1.023 to 1.000 (50 to 70 GeV), and light/b from 1.20 to 1.11
  and 1.19 to 1.11. A symmetric error hides this sign, so state it. The fit absorbs QCD as light jets, so this term overlaps with the non-b yield term: take the larger, do not add both.
- **The last λ bin is the least reliable one.** It collects all events with λ > 13, mostly wrong assignments, and data show that the simulation does not describe it well. The fit without it gives
  `range_shift`, which enters `err_total` in full. In closures with eight halves
  it was at most 0.007 (21 bins, both modes) and compatible with zero. With a light yield wrong by 30% it reached 0.011 below 300 GeV, so it overlaps partly with the yield stress below.
  In the 2016G+H data it was larger: up to +0.040 (L, 30 to 50 GeV) and −0.054 (M, 300 to 600 GeV).
- **The non-b yield is not constrained by data here**, only by the 20% prior on the simulated ratio. The published CMS method adds missing pT to the fit for this purpose; the script does not.
- **λ separates b and non-b probes only weakly**, so freely floating yields trade against SF_b. The ratio constraint reduced the combined closure error by a fifth; vary it.
- **A wrong light yield biases SF_b.** With the light yield of the pseudo-data times 1.3 or 0.7 and the 20% prior, on the same events, the shifts were:

  | pT (GeV) | 30–50  | 50–70  | 70–100 | 100–140 | 140–200 | 200–300 | 300–600 |
  | -------- | ------ | ------ | ------ | ------- | ------- | ------- | ------- |
  | M, × 1.3 | −0.032 | −0.014 | −0.008 | −0.006  | −0.007  | −0.011  | −0.050  |
  | M, × 0.7 | +0.018 | +0.008 | +0.004 | +0.004  | +0.005  | +0.008  | +0.049  |

  L is slightly smaller and T slightly larger. If only the misassigned part of the light yield is wrong by 30%, the M shift reaches 0.065 at 30 to 50 GeV. The p-value does not show it. Quote it.

- **The W-veto sideband does not fix the non-b yield by itself.** Events in which a W candidate passes DeepJet M were tried as a third fit region. Only 21 to 29% of the non-b probes in
  the fit region have a b among the W candidates, and in 43 to 54% one of the two b jets is not in the event. The region reduced the mean bias above from 0.013 to 0.008 (× 1.3), but a 10% error on its own yield moved SF_b by 0.03
  at 30 to 50 GeV, and with a 20% transfer uncertainty the bias was as large as without the region. It is not in the script.
- **Tight efficiency differences are not SFs of the official kind.** `deepJet_comb` combines muon-jet and tt̄ measurements; at the few-percent level a tt̄-only
  result may differ from it for real reasons (sample dependence). Compare with uncertainties from both.
- **Do not take SF_c from `deepJet_comb`.** Its c entry equals the b SF, so the fit would read the answer. The script uses 1 ± 0.3 (`--sf-c-err`). SF_light (`deepJet_incl`) is still an official input.
- **Smear simulated jets yourself.** NanoAOD jets are corrected (JEC) but not smeared; without JER the λ fits to data were worse (χ² 57 against 31 for M, 30 to 50 GeV, no other nuisances). The skims hold jets above 20 GeV, and need four above 25 GeV before
  smearing, so events that enter only through large upward smearing are missing. Units are GeV.

## Reference Files

- [scripts/btag_ttbar_sf.py](scripts/btag_ttbar_sf.py): selection, assignment, fit, closure, plots, official comparison

## Docs

- CMS heavy-flavour tagging at 13 TeV, section 8.4 (tt̄ methods): <https://arxiv.org/abs/1712.07158>
- BTV correction files: <https://gitlab.cern.ch/cms-nanoAOD/jsonpog-integration>
