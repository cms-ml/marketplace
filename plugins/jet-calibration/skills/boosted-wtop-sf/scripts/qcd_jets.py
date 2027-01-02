#!/usr/bin/env python3
"""AK8 jets of QCD simulation for the ParticleNet working points: one npz per file (pt, msd, WvsQCD, WMD, TvsQCD, genWeight, nb and nc: b and c hadrons in the jet).

qcd_jets.py --input <root:// URL or path> --output out.npz [--max-events N]
Jets: the two leading AK8 with pT > 200 GeV, |eta| < 2.4, tight ID. Stdout KEY=VALUE. Exit 0 ok.
"""
import argparse, json, sys, time
import awkward as ak, numpy as np, uproot
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--input", required=True); ap.add_argument("--output", required=True); ap.add_argument("--max-events", type=int, default=0)
a = ap.parse_args()
N = ["pt", "eta", "jetId", "msoftdrop", "particleNet_WvsQCD", "particleNet_TvsQCD", "particleNetMD_Xqq", "particleNetMD_Xcc", "particleNetMD_QCD", "nBHadrons", "nCHadrons"]
def retry(f):
    for i in range(5):
        try: return f()
        except OSError as e:
            if i == 4: raise
            print("retry", str(e)[:100], file=sys.stderr); time.sleep(15 * (i + 1))
n = retry(lambda: uproot.open(a.input)["Events"].num_entries); stop = min(n, a.max_events or n); out = []
for s in range(0, stop, 200000):
    e = retry(lambda: uproot.open(a.input)["Events"].arrays(["genWeight"] + ["FatJet_" + x for x in N], entry_start=s, entry_stop=min(s + 200000, stop)))
    j = ak.zip({x: e["FatJet_" + x] for x in N}); j["w"] = ak.broadcast_arrays(e.genWeight, j.pt)[0]; j = j[:, :2]
    j = ak.flatten(j[(j.pt > 200) & (abs(j.eta) < 2.4) & (j.jetId >= 2)]); x = j.particleNetMD_Xqq + j.particleNetMD_Xcc
    out.append({k: ak.to_numpy(v).astype(np.float32) for k, v in dict(pt=j.pt, msd=j.msoftdrop, W=j.particleNet_WvsQCD, Top=j.particleNet_TvsQCD, WMD=x / (x + j.particleNetMD_QCD), w=j.w, nb=j.nBHadrons, nc=j.nCHadrons).items()})
r = retry(lambda: uproot.open(a.input)["Runs"].arrays(["genEventSumw", "genEventCount"], library="np"))
sumw = float(r["genEventSumw"].sum()) * stop / n
np.savez_compressed(a.output, sumw=sumw, **{k: np.concatenate([o[k] for o in out]) for k in out[0]})
print(f"N_EVENTS={stop}\nN_JETS={sum(len(o['pt']) for o in out)}")
