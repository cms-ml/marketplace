#!/usr/bin/env python3
"""Merged W and top tagging scale factors (AK8) from semileptonic ttbar in the muon channel.

wtop_sf.py --skims DIR --samples samples.json --golden golden.json --lumi-csv lumibyls.csv \
           --tagger W|WMD|Top --cut 0.9 [--wp-name 1p0] [--closure 0.9 --closure-mode scale|score] [--cache FILE] --out result.json [--plots DIR]
Leading AK8 jet opposite to the muon, b-tagged AK4 jet on the muon side, MET > 50. Pass/fail in the tagger score, fit of the
soft-drop mass (50-220 GeV) per pT bin with truth classes: top (b q q' within 0.8), W (q q', no b), rest.
W: SF of the W class floats, top class SF constrained to 1 +- 0.3. Top: the reverse. 'other' SF: 1 +- 0.3 (mistag), yields float.
--closure X: pseudo-data from the simulation in which the measured class has SF = X; no data event is read.
  --closure-mode scale: the pass and fail templates are rescaled, which tests the algebra only. score: the jets nearest to the cut change side
  (sf_fit.score_shift), which also tests the assumption that pass and fail shapes do not depend on the SF. both: one after the other. A bin with X * eff_MC >= 1 is refused.
  --split-seeds 1-8: that many random halves in one call, then mean bias, its error and a verdict per bin (sf_fit.closure_summary).
Data fits run the score test at the fitted SF: method_shift = fitted - injected, err_total = sqrt(err^2 + method_shift^2); err is the fit alone.
One-sided bins have err = null and only limits. --mrange LO HI: other mass range, as a variation (combine_shifts.py nested).
Stdout: one line per bin, KEY=VALUE. Exit 0 ok, 1 bad fits (closure on several halves: a bin fails), 2 bad input, 3 no bad fit but bins with only a lower limit or refused.
The exit code is that of the worst bin: read "status" per bin. Units GeV.
"""
import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "jet-tagging-sf", "scripts"))
import sf_fit    # noqa: E402
import skim_io   # noqa: E402

DJ_M = 0.2489
# jmar files before 2026-11-11 (jsonpog-integration too) have the 2016 preVFP and postVFP ParticleNet SFs swapped: keep this release pinned
JMAR = "/cvmfs/cms-griddata.cern.ch/cat/metadata/JME/Run2-2016postVFP-UL-NanoAODv9/2026-11-11/jmar.json.gz"
TAG = {  # bins and correction names of JMAR
    "W": dict(edges=[200, 300, 400, 800], target="W", poi="ParticleNet_W_Nominal", score=lambda d: d["f_particleNet_WvsQCD"][:, 0]),
    "WMD": dict(edges=[200, 300, 400, 800], target="W", poi="ParticleNet_W_MD", score=lambda d: (lambda s, q: s / np.maximum(s + q, 1e-9))(
        d["f_particleNetMD_Xqq"][:, 0] + d["f_particleNetMD_Xcc"][:, 0], d["f_particleNetMD_QCD"][:, 0])),
    "Top": dict(edges=[300, 400, 480, 600, 1200], target="top", poi="ParticleNet_Top_Nominal", score=lambda d: d["f_particleNet_TvsQCD"][:, 0]),
}
MBINS = np.concatenate([np.arange(50, 130, 5), np.arange(130, 221, 10)]).astype(float)
WSYS = ["pileup", "muon", "prefire", "isr", "fsr", "qcdscale", "toppt"]


def dphi(a, b): return (a - b + np.pi) % (2 * np.pi) - np.pi


def select(d):
    lep_b = (d["j_pt"] > 30) & (abs(d["j_eta"]) < 2.4) & (d["j_btagDeepFlavB"] > DJ_M)
    dr = np.hypot(d["j_eta"] - d["mu_eta"][:, None], dphi(d["j_phi"], d["mu_phi"][:, None]))
    away = np.hypot(d["j_eta"] - d["f_eta"][:, :1], dphi(d["j_phi"], d["f_phi"][:, :1])) > 0.8
    lv = np.hypot(d["mu_pt"] * np.cos(d["mu_phi"]) + d["MET_pt"] * np.cos(d["MET_phi"]), d["mu_pt"] * np.sin(d["mu_phi"]) + d["MET_pt"] * np.sin(d["MET_phi"]))
    return ((d["mu_pt"] > 30) & (d["MET_pt"] > 50) & (d["nveto"] == 0) & (d["nele"] == 0) & (lv > 100) & (d["f_pt"][:, 0] > 190)
            & (abs(dphi(d["f_phi"][:, 0], d["mu_phi"])) > 2) & np.any(lep_b & away & (dr < 1.6), axis=1))


def truth(mc):
    nq, nb = mc["f_nq"][:, 0], mc["f_nb"][:, 0]
    return np.where((nq >= 2) & (nb >= 1), "top", np.where(nq >= 2, "W", "rest"))


def reduce(d, name, mc):
    """Compact columns of the probe jet, for all taggers."""
    o = {k: d["f_" + k][:, 0] for k in ("pt", "eta", "msoftdrop")} | {"score_" + t: v["score"](d).astype(np.float32) for t, v in TAG.items()}
    return np.ones(len(d["run"]), bool), o | ({"cls": truth(d)} if mc else {})


def hist(m, w): return np.histogram(m, MBINS, weights=w)[0]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for x in ("skims", "samples", "golden", "lumi-csv", "out"): ap.add_argument(f"--{x}", required=True)
    ap.add_argument("--tagger", choices=TAG, required=True); ap.add_argument("--cut", type=float, required=True); ap.add_argument("--wp-name", help="mistag name for the outputs, e.g. 1p0"); ap.add_argument("--official", action="store_true", help="add the official jmar SF of --wp-name (leave out for a blind measurement)")
    ap.add_argument("--closure", type=float); ap.add_argument("--closure-lumi", type=float, help="scale the simulation to this luminosity (/fb)"); ap.add_argument("--closure-split", choices=["odd", "even", "random"], help="pseudo-data from these events, templates from the others"); ap.add_argument("--split-seed", type=int, default=1); ap.add_argument("--split-seeds", type=sf_fit.seed_list, help="several random halves, e.g. 1-8")
    ap.add_argument("--closure-mode", choices=["scale", "score", "both"], default="scale"); ap.add_argument("--method-shift", action="store_true", help="run the score test at the fitted SF in a closure too"); ap.add_argument("--cache", help="file for the selected events; rebuilt when the inputs, options or scripts change")
    ap.add_argument("--ratio-prior", type=float, default=0.2, help="relative uncertainty of the simulated yield ratios; 0 = all yields float"); ap.add_argument("--mu-pt", type=float, default=55, help="muon pT cut; 55 as in CMS-DP-2025-010, 30 is the variation"); ap.add_argument("--plots"); ap.add_argument("--no-syst", action="store_true")
    ap.add_argument("--mrange", type=float, nargs=2, metavar=("LO", "HI"), help="soft-drop mass range of the fit, at bin edges (default 50 220)"); ap.add_argument("--era", choices=["G", "H"], help="data and luminosity of one run era (the pileup weights stay those of the full period)"); ap.add_argument("--label", default="CMS Open Data", help="text on the plots")
    a = ap.parse_args(argv)
    if a.official and not a.wp_name: ap.error("--official needs --wp-name")
    if a.split_seeds and (not a.closure or a.closure_split in ("odd", "even")): ap.error("--split-seeds needs --closure and random halves")
    if a.split_seeds: a.closure_split = "random"
    global MBINS
    if a.mrange:
        if not set(a.mrange) <= set(MBINS) or a.mrange[0] >= a.mrange[1]: ap.error(f"--mrange: LO and HI must be bin edges: {MBINS}")
        MBINS = MBINS[(MBINS >= a.mrange[0]) & (MBINS <= a.mrange[1])]
    data, mc, info = skim_io.load(a.skims, a.samples, a.golden, a.lumi_csv, keep=lambda d: select(d) & (d["mu_pt"] > a.mu_pt), reduce=reduce,
                                  with_data=not a.closure, cache=a.cache, script=__file__, options=dict(mu_pt=a.mu_pt), era=a.era)
    print(f"LUMI_FB={info['lumi_fb']:.3f}" + (f"\nN_DATA={len(data['run'])}" if data else "") + f"\nMC_YIELD={mc['w'].sum():.0f}")
    if info["dropped"]: print("DROPPED_SAMPLES=" + ",".join(info["dropped"]) + f"\nDROPPED_YIELD={sum(v['yield_'] for v in info['dropped'].values()):.0f}")
    for k in ("missing", "no_xsec"):
        if info[k]: print(f"{k.upper()}_SAMPLES=" + ",".join(info[k]))
    if a.closure and a.closure_lumi: mc["w"] = mc["w"] * a.closure_lumi / info["lumi_fb"]; info["lumi_fb"] = a.closure_lumi
    w0, out = mc["w"], []; seeds = a.split_seeds or [a.split_seed]
    for seed in seeds:
        wd, W = w0, w0
        if a.closure and a.closure_split: odd = skim_io.split_half(mc["event"], a.closure_split, seed); wd, W = 2 * w0 * odd, 2 * w0 * ~odd
        if a.split_seeds: print(f"SPLIT_SEED={seed}")
        measure(a, data, mc, wd, W, info, seed, out)
    res = dict(tagger=a.tagger, cut=a.cut, wp=a.wp_name, closure=a.closure, closure_mode=a.closure_mode if a.closure else None, closure_split=a.closure_split, split_seeds=a.split_seeds, era=a.era,
               mrange=[float(MBINS[0]), float(MBINS[-1])], info=info, bins=out)
    code = None
    if a.closure and len(seeds) > 1: res["summary"] = sf_fit.closure_summary(out); code = sf_fit.print_closure(f"{a.tagger} {a.wp_name or a.cut}", res["summary"])
    json.dump(res, open(a.out, "w"), indent=1)
    print(f"OUT={a.out}"); e = sf_fit.exit_code([b["status"] for b in out])
    return e if code is None else code


def measure(a, data, mc, wd, W, info, seed, out):
    """Fit all pT bins. wd: weights of the pseudo-data, W: weights of the templates. One row per bin and closure mode is added to out."""
    T = TAG[a.tagger]; cls = mc["cls"]
    unc = skim_io._corr(f"JME/{skim_io.ERA}/fatJet_jerc", "Summer19UL16_V7_MC_Total_AK8PFPuppi")
    u = unc.evaluate(mc["eta"].astype(float), np.clip(mc["pt"].astype(float), 15, 6000))
    score = mc["score_" + a.tagger]; sm = score > a.cut; msd, pt = mc["msoftdrop"], mc["pt"]
    groups = {c: cls == c for c in ("top", "W", "rest")}
    for lo, hi in zip(T["edges"][:-1], T["edges"][1:]):
        def tm(sel, mass, p, w):
            k = sel & (p >= lo) & (p < hi)
            return hist(mass[k & sm], w[k & sm]), hist(mass[k & ~sm], w[k & ~sm])
        w = W; procs = {}
        for c, sel in groups.items():
            p, f = tm(sel, msd, pt, w); vp, vf = tm(sel, msd, pt, w * w)
            procs[c] = dict(p=np.maximum(p, 0), f=np.maximum(f, 0), vp=vp, vf=vf, sf="float" if c == T["target"] else (1.0, 0.3), mu="float")
        o = "top" if T["target"] == "W" else "W"      # the other merged class comes from the same ttbar events
        if a.ratio_prior: procs[o].update(mu=(1.0, a.ratio_prior), rel=T["target"])
        syst = []
        if not a.no_syst:
            for s in WSYS:
                syst.append(dict(name=s, **{v: {c: tm(sel, msd, pt, w * mc[f"w_{s}_{v}"]) for c, sel in groups.items()} for v in ("up", "down")}))
            for s, fu, fd in (("jes", (1 + u, 1 + u), (1 - u, 1 - u)), ("jms", (1.02, 1.0), (0.98, 1.0))):
                syst.append(dict(name=s, up={c: tm(sel, msd * fu[0], pt * fu[1], w) for c, sel in groups.items()},
                                 down={c: tm(sel, msd * fd[0], pt * fd[1], w) for c, sel in groups.items()}))
            peak = {c: (msd - {"W": 82.0, "top": 172.0}[c]) for c in ("W", "top")}
            syst.append(dict(name="jmr", up={c: tm(groups[c], msd + 0.10 * peak[c], pt, w) for c in peak}, down={c: tm(groups[c], msd - 0.10 * peak[c], pt, w) for c in peak}))
        tgt = T["target"]; tp, tf = procs[tgt]["p"], procs[tgt]["f"]; eff = float(tp.sum() / max(tp.sum() + tf.sum(), 1e-9))

        def pseudo(x, mode, w):
            """Pass and fail histograms of simulation in which the measured class has SF = x."""
            H = {c: tm(sel, msd, pt, w) for c, sel in groups.items()}; hp, hf = H[tgt]
            if mode == "scale": np_, nf_ = x * hp, hf * (hp.sum() + hf.sum() - x * hp.sum()) / max(hf.sum(), 1e-9)
            else:
                k = groups[tgt] & (pt >= lo) & (pt < hi) & (msd >= MBINS[0]) & (msd < MBINS[-1]) & (w != 0)
                f = sf_fit.score_shift(score[k], w[k], sm[k], x); np_, nf_ = hist(msd[k], w[k] * f), hist(msd[k], w[k] * (1 - f))
            return np.maximum(sum(h[0] for h in H.values()) - hp + np_, 0), np.maximum(sum(h[1] for h in H.values()) - hf + nf_, 0)

        for mode in ["scale", "score"] if a.closure_mode == "both" else [a.closure_mode]:
            tag = dict(pt=[lo, hi], **(dict(mode=mode, seed=seed, injected=a.closure) if a.closure else {})); name = f"{a.tagger} pt {lo}-{hi}" + (f" {mode}" if a.closure_mode == "both" else "")
            if a.closure:
                e2 = tm(groups[tgt], msd, pt, wd); e2 = max(eff, e2[0].sum() / max(e2[0].sum() + e2[1].sum(), 1e-9))
                if a.closure * e2 >= 1:
                    out.append(tag | dict(eff_mc=eff, status="refused"))
                    print(f"{name}: status refused: SF {a.closure} x eff_mc {e2:.3f} >= 1 is not a possible efficiency"); continue
                dp, df = pseudo(a.closure, mode, wd)
            else:
                k = (data["pt"] >= lo) & (data["pt"] < hi); sd = data["score_" + a.tagger] > a.cut
                dp, df = hist(data["msoftdrop"][k & sd], None), hist(data["msoftdrop"][k & ~sd], None)
            r = sf_fit.fit(dp, df, procs, syst); v, e, st = r["sf"][tgt]
            row = tag | dict(sf=v, err=e, err_stat=st, eff_mc=eff, eff_data=eff * v, chi2=r["chi2"], ndf=r["ndf"], pvalue=r["pvalue"], status=r["status"], poor_fit=r["poor_fit"], one_sided=r["one_sided"],
                             limits=r["limits"].get(tgt), at_limit=r["at_limit"], n_pass=float(dp.sum()), n_fail=float(df.sum()), mu=r["mu"], pulls=r["pulls"],
                             purity_pass=float(tp.sum() / max(sum(q["p"].sum() for q in procs.values()), 1e-9)))
            text = f"{name}: N pass/fail {dp.sum():.0f}/{df.sum():.0f} eff_mc {eff:.3f} {sf_fit.describe(r, tgt)}"
            if not a.closure or a.method_shift:
                x = sf_fit.shift_point(r, tgt, eff); d = sf_fit.fit(*pseudo(x, "score", W), procs, syst); row |= dict(method_sf=x, method_status=d["status"])
                text += f" score test at SF {x:.3f}: {d['status']}" + sf_fit.add_shifts(row, r, tgt, method_shift=sf_fit.measured_shift(d, tgt, x))
            if a.official:
                import correctionlib; c = correctionlib.CorrectionSet.from_file(JMAR); wpc = c[T["poi"] + "_WP"].evaluate(a.wp_name); c = c[T["poi"]]; pc = min(0.5 * (lo + hi), hi - 1)
                row["official"] = [c.evaluate(0.5, pc, x, a.wp_name) for x in ("nom", "up", "down")]
                if abs(wpc - a.cut) > 5e-4: print(f"WARNING: the official cut of {a.wp_name} is {wpc}, not {a.cut}", file=sys.stderr)
                row["official_eff"] = sf_fit.official_check(row["official"][0], eff, name); text += f" official {row['official'][0]:.3f} official_x_eff_mc {row['official_eff']:.3f}"
            out.append(row); print(text + (f" AT-LIMIT {r['at_limit']}" if r["at_limit"] else ""), flush=True)
            if a.plots: plot(a, T, lo, hi, dp, df, r, info, f"_{mode}" if a.closure_mode == "both" else "")


def plot(a, T, lo, hi, dp, df, r, info, suffix=""):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    exp, var, parts = r["model"](); nb = len(dp); wd = np.diff(MBINS); x = 0.5 * (MBINS[1:] + MBINS[:-1])
    fig, axs = plt.subplots(2, 2, figsize=(12, 6.5), sharex=True, gridspec_kw=dict(height_ratios=[3, 1], hspace=0.05))
    for i, (d, lab) in enumerate(((dp, "pass"), (df, "fail"))):
        s = slice(i * nb, (i + 1) * nb); ax, rx = axs[0, i], axs[1, i]
        ax.stairs(np.zeros(nb), MBINS); base = np.zeros(nb)
        for c, col, l in (("rest", "#b9b9b9", "Not merged / other"), ("W", "#5790fc", "Merged W"), ("top", "#e42536", "Merged top")):
            ax.stairs(base + parts[c][s] / wd, MBINS, baseline=base, fill=True, color=col, label=l); base = base + parts[c][s] / wd
        ax.errorbar(x, d / wd, np.sqrt(d) / wd, fmt="ko", ms=4, label="Data" if not a.closure else "Pseudo-data")
        ax.set_title(f"{a.label}    {a.tagger} {a.wp_name or a.cut} {lab}, {lo} < $p_T$ < {hi} GeV    {info['lumi_fb']:.1f} fb$^{{-1}}$ (13 TeV)", fontsize=9); ax.set_ylabel("Jets / GeV"); ax.legend(fontsize=9)
        rx.errorbar(x, d / np.maximum(exp[s], 1e-9), np.sqrt(d) / np.maximum(exp[s], 1e-9), fmt="ko", ms=4); rx.axhline(1, c="grey", lw=1)
        rx.set_ylim(0.5, 1.5); rx.set_ylabel("Data / fit"); rx.set_xlabel("Soft-drop mass [GeV]")
    os.makedirs(a.plots, exist_ok=True); [fig.savefig(f"{a.plots}/fit_{a.tagger}_{a.wp_name or a.cut}_pt{lo}-{hi}{'_closure' if a.closure else ''}{suffix}.{x}", dpi=110, bbox_inches="tight") for x in ("png", "pdf")]; plt.close(fig)


if __name__ == "__main__":
    sys.exit(main())
