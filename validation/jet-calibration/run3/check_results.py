#!/usr/bin/env python3
"""Physics-sense checks of summary.json (standard library only). Exit 0 all pass, 1 a check fails, 2 no or unreadable input."""
import json
import math
import os
import sys

try:
    S = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "summary.json")))
    R = [r for v in S["results"].values() for r in v]
except (OSError, ValueError, KeyError) as e:
    print(f"error: {e}", file=sys.stderr); sys.exit(2)

checks = []


def check(name, bad):
    bad = list(bad); checks.append(not bad)
    print(f"{'PASS' if not bad else 'FAIL'} {name}" + ("" if not bad else f": {bad[:5]}"))


def tag(r): return f"{r['tagger']} {r['wp']} {r['pt'][0]}-{r['pt'][1]}"


sf = [r for r in R if r["quoted_as"] == "sf"]; lim = [r for r in R if r["quoted_as"] == "limit"]
closure = {(t, w, tuple(b["pt"])): b["verdict"] for t, c in S["closures"].items() for w, v in c.items() for b in v}
check("luminosity of 2016G+H between 14 and 17 /fb", [] if 14 < S["lumi_fb"] < 17 else [S["lumi_fb"]])
check("data/MC yield before any fit within 20%", [n for n, c in S["controls"].items() if abs(c["data_over_mc"] - 1) > 0.2])
check("all 51 bins present (3 taggers x 3 WPs x 3 or 4 pT bins, b 3 x 7)", [] if len(R) == 51 else [len(R)])
check("every bin has a closure verdict", [tag(r) for r in R if (r["tagger"], r["wp"], tuple(r["pt"])) not in closure])
check("simulated efficiencies in [0, 1]", [tag(r) for r in R if not 0 <= r["eff_mc"] <= 1])
check("p-values in [0, 1]", [tag(r) for r in R if not 0 <= r["pvalue"] <= 1])
check("quoted SF: status ok or poor-fit, closure pass or biased", [tag(r) for r in sf if r["status"] not in ("ok", "poor-fit") or r["closure"] not in ("pass", "biased")])
check("quoted SF: p > 0.01", [tag(r) for r in sf if r["pvalue"] <= 0.01])
check("quoted SF in (0.5, 1.6)", [tag(r) for r in sf if not 0.5 < r["sf"] < 1.6])
check("quoted SF: data efficiency at most 1", [tag(r) for r in sf if r["sf"] * r["eff_mc"] > 1.0001])
check("quoted SF: 0 < stat <= total, total finite", [tag(r) for r in sf if not (0 < r["stat"] <= r["total"] + 1e-9 and math.isfinite(r["total"]))])
check("total not below the error before the step-5 terms", [tag(r) for r in sf if r["total"] < r["err_total_before_step5"] - 1e-9])
check("limits between 0 and 1/eff_MC", [tag(r) for r in lim if r["lower95_total"] is None or not 0 <= r["lower95_total"] <= 1 / r["eff_mc"]])
check("systematic terms are null or non-negative", [tag(r) for r in R for t in r["terms"].values() if t["term"] is not None and t["term"] < 0])
bad_bins = {(r["tagger"], tuple(r["pt"])) for r in R if r["status"] in ("bad-fit", "not-converged", "at-zero")}
check("no working point quoted in a bin with a bad fit", [tag(r) for r in R if r["quoted"] and (r["tagger"], tuple(r["pt"])) in bad_bins])
check("W 5p0 200-300 not quoted", [tag(r) for r in R if r["tagger"] == "W" and r["wp"] == "5p0" and r["pt"] == [200, 300] and r["quoted"]])
check("same-events b closure without stress returns the injected SF (0.002)", [tag(r) for r in R if r["tagger"] == "b" and (lambda x: x is not None and abs(x) > 0.002)(r["terms"]["non_b_yield"]["light_stress"]["reference_x1p0"])])
n = sum(checks)
print(f"SUMMARY={n}/{len(checks)}")
sys.exit(0 if n == len(checks) else 1)
