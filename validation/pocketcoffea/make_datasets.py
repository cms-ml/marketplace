"""Write the hand-made fileset JSONs (no DAS); event counts read with uproot."""
import json
import os
import uproot

here = os.path.dirname(os.path.abspath(__file__))
D = "root://eospublic.cern.ch//eos/opendata/cms/Run2016G/SingleMuon/NANOAOD/UL2016_MiniAODv2_NanoAODv9-v1/130000/"
M = ("root://eospublic.cern.ch//eos/opendata/cms/mc/RunIISummer20UL16NanoAODv9/"
     "DYJetsToLL_M-50_TuneCP5_13TeV-amcatnloFXFX-pythia8/NANOAODSIM/106X_mcRun2_asymptotic_v17-v1/30000/")
inputs = {
    "DATA_SingleMuon_2016_PostVFP_EraG": dict(
        files=[D + f for f in ["0A4230E2-0C75-604D-890F-A4CE5E5C164E.root",
                               "A3279183-BDA6-F44C-8EF3-C063BC598B68.root",
                               "C760C7A6-E4AB-E447-93BB-1EAD0177DB41.root"]],
        metadata=dict(sample="DATA_SingleMuon", year="2016_PostVFP", isMC="False",  # string: Configurator compares with "True"
                      primaryDataset="SingleMuon", era="G"), out="DATA_SingleMuon.json"),
    "DYJetsToLL_M-50_2016_PostVFP": dict(
        files=[M + f for f in ["6C3CD8A5-A288-724E-BF9F-BAAC46A4C139.root",
                               "18DA8B20-842D-0741-BAFB-1A1C7C522921.root",
                               "A2058F3B-C2A2-4E43-B963-6C5A4DC8084B.root"]],
        metadata=dict(sample="DYJetsToLL", year="2016_PostVFP", isMC="True", xsec=6077.22),
        out="DYJetsToLL.json"),
}
for name, d in inputs.items():
    nev = 0
    for f in d["files"]:
        with uproot.open(f, timeout=300) as r:
            n = r["Events"].num_entries
        print(name, f.split("/")[-1], n)
        nev += n
    md = dict(d["metadata"], nevents=nev, size=0)  # "dataset" is reserved by coffea
    with open(os.path.join(here, "datasets", d["out"]), "w") as fp:
        json.dump({name: {"files": d["files"], "metadata": md}}, fp, indent=2)
