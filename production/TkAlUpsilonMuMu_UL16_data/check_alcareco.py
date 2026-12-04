"""FWLite check of a TkAlUpsilonMuMu ALCARECO (CMSSW_10_6, python2).

usage (el7 container, 10_6 environment):
    python upsilon_alcareco_check.py OUT.json [--mc] files...

Prints the evidence next to every verdict (notes/upsilon_alcareco_plan.md S9).
"""
import sys, json, math
import ROOT
ROOT.gROOT.SetBatch(True)
ROOT.gSystem.Load("libFWCoreFWLite.so"); ROOT.FWLiteEnabler.enable()
ROOT.gSystem.Load("libDataFormatsFWLite.so")
from DataFormats.FWLite import Events, Handle

args = sys.argv[1:]
out = args.pop(0)
isMC = "--mc" in args
files = [a for a in args if a != "--mc"]

S = "ALCARECOTkAlUpsilonMuMu"
H = {
    "tracks": (Handle("std::vector<reco::Track>"), (S,)),
    "cands": (Handle("std::vector<reco::VertexCompositeCandidate>"), (S + "Resonances",)),
    "muons": (Handle("std::vector<reco::Muon>"), (S + "Muons",)),
    "t2mu": (Handle("edm::Association<std::vector<reco::Muon> >"), (S + "Muons", "trackToMuon")),
    "globalTracks": (Handle("std::vector<reco::Track>"), (S + "Muons", "global")),
    "dedx": (Handle("edm::ValueMap<float>"), (S + "DeDxHarmonic2",)),
    "dedxPix": (Handle("edm::ValueMap<float>"), (S + "DeDxPixelHarmonic2",)),
    "dedxAll": (Handle("edm::ValueMap<float>"), (S + "DeDxAllHarmonic2",)),
    "origIdx": (Handle("edm::ValueMap<unsigned int>"), (S, "originalIndex")),
    "trig": (Handle("std::vector<pat::TriggerObjectStandAlone>"), ("slimmedPatTrigger",)),
    "trigres": (Handle("edm::TriggerResults"), ("TriggerResults", "", "HLT")),
    "l1": (Handle("BXVector<GlobalAlgBlk>"), ("gtStage2Digis",)),
    "l1mu": (Handle("BXVector<l1t::Muon>"), ("gmtStage2Digis", "Muon")),
    "bs": (Handle("reco::BeamSpot"), ("offlineBeamSpot",)),
    "pv": (Handle("std::vector<reco::Vertex>"), ("offlinePrimaryVertices",)),
}
if isMC:
    H.update({
        "pruned": (Handle("std::vector<reco::GenParticle>"), ("prunedGenParticles",)),
        "packed": (Handle("std::vector<pat::PackedGenParticle>"), ("packedGenParticles",)),
        "pu": (Handle("std::vector<PileupSummaryInfo>"), ("slimmedAddPileupInfo",)),
        "geninfo": (Handle("GenEventInfoProduct"), ("generator",)),
        "simtracks": (Handle("std::vector<SimTrack>"), ("prunedSimTruth",)),
        "simvertices": (Handle("std::vector<SimVertex>"), ("prunedSimTruth",)),
    })

UPS = (553, 100553, 200553)
MBINS = [8.5 + 0.1 * i for i in range(30)]  # 8.5-11.5, 0.1 GeV


def tightIso(mu):
    """TkAlGoodIdMuonSelector + the stock RelCombIso < 0.3, recomputed on a stored muon."""
    if not (mu.isGlobalMuon() and mu.isTrackerMuon()): return None
    gt = mu.globalTrack()
    if gt.isNull() or not gt.isAvailable(): return None
    tight = (mu.numberOfMatches() > 1 and gt.hitPattern().numberOfValidMuonHits() > 0
             and abs(mu.eta()) < 2.5 and gt.normalizedChi2() < 20.)
    iso = mu.isolationR03()
    rel = (iso.sumPt + iso.emEt + iso.hadEt) / mu.pt()
    return tight and rel < 0.3


r = dict(files=len(files), events=0, unreadable=[], has={k: 0 for k in H},
         candidates=0, os=0, ss=0, mass_hist=[0] * len(MBINS), mass_out_of_window=0,
         legs=0, legs_shallowclone=0, legs_master_in_muons=0, legs_master_track_match=0,
         legs_t2mu_agree=0, legs_tight_iso_recomputable=0, legs_tight_iso_pass=0,
         cands_both_legs_tight_iso=0, legs_track_not_stored=0,
         muons=0, muons_innertrack_stored=0, muons_global_available=0,
         tracks=0, dedx_size_ok=0, dedx_values=[0, 0.0, 0.0], dedx_events=0,
         trig_objects=0, trig_events_with_objects=0, trig_upsilon_path_objects=0,
         trig_events_upsilon_path_fired=0, l1_events_with_algblk=0, l1_events_any_final=0,
         gen_events_with_ups_mumu=0, gen_legs_matched=0, gen_legs_os=0, pu_events=0)
upsPaths = set()
for f in files:
    try:
        ev = Events(f)
        ev.size()
    except Exception as e:
        r["unreadable"].append(f)
        continue
    for e in ev:
        r["events"] += 1
        got = {}
        for k, (h, lab) in H.items():
            ok = e.getByLabel(lab, h) and h.isValid()
            got[k] = h.product() if ok else None
            r["has"][k] += int(ok)
        tr, mus, c = got["tracks"], got["muons"], got["cands"]
        if tr is not None:
            r["tracks"] += tr.size()
        # muons: inner tracks resolve into the stored tracks
        if mus is not None:
            for i in range(mus.size()):
                mu = mus.at(i); r["muons"] += 1
                it = mu.innerTrack()
                if not it.isNull() and it.isAvailable() and tr is not None and it.key() < tr.size():
                    r["muons_innertrack_stored"] += int(abs(it.pt() - tr.at(it.key()).pt()) < 1e-6)
                gt = mu.globalTrack()
                r["muons_global_available"] += int((not gt.isNull()) and gt.isAvailable())
        # dE/dx keyed on the stored tracks
        if tr is not None and got["dedx"] is not None:
            r["dedx_events"] += 1
            ok = all(got[k] is not None and got[k].size() == tr.size() for k in ("dedx", "dedxPix", "dedxAll"))
            r["dedx_size_ok"] += int(ok)
            for i in range(got["dedx"].size()):
                v = got["dedx"].get(i)
                r["dedx_values"][0] += 1; r["dedx_values"][1] += v; r["dedx_values"][2] += v * v
        # candidates and legs
        gmu = []
        if isMC and got["pruned"] is not None:
            p = got["pruned"]
            hasUps = False
            for i in range(p.size()):
                g = p.at(i)
                if abs(g.pdgId()) == 13 and g.status() == 1:
                    m = g.mother(0)
                    while m and abs(m.pdgId()) == 13: m = m.mother(0)
                    if m and abs(m.pdgId()) in UPS:
                        gmu.append(g); hasUps = True
            r["gen_events_with_ups_mumu"] += int(hasUps)
        if isMC and got["pu"] is not None:
            r["pu_events"] += 1
        if c is not None:
            for i in range(c.size()):
                b = c.at(i); r["candidates"] += 1
                m = b.mass()
                if m < 8.5 or m > 11.4: r["mass_out_of_window"] += 1
                bi = int((m - 8.5) / 0.1)
                if 0 <= bi < len(MBINS): r["mass_hist"][bi] += 1
                q = sum(b.daughter(j).charge() for j in range(b.numberOfDaughters()))
                r["os" if q == 0 else "ss"] += 1
                ntightiso = 0
                for j in range(b.numberOfDaughters()):
                    d = b.daughter(j); r["legs"] += 1
                    if not d.hasMasterClone(): continue
                    r["legs_shallowclone"] += 1
                    # masterClone() returns a const reference: PyROOT must not own it, or it
                    # frees it (the "masterClone() crashes PyROOT" of the B+ pilot)
                    mc = d.masterClone()
                    ROOT.SetOwnership(mc, False)
                    key = mc.key()
                    if mus is not None and key < mus.size():
                        r["legs_master_in_muons"] += 1
                        mu = mus.at(key)
                        it = mu.innerTrack()
                        if (not it.isNull()) and it.isAvailable():
                            r["legs_master_track_match"] += int(abs(it.pt() - d.pt()) / d.pt() < 1e-3
                                                                and it.charge() == d.charge())
                            if got["t2mu"] is not None:
                                a = got["t2mu"].get(it.key())
                                r["legs_t2mu_agree"] += int((not a.isNull()) and a.key() == key)
                        else:
                            r["legs_track_not_stored"] += 1
                        ti = tightIso(mu)
                        if ti is not None:
                            r["legs_tight_iso_recomputable"] += 1
                            r["legs_tight_iso_pass"] += int(ti)
                            ntightiso += int(ti)
                    if gmu and b.charge() == 0:
                        r["gen_legs_os"] += 1
                        best = min(math.hypot(d.eta() - g.eta(), math.atan2(math.sin(d.phi() - g.phi()), math.cos(d.phi() - g.phi())))
                                   for g in gmu if g.charge() == d.charge()) if any(g.charge() == d.charge() for g in gmu) else 9
                        r["gen_legs_matched"] += int(best < 0.02)
                r["cands_both_legs_tight_iso"] += int(ntightiso == 2)
        # trigger objects and paths
        to, res = got["trig"], got["trigres"]
        if to is not None:
            r["trig_objects"] += to.size()
            r["trig_events_with_objects"] += int(to.size() > 0)
            if res is not None:
                names = e.object().triggerNames(res)
                fired = [names.triggerName(i) for i in range(res.size()) if res.accept(i) and "Upsilon" in names.triggerName(i)]
                upsPaths.update(fired)
                r["trig_events_upsilon_path_fired"] += int(len(fired) > 0)
                for i in range(to.size()):
                    o = ROOT.pat.TriggerObjectStandAlone(to.at(i))
                    o.unpackPathNames(names)
                    pn = [str(x) for x in o.pathNames(False, False)]
                    r["trig_upsilon_path_objects"] += int(any("Upsilon" in x for x in pn))
        if got["l1"] is not None:
            l1 = got["l1"]
            r["l1_events_with_algblk"] += int(l1.size() > 0)
            if l1.size() > 0:
                blk = l1.at(0, 0)
                r["l1_events_any_final"] += int(any(blk.getAlgoDecisionFinal(i) for i in range(512)))

n = r["dedx_values"][0]
r["dedx_mean"] = r["dedx_values"][1] / n if n else None
r["dedx_rms"] = math.sqrt(max(r["dedx_values"][2] / n - r["dedx_mean"] ** 2, 0)) if n else None
r["upsilon_paths_fired"] = sorted(upsPaths)

ev_ok = r["events"] > 0 and not r["unreadable"]
checks = {
    "readable": ev_ok,
    "all_products_every_event": all(v == r["events"] for v in r["has"].values()),
    "candidates_in_window": r["candidates"] > 0 and r["mass_out_of_window"] == 0,
    "same_sign_kept": r["ss"] > 0,
    "legs_all_shallowclone": r["legs"] > 0 and r["legs_shallowclone"] == r["legs"],
    "legs_master_track_is_stored_track": r["legs_master_track_match"] == r["legs"],
    "legs_trackToMuon_agrees": r["legs_t2mu_agree"] == r["legs"],
    "tight_iso_recomputable_on_global_legs": r["legs_tight_iso_recomputable"] > 0,
    "muons_innertrack_stored": r["muons"] > 0 and r["muons_innertrack_stored"] == r["muons"],
    "dedx_keyed_on_tracks": r["dedx_events"] == r["events"] and r["dedx_size_ok"] == r["events"],
    "trigger_objects": r["trig_events_with_objects"] > 0,
    "l1_final_decisions": r["l1_events_any_final"] > 0,
}
if isMC:
    checks["gen_upsilon_mumu_every_event"] = r["gen_events_with_ups_mumu"] == r["events"]
    checks["gen_legs_matched_mostly"] = r["gen_legs_os"] > 0 and r["gen_legs_matched"] > 0.5 * r["gen_legs_os"]
r["checks"] = checks
r["ok"] = all(checks.values())
json.dump(r, open(out, "w"), indent=1, sort_keys=True)
print(json.dumps(r, indent=1, sort_keys=True))
