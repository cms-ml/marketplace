#!/usr/bin/env python3
"""Condor payload: muon + jets skim of 2016 Open Data NanoAODv9 for the jet tagging scale factors (one npz per job).

Contract of the lpc-condor job.sh: skim.py --inputs <comma-separated root:// URLs> --output <file.npz>.
One row per event; jets are padded to fixed length, so every selection, working point and systematic is applied later.

Event preselection (looser than any measurement): HLT_IsoMu24 or IsoTkMu24; exactly one muon with tight ID,
PF iso < 0.15, pT > 26, |eta| < 2.4; plus at least one of
  bit 1 (b, resolved tt)  >= 4 AK4 jets with pT > 25, |eta| < 2.4, one of them DeepJet medium
  bit 2 (W/top, boosted)  >= 1 AK8 jet with pT > 180, |eta| < 2.4, |dphi(mu, AK8)| > 1.5 and >= 1 DeepJet-loose AK4 jet
  bit 4 (W+c)             leading AK4 jet (pT > 20) contains a non-isolated muon with pT < 25, and mT > 40
AK4 jets: tight jet ID, dR(mu, jet) > 0.4, pT > 20, |eta| < 2.5, the 8 leading in pT (as j_*). AK8: the 2 leading (f_*).
Jet energies are the NanoAOD ones (JEC applied, no JER smearing in MC); gen pT and rho are stored so that JER can be applied later.
Truth (tt, tW): nq/nb = quarks from hadronic W, and b quarks from top, within dR < 0.8 of the AK8 jet;
j_orig = origin of the AK4 jet (dR < 0.4): 1 b of the leptonic top, 2 b of the hadronic top, 3 quark from W, 0 other.
No golden JSON is applied; the processed lumi sections are stored in 'ls' as run*100000+lumi. Units GeV.
Stdout: KEY=VALUE. Exit 0 ok, 2 missing branches; any other failure raises (exit 1), so a truncated output is never written.
"""
import argparse
import json
import sys
import time

import awkward as ak
import numpy as np
import uproot

DJ_L, DJ_M = 0.0480, 0.2489  # deepJet_wp_values, 2016postVFP_UL
NJ, NF = 8, 2
MU = ["pt", "eta", "phi", "charge", "tightId", "looseId", "pfRelIso04_all", "jetIdx"]
JET = ["pt", "eta", "phi", "mass", "jetId", "puId", "btagDeepFlavB", "btagDeepFlavCvB", "btagDeepFlavCvL", "btagDeepB"]
JET_MC = ["hadronFlavour", "partonFlavour", "genJetIdx"]
FAT = ["pt", "eta", "phi", "mass", "msoftdrop", "jetId", "tau1", "tau2", "tau3", "particleNet_TvsQCD", "particleNet_WvsQCD",
       "particleNetMD_Xqq", "particleNetMD_Xcc", "particleNetMD_Xbb", "particleNetMD_QCD", "particleNet_mass",
       "deepTagMD_WvsQCD", "deepTagMD_TvsQCD"]
FAT_MC = ["nBHadrons", "nCHadrons", "genJetAK8Idx"]
EVT = ["run", "luminosityBlock", "event", "MET_pt", "MET_phi", "PV_npvsGood", "fixedGridRhoFastjetAll"]
EVT_MC = ["genWeight", "Pileup_nTrueInt", "L1PreFiringWeight_Nom", "L1PreFiringWeight_Up", "L1PreFiringWeight_Dn"]
GEN = ["pdgId", "eta", "phi", "pt", "genPartIdxMother", "statusFlags"]


def dphi(a, b):
    return (a - b + np.pi) % (2 * np.pi) - np.pi


def dr(e1, p1, e2, p2):
    return np.sqrt((e1 - e2) ** 2 + dphi(p1, p2) ** 2)


def coll(ev, prefix, names):
    return ak.zip({n: ev[f"{prefix}_{n}"] for n in names})


def pad(x, n, fill=0.0):
    return ak.to_numpy(ak.fill_none(ak.pad_none(x, n, clip=True), fill))


def take(arr, idx, ok):
    """arr[idx] where ok, else 0 (event-wise jagged lookup)."""
    ok = ok & (idx < ak.num(arr))
    padded = ak.concatenate([arr, ak.zeros_like(ak.singletons(ak.firsts(arr, axis=1)))[:, :0]], axis=1)
    safe = ak.mask(idx, ok)
    return ak.fill_none(padded[safe], 0)


def near(gen, sel, eta, phi, r):
    """Number of selected gen particles within r of each jet."""
    g = gen[sel]
    p = ak.cartesian([ak.zip({"e": eta, "p": phi}), g], nested=True)
    return ak.sum(dr(p["0"].e, p["0"].p, p["1"].eta, p["1"].phi) < r, axis=-1)


def process(ev, mc):
    mu = coll(ev, "Muon", MU)
    good = (mu.pt > 26) & (abs(mu.eta) < 2.4) & mu.tightId & (mu.pfRelIso04_all < 0.15)
    s = ak.sum(good, axis=1) == 1
    ev, mu, good = ev[s], mu[s], good[s]
    if len(ev) == 0:
        return None
    lep = mu[good][:, 0]
    veto = ak.sum((mu.pt > 10) & (abs(mu.eta) < 2.4) & mu.looseId & (mu.pfRelIso04_all < 0.25) & ~good, axis=1)
    el = coll(ev, "Electron", ["pt", "eta", "cutBased"])
    nele = ak.sum((el.pt > 15) & (abs(el.eta) < 2.5) & (el.cutBased >= 2), axis=1)
    mt = np.sqrt(2 * lep.pt * ev.MET_pt * (1 - np.cos(dphi(lep.phi, ev.MET_phi))))

    j = coll(ev, "Jet", JET + (JET_MC if mc else []))
    j["idx"] = ak.local_index(j.pt)
    if mc:
        j["genpt"] = take(ev.GenJet_pt, j.genJetIdx, j.genJetIdx >= 0)
    j = j[(j.pt > 20) & (abs(j.eta) < 2.5) & (j.jetId >= 2) & (dr(j.eta, j.phi, lep.eta, lep.phi) > 0.4)]
    f = coll(ev, "FatJet", FAT + (FAT_MC if mc else []))
    if mc:
        f["genpt"] = take(ev.GenJetAK8_pt, f.genJetAK8Idx, f.genJetAK8Idx >= 0)
    f = f[(f.pt > 180) & (abs(f.eta) < 2.4) & (f.jetId >= 2) & (abs(dphi(f.phi, lep.phi)) > 1.5)]

    lead = ak.fill_none(ak.firsts(j.idx), -9)
    soft = mu[(mu.pt > 3) & (mu.pt < 25) & mu.looseId & (mu.pfRelIso04_all > 0.2) & (mu.jetIdx == lead)]
    sm = ak.firsts(soft[ak.argsort(soft.pt, ascending=False)])
    j25 = j[(j.pt > 25) & (abs(j.eta) < 2.4)]
    cat = (1 * ak.values_astype((ak.num(j25) >= 4) & ak.any(j25.btagDeepFlavB > DJ_M, axis=1), "int32")
           + 2 * ak.values_astype((ak.num(f) >= 1) & ak.any(j.btagDeepFlavB > DJ_L, axis=1), "int32")
           + 4 * ak.values_astype((ak.num(soft) >= 1) & (mt > 40), "int32"))
    k = cat > 0
    if not ak.any(k):
        return None
    ev, lep, veto, nele, mt, j, f, sm, cat = (x[k] for x in (ev, lep, veto, nele, mt, j, f, sm, cat))

    o = {n: ak.to_numpy(ev[n]) for n in EVT}
    o |= {f"mu_{n}": ak.to_numpy(lep[n]) for n in ("pt", "eta", "phi", "charge")}
    o |= {"cat": ak.to_numpy(cat), "nveto": ak.to_numpy(veto), "nele": ak.to_numpy(nele), "mt": ak.to_numpy(mt),
          "nj": ak.to_numpy(ak.num(j)), "nf": ak.to_numpy(ak.num(f))}
    o |= {f"sm_{n}": ak.to_numpy(ak.fill_none(sm[n], 0)) for n in ("pt", "eta", "phi", "charge")}
    drop = ("jetId", "idx", "genJetIdx", "genJetAK8Idx")
    if mc:
        o |= {n: ak.to_numpy(ev[n]) for n in EVT_MC}
        o["LHE_HT"] = ak.to_numpy(ev["LHE_HT"]) if "LHE_HT" in ev.fields else np.zeros(len(ev))
        o["psw"] = pad(ev.PSWeight, 4, 1.0)            # ISR up, FSR up, ISR down, FSR down
        o["scw"] = pad(ev.LHEScaleWeight, 9, 1.0) if "LHEScaleWeight" in ev.fields else np.ones((len(ev), 9))
        g = coll(ev, "GenPart", GEN)
        hasm = g.genPartIdxMother >= 0
        midx = ak.where(hasm, g.genPartIdxMother, 0)
        mid = ak.where(hasm, g.pdgId[midx], 0)
        gmid = ak.where(hasm & (midx >= 0), mid[midx], 0)   # mother of the mother
        last = (g.statusFlags & (1 << 13)) != 0
        apid = abs(g.pdgId)
        wq = (apid <= 5) & (abs(mid) == 24)
        bt = (apid == 5) & (abs(mid) == 6)
        topq = (apid == 6) & last
        o["gentop_pt"] = pad(g.pt[topq], 2, 0.0)
        # a W radiates copies: the sign of its charge identifies the top it came from (W+ from t, W- from tbar)
        qw = ak.fill_none(ak.max(ak.where(wq, ak.where(mid > 0, 1, -1), -9), axis=1), -9)
        bhad = bt & (ak.where(g.pdgId > 0, 1, -1) == qw)     # t -> b W+ : b (pdgId 5) goes with W+
        blep = bt & ~bhad
        j["orig"] = ak.where(near(g, blep, j.eta, j.phi, 0.4) > 0, 1,
                             ak.where(near(g, bhad, j.eta, j.phi, 0.4) > 0, 2,
                                      ak.where(near(g, wq, j.eta, j.phi, 0.4) > 0, 3, 0)))
        f["nq"] = near(g, wq, f.eta, f.phi, 0.8)
        f["nb"] = near(g, bt, f.eta, f.phi, 0.8)
    for pre, c, n in (("j", j, NJ), ("f", f, NF)):
        o |= {f"{pre}_{x}": pad(c[x], n) for x in c.fields if x not in drop}
    return o


def retry(f, what, tries=5):
    """XRootD reads from eospublic time out now and then ("Operation expired"): wait, then try again."""
    for i in range(tries):
        try:
            return f()
        except (OSError, TimeoutError) as e:
            if i == tries - 1:
                raise
            print(f"retry {i + 1} for {what}: {str(e)[:120]}", file=sys.stderr)
            time.sleep(20 * (i + 1))


def read_chunk(url, br, start, stop):
    """One entry range, read with a fresh file handle on every attempt; a failed attempt adds nothing to the output."""
    def go():
        with uproot.open(url) as f:
            return f["Events"].arrays(br, entry_start=start, entry_stop=stop, library="ak")
    return retry(go, f"{url.split('/')[-1]}[{start}:{stop}]")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--max-events", type=int, default=0, help="per file, for tests; 0 = all")
    a = ap.parse_args(argv)
    files = [x for x in a.inputs.split(",") if x]
    mc = "/mc/" in files[0]
    out, ls, info = [], [], {"files": [], "is_mc": mc, "sumw": 0.0, "sumw2": 0.0, "nev": 0}
    want = ([f"Muon_{x}" for x in MU] + [f"Jet_{x}" for x in JET + (JET_MC if mc else [])]
            + [f"FatJet_{x}" for x in FAT + (FAT_MC if mc else [])] + EVT + ["Electron_pt", "Electron_eta", "Electron_cutBased"]
            + ["HLT_IsoMu24", "HLT_IsoTkMu24"]
            + (EVT_MC + [f"GenPart_{x}" for x in GEN] + ["GenJet_pt", "GenJetAK8_pt", "PSWeight"] if mc else []))
    for url in files:
        rf = retry(lambda: uproot.open(url), url)
        t = rf["Events"]
        keys = set(t.keys())
        miss = [b for b in want if b not in keys]
        if miss:
            print(f"error: branches missing in {url}: {miss}", file=sys.stderr)
            return 2
        br = want + [b for b in ("LHE_HT", "LHEScaleWeight") if mc and b in keys]
        if mc:
            r = retry(lambda: rf["Runs"].arrays(["genEventSumw", "genEventSumw2", "genEventCount"], library="np"), url)
            info["sumw"] += float(np.sum(r["genEventSumw"]))
            info["sumw2"] += float(np.sum(r["genEventSumw2"]))
            info["nev"] += int(np.sum(r["genEventCount"]))
        else:
            lb = retry(lambda: rf["LuminosityBlocks"].arrays(["run", "luminosityBlock"], library="np"), url)
            ls.append(np.unique(lb["run"].astype(np.int64) * 100000 + lb["luminosityBlock"]))
        n_f = n_s = 0
        n_tot = min(t.num_entries, a.max_events or t.num_entries)
        step = max(int(t.num_entries_for("100 MB", br)), 1000)
        for start in range(0, n_tot, step):
            ev = read_chunk(url, br, start, min(start + step, n_tot))
            n_f += len(ev)
            ev = ev[(ev.HLT_IsoMu24 | ev.HLT_IsoTkMu24)]
            o = process(ev, mc) if len(ev) else None
            if o is not None:
                n_s += len(o["run"])
                out.append(o)
        if n_f != n_tot:
            raise RuntimeError(f"{url}: read {n_f} of {n_tot} events")
        info["files"].append({"url": url, "n_events": n_f, "n_selected": n_s})
        print(f"{url.split('/')[-1]} events={n_f} selected={n_s}", file=sys.stderr)
    arr = {k: np.concatenate([o[k] for o in out]) for k in out[0]} if out else {}
    for k, v in arr.items():
        if v.dtype == np.float64:
            arr[k] = v.astype(np.float32)
        elif v.dtype == np.int64 and k != "event":
            arr[k] = v.astype(np.int32)
    if not mc:
        arr["ls"] = np.unique(np.concatenate(ls))
    arr["info"] = np.array(json.dumps(info))
    np.savez_compressed(a.output, **arr)
    print(f"N_EVENTS={sum(x['n_events'] for x in info['files'])}")
    print(f"N_SELECTED={sum(x['n_selected'] for x in info['files'])}")
    print(f"OUT={a.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
