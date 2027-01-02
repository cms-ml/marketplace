#!/usr/bin/env python3
"""Assemble summary.json and results/tables.md from the JSON files of run_all.sh, applying the fixed rules of specification.md.

No fit is done here. Run from the run3 directory. Needs results/, controls.json and combine_shifts/judge_bins outputs.
"""
import json
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
VALID = ("ok", "poor-fit")
TAGGERS = {"W": ["5p0", "1p0", "0p5"], "WMD": ["2p5", "1p0", "0p5"], "Top": ["1p0", "0p5", "0p1"], "b": ["L", "M", "T"]}
CUTS = {k: v for k, v in json.load(open("../wp_official.json")).items() if k != "source"} | {"b": {"L": 0.0480, "M": 0.2489, "T": 0.6377}}


def J(path): return json.load(open(path))
def quad(v): return math.sqrt(sum(x * x for x in v))


def stress(w):
    """(a) light yield +-30% of the pseudo-data, same events: SF - injected per bin."""
    F = {f: J(f"results/stress_b_{w}_{f}.json") for f in ("1.3", "0.7", "1.0")}
    out = []
    for i in range(len(F["1.3"]["bins"])):
        d = {f: (F[f]["bins"][i]["sf"] - F[f]["bins"][i]["injected"]) if F[f]["bins"][i]["status"] in VALID else None for f in F}
        v = [abs(d[f]) for f in ("1.3", "0.7") if d[f] is not None]
        out.append(dict(light_x1p3=d["1.3"], light_x0p7=d["0.7"], reference_x1p0=d["1.0"], term=max(v) if v else None, untested=2 - len(v),
                        status={f: F[f]["bins"][i]["status"] for f in F}))
    return out


def qcd(w):
    """Shift of the mean SF over the random halves when the left-out QCD is put back into the pseudo-data."""
    F = {f: J(f"results/qcd_b_{w}_{f}.json")["bins"] for f in ("0", "0.3", "0.7")}
    key = lambda r: (tuple(r["pt"]), r["seed"], r["mode"])
    F = {f: {key(r): r for r in v} for f, v in F.items()}
    out = []
    for pt in dict.fromkeys(k[0] for k in F["0"]):
        d = {}
        for f in ("0.3", "0.7"):
            p = [F[f][k]["sf"] - r["sf"] for k, r in F["0"].items() if k[0] == pt and r["status"] in VALID and F[f][k]["status"] in VALID]
            d[f] = dict(shift=sum(p) / len(p) if p else None, halves=len(p))
        v = [abs(x["shift"]) for x in d.values() if x["shift"] is not None]
        out.append(dict(pt=list(pt), pass_0p3=d["0.3"], pass_0p7=d["0.7"], term=max(v) if v else None, untested=2 - len(v)))
    return out


def extra_terms(t, w, i):
    """Step-5 terms of one bin: {name: dict(term=, untested=, detail=)}."""
    def comb(name):
        b = J(f"results/shift_{name}_{t}_{w}.json")["bins"][i]
        return dict(term=b["term"], untested=b["untested"], detail=b["variations"])
    if t != "b":
        return {"ratio_prior": comb("ratio"), "mass_range": comb("range"), "run_era": comb("era"), "muon_pt": comb("mupt")}
    a, b = STRESS[w][i], comb("ratio")
    v = [x for x in (a["term"], b["term"]) if x is not None]
    nonb = dict(term=max(v) if v else None, untested=int(a["untested"] > 0) + int(b["untested"] > 0), light_stress=a, ratio_prior=b)
    return {"non_b_yield": nonb, "lambda_binning": comb("binning"), "run_era": comb("era"), "qcd_left_out": {k: v for k, v in QCD[w][i].items() if k != "pt"} | {}}


STRESS = {w: stress(w) for w in TAGGERS["b"]}
QCD = {w: qcd(w) for w in TAGGERS["b"]}
controls = J("controls.json")
S = dict(title="b, merged W and merged top tagging scale factors, 2016G+H CMS Open Data (not a CMS result)", blind=True,
         lumi_fb=controls["boosted"]["lumi_fb"], sqrt_s_tev=13, cuts=CUTS, controls={}, working_point_check={}, closures={}, results={})
for name, c in controls.items():
    S["controls"][name] = {k: c[k] for k in ("n_data", "mc_yield", "data_over_mc", "samples", "dropped", "missing", "no_xsec")}
    S["controls"][name]["variables"] = {v: {k: q[k] for k in ("data_over_mc_in_range", "bins_off_20pct")} for v, q in c["variables"].items()}
for line in open("results/wp_check.log"):
    m = re.match(r"CHECK (\w+)\s+(\w+): cut ([\d.]+) mistag ([\d.]+) \+- ([\d.]+)", line)
    if m:
        t, w, cut, rate, err = m.groups()
        S["working_point_check"].setdefault(t, {})[w] = dict(cut=float(cut), nominal_percent=float(w.replace("p", ".")), measured_percent=float(rate), stat_percent=float(err))

for t, wps in TAGGERS.items():
    S["closures"][t] = {w: J(f"results/closure_{t}_{w}.json")["summary"] for w in wps}
    judged = J(f"results/final_{t}.json")["bins"]
    rows = []
    for r in judged:
        w, pt = r["wp"], r["pt"]
        d = J(f"results/data_{t}_{w}.json")
        i = [b["pt"] for b in d["bins"]].index(pt); b = d["bins"][i]
        terms = extra_terms(t, w, i)
        v = [x["term"] for x in terms.values() if x["term"] is not None]
        untested = [k for k, x in terms.items() if x["term"] is None]
        partly = [k for k, x in terms.items() if x["term"] is not None and x.get("untested")]
        quoted_as, reason = r["quoted"], r["reason"]
        if t == "W" and w == "5p0" and pt == [200, 300]:
            quoted_as, reason = "none", "fixed rule: W 5p0 200-300 GeV is not quoted (score closure fails)"
        row = dict(tagger=t, wp=w, cut=CUTS[t][w], pt=pt, status=r["status"], closure=r["closure"], quoted=quoted_as != "none",
                   quoted_as=None if quoted_as == "none" else quoted_as, reason=reason, flags=r["flags"],
                   fitted_sf=b["sf"], fit_err=b["err"], err_stat=b["err_stat"], method_shift=b.get("method_shift"), method_used=r["method_used"], range_shift=b.get("range_shift"),
                   eff_mc=b["eff_mc"], chi2=b["chi2"], ndf=b["ndf"], pvalue=b["pvalue"], n_pass=b["n_pass"], n_fail=b["n_fail"],
                   fit_limits=b["limits"], terms=terms, untested_terms=untested, partly_tested_terms=partly,
                   sf=None, stat=None, syst=None, total=None, lower95_total=None)
        if t == "b": row |= dict(light_over_b=b["light_over_b"], light_ratio_flag=b["light_ratio_flag"])
        if quoted_as == "sf":
            total = quad([r["err_total"]] + v)
            row |= dict(sf=r["sf"], stat=r["err_stat"], total=total, syst=math.sqrt(max(total**2 - r["err_stat"]**2, 0)), err_total_before_step5=r["err_total"])
        elif quoted_as == "limit":
            row["lower95_total"] = r["lower95_total"]
        rows.append(row)
    S["results"][t] = rows
json.dump(S, open("summary.json", "w"), indent=1)


def f(x, n=3): return "-" if x is None else f"{x:.{n}f}"


out = []
for t, rows in S["results"].items():
    out += [f"\n### {t}\n", "| WP | pT (GeV) | SF | stat | syst | total | χ²/ndf | p | status | closure | remarks |", "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        rem = ([r["reason"]] if r["reason"] else []) + r["flags"]
        if r["quoted_as"] == "sf":
            val = f(r["sf"])
            if r["untested_terms"]: rem.append("not tested: " + ", ".join(r["untested_terms"]))
            if r["partly_tested_terms"]: rem.append("one variation not tested: " + ", ".join(r["partly_tested_terms"]))
        elif r["quoted_as"] == "limit":
            val = f"> {f(r['lower95_total'])} (95% CL)"; rem.append("limit: step-5 terms not included")
        else:
            val = "not quoted"
        out.append(f"| {r['wp']} | {r['pt'][0]}–{r['pt'][1]} | {val} | {f(r['stat'])} | {f(r['syst'])} | {f(r['total'])} | {r['chi2']:.1f}/{r['ndf']} | {f(r['pvalue'])} | {r['status']} | {r['closure'] or '-'} | {'; '.join(rem)} |")
out += ["\n### b: details per bin (both non-b estimates, QCD term, fitted light/b)\n", "| WP | pT (GeV) | fitted SF | (a) light ±30% | (b) ratio prior | non-b term used | λ binning | Run G/H | QCD left out | range_shift | light/b | flag |", "| " + "--- | " * 12]
for r in S["results"]["b"]:
    t = r["terms"]; n = t["non_b_yield"]
    out.append(f"| {r['wp']} | {r['pt'][0]}–{r['pt'][1]} | {f(r['fitted_sf'])}{'' if r['quoted'] else ' (not quoted)'} | {f(n['light_stress']['term'])} | {f(n['ratio_prior']['term'])} | {f(n['term'])} | {f(t['lambda_binning']['term'])} | {f(t['run_era']['term'])} | {f(t['qcd_left_out']['term'])} | {f(r['range_shift'])} | {r['light_over_b'][0]:.2f} ± {r['light_over_b'][1]:.2f} | {'FLAG' if r['light_ratio_flag'] else ''} |")
out += ["\n### Step-5 terms, W / WMD / Top, quoted SFs\n", "| tagger | WP | pT (GeV) | ratio prior | mass range | Run G/H | muon pT | method shift used |", "| " + "--- | " * 8]
for tg in ("W", "WMD", "Top"):
    for r in S["results"][tg]:
        if r["quoted_as"] == "sf": out.append(f"| {tg} | {r['wp']} | {r['pt'][0]}–{r['pt'][1]} | " + " | ".join("not tested" if x["term"] is None else f(x["term"]) for x in r["terms"].values()) + f" | {f(r['method_used'])} |")
open("results/tables.md", "w").write("\n".join(out) + "\n")
print("\n".join(out))
for k in ("sf", "limit"): print(f"N_{k.upper()}={sum(r['quoted_as'] == k for v in S['results'].values() for r in v)}")
print(f"N_NOT_QUOTED={sum(not r['quoted'] for v in S['results'].values() for r in v)}\nOUT=summary.json")
