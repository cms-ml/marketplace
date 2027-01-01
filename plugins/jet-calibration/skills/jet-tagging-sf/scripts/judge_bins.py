#!/usr/bin/env python3
"""Final table of one tagger: judge the working points of each pT bin together, because they are fits to the same events.

judge_bins.py --out final.json [--closure CLOSURE.json ...] RESULT.json RESULT.json ...
RESULT: data fits of wtop_sf.py or btag_ttbar_sf.py, one file per working point, all of one tagger and with the same pT bins.
CLOSURE: closures on several random halves in both modes (--split-seeds 1-8 --closure-mode both), one file per working point.
Rules, per pT bin:
  1. If any working point is bad-fit, not-converged or at-zero, no working point of that bin is quoted, neither as SF nor as limit.
  2. Otherwise: ok and poor-fit give an SF (poor-fit is flagged), one-sided gives the 95% lower limit, refused gives nothing and does not block the others.
  3. An SF whose err_total is null (a shift that could not be measured) is not quoted.
  4. With --closure: a bin whose closure is "fail" or missing is not quoted; for "biased" the larger of |method_shift| and the closure bias enters the error.
Stdout: a Markdown table and counts. Exit 0 done (also if bins are not quoted), 2 bad input.
"""
import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sf_fit    # noqa: E402


def stop(text): print(f"error: {text}", file=sys.stderr); sys.exit(2)


def judge(results, closures=None):
    """results, closures: loaded JSON files. Returns the list of judged rows; raises ValueError for files that do not belong together."""
    name = lambda d: d.get("wp") or str(d.get("cut")); tag = lambda d: d.get("tagger", "b"); wps = [name(d) for d in results]; pts = [[tuple(b["pt"]) for b in d["bins"]] for d in results]
    if len({tag(d) for d in results}) != 1: raise ValueError("the files are of different taggers")
    if len(set(wps)) != len(wps): raise ValueError(f"a working point occurs twice: {wps}")
    if any(p != pts[0] for p in pts) or len(set(pts[0])) != len(pts[0]): raise ValueError("the files have different or repeated pT bins")
    if len({d.get("era") for d in results}) != 1: raise ValueError("the files are of different run eras")
    if any(d.get("closure") for d in results): raise ValueError("a RESULT file is a closure")
    clo = {}
    for c in closures or []:
        if tag(c) != tag(results[0]): raise ValueError("a closure is of another tagger")
        if "summary" not in c or any(set(b["modes"]) != {"scale", "score"} for b in c["summary"]): raise ValueError("a closure needs --split-seeds and --closure-mode both")
        clo.update({(name(c), tuple(b["pt"])): b for b in c["summary"]})
    out = []
    for i, pt in enumerate(pts[0]):
        bad = [f"{w} {d['bins'][i]['status']}" for w, d in zip(wps, results) if d["bins"][i]["status"] in sf_fit.BAD]
        for w, d in zip(wps, results):
            b = d["bins"][i]; s = b["status"]; c = clo.get((w, pt)); flags = []; method, rng = b.get("method_shift"), b.get("range_shift", 0.0)
            if s == "poor-fit" or b.get("poor_fit"): flags.append("poor fit")
            if b.get("light_ratio_flag"): flags.append("light/b pulled")
            row = dict(wp=w, pt=list(pt), status=s, pvalue=b.get("pvalue"), sf=None, err=None, err_stat=None, err_total=None, lower95=None, lower95_total=None, quoted="none", reason="", closure=c["verdict"] if c else None)
            if c and c["verdict"] == "biased":
                flags.append("closure bias")
                if method is not None and c["bias_to_cover"] > abs(method): method = c["bias_to_cover"]; flags.append("bias used as method shift")
            if bad: row["reason"] = "bad fit in this bin: " + ", ".join(bad)
            elif s == "refused": row["reason"] = "refused"
            elif closures and (not c or c["verdict"] == "fail"): row["reason"] = "closure failed" if c else "no closure"
            elif s == "one-sided":
                L = sf_fit.limits_with_shifts(b["sf"], {k: b["limits"][k] for k in ("lower68", "lower95")}, [method, rng]); row |= dict(lower95=L["lower95"], lower95_total=L["lower95_total"], quoted="limit")
            elif method is None or rng is None or b["err"] is None: row["reason"] = "a shift could not be measured"
            else: row |= dict(sf=b["sf"], err=b["err"], err_stat=b["err_stat"], err_total=float(np.sqrt(b["err"] ** 2 + method ** 2 + rng ** 2)), quoted="sf")
            out.append(row | dict(method_used=method, range_shift=b.get("range_shift"), flags=flags))
    return out


def table(rows):
    f = lambda x: "-" if x is None else f"{x:.3f}"
    t = ["| WP | pT (GeV) | SF | stat | total | p | status | closure | quoted | remarks |", "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        v = f(r["sf"]) if r["quoted"] != "limit" else f"> {f(r['lower95_total'] if r['lower95_total'] is not None else r['lower95'])} (95%{'' if r['lower95_total'] is not None else ', fit only'})"
        t.append(f"| {r['wp']} | {r['pt'][0]}-{r['pt'][1]} | {v} | {f(r['err_stat'])} | {f(r['err_total'])} | {f(r['pvalue'])} | {r['status']} | {r['closure'] or '-'} | {r['quoted']} | {'; '.join(([r['reason']] if r['reason'] else []) + r['flags'])} |")
    return "\n".join(t)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("results", nargs="+", metavar="RESULT.json"); ap.add_argument("--closure", nargs="+", default=None, metavar="CLOSURE.json"); ap.add_argument("--out", required=True); a = ap.parse_args(argv)
    try:
        R = [json.load(open(f)) for f in a.results]; C = [json.load(open(f)) for f in a.closure or []]; rows = judge(R, C if a.closure else None)
    except (OSError, ValueError, KeyError, TypeError) as e: stop(f"{type(e).__name__}: {e}")
    print(table(rows)); json.dump(dict(tagger=R[0].get("tagger", "b"), era=R[0].get("era"), files=a.results, closures=a.closure, bins=rows), open(a.out, "w"), indent=1)
    print("\n" + "\n".join(f"{k.upper()}={sum(r['quoted'] == v for r in rows)}" for k, v in (("quoted_sf", "sf"), ("quoted_limit", "limit"), ("not_quoted", "none"))) + f"\nOUT={a.out}"); return 0


if __name__ == "__main__":
    sys.exit(main())
