#!/usr/bin/env python3
"""b-jet tagging scale factors (AK4, DeepJet) from semileptonic ttbar with top reconstruction, muon channel.

btag_ttbar_sf.py --skims DIR --samples samples.json --golden golden.json --lumi-csv lumibyls.csv --wp M --out result.json [--cache FILE] [--closure 0.95 --closure-mode scale|score]
1. Simulated jets are smeared (JER, hybrid method); jets and events are selected again for every JES and JER variation (4 or 5 jets, pT > 30).
2. The jets are assigned to (b_lep, b_had, q, q') by the smallest lambda = -log L(mW, mtop - mW) - log P(m(mu, b_lep)); no b-tag information enters.
3. Tag: the b_had candidate passes DeepJet tight and q, q' fail medium (removes events where the second b was taken as a W jet).
   Probe: the b_lep candidate; no requirement is made on its own tag.
4. lambda is fitted in passing and failing probes, per probe pT bin, with templates by true probe flavour (b, c, light).
   SF_b floats; SF_c = 1 +- --sf-c-err; SF_light is constrained to the official value and uncertainty (deepJet_incl).
--closure X: pseudo-data from simulation with SF_b = X; no data event is read. --closure-mode scale: pass and fail templates rescaled (algebra only);
  score: the jets nearest to the cut change side (sf_fit.score_shift); both: one after the other. --closure-light F: light yield of the pseudo-data times F (stress of the yield prior).
  --split-seeds 1-8: that many random halves in one call, then mean bias, its error and a verdict per bin (sf_fit.closure_summary).
Data fits add two tests: method_shift = score test at the fitted SF, fitted - injected; range_shift = SF without the last lambda bin (overflow) - SF.
err_total = sqrt(err^2 + method_shift^2 + range_shift^2); err is the fit alone. One-sided bins have err = null and only limits.
Stdout: one line per bin, KEY=VALUE. Exit 0 ok, 1 bad fits (closure on several halves: a bin fails), 2 bad input, 3 no bad fit but bins with only a lower limit or refused.
The exit code is that of the worst bin: read "status" per bin. GeV.
"""
import argparse
import itertools
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "jet-tagging-sf", "scripts"))
import sf_fit    # noqa: E402
import skim_io   # noqa: E402

WP = {"L": 0.0480, "M": 0.2489, "T": 0.6377}
PT = [30, 50, 70, 100, 140, 200, 300, 600]
LBINS = np.linspace(0, 14, 15)
WSYS = ["pileup", "muon", "prefire", "isr", "fsr", "qcdscale", "toppt"]
JSYS = ["jes", "jer"]
MW, SW, DT, ST = 80.0, 12.0, 85.0, 15.0   # matched-jet mW and mtop - mW: centre, width
FLAV = {"b": 5, "c": 4, "light": 0}


def p4(pt, eta, phi, m):
    return np.stack([np.sqrt(m**2 + (pt * np.cosh(eta))**2), pt * np.cos(phi), pt * np.sin(phi), pt * np.sinh(eta)], -1)


def mass(v): return np.sqrt(np.maximum(v[..., 0]**2 - np.sum(v[..., 1:]**2, -1), 0))


def jet_factors(d, seed):
    """Factors on the pT and mass of simulated jets: nominal JER smearing, and JER and JES up and down on top. One random number per jet for all."""
    pt, eta = d["j_pt"].astype(float), d["j_eta"].astype(float); sh = pt.shape; f = np.clip(eta.ravel(), -4.7, 4.7)
    sf, res = (skim_io._corr(f"JME/{skim_io.ERA}/jet_jerc", f"Summer20UL16_JRV3_MC_{x}_AK4PFchs") for x in ("ScaleFactor", "PtResolution"))
    unc = skim_io._corr(f"JME/{skim_io.ERA}/jet_jerc", "Summer19UL16_V7_MC_Total_AK4PFchs")
    r = res.evaluate(f, np.maximum(pt.ravel(), 15.0), np.repeat(d["fixedGridRhoFastjetAll"].astype(float), sh[1])).reshape(sh)
    gen = d["j_genpt"].astype(float); match = (gen > 0) & (abs(pt - gen) < 3 * r * pt); z = np.random.default_rng(seed).normal(size=sh); k = {}
    for name, v in (("nom", "nom"), ("jer_up", "up"), ("jer_down", "down")):
        s = sf.evaluate(f, v).reshape(sh)
        k[name] = np.maximum(np.where(match, 1 + (s - 1) * (pt - gen) / np.maximum(pt, 1), 1 + z * r * np.sqrt(np.maximum(s * s - 1, 0))), 0.01)
    u = unc.evaluate(f, np.clip((pt * k["nom"]).ravel(), 15, 6000)).reshape(sh)
    k["jes_up"], k["jes_down"] = k["nom"] * (1 + u), k["nom"] * (1 - u)
    return k


def reconstruct(d, k=None, chunk=100000):
    """Stored indices of (b_lep, b_had, q, q') and lambda, for events with 4 or 5 good jets (pT > 30, |eta| < 2.4 after the factor k); else lambda = 98."""
    pt = d["j_pt"].astype(float) * (1 if k is None else k); m = d["j_mass"].astype(float) * (1 if k is None else k)
    good = (pt > 30) & (abs(d["j_eta"]) < 2.4); n = good.sum(1); nev = len(n); lam = np.full(nev, 98.0); out = np.zeros((nev, 4), int)
    order = np.argsort(np.where(good, -pt, 1e9), axis=1, kind="stable")[:, :5]; todo = np.where((n >= 4) & (n <= 5))[0]
    for s in range(0, len(todo), chunk):
        e = todo[s:s + chunk]; R = e[:, None]; o = order[e]; ok = good[R, o]
        J = p4(pt[R, o], d["j_eta"][R, o].astype(float), d["j_phi"][R, o].astype(float), m[R, o])
        L = p4(d["mu_pt"][e].astype(float), d["mu_eta"][e].astype(float), d["mu_phi"][e].astype(float), 0.10566)
        mlb = mass(J + L[:, None]); fl = 0.5 * ((mlb - 100) / np.where(mlb > 100, 32, 38))**2
        best = np.full(len(e), 98.0); idx = np.zeros((len(e), 4), int)
        for q1, q2 in itertools.combinations(range(5), 2):
            w = J[:, q1] + J[:, q2]; mw = mass(w); lw = 0.5 * ((mw - MW) / SW)**2
            for bh in set(range(5)) - {q1, q2}:
                lt = lw + 0.5 * ((mass(w + J[:, bh]) - mw - DT) / ST)**2
                for bl in set(range(5)) - {q1, q2, bh}:
                    v = np.where(ok[:, q1] & ok[:, q2] & ok[:, bh] & ok[:, bl], lt + fl[:, bl], 98.0)
                    b = v < best; best = np.where(b, v, best); idx[b] = (bl, bh, q1, q2)
        lam[e] = best; out[e] = np.take_along_axis(o, idx, 1)
    return out, lam


def reduce(d, name, mc, need_tag=True):
    """Compact columns per jet variation: tag decision, lambda, probe pT, score and flavour. need_tag=False: all events with an assignment count as tagged."""
    pre = ((d["cat"] & 1) > 0) & (d["mu_pt"] > 30) & (d["nveto"] == 0) & (d["nele"] == 0) & (d["mt"] > 40)
    if need_tag: pre &= np.any((d["j_btagDeepFlavB"] > WP["T"]) & (abs(d["j_eta"]) < 2.4), axis=1)
    i = np.where(pre)[0]; d = {k: v[i] for k, v in d.items() if k.startswith(("j_", "mu_")) or k == "fixedGridRhoFastjetAll"}; r = np.arange(len(i)); o = {}
    K = jet_factors(d, skim_io.seed_of(name)) if mc else {"nom": None}; D = d["j_btagDeepFlavB"]; keep = np.zeros(len(i), bool)
    for v, k in K.items():
        ix, lam = reconstruct(d, k); bl, bh = ix[:, 0], ix[:, 1]; sel = lam < 98
        veto = np.maximum(D[r, ix[:, 2]], D[r, ix[:, 3]]) > WP["M"]
        tag = sel & (((D[r, bh] > WP["T"]) & ~veto) | (not need_tag)); keep |= tag
        o |= {f"tag_{v}": tag, f"lam_{v}": lam.astype(np.float32), f"disc_{v}": D[r, bl], f"pt_{v}": (d["j_pt"][r, bl] * (1 if k is None else k[r, bl])).astype(np.float32)}
        if mc: o[f"fl_{v}"] = d["j_hadronFlavour"][r, bl].astype(np.int8)
    m = np.zeros(len(pre), bool); m[i[keep]] = True
    return m, {k: v[keep] for k, v in o.items()}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for x in ("skims", "samples", "golden", "lumi-csv", "out"): ap.add_argument(f"--{x}", required=True)
    ap.add_argument("--wp", choices=WP, default="M"); ap.add_argument("--closure", type=float); ap.add_argument("--closure-lumi", type=float, help="scale the simulation to this luminosity (/fb)")
    ap.add_argument("--closure-split", choices=["odd", "even", "random"], help="pseudo-data from these events, templates from the others"); ap.add_argument("--split-seed", type=int, default=1); ap.add_argument("--split-seeds", type=sf_fit.seed_list, help="several random halves, e.g. 1-8")
    ap.add_argument("--closure-mode", choices=["scale", "score", "both"], default="scale"); ap.add_argument("--closure-light", type=float, default=1.0, help="light yield of the pseudo-data, relative to simulation")
    ap.add_argument("--method-shift", action="store_true", help="run the score test at the fitted SF in a closure too"); ap.add_argument("--range-shift", action="store_true", help="repeat the fit without the last lambda bin in a closure too")
    ap.add_argument("--lbins", type=float, nargs="+", default=[14], metavar=("N", "MAX"), help="lambda bins: number [upper edge, default 14]"); ap.add_argument("--no-overflow", action="store_true", help="leave out events above the upper edge instead of adding them to the last bin")
    ap.add_argument("--era", choices=["G", "H"], help="data and luminosity of one run era (the pileup weights stay those of the full period)"); ap.add_argument("--label", default="CMS Open Data", help="text on the plots"); ap.add_argument("--cache", help="file for the selected events; rebuilt when the inputs or scripts change")
    ap.add_argument("--ratio-prior", type=float, default=0.2, help="relative uncertainty of the simulated yield ratios; 0 = all yields float"); ap.add_argument("--sf-c-err", type=float, default=0.3, help="SF_c = 1 +- this")
    ap.add_argument("--official", action="store_true", help="add the official deepJet_comb SF (leave out for a blind measurement)"); ap.add_argument("--plots"); ap.add_argument("--no-syst", action="store_true"); a = ap.parse_args(argv)
    if a.split_seeds and (not a.closure or a.closure_split in ("odd", "even")): ap.error("--split-seeds needs --closure and random halves")
    if a.split_seeds: a.closure_split = "random"
    if len(a.lbins) > 2 or a.lbins[0] < 2 or a.lbins[0] != int(a.lbins[0]): ap.error("--lbins N [MAX]")
    global LBINS
    LBINS = np.linspace(0, a.lbins[1] if len(a.lbins) > 1 else 14, int(a.lbins[0]) + 1)
    data, mc, info = skim_io.load(a.skims, a.samples, a.golden, a.lumi_csv, reduce=reduce, with_data=not a.closure, cache=a.cache, script=__file__, era=a.era)
    if a.closure and a.closure_lumi: mc["w"] = mc["w"] * a.closure_lumi / info["lumi_fb"]; info["lumi_fb"] = a.closure_lumi
    print(f"LUMI_FB={info['lumi_fb']:.3f}")
    if info["dropped"]: print("DROPPED_SAMPLES=" + ",".join(info["dropped"]) + f"\nDROPPED_YIELD={sum(v['yield_'] for v in info['dropped'].values()):.0f}")
    for k in ("missing", "no_xsec"):
        if info[k]: print(f"{k.upper()}_SAMPLES=" + ",".join(info[k]))
    w0 = mc["w"]; cut, out = WP[a.wp], []; incl = skim_io._corr(f"BTV/{skim_io.ERA}/btagging", "deepJet_incl")
    seeds = a.split_seeds or [a.split_seed]; modes = ["scale", "score"] if a.closure_mode == "both" else [a.closure_mode]
    for seed in seeds:
        wd, W = w0, w0
        if a.closure and a.closure_split: odd = skim_io.split_half(mc["event"], a.closure_split, seed); wd, W = 2 * w0 * odd, 2 * w0 * ~odd
        if a.closure: wd = np.where(mc["fl_nom"] == 0, wd * a.closure_light, wd)
        if a.split_seeds: print(f"SPLIT_SEED={seed}")
        measure(a, data, mc, wd, W, info, incl, cut, seed, modes, out)
    res = dict(tagger="b", wp=a.wp, closure=a.closure, closure_mode=a.closure_mode if a.closure else None, closure_split=a.closure_split, split_seeds=a.split_seeds, closure_light=a.closure_light, era=a.era,
               lbins=[float(x) for x in LBINS], overflow=not a.no_overflow, info=info, bins=out)
    code = None
    if a.closure and len(seeds) > 1: res["summary"] = sf_fit.closure_summary(out); code = sf_fit.print_closure(f"b {a.wp}", res["summary"])
    json.dump(res, open(a.out, "w"), indent=1)
    print(f"OUT={a.out}"); e = sf_fit.exit_code([b["status"] for b in out])
    return e if code is None else code


def measure(a, data, mc, wd, W, info, incl, cut, seed, modes, out):
    """Fit all pT bins. wd: weights of the pseudo-data, W: weights of the templates. One row per bin and closure mode is added to out."""
    tagged = mc["tag_nom"]
    if data: print(f"N_DATA_TAGGED={data['tag_nom'].sum()}")
    print(f"MC_YIELD_TAGGED={W[tagged].sum():.0f}\nPROBE_B_PURITY={W[tagged & (mc['fl_nom'] == 5)].sum() / W[tagged].sum():.3f}")
    top = np.inf if a.no_overflow else LBINS[-1] - 1e-3
    H = lambda q, v, k, w: np.histogram(np.minimum(q["lam_" + v][k], top), LBINS, weights=None if w is None else w[k])[0].astype(float)
    for lo, hi in zip(PT[:-1], PT[1:]):
        def sel(n, v="nom"):
            return mc["tag_" + v] & (mc["pt_" + v] >= lo) & (mc["pt_" + v] < hi) & (mc["fl_" + v] == FLAV[n])

        def tm(n, w, v="nom"):
            k = sel(n, v); s = mc["disc_" + v] > cut
            return H(mc, v, k & s, w), H(mc, v, k & ~s, w)
        x0 = 0.5 * (lo + hi); procs = {}
        for n in FLAV:
            p, q = tm(n, W); vp, vq = tm(n, W * W); procs[n] = dict(p=np.maximum(p, 0), f=np.maximum(q, 0), vp=vp, vf=vq, sf="float", mu="float")
            if n == "c": procs[n].update(sf=(1.0, a.sf_c_err), mu=(1.0, 0.3))
            if n == "light":
                v = [incl.evaluate(z, a.wp, 0, 1.0, x0) for z in ("central", "up", "down")]; procs[n]["sf"] = (1.0 if a.closure else v[0], max(abs(v[1] - v[0]), abs(v[0] - v[2])))
            if a.ratio_prior and n != "b": procs[n].update(mu=(1.0, a.ratio_prior * (1.5 if n == "c" else 1)), rel="b")
        syst = []
        if not a.no_syst:
            syst = [dict(name=s, **{v: {n: tm(n, W * mc[f"w_{s}_{v}"]) for n in FLAV} for v in ("up", "down")}) for s in WSYS]
            syst += [dict(name=s, **{v: {n: tm(n, W, f"{s}_{v}") for n in FLAV} for v in ("up", "down")}) for s in JSYS]
        tp, tf = procs["b"]["p"], procs["b"]["f"]; eff = float(tp.sum() / (tp.sum() + tf.sum()))

        def pseudo(x, mode, w):
            """Pass and fail histograms of simulation with SF_b = x."""
            T = {n: tm(n, w) for n in FLAV}; hp, hf = T["b"]
            if mode == "scale": np_, nf_ = x * hp, hf * (hp.sum() + hf.sum() - x * hp.sum()) / max(hf.sum(), 1e-9)
            else:
                k = sel("b") & (w != 0); f = np.zeros(len(w)); f[k] = sf_fit.score_shift(mc["disc_nom"][k], w[k], mc["disc_nom"][k] > cut, x)
                np_, nf_ = H(mc, "nom", k, w * f), H(mc, "nom", k, w * (1 - f))
            return np.maximum(sum(h[0] for h in T.values()) - hp + np_, 0), np.maximum(sum(h[1] for h in T.values()) - hf + nf_, 0)

        for mode in modes:
            tag = dict(pt=[lo, hi], **(dict(mode=mode, seed=seed, injected=a.closure) if a.closure else {})); name = f"b {a.wp} pt {lo}-{hi}" + (f" {mode}" if len(modes) > 1 else "")
            if a.closure:
                e2 = tm("b", wd); e2 = max(eff, e2[0].sum() / (e2[0].sum() + e2[1].sum()))
                if a.closure * e2 >= 1:
                    out.append(tag | dict(eff_mc=eff, status="refused"))
                    print(f"{name}: status refused: SF {a.closure} x eff_mc {e2:.3f} >= 1 is not a possible efficiency"); continue
                dp, df = pseudo(a.closure, mode, wd)
            else:
                k = data["tag_nom"] & (data["pt_nom"] >= lo) & (data["pt_nom"] < hi); s = data["disc_nom"] > cut; dp, df = H(data, "nom", k & s, None), H(data, "nom", k & ~s, None)
            r = sf_fit.fit(dp, df, procs, syst); v, e, st = r["sf"]["b"]; ratio = r["mu"]["light"] if a.ratio_prior else (r["mu"]["light"][0] / r["mu"]["b"][0], float("nan"), float("nan"))
            pulled = bool(a.ratio_prior and abs(ratio[0] - 1) > a.ratio_prior)      # the data pull the yield ratio by more than its prior width
            row = tag | dict(sf=v, err=e, err_stat=st, eff_mc=eff, eff_data=eff * v, chi2=r["chi2"], ndf=r["ndf"], pvalue=r["pvalue"], status=r["status"], poor_fit=r["poor_fit"], one_sided=r["one_sided"],
                             limits=r["limits"].get("b"), at_limit=r["at_limit"], light_over_b=ratio[:2] if a.ratio_prior else [ratio[0], None], light_ratio_flag=pulled, mu=r["mu"], sf_all=r["sf"], pulls=r["pulls"], n_pass=float(dp.sum()), n_fail=float(df.sum()))
            text = f"{name}: N pass/fail {dp.sum():.0f}/{df.sum():.0f} eff_mc {eff:.3f} {sf_fit.describe(r, 'b')} light/b {ratio[0]:.2f} +- {ratio[1]:.2f} of simulation" + (" LIGHT-RATIO-FLAG" if pulled else ""); shifts = {}
            if not a.closure or a.method_shift:
                x = sf_fit.shift_point(r, "b", eff); d = sf_fit.fit(*pseudo(x, "score", W), procs, syst); row |= dict(method_sf=x, method_status=d["status"])
                shifts["method_shift"] = sf_fit.measured_shift(d, "b", x); text += f" score test at SF {x:.3f}: {d['status']}"
            if (not a.closure or a.range_shift) and not a.no_overflow:
                d = sf_fit.fit(*sf_fit.drop_last_bin(dp, df, procs, syst)); row |= dict(range_status=d["status"], range_pvalue=d["pvalue"])
                shifts["range_shift"] = sf_fit.measured_shift(d, "b", v); text += f" without overflow bin: p {d['pvalue']:.3f} {d['status']}"
            if shifts: text += sf_fit.add_shifts(row, r, "b", **shifts)
            if a.official:
                comb = skim_io._corr(f"BTV/{skim_io.ERA}/btagging", "deepJet_comb"); row["official"] = [comb.evaluate(z, a.wp, 5, 1.0, x0) for z in ("central", "up", "down")]
                row["official_eff"] = sf_fit.official_check(row["official"][0], eff, name); text += f" official {row['official'][0]:.3f} +- {row['official'][1] - row['official'][0]:.3f} official_x_eff_mc {row['official_eff']:.3f}"
            out.append(row); print(text + (f" AT-LIMIT {r['at_limit']}" if r["at_limit"] else ""), flush=True)
            if a.plots: plot(a, lo, hi, dp, df, r, info, f"_{mode}" if len(modes) > 1 else "")


def plot(a, lo, hi, dp, df, r, info, suffix=""):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    exp, _, parts = r["model"](); nb = len(dp); x = 0.5 * (LBINS[1:] + LBINS[:-1])
    fig, axs = plt.subplots(2, 2, figsize=(12, 6.5), sharex=True, gridspec_kw=dict(height_ratios=[3, 1], hspace=0.05))
    for i, (d, lab) in enumerate(((dp, "pass"), (df, "fail"))):
        s = slice(i * nb, (i + 1) * nb); ax, rx = axs[0, i], axs[1, i]; base = np.zeros(nb)
        for c, col, l in (("light", "#b9b9b9", "Light probe"), ("c", "#f89c20", "c probe"), ("b", "#5790fc", "b probe")):
            ax.stairs(base + parts[c][s], LBINS, baseline=base, fill=True, color=col, label=l); base = base + parts[c][s]
        ax.errorbar(x, d, np.sqrt(d), fmt="ko", ms=4, label="Pseudo-data" if a.closure else "Data")
        ax.set_title(f"{a.label}    DeepJet {a.wp} {lab}, {lo} < $p_T$ < {hi} GeV    {info['lumi_fb']:.1f} fb$^{{-1}}$ (13 TeV)", fontsize=9); ax.set_ylabel("Probes / bin"); ax.legend(fontsize=9)
        m = np.maximum(exp[s], 1e-9); rx.errorbar(x, d / m, np.sqrt(d) / m, fmt="ko", ms=4); rx.axhline(1, c="grey", lw=1)
        rx.set_ylim(0.5, 1.5); rx.set_ylabel("Data / fit"); rx.set_xlabel("Reconstruction discriminant")
    os.makedirs(a.plots, exist_ok=True); [fig.savefig(f"{a.plots}/fit_b_{a.wp}_pt{lo}-{hi}{'_closure' if a.closure else ''}{suffix}.{x}", dpi=110, bbox_inches="tight") for x in ("png", "pdf")]; plt.close(fig)


if __name__ == "__main__":
    sys.exit(main())
