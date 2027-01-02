#!/usr/bin/env python3
"""Generator cross section of every MC sample, from the CERN Open Data record of its 2016 (postVFP) MINIAODSIM parent.

NANOAODSIM records have no cross_section field; the MINIAODSIM records of the same sample do.
usage: get_xsec.py samples.json [-o xsec_records.json]   (needs outbound https to opendata.cern.ch)
"""
import argparse, json, subprocess, urllib.parse
from concurrent.futures import ThreadPoolExecutor
ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("samples"); ap.add_argument("-o", default="xsec_records.json"); a = ap.parse_args()
S = json.load(open(a.samples)); names = {k: v["path"].split("/")[-1] for k, v in S.items() if not k.startswith("data")}
for h in ("200to300", "300to500", "500to700", "700to1000", "1000to1500", "1500to2000", "2000toInf"): names["qcd_ht" + h.split("to")[0]] = f"QCD_HT{h}_TuneCP5_PSWeights_13TeV-madgraph-pythia8"
def get(n):
    for ver in ("v17-v1", "v17-v2", "v17-v3"):
        q = urllib.parse.quote(f'title:"/{n}/RunIISummer20UL16MiniAODv2-106X_mcRun2_asymptotic_{ver}/MINIAODSIM"')
        for _ in range(3):
            r = subprocess.run(["curl", "-sS", "-m", "30", f"https://opendata.cern.ch/api/records/?q={q}&size=10"], capture_output=True, text=True)
            try: h = json.loads(r.stdout)["hits"]["hits"]; break
            except Exception: h = []
        for x in h:
            m = x["metadata"]
            if m.get("title", "").startswith(f"/{n}/RunIISummer20UL16MiniAODv2-") and m.get("cross_section"):
                return dict(recid=m["recid"], title=m["title"], **m["cross_section"])
    return None
with ThreadPoolExecutor(6) as ex: R = dict(zip(names, ex.map(get, names.values())))
for k, r in R.items(): print(f"{k:14s}", "-" if r is None else f"{r['total_value']} +- {r.get('total_value_uncertainty')} pb  filter {r.get('filter_efficiency')} negw {r.get('neg_weight_fraction')} recid {r['recid']}")
json.dump(R, open(a.o, "w"), indent=1)
