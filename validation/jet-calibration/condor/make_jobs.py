#!/usr/bin/env python3
"""List the Open Data files of every sample (samples.json) and write jobs.txt: '<sample>_<i> <url1,url2,...>'.

Jobs are cut by size (--gb per job), so they take similar times. Needs xrdfs (LCG view). Listings run 8 at a time.
"""
import argparse, json, re, subprocess
from concurrent.futures import ThreadPoolExecutor
ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("--samples", default="samples.json"); ap.add_argument("--gb", type=float, default=10.0); ap.add_argument("-o", default="jobs.txt")
a = ap.parse_args()
S = "root://eospublic.cern.ch"; S_ = json.load(open(a.samples))

def ls(path):
    r = subprocess.run(["xrdfs", S, "ls", "-l", "-R", "/eos/opendata/cms/" + path], capture_output=True, text=True, timeout=120, check=True)
    f = []
    for l in r.stdout.splitlines():
        if l.endswith(".root"):
            w = l.split(); f.append((w[-1], int(next(x for x in w if re.fullmatch(r"\d{5,}", x)))))
    if not f: raise SystemExit(f"no files for {path}")
    return sorted(f)

with ThreadPoolExecutor(8) as ex:
    lists = dict(zip(S_, ex.map(lambda s: ls(S_[s]["path"]), S_)))
n = 0
with open(a.o, "w") as fo:
    for s, fl in lists.items():
        jobs, cur, size = [], [], 0
        for f, b in fl:
            if cur and size + b > a.gb * 1e9: jobs.append(cur); cur, size = [], 0
            cur.append(f"{S}/{f}"); size += b
        jobs.append(cur); n += len(jobs)
        for i, j in enumerate(jobs): fo.write(f"{s}_{i} {','.join(j)}\n")
        print(f"{s:14s} files={len(fl):4d} GB={sum(b for _, b in fl)/1e9:6.0f} jobs={len(jobs)}")
print(f"JOBS={n}")
