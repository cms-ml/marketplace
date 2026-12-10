"""Compare the futures and condor outputs and write summary.json.

Usage (inside the image): python make_summary.py <futures.coffea> <merged_condor.coffea> <n_jobs> <n_done> <recreated>
"""
import json
import os
import sys

import numpy as np
from coffea.util import load

import pocket_coffea

fut_path, con_path = sys.argv[1], sys.argv[2]
n_jobs, n_done, recreated = (int(x) for x in sys.argv[3:6])
fut, con = load(fut_path), load(con_path)
here = os.path.dirname(os.path.abspath(__file__))
D, M = "DATA_SingleMuon_2016_PostVFP_EraG", "DYJetsToLL_M-50_2016_PostVFP"
SD, SM = "DATA_SingleMuon", "DYJetsToLL"


def nom(h):
    return h[{"variation": "nominal"}] if "variation" in [a.name for a in h.axes] else h


def block(o, sample, ds, n_files):
    cf = o["cutflow"]
    h = nom(o["variables"]["mll"][sample][ds])
    hz, hb = h[{"cat": "zwindow"}], h[{"cat": "baseline"}]
    w = hz.values()
    centers = hz.axes[0].centers
    return {
        "n_files": n_files,
        "initial": int(cf["initial"][ds]),
        "skim": int(cf["skim"][ds]),
        "presel": int(cf["presel"][ds]["nominal"]),
        "zwindow": int(cf["zwindow"][ds][sample]["nominal"]),
        "mll_mean_zwindow": float((w * centers).sum() / w.sum()),
        "_yield_zwindow": float(hz.sum(flow=True).value),
        "_yield_baseline": float(hb.sum(flow=True).value),
    }


def hist_sums(o):
    out = {}
    for hn, bys in o["variables"].items():
        for s, byd in bys.items():
            for d, h in byd.items():
                out[f"{hn}/{s}/{d}"] = float(h.sum(flow=True).value)
    return out


def cutflow_flat(o):
    flat = {}
    for step, v in o["cutflow"].items():
        flat[step] = json.loads(json.dumps(v, default=float))
    return flat


hf, hc = hist_sums(fut), hist_sums(con)
cut_agree = cutflow_flat(fut) == cutflow_flat(con)
hist_agree = hf.keys() == hc.keys() and all(np.isclose(hf[k], hc[k], rtol=1e-6) for k in hf)
# sum_genweights is float32 in the output: different chunk order differs at ~1e-7
sgw_agree = np.isclose(float(fut["sum_genweights"][M]), float(con["sum_genweights"][M]), rtol=1e-6)
print("cutflow agree:", cut_agree, "| hist sums agree:", hist_agree, "| sum_genweights agree:", sgw_agree)
for k in hf:
    print(f"  {k}: futures={hf[k]:.6g} condor={hc.get(k, float('nan')):.6g}")

data, mc = block(con, SD, D, 3), block(con, SM, M, 3)
mc["sum_genweights"] = float(con["sum_genweights"][M])
mc["variations"] = sorted(con["variables"]["mll"][SM][M].axes["variation"], key=lambda v: (v != "nominal", v))
frac = {k: x.pop("_yield_zwindow") / x.pop("_yield_baseline") for k, x in (("data", data), ("mc", mc))}
summary = {
    "pocketcoffea_version": pocket_coffea.__version__,
    "data": data,
    "mc": mc,
    "zwindow_fraction": frac,
    "condor": {"n_jobs": n_jobs, "n_done": n_done, "recreated": recreated, "merged_file": os.path.basename(con_path)},
    "futures_condor_agree": bool(cut_agree and hist_agree and sgw_agree),
}
with open(os.path.join(here, "summary.json"), "w") as f:
    json.dump(summary, f, indent=2)
print(json.dumps(summary, indent=2))
