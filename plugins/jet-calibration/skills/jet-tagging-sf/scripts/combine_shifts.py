#!/usr/bin/env python3
"""Turn the shift of a variation fit into an uncertainty, without counting its statistical fluctuation as a systematic effect.

term = sqrt(max(d^2 - s^2, 0)), d = shift, s = its statistical uncertainty. Per pT bin, from the JSON files of wtop_sf.py or btag_ttbar_sf.py:
combine_shifts.py same   NOMINAL.json VARIED.json ...   same events (yield prior, other nuisances): s = 0, term = |d|
combine_shifts.py nested NOMINAL.json VARIED.json ...   one sample contains the other, or both overlap strongly (binning, mass range, muon pT):
                                                        s^2 = |stat_varied^2 - stat_nominal^2|, at least (0.1 stat_nominal)^2
combine_shifts.py era    G.json H.json                  disjoint samples: d = (SF_G - SF_H)/2, s = sqrt(stat_G^2 + stat_H^2)/2
combine_shifts.py --selftest
The nested formula assumes that the varied fit uses the same information in the common events; if a term matters, replace s by the spread of toys: term(d, s).
Uses err_stat. A fit that is not ok or poor-fit gives no shift: the term is null ("not tested"), which is not zero. Several VARIED files: also the largest term.
Stdout: one line per bin. --out FILE writes JSON. Exit 0 done, 1 self test failed, 2 bad input.
"""
import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sf_fit import VALID    # noqa: E402

FLOOR = 0.1


def term(d, s): return math.sqrt(max(d * d - s * s, 0.0))


def nested_sigma(nominal, varied): return math.sqrt(max(abs(varied**2 - nominal**2), (FLOOR * nominal) ** 2))


def shift(kind, a, b):
    """d, s and term for two rows (nominal and varied, or era G and H)."""
    bad = [r["status"] for r in (a, b) if r["status"] not in VALID or r.get("err_stat") is None]
    if bad: return dict(shift=None, sigma=None, term=None, note="not tested: " + ", ".join(bad))
    if kind == "era": d, s = 0.5 * (a["sf"] - b["sf"]), 0.5 * math.hypot(a["err_stat"], b["err_stat"])
    else: d, s = b["sf"] - a["sf"], 0.0 if kind == "same" else nested_sigma(a["err_stat"], b["err_stat"])
    return dict(shift=d, sigma=s, term=term(d, s), note="")


def combine(kind, files):
    J = [json.load(open(f)) for f in files]; key = lambda j: (j.get("tagger", "b"), j.get("wp") or j.get("cut"), [b["pt"] for b in j["bins"]])
    if any(key(j) != key(J[0]) for j in J): raise ValueError("the files differ in tagger, working point or pT bins")
    if kind == "era" and [j.get("era") for j in J] != ["G", "H"]: raise ValueError("era needs exactly two files, made with --era G and --era H")
    out = []
    for i, a in enumerate(J[0]["bins"]):
        v = [shift(kind, a, j["bins"][i]) for j in J[1:]]; t = [x["term"] for x in v if x["term"] is not None]
        out.append(dict(pt=a["pt"], variations=v, term=max(t) if t else None, untested=len(v) - len(t)))
    return out


def selftest():
    import numpy as np
    ok = abs(term(0.05, 0.03) - 0.04) < 1e-12 and term(0.02, 0.03) == 0 and abs(nested_sigma(0.03, 0.05) - 0.04) < 1e-12 and abs(nested_sigma(0.03, 0.03) - 0.003) < 1e-12
    g, h = dict(sf=1.1, err_stat=0.03, status="ok"), dict(sf=1.0, err_stat=0.04, status="poor-fit"); r = shift("era", g, h)
    ok &= abs(r["shift"] - 0.05) < 1e-12 and abs(r["sigma"] - 0.025) < 1e-12 and shift("era", g, dict(sf=1.2, err_stat=None, status="one-sided"))["term"] is None
    ok &= shift("same", g, dict(h, status="bad-fit"))["term"] is None and abs(shift("same", g, h)["term"] - 0.1) < 1e-12
    # nested means: half of the events, so stat_varied^2 - stat_nominal^2 must be the variance of the difference
    x = np.random.default_rng(1).normal(size=(4000, 200)); rms = float(np.std(x[:, :100].mean(1) - x.mean(1))); s = nested_sigma(200**-0.5, 100**-0.5); ok &= abs(rms / s - 1) < 0.05
    print(f"NESTED: TOY_RMS={rms:.4f} FORMULA={s:.4f}\nSELFTEST={'PASS' if ok else 'FAIL'}"); return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", nargs="?", choices=["same", "nested", "era"]); ap.add_argument("files", nargs="*", metavar="FILE.json"); ap.add_argument("--out"); ap.add_argument("--selftest", action="store_true"); a = ap.parse_args(argv)
    if a.selftest: return selftest()
    if not a.kind or len(a.files) < 2: ap.error("give same, nested or era, and at least two files")
    try: rows = combine(a.kind, a.files)
    except (OSError, ValueError, KeyError) as e: print(f"error: {type(e).__name__}: {e}", file=sys.stderr); return 2
    f = lambda x, t="+.4f": "-" if x is None else format(x, t)
    for r in rows:
        print(f"pt {r['pt'][0]}-{r['pt'][1]}: " + " | ".join(f"shift {f(v['shift'])} sigma {f(v['sigma'], '.4f')} term {f(v['term'], '.4f')}{' ' + v['note'] if v['note'] else ''}" for v in r["variations"]) + f" | TERM {f(r['term'], '.4f')} UNTESTED {r['untested']}")
    if a.out: json.dump(dict(kind=a.kind, files=a.files, bins=rows), open(a.out, "w"), indent=1); print(f"OUT={a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
