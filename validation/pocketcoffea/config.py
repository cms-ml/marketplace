import os
import cloudpickle
from pocket_coffea.utils.configurator import Configurator
from pocket_coffea.lib.cut_functions import get_nPVgood, goldenJson, eventFlags, get_HLTsel
from pocket_coffea.parameters.cuts import passthrough
from pocket_coffea.parameters.histograms import HistConf, Axis, count_hist
from pocket_coffea.lib.weights.common import common_weights
from pocket_coffea.parameters import defaults

import workflow
import custom_cut_functions
from workflow import ZmumuProcessor
from custom_cut_functions import dimuon_presel, zwindow_cut

cloudpickle.register_pickle_by_value(workflow)
cloudpickle.register_pickle_by_value(custom_cut_functions)

localdir = os.path.dirname(os.path.abspath(__file__))

default_parameters = defaults.get_default_parameters()
defaults.register_configuration_dir("config_dir", localdir + "/params")
parameters = defaults.merge_parameters_from_files(
    default_parameters,
    f"{localdir}/params/object_preselection.yaml",
    f"{localdir}/params/triggers.yaml",
    f"{localdir}/params/plotting.yaml",
    update=True,
)

cfg = Configurator(
    parameters=parameters,
    datasets={
        "jsons": [f"{localdir}/datasets/DATA_SingleMuon.json", f"{localdir}/datasets/DYJetsToLL.json"],
        "filter": {"samples": ["DATA_SingleMuon", "DYJetsToLL"], "samples_exclude": [], "year": ["2016_PostVFP"]},
    },
    workflow=ZmumuProcessor,
    skim=[get_nPVgood(1), eventFlags, goldenJson, get_HLTsel()],
    preselections=[dimuon_presel],
    categories={
        "baseline": [passthrough],
        "zwindow": [zwindow_cut],
    },
    weights_classes=common_weights,
    weights={
        "common": {
            "inclusive": ["genWeight", "lumi", "XS", "pileup", "sf_mu_id", "sf_mu_iso"],
            "bycategory": {},
        },
        "bysample": {},
    },
    calibrators=[],
    variations={
        "weights": {"common": {"inclusive": ["pileup", "sf_mu_id", "sf_mu_iso"], "bycategory": {}}, "bysample": {}},
    },
    variables={
        "mll": HistConf([Axis(coll="ll", field="mass", bins=60, start=60, stop=120, label=r"$m_{\mu\mu}$ [GeV]")]),
        "MuonGood_pt_1": HistConf([Axis(coll="MuonGood", field="pt", pos=0, bins=50, start=0, stop=200,
                                        label=r"Leading muon $p_T$ [GeV]")]),
        **count_hist(coll="MuonGood", bins=5, start=0, stop=5),
    },
    columns={},
)
