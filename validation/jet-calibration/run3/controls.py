#!/usr/bin/env python3
"""Step 1: luminosity, yields per sample and data/MC agreement before any fit.

controls.py --work DIR [--skims DIR]   (run from the run3 directory; caches go to --work)
Writes controls.json and plots/datamc_<selection>_<variable>.{png,pdf}. Nominal simulation, no fit, no b-tag SF. GeV.
"""
import argparse, json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); JC = os.path.dirname(HERE)
SK = os.path.join(JC, "..", "..", "plugins", "jet-calibration", "skills")
sys.path[:0] = [os.path.join(SK, s, "scripts") for s in ("jet-tagging-sf", "boosted-wtop-sf", "btag-sf-ttbar")]
import skim_io, wtop_sf as W, btag_ttbar_sf as B  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--work", required=True); ap.add_argument("--skims", default=None); a = ap.parse_args()
SKIMS = a.skims or os.path.join(JC, "work", "skim")
ARGS = (SKIMS, os.path.join(JC, "condor", "samples.json"), os.path.join(JC, "work", "golden.json"), os.path.join(JC, "work", "lumibyls.csv"))


def red_boost(d, name, mc):
    o = {"MET": d["MET_pt"], "fpt": d["f_pt"][:, 0], "msd": d["f_msoftdrop"][:, 0],
         "nj": ((d["j_pt"] > 30) & (abs(d["j_eta"]) < 2.4)).sum(1)}
    return np.ones(len(d["run"]), bool), o | ({"cls": W.truth(d)} if mc else {})


def red_b(d, name, mc):
    m, o = B.reduce(d, name, mc)
    # number of jets with the same smearing as in B.reduce: same preselection, same seed, same order
    pre = ((d["cat"] & 1) > 0) & (d["mu_pt"] > 30) & (d["nveto"] == 0) & (d["nele"] == 0) & (d["mt"] > 40)
    pre &= np.any((d["j_btagDeepFlavB"] > B.WP["T"]) & (abs(d["j_eta"]) < 2.4), axis=1)
    i = np.where(pre)[0]; s = {k: v[i] for k, v in d.items() if k.startswith("j_") or k == "fixedGridRhoFastjetAll"}
    k = B.jet_factors(s, skim_io.seed_of(name))["nom"] if mc else 1.0
    nj = np.zeros(len(pre), int); nj[i] = ((s["j_pt"] * k > 30) & (abs(s["j_eta"]) < 2.4)).sum(1)
    keep = o["tag_nom"]; idx = np.where(m)[0][keep]
    m2 = np.zeros(len(pre), bool); m2[idx] = True
    cols = {"MET": d["MET_pt"][idx], "nj": nj[idx], "lam": o["lam_nom"][keep], "ppt": o["pt_nom"][keep]}
    return m2, cols | ({"fl": o["fl_nom"][keep]} if mc else {})


def group(proc):
    g = np.full(len(proc), "other", dtype="U8")
    for pre, n in (("tt_", "ttbar"), ("tW", "single t"), ("st_", "single t"), ("wjets", "W+jets"), ("qcd", "QCD")):
        g[np.char.startswith(proc.astype(str), pre)] = n
    return g


SEL = {
    "boosted": dict(keep=lambda d: W.select(d) & (d["mu_pt"] > 55), reduce=red_boost, mask=lambda d: d["fpt"] > 200, vars={
        "mu_pt": (np.linspace(55, 355, 31), "Muon $p_T$ [GeV]"), "MET": (np.linspace(50, 350, 31), "MET [GeV]"),
        "fpt": (np.array([200, 225, 250, 275, 300, 350, 400, 480, 600, 800, 1200.]), "AK8 jet $p_T$ [GeV]"),
        "msd": (W.MBINS, "AK8 soft-drop mass [GeV]"), "nj": (np.arange(0.5, 9.5), "Number of AK4 jets ($p_T$ > 30 GeV)")}),
    "b": dict(keep=None, reduce=red_b, mask=lambda d: np.ones(len(d["MET"]), bool), vars={
        "mu_pt": (np.linspace(30, 230, 41), "Muon $p_T$ [GeV]"), "MET": (np.linspace(0, 250, 26), "MET [GeV]"),
        "nj": (np.arange(3.5, 6.5), "Number of jets ($p_T$ > 30 GeV)"), "lam": (B.LBINS, "Reconstruction discriminant $\\lambda$ (last bin: overflow)"),
        "ppt": (np.array(B.PT, float), "Probe jet $p_T$ [GeV]")}),
}

import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
os.makedirs(os.path.join(HERE, "plots"), exist_ok=True)
out = {}
for name, S in SEL.items():
    data, mc, info = skim_io.load(*ARGS, keep=S["keep"], reduce=S["reduce"], cache=os.path.join(a.work, f"control_{name}.npz"), script=__file__, options=name)
    md, mm = S["mask"](data), S["mask"](mc); g = group(mc["proc"]); w = mc["w"]
    r = out[name] = dict(lumi_fb=info["lumi_fb"], n_data=int(md.sum()), mc_yield=float(w[mm].sum()), data_over_mc=float(md.sum() / w[mm].sum()),
                         samples={s: dict(yield_=float(w[mm & (mc["proc"] == s)].sum()), n_mc=int((mm & (mc["proc"] == s)).sum()), max_weight=v["max_weight"], files=v["files"]) for s, v in info["samples"].items()},
                         dropped=info["dropped"], missing=info["missing"], no_xsec=info["no_xsec"], variables={})
    for v, (bins, label) in S["vars"].items():
        x = lambda d, m: np.clip(d[v][m], bins[0], bins[-1] - 1e-4) if v in ("lam", "nj") else d[v][m]
        hd = np.histogram(x(data, md), bins)[0].astype(float)
        comp = {c: np.histogram(x(mc, mm & (g == c)), bins, weights=w[mm & (g == c)])[0] for c in ("QCD", "other", "W+jets", "single t", "ttbar")}
        tot = sum(comp.values()); var = np.histogram(x(mc, mm), bins, weights=w[mm] ** 2)[0]
        ratio = hd / np.maximum(tot, 1e-9); err = ratio * np.sqrt(1 / np.maximum(hd, 1) + var / np.maximum(tot, 1e-9) ** 2)
        off = [dict(lo=float(bins[i]), hi=float(bins[i + 1]), ratio=float(ratio[i]), err=float(err[i]), data=int(hd[i])) for i in range(len(hd)) if hd[i] >= 25 and abs(ratio[i] - 1) > 0.2]
        r["variables"][v] = dict(data_over_mc_in_range=float(hd.sum() / tot.sum()), bins_off_20pct=off, edges=bins.tolist(), data=hd.tolist(), mc=tot.tolist())
        wd = np.diff(bins) if v not in ("nj",) else np.ones(len(hd))
        fig, (ax, rx) = plt.subplots(2, 1, figsize=(7, 6), sharex=True, gridspec_kw=dict(height_ratios=[3, 1], hspace=0.05))
        base = np.zeros(len(hd))
        for c, col in zip(comp, ("#b9b9b9", "#92dadd", "#f89c20", "#964a8b", "#5790fc")):
            ax.stairs(base + comp[c] / wd, bins, baseline=base, fill=True, color=col, label=c); base = base + comp[c] / wd
        c = 0.5 * (bins[1:] + bins[:-1]); ax.errorbar(c, hd / wd, np.sqrt(hd) / wd, fmt="ko", ms=3, label="Data")
        ax.set_title(f"CMS Open Data   {name} selection   {info['lumi_fb']:.1f} fb$^{{-1}}$ (13 TeV)", fontsize=10)
        ax.set_ylabel("Events" if np.allclose(wd, 1) else "Events / GeV" if "GeV" in label else "Events / unit"); ax.legend(fontsize=8)
        if v in ("fpt", "ppt", "mu_pt"): ax.set_yscale("log")
        rx.errorbar(c, ratio, err, fmt="ko", ms=3); rx.axhline(1, c="grey", lw=1); rx.axhspan(0.8, 1.2, color="grey", alpha=0.12); rx.set_ylim(0.5, 1.5); rx.set_ylabel("Data / MC"); rx.set_xlabel(label)
        for e in ("png", "pdf"): fig.savefig(os.path.join(HERE, "plots", f"datamc_{name}_{v}.{e}"), dpi=110, bbox_inches="tight")
        plt.close(fig)
    print(f"{name}: lumi {info['lumi_fb']:.3f} data {r['n_data']} mc {r['mc_yield']:.0f} data/mc {r['data_over_mc']:.3f} dropped {list(info['dropped'])} missing {info['missing']} no_xsec {info['no_xsec']}")
    for s, v in r["samples"].items(): print(f"  {s:14s} yield {v['yield_']:10.1f} n_mc {v['n_mc']:8d} maxw {v['max_weight']:.2f}")
    for v, q in r["variables"].items():
        print(f"  {v}: in-range data/mc {q['data_over_mc_in_range']:.3f}; bins off >20%: " + (", ".join(f"[{o['lo']:g},{o['hi']:g}] {o['ratio']:.2f}+-{o['err']:.2f}" for o in q["bins_off_20pct"]) or "none"))
json.dump(out, open(os.path.join(HERE, "controls.json"), "w"), indent=1)
