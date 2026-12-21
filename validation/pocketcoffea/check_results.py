#!/usr/bin/env python3
"""Sanity checks on the pocketcoffea validation outputs.

Reads summary.json (and plots/ next to it) and checks that the PocketCoffea
Z->mumu run makes physics sense: the cutflow only decreases, the Z peak sits
at the Z mass in data and MC, data and MC agree on the fraction of events in
the Z window, the requested MC variations exist, and the condor run and its
merge completed and agree with the local run. Standard library only, so CI
can run it. It does not rerun the analysis.

Usage:
    check_results.py [validation/pocketcoffea]

Stdout: one "PASS|FAIL <check>: <detail>" line per check, then SUMMARY=<n_pass>/<n>.
Exit codes: 0 all pass, 1 some check failed, 2 summary.json missing or unreadable.
"""
from __future__ import annotations

import json
import os
import sys

results: list[tuple[bool, str, str]] = []


def check(name: str, ok: bool, detail: str) -> None:
    results.append((bool(ok), name, detail))


def main() -> int:
    base = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    try:
        with open(os.path.join(base, "summary.json")) as f:
            s = json.load(f)
        d, m = s["data"], s["mc"]
        frac, condor = s["zwindow_fraction"], s["condor"]
    except (OSError, json.JSONDecodeError, KeyError) as e:
        print(f"ERROR cannot read summary.json: {e}", file=sys.stderr)
        return 2

    for label, x in (("data", d), ("mc", m)):
        steps = [x["initial"], x["skim"], x["presel"], x["zwindow"]]
        check(f"{label}_cutflow_decreasing", all(a >= b > 0 for a, b in zip(steps, steps[1:])),
              f"initial>=skim>=presel>=zwindow>0: {steps}")
        check(f"{label}_n_files", x["n_files"] == 3, f"n_files={x['n_files']}")
        check(f"{label}_z_peak", 89.0 < x["mll_mean_zwindow"] < 93.0,
              f"mean m_mumu in window = {x['mll_mean_zwindow']:.2f} GeV (expect 89-93)")

    check("mc_sum_genweights_positive", m["sum_genweights"] > 0, f"sum_genweights={m['sum_genweights']:.4g}")

    fd, fm = frac["data"], frac["mc"]
    ok_range = 0.0 < fd <= 1.0 and 0.0 < fm <= 1.0
    check("zwindow_fraction_range", ok_range, f"data={fd:.3f} mc={fm:.3f} (must be in (0, 1])")
    check("zwindow_fraction_data_mc", ok_range and abs(fd - fm) / fm < 0.10,
          f"|data-mc|/mc = {abs(fd - fm) / fm:.3f} (expect < 0.10)" if fm > 0 else "mc fraction is 0")

    variations = set(m.get("variations", []))
    needed = {"nominal"} | {f"{w}{s}" for w in ("pileup", "sf_mu_id", "sf_mu_iso") for s in ("Up", "Down")}
    missing = sorted(needed - variations)
    check("mc_weight_variations", not missing, f"missing: {missing}" if missing else "all present")

    check("condor_all_done", condor["n_done"] == condor["n_jobs"] > 0,
          f"{condor['n_done']}/{condor['n_jobs']} jobs done, {condor.get('recreated', 0)} recreated")
    check("condor_merged_file", condor.get("merged_file", "").endswith(".coffea"), f"merged_file={condor.get('merged_file')}")
    check("futures_condor_agree", s.get("futures_condor_agree") is True, f"futures_condor_agree={s.get('futures_condor_agree')}")

    plots = os.path.join(base, "plots")
    n_png = sum(f.endswith(".png") for _, _, fs in os.walk(plots) for f in fs) if os.path.isdir(plots) else 0
    check("plots_present", n_png > 0, f"{n_png} png files in plots/")

    for ok, name, detail in results:
        print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")
    n_pass = sum(ok for ok, _, _ in results)
    print(f"SUMMARY={n_pass}/{len(results)}")
    return 0 if n_pass == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
