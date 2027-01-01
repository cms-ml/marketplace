#!/usr/bin/env python3
"""Level of agreement with the official CMS SFs per bin, without the official values.
Reads the validator's ../cms-comparison/comparison.json (not in the repository: it holds the official values) and ../summary.json.
Writes agreement.png and agreement.pdf next to this script; prints the counts."""
import collections
import json
import os

import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle

H = os.path.dirname(os.path.abspath(__file__)); L = lambda f: json.load(open(os.path.join(H, "..", f)))
S, C = L("summary.json"), L("cms-comparison/comparison.json")["comparison"]
COL = {"within 1σ": "#9ec9e8", "1 to 2σ": "#f6b26b", "above 2σ": "#c0392b", "limit": "#ffffff", "none": "#d9d9d9"}
DOUBT = {("Top", "0p5", 600), ("b", "L", 30)}        # the validator does not count these: untested error terms, poor fit
NAME = {"W": "W", "WMD": "W, mass decorrelated", "Top": "top", "b": "b (DeepJet)"}
n = collections.Counter(); fig, axs = plt.subplots(4, 1, figsize=(10, 9.6), gridspec_kw=dict(hspace=0.62))
for ax, t in zip(axs, ("W", "WMD", "Top", "b")):
    rows = S["results"][t]; wps = list(dict.fromkeys(r["wp"] for r in rows)); pts = sorted({tuple(r["pt"]) for r in rows})
    for r in rows:
        c = C[f"{t}_{r['wp']}"]; c = c.get("official") or c["comb"]; x, y = pts.index(tuple(r["pt"])), len(wps) - 1 - wps.index(r["wp"])
        if r["quoted_as"] == "sf":
            p = next(b["pull"] for b in c["bins"] if tuple(b["pt"]) == tuple(r["pt"])); k = "within 1σ" if abs(p) < 1 else "1 to 2σ" if abs(p) < 2 else "above 2σ"; txt = k + ("  ▲" if p > 0 else "  ▼")
        elif r["quoted_as"] == "limit":
            ok = next(b["compatible"] for b in c["limits"] if tuple(b["pt"]) == tuple(r["pt"])); k = "limit"; txt = "limit, compatible" if ok else "limit, NOT compatible"
        else: k, txt = "none", "not quoted"
        d = (t, r["wp"], r["pt"][0]) in DOUBT; n[k] += 1
        ax.add_patch(Rectangle((x, y), 1, 1, fc=COL[k], ec="#555555", lw=1, hatch="///" if d else None)); ax.text(x + 0.5, y + 0.5, txt, ha="center", va="center", fontsize=9, bbox=dict(fc=COL[k], ec="none", pad=1.5) if d else None)
    ax.set_xlim(0, len(pts)); ax.set_ylim(0, len(wps)); ax.set_xticks([i + 0.5 for i in range(len(pts))], [f"{a}–{b}" for a, b in pts]); ax.set_yticks([i + 0.5 for i in range(len(wps))], wps[::-1])
    ax.tick_params(length=0); ax.set_title(NAME[t], loc="left", fontsize=11, weight="bold")
    for s in ax.spines.values(): s.set_visible(False)
axs[-1].set_xlabel("Jet $p_T$ (GeV)")
fig.suptitle("Agreement of the run3 scale factors with the official CMS values", x=0.125, y=0.965, ha="left", fontsize=13, weight="bold")
fig.text(0.125, 0.927, f"CMS Open Data, {S['lumi_fb']:.1f} fb$^{{-1}}$ (13 TeV), private work.  ▲ ours is higher, ▼ ours is lower.  σ: both errors combined.", fontsize=9)
fig.legend(handles=[Patch(fc=COL[k], ec="#555555", label=k) for k in ("within 1σ", "1 to 2σ")] + [Patch(fc="w", ec="#555555", hatch="///", label="does not count (poor fit or incomplete error)")], loc="lower center", ncol=3, frameon=False, fontsize=9, bbox_to_anchor=(0.5, 0.01))
for e in ("png", "pdf"): fig.savefig(os.path.join(H, f"agreement.{e}"), dpi=120, bbox_inches="tight")
print(" ".join(f"{k.replace(' ', '_')}={v}" for k, v in sorted(n.items())))
