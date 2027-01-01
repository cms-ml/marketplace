#!/usr/bin/env python3
"""ParticleNet W / WMD / Top cuts at fixed QCD mistag rates, from the npz files of qcd_jets.py.

derive_wp.py --dir DIR --xsec xsec.json [--check cuts.json] [--out wp.json]     (files <sample>_<n>.npz, xsec.json: {sample: pb})
The mistag rate is the weighted fraction of QCD AK8 jets above the cut. The first definition is the JME one: 400 < pT < 600 GeV, no mass
window for W and Top; for WMD 65 < mSD < 105 GeV is required in the numerator only. The others show how much the definition matters.
--check: {tagger: {"5p0": cut}}, prints the mistag rate at these cuts in the JME definition. Stdout: table and OUT=. Exit 0.
"""
import argparse, glob, json, os, re
import numpy as np
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--dir", required=True); ap.add_argument("--xsec", required=True); ap.add_argument("--out"); ap.add_argument("--check"); a = ap.parse_args()
X = json.load(open(a.xsec)); P = {}
for f in sorted(glob.glob(a.dir + "/*.npz")): P.setdefault(re.sub(r"_\d+$", "", os.path.basename(f)[:-4]), []).append(np.load(f))
miss = sorted(set(X) - set(P)); assert not miss, f"missing samples: {miss}"
d = {k: [] for k in ("pt", "msd", "W", "WMD", "Top", "w")}
for s, z in P.items():
    n = sum(float(x["sumw"]) for x in z)
    for x in z:
        for k in d: d[k].append(x[k].astype(float) * (X[s] / n if k == "w" else 1))
d = {k: np.concatenate(v) for k, v in d.items()}
WP = {"W": (5, 1, 0.5), "WMD": (2.5, 1, 0.5), "Top": (1, 0.5, 0.1)}
INF = 1e9   # definition: name, pT range, mSD window, window in the numerator only
DEF = {"W": [("JME 400<pT<600", 400, 600, 0, INF, False), ("pT>200", 200, INF, 0, INF, False), ("pT>200, mSD 65-105", 200, INF, 65, 105, False)],
       "WMD": [("JME 400<pT<600", 400, 600, 65, 105, True), ("400<pT<600, no mSD", 400, 600, 0, INF, False), ("pT>200, no mSD", 200, INF, 0, INF, False)],
       "Top": [("JME 400<pT<600", 400, 600, 0, INF, False), ("pT>300", 300, INF, 0, INF, False), ("pT>300, mSD 105-210", 300, INF, 105, 210, False)]}
out = {}


def jets(t, p0, p1, m0, m1, num_only):
    """Scores and weights of the jets that can pass, and the denominator."""
    k = (d["pt"] > p0) & (d["pt"] < p1); m = (d["msd"] > m0) & (d["msd"] < m1)
    return d[t][k & m], d["w"][k & m], d["w"][k if num_only else k & m].sum()


for t in WP:
    for name, *cfg in DEF[t]:
        s, w, den = jets(t, *cfg); o = np.argsort(-s); c = np.cumsum(w[o]) / den; w2 = np.cumsum(w[o]**2)
        r = {}
        for m in WP[t]:
            i = min(np.searchsorted(c, m / 100), len(o) - 1); r[f"{m:.1f}".replace(".", "p")] = dict(cut=round(float(s[o][i]), 4), rel_stat=round(float(np.sqrt(w2[i]) / (c[i] * den)), 3))
        out.setdefault(t, {})[name] = r; print(f"{t:4s} {name:22s} n={len(s):8d} " + "  ".join(f"{q}%: {v['cut']:.4f} (+-{100 * v['rel_stat']:.0f}% of the rate)" for q, v in r.items()))
if a.check:
    for t, cuts in json.load(open(a.check)).items():
        if t not in DEF: continue
        s, w, den = jets(t, *DEF[t][0][1:])
        for q, c in cuts.items():
            k = s > c; print(f"CHECK {t:4s} {q}: cut {c} mistag {100 * w[k].sum() / den:.3f} +- {100 * np.sqrt((w[k]**2).sum()) / den:.3f} %")
if a.out: json.dump(out, open(a.out, "w"), indent=1); print("OUT=" + a.out)
