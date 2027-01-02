#!/usr/bin/env python3
"""Cross section of each W+jets HT bin = sigma_inclusive x fraction of the inclusive sample in that LHE_HT range (no external table needed)."""
import json, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np, uproot
S = "root://eospublic.cern.ch/"; P = "/eos/opendata/cms/mc/RunIISummer20UL16NanoAODv9/WJetsToLNu_TuneCP5_13TeV-madgraphMLM-pythia8"
E = [0, 70, 100, 200, 400, 600, 800, 1200, 2500, 1e9]; SIG = 61526.7   # pb, NNLO, W -> l nu, 3 flavours
def one(f):
    for i in range(4):
        try:
            a = uproot.open(S + f)["Events"].arrays(["LHE_HT", "genWeight"], library="np"); break
        except OSError:
            if i == 3: raise
    return np.histogram(a["LHE_HT"], E, weights=a["genWeight"])[0], np.histogram(a["LHE_HT"], E)[0]
if __name__ == "__main__":
    fl = [x for x in subprocess.run(["xrdfs", S, "ls", "-R", P], capture_output=True, text=True).stdout.split() if x.endswith(".root")]
    with ProcessPoolExecutor(3) as ex: r = list(ex.map(one, fl))
    w, n = sum(x[0] for x in r), sum(x[1] for x in r)
    print("files", len(fl), "events", int(n.sum()))
    for i in range(len(w)): print(f"HT {E[i]:.0f}-{E[i+1]:.0f}: xsec_pb={SIG * w[i] / w.sum():.5g} rel_err={1/np.sqrt(max(n[i],1)):.3f} n={int(n[i])}")
