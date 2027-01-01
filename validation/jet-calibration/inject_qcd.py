"""b closure with the left-out QCD put back into the pseudo-data only, with a smooth shape (same QCD samples, no b-tag requirement).
inject_qcd.py PASS_FRACTION <btag_ttbar_sf.py options, with --closure X and a split (--split-seeds 1-8, or --closure-split odd|even|random)>
PASS_FRACTION: share of the injected events with a tagged probe (0 = no injection, the reference). The injected yield is the one btag_ttbar_sf.py left out of
its templates (its DROPPED_YIELD, at the luminosity of the closure); a number after PASS_FRACTION replaces it (events at the full luminosity)."""
import sys,glob,os,numpy as np
if len(sys.argv)<3 or sys.argv[1] in("-h","--help"): sys.exit(__doc__)
if not {"--split-seeds","--closure-split"}&set(sys.argv): sys.exit("needs a split closure: the injected events must not enter the templates")
H=os.path.dirname(os.path.abspath(__file__)); K=H+"/../../plugins/jet-calibration/skills/"; SK=sys.argv[sys.argv.index("--skims")+1]; sys.path[:0]=[K+"btag-sf-ttbar/scripts",K+"jet-tagging-sf/scripts"]
import skim_io as S, btag_ttbar_sf as B
fp,Y=float(sys.argv[1]),None; rest=sys.argv[2:]
if not rest[0].startswith("-"): Y=float(rest.pop(0))
sys.argv=sys.argv[:1]+rest; load0,split0=S.load,S.split_half; wp=sys.argv[sys.argv.index("--wp")+1] if "--wp" in sys.argv else "M"; N=[0]
def load(*a,**k):
    data,mc,info=load0(*a,**k); y=Y if Y is not None else sum(v["yield_"] for v in info["dropped"].values())
    if not fp: return data,mc,info
    # every event gets the same weight (cross sections ignored): the aim is a smooth shape, not the exact QCD mixture
    q,_,_=S._cat(sorted(f for s in ("qcdmu_80","qcdmu_120","qcdmu_170") for f in glob.glob(f"{SK}/output_{s}_*.npz")),reduce=lambda d,n,m: B.reduce(d,n,m,need_tag=False))
    q={x:v[q["tag_nom"]] for x,v in q.items()}; n=N[0]=len(q["event"]); ps=q["disc_nom"]>B.WP[wp]
    q["w"]=np.ones(n)
    for c,fr in ((ps,fp),(~ps,1-fp)): q["w"][c]*=fr*y/c.sum()/2          # the pseudo-data half gets a factor 2 in the split
    q["fl_nom"]=np.zeros(n,np.int8); q["proc"]=np.full(n,"qcd_inj")
    print(f"INJECTED_EVENTS={n} PROBE_PASS={ps.sum()} YIELD={y:.0f}",flush=True); mc=dict(mc)
    for x in mc:
        v=q[x] if x in q else np.ones(n) if x.startswith("w_") else np.zeros((n,)+mc[x].shape[1:])
        mc[x]=np.concatenate([mc[x],v if x=="proc" else v.astype(mc[x].dtype)])
    return data,mc,info
def split(event,*a,**k):
    """The injected events, the last ones, always belong to the pseudo-data; the other events are split as without injection."""
    m=split0(event,*a,**k)
    if N[0]: m=m.copy(); m[-N[0]:]=True
    return m
S.load,S.split_half=load,split
if __name__=="__main__": sys.exit(B.main())
