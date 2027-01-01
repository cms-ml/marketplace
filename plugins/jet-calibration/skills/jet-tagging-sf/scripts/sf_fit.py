#!/usr/bin/env python3
"""Simultaneous pass/fail template fit for jet tagging scale factors (SF = eff_data / eff_MC).

Model, per process p with MC templates T_pass, T_fail (weighted, normalised to the data luminosity):
    pass bin i:  sum_p mu_p * SF_p * T_pass_p[i]
    fail bin i:  sum_p mu_p * (N_p - SF_p * N_pass_p) / N_fail_p * T_fail_p[i]
mu_p scales the total (pass + fail) yield, so SF_p moves jets between pass and fail without changing their number.
SF_p floats for the processes being measured and is fixed, or Gaussian constrained, for the others.
Systematics are nuisance parameters (unit Gaussian): linear beyond +-1 sigma, the smooth Combine polynomial inside (separate up and
down slopes would leave a kink at 0, where minuit reports a good minimum as not converged); the efficiency
change inside a variation is removed for floating SFs (keep_eff=False), so it cannot be double counted with the SF.
MC statistics: Barlow-Beeston lite (one analytically profiled factor per bin).

Acceptance: status "ok" needs a converged fit with p-value > 0.05 that is not "one-sided"; "poor-fit" is the same with 0.01 < p <= 0.05: still an SF, but flagged.
One-sided = SF at, or closer than about half an error to, efficiency = 1: the data only give a lower limit; one-sided 68% and 95% limits come from a likelihood scan,
and the errors are None. The working points of one pT bin share their events: judge them together with judge_bins.py.

Library use:
    r = fit(data_pass, data_fail, procs, systs)      # see fit()
    f = score_shift(score, w, passed, X)             # pseudo-data for SF = X in which the jets nearest to the cut change side
    x = shift_point(r, name, eff_mc)                 # SF at which to run that test for a data fit
    c = closure_summary(rows)                        # mean bias and verdict per bin of a closure on several random halves
Self test (templates with known SFs, toys, coverage):
    sf_fit.py --selftest [--toys 200]
Stdout: KEY=VALUE. Exit 0 ok, 1 self test failed.
"""
import argparse
import sys

import numpy as np
from iminuit import Minuit
from scipy.optimize import brentq
from scipy.stats import chi2 as chi2_dist

P_MIN, P_POOR = 0.01, 0.05        # bad fit at or below the first, poor fit at or below the second
Q68, Q95 = 0.2187, 2.7055         # change of -2lnL of one-sided 68% and 95% limits
VALID = ("ok", "poor-fit")
BAD = ("not-converged", "bad-fit", "at-zero")


def score_shift(score, w, passed, x):
    """Share of each jet that passes if the SF is x and the jets nearest to the cut change side (jets of the measured class, inside the fit window).

    x < 1: the lowest-score passing jets fail until (1 - x) of the passing yield has moved; x > 1: the highest-score failing jets pass.
    Pseudo-data: pass = hist(v, w * share), fail = hist(v, w * (1 - share)). The last moved jet is split, so the yield is exact."""
    passed = np.asarray(passed, bool); share = passed.astype(float); w = np.asarray(w, float); score = np.asarray(score, float)
    need = abs(1 - x) * w[passed].sum()
    i = np.where(passed if x < 1 else ~passed)[0]; i = i[np.argsort(score[i] if x < 1 else -score[i], kind="stable")]
    c = np.cumsum(w[i]); new = 0.0 if x < 1 else 1.0
    if need <= 0: return share
    k = int(np.argmax(c >= need)) if len(c) else 0      # first crossing: the weight of that jet is positive even with negative weights around
    if not len(c) or c[k] < need: raise ValueError(f"SF = {x}: not enough jets to move")
    share[i[:k]] = new; part = (need - (c[k] - w[i[k]])) / w[i[k]]
    share[i[k]] = 1 - part if x < 1 else part
    return share


def shift_point(r, name, eff_mc):
    """SF for the score-shift test of a data fit: the fitted SF, at least one statistical error away from 1, with SF * eff_mc < 1."""
    v, _, st = r["sf"][name]
    if name in r["limits"]: v = r["limits"][name]["lower68"]; st = 1 / eff_mc - v      # no error here: the distance to efficiency = 1 replaces it
    elif abs(v - 1) < st: v = 1 + st if v > 1 else 1 - st
    if v * eff_mc > 0.995: v = 1 - max(min(st, 0.2), 0.01)
    return float(np.clip(v, 0.05, None))


def total_error(r, name, *shifts):
    """Fit error and method or range shifts in quadrature. None for a one-sided bin, or if a shift could not be measured (None)."""
    e = r["sf"][name][1]
    return None if e is None or any(x is None for x in shifts) else float(np.sqrt(e * e + sum(x * x for x in shifts)))


def limits_with_shifts(sf, limits, shifts):
    """Add lower68_total and lower95_total, which contain the shifts, to the limits of a one-sided bin: the distance from the fitted SF to the limit
    and z * shift are added in quadrature (z = 0.47 and 1.64, the one-sided 68% and 95% quantiles). None as limits: None. A shift None (not measured): None as totals."""
    if limits is None: return None
    s2 = None if any(x is None for x in shifts) else sum(x * x for x in shifts)
    return limits | {k + "_total": None if s2 is None else max(float(sf - np.sqrt((sf - limits[k]) ** 2 + q * s2)), 0.0) for k, q in (("lower68", Q68), ("lower95", Q95))}


def measured_shift(r, name, ref):
    """Fitted SF minus ref, or None if that fit did not converge (then the shift, and err_total, are unknown, not zero)."""
    return None if r["status"] == "not-converged" else float(r["sf"][name][0] - ref)


def add_shifts(row, r, name, **shifts):
    """Store the shifts, err_total and the limits that contain the shifts in an output row; returns the text for the log."""
    v = list(shifts.values()); row |= shifts | dict(err_total=total_error(r, name, *v), limits=limits_with_shifts(r["sf"][name][0], r["limits"].get(name), v)); f = lambda x, t: "-" if x is None else format(x, t)
    return "".join(f" {k} {f(x, '+.3f')}" for k, x in shifts.items()) + f" err_total {f(row['err_total'], '.3f')}" + (f" LOWER95_TOTAL {f(row['limits']['lower95_total'], '.3f')}" if row["limits"] else "")


def drop_last_bin(data_pass, data_fail, procs, systs):
    """The inputs of fit() without the last bin of the template variable (an overflow bin): fit range as a systematic."""
    c = lambda x: np.asarray(x, float)[:-1]
    return (c(data_pass), c(data_fail), {k: {q: c(v) if q in ("p", "f", "vp", "vf") else v for q, v in p.items()} for k, p in procs.items()},
            [{**x, **{v: {k: (c(p), c(q)) for k, (p, q) in x[v].items()} for v in ("up", "down")}} for x in systs])


def official_check(official, eff_mc, label):
    """Official SF times the simulated efficiency. Above 1 it cannot be reproduced by this fit, which is bounded at efficiency = 1: warn."""
    x = float(official * eff_mc)
    if x > 1: print(f"WARNING: {label}: official SF x eff_mc = {x:.3f} is above 1; this fit is bounded at 1 and cannot return it", file=sys.stderr)
    return x


def closure_summary(rows):
    """Verdict per pT bin of a closure on several random halves. rows: dicts with pt, mode, injected, status, sf, err (optional method_shift, range_shift).

    pass: every half has a valid fit (status ok or poor-fit) and |mean bias| < mean fit error, in every mode that was run. biased: passes, but |mean bias| is
    also more than twice its own error (spread / sqrt(n)): use the larger of bias and method_shift. fail: anything else. """
    out = []
    for pt in dict.fromkeys(tuple(r["pt"]) for r in rows):
        b = dict(pt=list(pt), modes={}); bias = 0.0
        for mode in dict.fromkeys(r["mode"] for r in rows):
            q = [r for r in rows if tuple(r["pt"]) == pt and r["mode"] == mode]; g = [r for r in q if r["status"] in VALID]; n = len(g)
            m = dict(n=len(q), n_valid=n, status={s: sum(r["status"] == s for r in q) for s in sorted({r["status"] for r in q})}, injected=q[0]["injected"],
                     mean_sf=None, bias=None, bias_err=None, mean_err=None, min_pvalue=min((r["pvalue"] for r in q if "pvalue" in r), default=None))
            if n:
                d = np.array([r["sf"] - r["injected"] for r in g])
                m |= dict(mean_sf=float(np.mean([r["sf"] for r in g])), bias=float(d.mean()), bias_err=float(d.std(ddof=1) / np.sqrt(n)) if n > 1 else None, mean_err=float(np.mean([r["err"] for r in g])))
                for k in ("method_shift", "range_shift"):
                    v = np.array([r[k] for r in g if r.get(k) is not None])
                    if len(v) > 1: m |= {k: float(v.mean()), k + "_err": float(v.std(ddof=1) / np.sqrt(len(v)))}
            ok = n == len(q) and abs(m["bias"]) < m["mean_err"]; biased = ok and n > 1 and abs(m["bias"]) > 2 * m["bias_err"]
            m["verdict"] = "biased" if biased else "pass" if ok else "fail"; b["modes"][mode] = m
            if biased: bias = max(bias, abs(m["bias"]))
        v = [m["verdict"] for m in b["modes"].values()]
        b |= dict(verdict="fail" if "fail" in v else "biased" if "biased" in v else "pass", bias_to_cover=bias); out.append(b)
    return out


def print_closure(name, summary):
    """One line per bin and mode, then the verdict of the bin; returns the exit code: 1 if a bin fails, else 0."""
    f = lambda x, t="+.4f": "-" if x is None else format(x, t)
    for b in summary:
        for mode, m in b["modes"].items():
            print(f"CLOSURE {name} pt {b['pt'][0]}-{b['pt'][1]} {mode}: injected {m['injected']} mean {f(m['mean_sf'], '.4f')} bias {f(m['bias'])} +- {f(m['bias_err'], '.4f')} mean_err {f(m['mean_err'], '.4f')} "
                  + "".join(f"{k} {f(m[k])} +- {f(m[k + '_err'], '.4f')} " for k in ("method_shift", "range_shift") if k in m)
                  + f"min_p {f(m['min_pvalue'], '.3f')} status " + ",".join(f"{k}:{n}" for k, n in m["status"].items()) + f" {m['verdict']}")
        print(f"VERDICT {name} pt {b['pt'][0]}-{b['pt'][1]}: {b['verdict'].upper()} ({'+'.join(b['modes'])})" + (f" bias_to_cover {b['bias_to_cover']:.4f}" if b["bias_to_cover"] else ""))
    return int(any(b["verdict"] == "fail" for b in summary))


def seed_list(text):
    """'1-8' or '1,4,7' as a list of integers."""
    return [i for p in text.split(",") for i in (range(int(p.split("-")[0]), int(p.split("-")[1]) + 1) if "-" in p else [int(p)])]


def _bb_lite(data, exp, var):
    """Profiled per-bin factor and -2lnL (Poisson with a Gaussian constraint of relative variance var/exp^2)."""
    exp = np.maximum(exp, 1e-9)
    s2 = np.maximum(var, 0) / exp**2
    b = exp * s2 - 1.0
    g = np.where(s2 > 0, 0.5 * (-b + np.sqrt(b * b + 4 * data * s2)), 1.0)
    g = np.maximum(g, 1e-9)
    m = g * exp
    pois = 2 * (m - data + np.where(data > 0, data * np.log(np.where(data > 0, data, 1) / m), 0.0))
    con = np.where(s2 > 0, (g - 1) ** 2 / np.where(s2 > 0, s2, 1), 0.0)
    return pois + con


def fit(data_pass, data_fail, procs, systs=()):
    """Fit scale factors.

    procs: {name: dict(p=, f=  templates; vp=, vf=  sum of w^2 per bin;
                       sf="float" | (value, sigma) | value ;  mu="float" | (1, sigma) | 1 ;
                       rel=name  optional: mu multiplies the mu of that process, i.e. it is a yield ratio)}
    systs: iterable of dict(name=, up={proc: (p, f)}, down={proc: (p, f)}, keep_eff=False); missing processes do not move.
    status: "ok", "poor-fit" (0.01 < p <= 0.05), "one-sided" (see the top of the file; poor_fit tells its p-value class), "bad-fit" (p-value <= 0.01),
    "not-converged", or "at-zero" (SF = 0); valid: status is "ok" or "poor-fit".
    one_sided is also set when the fit is bad. limits: {p: dict(lower68=, lower95=, dq_limit=)} for floating SFs that are one-sided, with
    dq_limit = change of -2lnL at efficiency = 1. start_spread: chi2 difference between the worst and best start.
    Returns dict(sf={p: (value, err_total, err_stat)}, mu=, pulls=, chi2=, ndf=, pvalue=, status=, valid=, one_sided=, limits=, minuit=, model=callable).
    err_total and err_stat are None for a one-sided SF. err_stat: spread of the SF under Poisson fluctuations of the data alone, everything refitted.
    """
    d = np.concatenate([np.asarray(data_pass, float), np.asarray(data_fail, float)])
    nb = len(data_pass)
    names = list(procs)
    T0 = {k: (np.asarray(v["p"], float), np.asarray(v["f"], float)) for k, v in procs.items()}
    V = {k: (np.asarray(v.get("vp", np.zeros(nb)), float), np.asarray(v.get("vf", np.zeros(nb)), float)) for k, v in procs.items()}
    systs = list(systs)
    shifts = []
    for s in systs:
        sh = {}
        for k in names:
            row = []
            for side in ("up", "down"):
                tp, tf = s[side].get(k, T0[k])
                tp, tf = np.asarray(tp, float), np.asarray(tf, float)
                if not s.get("keep_eff", False) and procs[k]["sf"] == "float" and tp.sum() > 0 and tf.sum() > 0:
                    n, e0 = tp.sum() + tf.sum(), T0[k][0].sum() / (T0[k][0].sum() + T0[k][1].sum())
                    tp, tf = tp * n * e0 / tp.sum(), tf * n * (1 - e0) / tf.sum()
                row.append((tp - T0[k][0], tf - T0[k][1]))
            if any(np.any(x) for r in row for x in r):
                sh[k] = row
        shifts.append(sh)
    par, start, cons = [], [], {}
    for k in names:
        for q in ("sf", "mu"):
            v = procs[k].get(q, 1.0)
            if isinstance(v, str):
                par.append((q, k)); start.append(1.0)
            elif isinstance(v, (tuple, list)):
                cons[len(par)] = v; par.append((q, k)); start.append(v[0])
    for i, _ in enumerate(systs):
        cons[len(par)] = (0.0, 1.0); par.append(("nu", i)); start.append(0.0)
    idx = {x: i for i, x in enumerate(par)}

    def model(x, split=False):
        exp, var, parts = np.zeros(2 * nb), np.zeros(2 * nb), {}
        for k in names:
            tp, tf = T0[k]
            for i, sh in enumerate(shifts):
                if k in sh:
                    a = x[idx[("nu", i)]]
                    s = np.sign(a) if abs(a) >= 1 else 0.125 * a * (a * a * (3 * a * a - 10) + 15)
                    (up, uf), (dp, df) = sh[k]
                    tp = tp + 0.5 * a * ((up - dp) + s * (up + dp)); tf = tf + 0.5 * a * ((uf - df) + s * (uf + df))
            tp, tf = np.maximum(tp, 0), np.maximum(tf, 0)
            get = lambda q: x[idx[(q, k)]] if (q, k) in idx else float(procs[k].get(q, 1.0))
            sf, mu = get("sf"), get("mu")
            if "rel" in procs[k]:
                r = procs[k]["rel"]; mu = mu * (x[idx[("mu", r)]] if ("mu", r) in idx else float(procs[r].get("mu", 1.0)))
            np_, nf_ = tp.sum(), tf.sum()
            cp = mu * sf
            cf = mu * max((np_ + nf_ - sf * np_) / nf_, 0.0) if nf_ > 0 else 0.0
            part = np.concatenate([cp * tp, cf * tf])
            exp += part
            var += np.concatenate([cp**2 * V[k][0], cf**2 * V[k][1]])
            parts[k] = part
        return (exp, var, parts) if split else (exp, var)

    def nll2(x):
        e, v = model(x)
        return float(np.sum(_bb_lite(d, e, v)) + sum(((x[i] - m) / s) ** 2 for i, (m, s) in cons.items()))

    m = Minuit(nll2, np.array(start), name=[f"{q}_{k if q != 'nu' else systs[k]['name']}" for q, k in par])
    m.errordef = 1.0
    m.strategy = 1
    for i, (q, k) in enumerate(par):
        m.limits[i] = (0, 10) if q != "nu" else (-5, 5)
        if q == "sf" and T0[k][0].sum() > 0:
            m.limits[i] = (0, max((T0[k][0].sum() + T0[k][1].sum()) / T0[k][0].sum(), 1.001))   # efficiency <= 1
        m.errors[i] = 0.05 if q != "nu" else 0.3
    # Several starts, yields first and nuisances second; the best is kept and the chi2 spread between starts is returned.
    isf = [i for i, (q, _) in enumerate(par) if q == "sf" and i not in cons]
    tries = []
    for s0 in (1.0, 0.8, 1.15):
        m.values = start
        for i in isf: m.values[i] = min(s0, 0.98 * m.limits[i][1])
        for i in range(len(par)): m.errors[i] = 0.05 if par[i][0] != "nu" else 0.3; m.fixed[i] = i in cons
        m.migrad()
        for i in range(len(par)): m.fixed[i] = False
        m.migrad()
        if not m.valid: m.simplex(); m.migrad()
        tries.append((float(m.fval), np.array(m.values)))
    tries.sort(key=lambda t: t[0])
    m.values = tries[0][1]
    for m.strategy in (1, 2, 2):         # the profiled MC-statistics factors make the edm criterion noisy: retry with the careful strategy
        m.migrad()
        if m.valid: break
    m.hesse()
    if not m.valid and tries[-1][0] - tries[0][0] < 0.1:
        # All starts reach one minimum but the edm test stays noisy: restart there with small steps, and accept only if the minimum has not moved.
        keep, f0 = (np.array(m.values), np.array(m.errors)), float(m.fval)
        m.errors = 0.1 * keep[1]; m.strategy = 0; m.migrad(); m.strategy = 1; m.hesse()
        if not m.valid or abs(m.fval - f0) > 0.01: m.values, m.errors = keep; m.strategy = 2; m.migrad(); m.hesse()
    best, err = np.array(m.values), np.array(m.errors)
    conv = bool(m.valid)
    chi2 = float(m.fval)
    # Statistical error: the data fluctuate, everything is refitted. Linear response of the fit: d par = C G (d - m)/V with C the full covariance (priors included),
    # G = dm/dpar and V = data + MC-statistics variance per bin, so var = C G V^-1 diag(m) V^-1 G^T C. Priors and MC statistics do not add to it.
    stat = err.copy()
    if m.covariance is not None:
        e0, v0 = model(best); G = []
        for i in range(len(par)):
            a, b = best.copy(), best.copy(); a[i] += 1e-3; b[i] -= 1e-3; G.append((model(a)[0] - model(b)[0]) / 2e-3)
        stat = np.minimum(np.sqrt(np.sum((np.array(m.covariance) @ (np.array(G) / np.maximum(e0 + v0, 1e-9))) ** 2 * e0, axis=1)), err)
    out = lambda q: {k: (float(best[i]), float(err[i]), float(stat[i])) for i, (qq, k) in enumerate(par) if qq == q}
    nfree = sum(1 for i in range(len(par)) if i not in cons)
    at_limit = [m.parameters[i] for i in range(len(par))
                if min(best[i] - m.limits[i][0], m.limits[i][1] - best[i]) < 0.01 * max(err[i], 1e-6)]
    ndf = int(np.sum(d > 0)) - nfree
    pval = float(chi2_dist.sf(chi2, ndf)) if ndf > 0 else 1.0

    def scan(i, v, x0=[best]):
        """-2lnL at parameter i = v, minimised over the others."""
        x = x0[0].copy(); x[i] = v; q = Minuit(nll2, x, name=m.parameters); q.errordef = 1.0; q.strategy = 1
        for j in range(len(par)): q.limits[j] = m.limits[j]; q.errors[j] = min(max(err[j], 1e-3), 0.3)
        q.fixed[i] = True; q.migrad()
        if not q.valid: q.simplex(); q.migrad()
        x0[0] = np.array(q.values); return float(q.fval)

    limits, zero = {}, False
    for i in isf:
        top = m.limits[i][1]
        if T0[par[i][1]][0].sum() <= 0: continue
        zero |= best[i] < 1e-3
        dq = scan(i, top) - chi2
        if top - best[i] >= 0.5 * err[i] and dq >= 0.25: continue
        low = {}
        for n, q in (("lower68", Q68), ("lower95", Q95)):
            seen = {}                    # a repeated scan starts elsewhere and can return another value: keep each one, so that the bracket of brentq stays valid

            def g(v):
                if v not in seen: seen[v] = scan(i, v) - chi2 - q
                return seen[v]
            lo = best[i]; step = 0.02
            while lo > 0 and g(lo) < 0: lo = max(lo - step, 0.0); step *= 1.6
            low[n] = 0.0 if lo <= 0 else float(brentq(g, lo, best[i], xtol=1e-3)) if g(best[i]) < 0 else float(lo)
        limits[par[i][1]] = dict(low, dq_limit=float(dq))
    status = "not-converged" if not conv else "bad-fit" if pval <= P_MIN else "at-zero" if zero else "one-sided" if limits else "poor-fit" if pval <= P_POOR else "ok"
    sf = {k: (v[0], None, None) if k in limits else v for k, v in out("sf").items()}      # minuit errors at a limit mean nothing
    return dict(sf=sf, mu=out("mu"), pulls={systs[k]["name"]: v for k, v in out("nu").items()}, chi2=chi2,
                ndf=ndf, pvalue=pval, status=status, valid=status in VALID, poor_fit=P_MIN < pval <= P_POOR, one_sided=bool(limits), limits=limits,
                start_spread=float(tries[-1][0] - tries[0][0]), at_limit=at_limit, minuit=m, model=lambda split=True: model(best, split))


def describe(r, name):
    """Text for one fit: SF or limit, chi2, p-value and status, the same in all scripts."""
    v, e, st = r["sf"][name]; t = f"SF {v:.3f} " + ("(no error: one-sided)" if e is None else f"+- {e:.3f} (stat {st:.3f})") + f" chi2/ndf {r['chi2']:.0f}/{r['ndf']} p {r['pvalue']:.3f} status {r['status']}" + (" (poor fit)" if r["poor_fit"] and r["status"] == "one-sided" else "")
    if name in r["limits"]: t += f" LOWER68 {r['limits'][name]['lower68']:.3f} LOWER95 {r['limits'][name]['lower95']:.3f}"
    return t


def exit_code(statuses):
    """1 if any fit is bad, else 3 if a bin has only a limit or was refused, else 0 (poor fits count as measured). Prints the counts.
    The code describes the worst bin: the other bins of the file can be fine, so read the status of each bin."""
    n = {k: sum(s == k for s in statuses) for k in (*BAD, "poor-fit", "one-sided", "refused")}
    print("BAD_FITS=" + str(sum(n[k] for k in BAD)) + f"\nPOOR_FITS={n['poor-fit']}\nONE_SIDED={n['one-sided']}\nREFUSED={n['refused']}")
    return 1 if any(n[k] for k in BAD) else 3 if n["one-sided"] or n["refused"] else 0


def _toy_problem(rng, sf_true=(0.92, 1.05), n_mc=40000, eff_true=(0.65, 0.55)):
    """W-like and top-like peaks on a falling background, 65-210 GeV; MC histograms with their own fluctuations."""
    edges = np.linspace(50, 220, 35)
    def gen(kind, n):
        if kind == "W": return rng.normal(84, 9, n)
        if kind == "top": return rng.normal(174, 14, n)
        return 40 + rng.exponential(60, n)
    truth, procs, exp_p, exp_f = {}, {}, 0, 0
    for k, y, eff, sf in (("W", 6000, eff_true[0], sf_true[0]), ("top", 2500, eff_true[1], sf_true[1]), ("other", 9000, 0.06, 1.0)):
        big_p, big_f = (np.histogram(gen(k, 400000), edges)[0] / 400000 for _ in range(2))
        exp_p, exp_f = exp_p + y * eff * sf * big_p, exp_f + y * (1 - eff * sf) * big_f
        npm = rng.binomial(n_mc, eff); w = y / n_mc
        hp, hf = np.histogram(gen(k, npm), edges)[0], np.histogram(gen(k, n_mc - npm), edges)[0]
        procs[k] = dict(p=hp * w, f=hf * w, vp=hp * w * w, vf=hf * w * w, sf="float" if k != "other" else 1.0, mu="float")
        if k == "other": procs[k]["sf"] = (1.0, 0.2)
        truth[k] = sf
    return procs, exp_p, exp_f, truth


def selftest(n_toys, seed=1):
    rng = np.random.default_rng(seed)
    res = {"W": [], "top": []}; conv = lowp = side = 0; gof = []
    for _ in range(n_toys):
        procs, ep, ef, truth = _toy_problem(rng)
        r = fit(rng.poisson(ep), rng.poisson(ef), procs)
        conv += r["status"] == "not-converged"; lowp += r["status"] == "bad-fit"; side += r["one_sided"]
        if not r["valid"]: continue
        gof.append(r["chi2"] / r["ndf"])
        for k in res: res[k].append((r["sf"][k][0] - truth[k], r["sf"][k][1]))
    # the p-value cut rejects 1% of good fits by construction
    ok = conv <= 0.02 * n_toys and lowp <= P_MIN * n_toys + 3 * np.sqrt(P_MIN * n_toys) and side <= 0.02 * n_toys
    print(f"TOYS={n_toys}\nNOT_CONVERGED={conv}\nLOW_PVALUE={lowp}\nONE_SIDED={side}\nMEAN_CHI2_NDF={np.mean(gof):.2f}")
    for k, v in res.items():
        v = np.array(v); pull = v[:, 0] / v[:, 1]; se = 1 / np.sqrt(len(pull))
        print(f"{k}: SF_TRUE={truth[k]} BIAS={v[:, 0].mean():+.4f} MEAN_ERR={v[:, 1].mean():.4f} PULL_MEAN={pull.mean():+.2f}+-{se:.2f} "
              f"PULL_RMS={pull.std():.2f} COVERAGE68={np.mean(abs(pull) < 1):.2f}")
        ok &= abs(pull.mean()) < 0.2 + 3 * se and 0.8 < pull.std() < 1.2
    # one-sided case: efficiency 0.97 in simulation and 1 in data, so the fit must not be called valid and the limits must hold
    n1 = max(n_toys // 2, 20); c68 = c95 = flag = 0; true = 1 / 0.97
    for _ in range(n1):
        procs, ep, ef, _ = _toy_problem(rng, sf_true=(true, 1.05), eff_true=(0.97, 0.55))
        r = fit(rng.poisson(ep), rng.poisson(ef), procs)
        if "W" in r["limits"]: flag += 1; c68 += r["limits"]["W"]["lower68"] <= true; c95 += r["limits"]["W"]["lower95"] <= true
    print(f"ONE_SIDED_CASE: TOYS={n1} FLAGGED={flag} LOWER68_HOLDS={c68 / max(flag, 1):.2f} LOWER95_HOLDS={c95 / max(flag, 1):.2f}")
    # flagged if the fit lands less than half an error below the limit: P(z > -0.5) = 0.69, tested at 3 sigma
    ok &= flag >= 0.69 * n1 - 3 * np.sqrt(0.214 * n1) and c68 >= 0.68 * flag - 3 * np.sqrt(0.22 * flag) and c95 >= 0.95 * flag - 3 * np.sqrt(0.05 * flag)
    # constrained yield ratio, weakly separated classes: err_stat must be the spread of the SF when only the data fluctuate
    edges = np.linspace(0, 14, 15); h = lambda t: -np.diff(np.exp(-edges / t)); b, l = 10000 * h(2.0), 8000 * h(4.5)
    pr = {"b": dict(p=0.75 * b, f=0.25 * b, sf="float", mu="float"), "light": dict(p=0.15 * l, f=0.85 * l, sf=(1.0, 0.1), mu=(1.0, 0.2), rel="b")}
    n2 = max(2 * n_toys, 100); v = [fit(rng.poisson(0.9 * 0.75 * b + 0.15 * l), rng.poisson(0.325 * b + 0.85 * l), pr)["sf"]["b"] for _ in range(n2)]
    rms = np.std([x[0] for x in v], ddof=1); st = np.mean([x[2] for x in v if x[2] is not None]); q = st / rms
    print(f"YIELD_RATIO_CASE: TOYS={n2} RMS={rms:.4f} MEAN_ERR_STAT={st:.4f} RATIO={q:.2f} MEAN_ERR={np.mean([x[1] for x in v if x[1] is not None]):.4f}")
    ok &= abs(q - 1) < 0.15 + 3 / np.sqrt(2 * n2)
    # closure rule on made-up halves: a clear bias below the fit error is "biased", above it, or with an unusable half, "fail"
    mk = lambda pt, d, status="ok": [dict(pt=pt, mode="score", injected=0.9, sf=0.9 + d + x, err=0.05, status=status if i == 0 else "ok") for i, x in enumerate((-.01, .01, -.01, .01))]
    c = closure_summary(mk([1, 2], 0) + mk([2, 3], -0.03) + mk([3, 4], -0.06) + mk([4, 5], 0, "one-sided")); good = [b["verdict"] for b in c] == ["pass", "biased", "fail", "fail"]
    print(f"CLOSURE_RULE={'PASS' if good else 'FAIL'}"); ok &= good
    # score shift: the moved yield is exact, also with negative weights, and the right jets move
    sc = rng.random(5000); w = np.where(rng.random(5000) < 0.1, -1.0, 1.0); p = sc > 0.4; good = True
    for x in (0.8, 1.2):
        s = score_shift(sc, w, p, x); moved = s != p; good &= np.isclose((w * s).sum(), x * w[p].sum())
        good &= sc[moved].max() < np.quantile(sc, 0.65) if x < 1 else sc[moved].min() > 0.2
    print(f"SCORE_SHIFT={'PASS' if good else 'FAIL'}"); ok &= bool(good)
    print(f"SELFTEST={'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true"); ap.add_argument("--toys", type=int, default=200); ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    if not a.selftest: ap.error("this file is a library; run it with --selftest, or import fit()")
    sys.exit(selftest(a.toys, a.seed))
