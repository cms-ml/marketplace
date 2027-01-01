#!/usr/bin/env python3
"""Is the skim set complete against condor/jobs.txt? Prints events read and selected per sample. Exit 1 if not complete."""
import json,glob,os,re
import numpy as np
os.chdir(os.path.dirname(os.path.abspath(__file__))+"/..")
jobs={l.split()[0]:l.split()[1].split(",") for l in open("condor/jobs.txt") if l.strip()}
have={os.path.basename(f)[7:-4]:f for f in glob.glob("work/skim/output_*.npz")}
print("N_JOBS",len(jobs),"N_SKIMS",len(have),"MISSING",sorted(set(jobs)-set(have)),"EXTRA",sorted(set(have)-set(jobs)))
bad=[]; tot={}
for j,f in have.items():
    i=json.loads(str(np.load(f)["info"])); s=re.sub(r"_\d+$","",j)
    if j in jobs and sorted(x["url"] for x in i["files"])!=sorted(jobs[j]): bad.append(j)
    t=tot.setdefault(s,[0,0,0,0]); t[0]+=1; t[1]+=sum(x["n_events"] for x in i["files"]); t[2]+=sum(x["n_selected"] for x in i["files"]); t[3]+=i["nev"]
print("FILE_LIST_MISMATCH",bad)
for s,t in sorted(tot.items()): print(f"{s:14s} jobs {t[0]:3d} events_read {t[1]:11d} selected {t[2]:9d} runs_genEventCount {t[3]:11d}")
print("OUT=stdout")
raise SystemExit(1 if bad or set(jobs)^set(have) else 0)
