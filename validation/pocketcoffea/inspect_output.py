"""Print cutflow, histogram sums and variations of a PocketCoffea output."""
import sys
from coffea.util import load

o = load(sys.argv[1])
for k in ["initial", "skim", "presel", "baseline", "zwindow"]:
    print(k, o["cutflow"].get(k))
print("sum_genweights", o["sum_genweights"])
for h, bys in o["variables"].items():
    for s, byd in bys.items():
        for d, hh in byd.items():
            names = [a.name for a in hh.axes]
            sel = {"variation": "nominal"} if "variation" in names else {}  # data: no variation axis
            print(h, s, d, names, list(hh.axes["variation"]) if sel else None,
                  {c: float(hh[{"cat": c, **sel}].sum(flow=True).value) for c in hh.axes["cat"]})
