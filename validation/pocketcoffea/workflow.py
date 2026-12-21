import awkward as ak
from pocket_coffea.workflows.base import BaseProcessorABC
from pocket_coffea.utils.configurator import Configurator
from pocket_coffea.lib.objects import lepton_selection, get_dilepton


class ZmumuProcessor(BaseProcessorABC):
    def __init__(self, cfg: Configurator):
        super().__init__(cfg)

    def apply_object_preselection(self, variation):
        muons = lepton_selection(self.events, "Muon", self.params)
        self.events["MuonGood"] = muons[ak.argsort(muons.pt, ascending=False)]

    def count_objects(self, variation):
        self.events["nMuonGood"] = ak.num(self.events.MuonGood)

    def define_common_variables_before_presel(self, variation):
        # dimuon from the two leading good muons (zeros if fewer than 2)
        self.events["ll"] = get_dilepton(None, self.events.MuonGood)
