"""Load the muon + jets skims (validation/jet-calibration/condor/skim.py) with all event weights. Import only.

load(dir, samples_json, golden, lumi_csv, ...) -> (data, mc, info): dicts of flat/padded numpy arrays. mc has 'w' (nominal weight,
normalised to the luminosity of the processed certified data), 'proc' (sample name) and w_<syst>_<up|down> relative weights.
load(with_data=False): only the luminosity is taken from the data skims, no data event is read (data is None): use it for closures.
load(era="G"): only the data files of that run era, and its luminosity. The simulation and its pileup weights stay those of the full period (2016 postVFP).
load(reduce=f): f(d, name, is_mc) -> (mask, columns) turns the padded jets of one file into the few columns a measurement needs.
load(cache=FILE): result stored in FILE and read back while the skims, the options and the calling script are unchanged.
split_half(): which events make the pseudo-data of a closure on independent events.
"""
import glob
import hashlib
import json
import os
import re
import sys
import zlib

import numpy as np

POG = "/cvmfs/cms.cern.ch/rsync/cms-nanoAOD/jsonpog-integration/POG"
ERA = "2016postVFP_UL"
WCOLS = {"run", "genWeight", "Pileup_nTrueInt", "L1PreFiringWeight_Nom", "L1PreFiringWeight_Up", "L1PreFiringWeight_Dn", "psw", "scw", "gentop_pt", "mu_pt", "mu_eta"}


def golden_keys(path):
    j = json.load(open(path))
    return np.unique(np.concatenate([int(r) * 100000 + np.arange(a, b + 1, dtype=np.int64) for r, v in j.items() for a, b in v]))


def recorded_lumi_fb(csv_path, keys):
    """Recorded luminosity (/fb) of run*100000+ls keys from the Open Data brilcalc CSV (pp_2016lumibyls.csv)."""
    k, rec = [], []
    for line in open(csv_path):
        if line.startswith("#"):
            continue
        c = line.strip().split(",")
        k.append(int(c[0].split(":")[0]) * 100000 + int(c[1].split(":")[0])); rec.append(float(c[6]))
    return float(np.array(rec)[np.isin(np.array(k, dtype=np.int64), keys)].sum())


def _cat(files, keep=None, columns=None, golden=None, ht_max=None, reduce=None):
    """Concatenate skim files, filtering each one as it is read (the full tt sample does not fit in memory unfiltered)."""
    parts, ls, sumw = [], [], 0.0
    for f in files:
        with np.load(f) as z:
            info = json.loads(str(z["info"])); sumw += info["sumw"]
            if "ls" in z.files: ls.append(z["ls"])
            if "run" not in z.files: continue
            d = {k: z[k] for k in z.files if k not in ("info", "ls")}
        m = np.ones(len(d["run"]), bool)
        if golden is not None: m &= np.isin(d["run"].astype(np.int64) * 100000 + d["luminosityBlock"], golden)
        if ht_max is not None: m &= d["LHE_HT"] < ht_max
        if keep: m &= keep(d)
        if reduce:
            d = {k: v[m] for k, v in d.items()}; k2, cols = reduce(d, os.path.basename(f), "genWeight" in d)
            parts.append({**{k: d[k][k2] for k in (WCOLS | {"event"}) if k in d}, **cols}); continue
        # with a column list only the 5 leading AK4 jets are kept (keep() has already seen all 8)
        parts.append({k: (v[m][:, :5] if columns and k.startswith("j_") else v[m]) for k, v in d.items() if columns is None or k in columns or k in WCOLS})
    return ({k: np.concatenate([p[k] for p in parts]) for k in parts[0]} if parts else None), ls, sumw


def _corr(rel, name):
    import correctionlib
    return correctionlib.CorrectionSet.from_file(f"{POG}/{rel}.json.gz")[name]


def add_weights(d):
    """Pileup, L1 prefiring, muon ID x iso x trigger SF, and relative weights of their variations and of ISR/FSR/scales."""
    pu = _corr(f"LUM/{ERA}/puWeights", "Collisions16_UltraLegacy_goldenJSON")
    n = np.clip(d["Pileup_nTrueInt"].astype(float), 0, 98.9)
    p0, pu_, pd_ = (pu.evaluate(n, x) for x in ("nominal", "up", "down"))
    eta, pt = np.abs(d["mu_eta"]).astype(float), np.clip(d["mu_pt"].astype(float), 26.01, None)
    mu0, muu = 1.0, 0.0
    for c in ("NUM_TightID_DEN_TrackerMuons", "NUM_TightRelIso_DEN_TightIDandIPCut", "NUM_IsoMu24_or_IsoTkMu24_DEN_CutBasedIdTight_and_PFIsoTight"):
        s = _corr(f"MUO/{ERA}/muon_Z", c)
        a, b = s.evaluate(eta, pt, "nominal"), s.evaluate(eta, pt, "systup")
        mu0 = mu0 * a; muu = muu + (b / a - 1) ** 2
    muu = np.sqrt(muu); l1 = d["L1PreFiringWeight_Nom"].astype(float)
    # top pT reweighting of tt (data / Powheg+Pythia8, TOP PAG: exp(0.0615 - 0.0005 pT) per top); variation = not applied / applied twice
    t = np.asarray(d["gentop_pt"], float); tt = (t[:, 0] > 0) & (t[:, 1] > 0)
    tw = np.where(tt, np.exp(0.0615 - 0.00025 * np.minimum(t, 500).sum(1)), 1.0)
    d["w"] = np.asarray(d["genWeight"], float) * p0 * mu0 * l1 * tw; d["w_toppt_up"], d["w_toppt_down"] = tw, 1 / tw
    r = lambda x: np.clip(np.where(np.isfinite(x), x, 1.0), 0, 10)
    safe = np.where(p0 > 0, p0, 1)
    d["w_pileup_up"], d["w_pileup_down"] = r(pu_ / safe), r(pd_ / safe)
    d["w_muon_up"], d["w_muon_down"] = 1 + muu, 1 - muu
    d["w_prefire_up"], d["w_prefire_down"] = r(d["L1PreFiringWeight_Up"] / l1), r(d["L1PreFiringWeight_Dn"] / l1)
    # PSWeight order in NanoAODv9 (branch title): 0 ISR=2 FSR=1; 1 ISR=1 FSR=2; 2 ISR=0.5 FSR=1; 3 ISR=1 FSR=0.5
    for i, k in enumerate(("isr_up", "fsr_up", "isr_down", "fsr_down")): d[f"w_{k}"] = r(d["psw"][:, i].astype(float))
    d["w_qcdscale_up"], d["w_qcdscale_down"] = r(d["scw"][:, -1].astype(float)), r(d["scw"][:, 0].astype(float))


def seed_of(name):
    """Fixed random seed of a skim file, so that smearing does not depend on the order in which files are read."""
    return zlib.crc32(name.encode())


def split_half(event, split, seed=1):
    """Mask of the pseudo-data half: 'odd' or 'even' event numbers, or 'random' halves that depend on the seed."""
    return np.random.default_rng(seed).random(len(event)) < 0.5 if split == "random" else event % 2 == (split == "odd")


def _key(path, inputs, options):
    """Hash of everything the result of load() depends on: skims (name, size, time), small inputs, scripts and options."""
    h = hashlib.sha256(json.dumps(options, sort_keys=True).encode())
    for f in sorted(glob.glob(os.path.join(path, "*.npz"))): t = os.stat(f); h.update(f"{os.path.abspath(f)} {t.st_size} {t.st_mtime_ns}".encode())
    for f in [__file__, *inputs]: h.update(hashlib.sha256(open(f, "rb").read()).digest())
    return h.hexdigest()


def _cached(cache, key):
    if not cache or not os.path.exists(cache): return None
    with np.load(cache) as z:
        if str(z["key"]) != key: print(f"CACHE_OUTDATED={cache}", file=sys.stderr); return None
        mc = {k[3:]: z[k] for k in z.files if k.startswith("mc_")}; data = {k[5:]: z[k] for k in z.files if k.startswith("data_")}
        return data or None, mc, json.loads(str(z["info"]))


def load(path, samples_json, golden, lumi_csv, keep=None, columns=None, max_weight=20., reduce=None, with_data=True, cache=None, script=None, options=None, era=None):
    """See the top of the file. script and options (JSON-serialisable) of the caller belong to the key of the cache."""
    key = _key(path, [samples_json, golden, lumi_csv] + ([script] if script else []), [with_data, max_weight, options, era]) if cache else ""
    r = _cached(cache, key)
    if r is None:
        r = _load(path, samples_json, golden, lumi_csv, keep, columns, max_weight, reduce, with_data, era)
        if cache:
            tmp = f"{cache}.{os.getpid()}.npz"
            np.savez(tmp, key=key, info=json.dumps(r[2]), **{"mc_" + k: v for k, v in r[1].items()}, **{"data_" + k: v for k, v in (r[0] or {}).items()})
            os.replace(tmp, cache)
    return r


def _load(path, samples_json, golden, lumi_csv, keep, columns, max_weight, reduce, with_data, era=None):
    """keep(d) -> bool mask, applied file by file; columns: names to keep (weights are always kept).
    A sample with a selected event above max_weight has too few events for a template: it is left out and its yield is reported in info["dropped"]."""
    xs = {k: v for k, v in json.load(open(samples_json)).items() if v.get("use", True)}
    files = {}
    for f in sorted(glob.glob(os.path.join(path, "*.npz"))):
        s = re.sub(r"_\d+$", "", re.sub(r"^output_", "", os.path.basename(f)[:-4]))
        if s in xs: files.setdefault(s, []).append(f)
    data, ls = [], []
    gk = golden_keys(golden)
    for s in [x for x in files if x.startswith("data") and (era is None or x == f"data_{era}")]:
        if with_data: d, l, _ = _cat(files[s], keep, columns, golden=gk, reduce=reduce); ls += l; data.append(d)
        else:
            for f in files[s]:
                with np.load(f) as z: ls.append(z["ls"])
    if not ls: raise SystemExit(f"no data skims{f' of era {era}' if era else ''} in {path}")
    lumi = recorded_lumi_fb(lumi_csv, np.intersect1d(np.unique(np.concatenate(ls)), gk))
    data = {k: np.concatenate([d[k] for d in data]) for k in data[0]} if with_data else None
    mc, used, dropped, skipped = [], {}, {}, []
    for s in [x for x in files if not x.startswith("data")]:
        if "xsec_pb" not in xs[s]: skipped.append(s); continue
        d, _, sumw = _cat(files[s], keep, columns, ht_max=xs[s].get("lhe_ht_max"), reduce=reduce)
        if d is None or len(d["run"]) == 0: continue
        add_weights(d)
        for k in ("psw", "scw", "genWeight"): d.pop(k)
        for k in d:
            if k.startswith("w_"): d[k] = d[k].astype(np.float32)
        d["w"] = d["w"] * xs[s]["xsec_pb"] * lumi * 1000 / sumw
        aw = np.abs(d["w"]); s_info = dict(n=int(len(aw)), yield_=float(d["w"].sum()), max_weight=float(aw.max()), files=len(files[s]))
        if aw.max() > max_weight:
            dropped[s] = s_info
            print(f"WARNING: {s} left out of the templates: {len(aw)} events, yield {s_info['yield_']:.0f}, weights up to {aw.max():.0f}", file=sys.stderr); continue
        used[s] = s_info; d["proc"] = np.full(len(d["w"]), s); mc.append(d)
    keys = set.intersection(*(set(d) for d in mc))
    mc = {k: np.concatenate([d[k] for d in mc]) for k in keys}
    return data, mc, dict(lumi_fb=lumi, samples=used, dropped=dropped, missing=sorted(set(xs) - set(files)), no_xsec=skipped)
