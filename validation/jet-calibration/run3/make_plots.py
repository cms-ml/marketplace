#!/usr/bin/env python3
"""SF versus pT and closure summary plots from summary.json (PNG and PDF). Run from the run3 directory."""
import json
import os

import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

os.chdir(os.path.dirname(os.path.abspath(__file__)))
S = json.load(open("summary.json"))
HEAD = f"CMS Open Data    {S['lumi_fb']:.1f} fb$^{{-1}}$ (13 TeV)"
COL = ["#5790fc", "#f89c20", "#e42536"]


def save(fig, name):
    for e in ("png", "pdf"): fig.savefig(f"plots/{name}.{e}", dpi=120, bbox_inches="tight")
    plt.close(fig)


for t, rows in S["results"].items():
    wps = list(dict.fromkeys(r["wp"] for r in rows))
    fig, axs = plt.subplots(len(wps), 1, figsize=(8, 2.6 * len(wps)), sharex=True, gridspec_kw=dict(hspace=0.08))
    for ax, w, col in zip(axs, wps, COL):
        for r in (x for x in rows if x["wp"] == w):
            lo, hi = r["pt"]; x = 0.5 * (lo + hi); hw = 0.5 * (hi - lo)
            if r["quoted_as"] == "sf":
                ax.errorbar(x, r["sf"], r["total"], xerr=hw, fmt="o", color=col, ms=5)
                ax.errorbar(x, r["sf"], r["stat"], fmt="none", color="k", capsize=3)
            elif r["quoted_as"] == "limit":
                ax.errorbar(x, r["lower95_total"], 0.12, xerr=hw, lolims=True, color=col, fmt="_")
            else:
                ax.text(x, 0.62, "not quoted", ha="center", fontsize=7, color="grey", rotation=0)
        ax.axhline(1, c="grey", lw=1, ls="--"); ax.set_ylim(0.55, 1.5); ax.set_ylabel(f"SF ({w})")
    axs[0].set_title(f"{HEAD}    {t} tagging SF   (bar: total, cap: stat; arrow: 95% lower limit)", fontsize=9)
    axs[-1].set_xlabel("Jet $p_T$ [GeV]")
    save(fig, f"sf_vs_pt_{t}")

for t, C in S["closures"].items():
    fig, axs = plt.subplots(len(C), 1, figsize=(8, 2.4 * len(C)), sharex=True, gridspec_kw=dict(hspace=0.08))
    for ax, (w, bins) in zip(axs, C.items()):
        x = np.arange(len(bins))
        for mode, off, col, mk in (("scale", -0.1, "#5790fc", "o"), ("score", 0.1, "#e42536", "s")):
            m = [b["modes"][mode] for b in bins]
            y = np.array([np.nan if q["bias"] is None else q["bias"] for q in m]); e = np.array([np.nan if q["bias_err"] is None else q["bias_err"] for q in m])
            ax.errorbar(x + off, y, e, fmt=mk, color=col, label=f"{mode}: mean bias +- its error")
            ax.plot(x + off, [np.nan if q["mean_err"] is None else q["mean_err"] for q in m], "_", color="grey", ms=14)
            ax.plot(x + off, [np.nan if q["mean_err"] is None else -q["mean_err"] for q in m], "_", color="grey", ms=14)
        for i, b in enumerate(bins): ax.text(i, 0.9, b["verdict"], transform=ax.get_xaxis_transform(), ha="center", fontsize=8)
        ax.axhline(0, c="grey", lw=1); ax.set_ylabel(f"SF - injected ({w})")
        lo, hi = ax.get_ylim(); ax.set_ylim(lo, hi + 0.25 * (hi - lo))
    axs[0].set_title(f"CMS Open Data simulation    closure at 12 fb$^{{-1}}$ (13 TeV)    {t}   (grey: mean fit error)", fontsize=9); fig.legend(*axs[0].get_legend_handles_labels(), fontsize=8, loc="lower center", ncol=2, bbox_to_anchor=(0.5, 0.0))
    axs[-1].set_xticks(x, [f"{b['pt'][0]}-{b['pt'][1]}" for b in bins]); axs[-1].set_xlabel("Jet $p_T$ [GeV]")
    save(fig, f"closure_{t}")
print("OUT=plots/")
