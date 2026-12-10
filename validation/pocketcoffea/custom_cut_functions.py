import awkward as ak
from pocket_coffea.lib.cut_definition import Cut


def dimuon_os(events, params, **kwargs):
    mu = ak.pad_none(events.MuonGood, 2)
    return ak.fill_none(
        (events.nMuonGood == 2)
        & (mu[:, 0].pt > params["pt_leading"])
        & (mu[:, 0].charge * mu[:, 1].charge < 0),
        False,
    )


dimuon_presel = Cut(name="dimuon_OS", params={"pt_leading": 26.0}, function=dimuon_os)


def mll_window(events, params, **kwargs):
    return (events.ll.mass > params["low"]) & (events.ll.mass < params["high"])


zwindow_cut = Cut(name="zwindow", params={"low": 81.0, "high": 101.0}, function=mll_window)
