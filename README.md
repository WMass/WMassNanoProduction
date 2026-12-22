# WMass NanoAOD production (CMSSW_16_0_11)

The private W-mass NanoAOD production requires CMSSW_16_0_11 with the WMass/cmssw branch
`WmassNanoProd_16_0_11`. The default output format is RNTuple. Use `--ttree` for TTree.
`scripts/prepareCrab.py` generates the cmsDriver configs from the scripts
`scripts/makeNanoV15[AlcaReco]{MC,Data}[TagAndProbe].sh` and the crab submit files from
`Templates/submitCrabNanoV15Template`, splits a production between people and records every
submission under `history/`.

## Campaigns

`scripts/campaign.sh` is the one table of the campaigns: detection from the dataset name (DAS path
or LFN), era (+ NANO modifier), global tag, campaign-specific customise and output label.
`prepareCrab.py` asks it; `--campaign` overrides the detection.

| campaign | data | era (NANO) | GT data / MC | label |
|---|---|---|---|---|
| 2016preVFP, 2016postVFP | UL2016 | Run2_2016[_HIPM],run2_nanoAOD_106Xv2 | 150X_dataRun2_v1 / 150X_mcRun2_asymptotic[_preVFP]_v1 | PreVFP, PostVFP |
| 2017, 2018 | UL2017 B-F, UL2018 | Run2_201x,run2_nanoAOD_106Xv2 | 150X_dataRun2_v1 / 150X_mc201x_realistic_v1 | 2017, 2018 |
| 2017LowPU | 2017H, 13 TeV low PU | Run2_2017,run2_nanoAOD_106Xv2 | 150X_dataRun2_v1 / 150X_mc2017_realistic_v1 | LowPU |
| 2017LowPU5TeV | 2017G, 5.02 TeV pp ref | Run2_2017,run2_nanoAOD_106Xv2 | 150X_dataRun2_v1 / 106X_mc2017_realistic_forppRef5TeV_v3 | LowPU5TeV |
| 2022, 2022EE | 2022 C-D, E-G (MiniAODv4) | Run3,run3_nanoAOD_pre142X | 150X_dataRun3_v6 / 150X_mcRun3_2022_realistic[_postEE]_v1 | 2022, 2022EE |
| 2023, 2023BPix | 2023 C, D (MiniAODv4) | Run3_2023,run3_nanoAOD_pre142X | 150X_dataRun3_v6 / 150X_mcRun3_2023_realistic[_postBPix]_v1 | 2023, 2023BPix |
| 2024 | 2024 (14_0: PromptReco B, F-I; 2024CDEReprocessing C-E; 140X Summer24 MC) | Run3_2024,run3_nanoAOD_pre142X | 150X_dataRun3_v6 / 150X_mcRun3_2024_realistic_v2 | 2024 |
| 2024ppRef | 2024J, 5.36 TeV pp ref (PromptReco 14_1) | Run3_2024,run3_nanoAOD_pre142X | 150X_dataRun3_v6 / 141X_mcRun3_2024_realistic_ppRef5TeV_v7 | 2024PPRef |
| 2025 | 2025 (PromptReco 15_0) | Run3_2025 | 150X_dataRun3_v6 / 150X_mcRun3_2025_realistic_v3 | 2025 |
| 2025LowPU | 13.6 TeV low-PU fills of 2025 | Run3_2025 | as 2025 | 2025LowPU |

* Global tags: Run 2 and 2022-2024 MC are the tags of the central NanoAODv15 production;
  `150X_dataRun3_v6` = the central `150X_dataRun3_v5` + newer JECs, offline tracker alignment
  through 2026 (covers 2025). The 5.02 TeV MC keeps its own 106X tag: checked on the same events
  against `150X_mc2017_realistic_v1`, the tracking, CVH, muon, trigger-object and DeepMET output is
  identical, but the 150X tag carries the 13 TeV 2017 L1 menu (wrong `L1_*` names for the 5 TeV MC)
  and a different JER (PuppiMET covariance/significance). For the same reason the 2024 pp-reference
  MC keeps its 141X tag (pp-reference L1 menu); the 13 TeV low-PU MC tag has the standard 2017 L1 menu,
  so the 150X 2017 tag is used there.
* 2025LowPU shares the 2025 primary datasets: run it with `--campaign 2025LowPU` and the run range
  of the low-pileup runs (`--runRange`, or `run_range_of` in `campaign.sh`).

## Workflows

* **W-mass nano** (`makeNanoV15{MC,Data}.sh`, every campaign): stock CMSSW_16_0_11 NANO on the campaign's
  MiniAOD + `nanoAOD_wmassContent` (+ `nanoGenWmassCustomize` for MC) + the campaign's customise
  + the CVH muon refit `nanoAOD_addCvhMuon[MC]`, which every campaign gets, with the CMSSW
  defaults of the WMass/cmssw branch and no further customisation. With those defaults the refit
  keeps the pixel edge and single-column hits and exports the columns of their class corrections
  (parmtypes 16-21, 8640 parameters appended to the catalog): the calibration applied to this nano
  must be derived with the same setting. The dimuon two-track refit and the `Dimuon` table are off
  by default (`nano_cff.nanoAOD_cvhDimuon` adds them). The refit is
  multithreaded (`-j 4`, the default; the crab jobs get `numCores = nThreads`). Its Geant4 world
  is the sim geometry of the detector era (`nano_cff._cvhSimGeometry`).
  The refit needs the muon tracker hits in the MiniAOD: the MC MiniAODv2/v4/v6 keep them; for the
  2017 data only the `UL2017_MiniAODv2_GT36` versions do (the plain `UL2017_MiniAODv2` versions of
  2017G/H have no muon track extras, so their muons would get no CVH values).
* **2017 low-PU runs**: 2017H (13 TeV, `inputs/lowPU{MC,Data}_UL.txt`) adds `nanoAOD_wmassLowPU`
  (HI-menu trigger objects, low-PU DeepMET models); 2017G (5.02 TeV, `inputs/lowPU5TeV{MC,Data}_UL.txt`)
  adds `nanoAOD_wmassLowPU5TeV` (the same HI-menu trigger objects, stock DeepMET).
* **Per-sample fixes** (`scripts/campaign.sh` `sample_customise` / `sample_tag`; MC, nano and
  tag-and-probe; `prepareCrab.py` gives such samples their own config, `<name>_<tag>_cfg.py`):
  - `BS2018`: the beamspot of 15 RunIILowPUSummer20UL17 samples (all POWHEG-MiNNLO W/Z, the lowPU
    ttbar and single top). Their GEN-SIM used the 2018 vertex smearing
    (`Realistic25ns13TeVEarly2018Collision`, McM wmLHEGS requests) but their RECO the 2017 MC
    beamspot of `106X_mc2017_realistic_v9For2017H_v1`, so the `offlineBeamSpot` in their AOD/MiniAOD
    is ~450 um off the collisions (generated vertex - beamspot = +356, -276 um) and every
    beamspot-constrained quantity is biased (CVH dimuon mass -1.9%, `Muon_bsConstrainedPt` -0.9%).
    `nano_cff.nanoAOD_beamSpotEarly2018MC` re-makes `offlineBeamSpot` in the nano job from the 2018 MC
    beamspot tag, which matches the generated vertices; every consumer in the job (the BeamSpot/PVBS
    tables, `Muon_bsConstrained*`, the lepton impact points, the CVH refits, ...)
    then uses it (also PAT in the tag-and-probe job: `Muon_dxybs` recomputed). Not recoverable: the
    primary vertices of these samples (reconstructed with the wrong beamspot: ~70 um pull, 4x worse
    resolution, so `Muon_dxy` w.r.t. the PV is degraded) and, in the nano from MiniAOD, the dxybs
    magnitudes stored there. The pomflux and MinBias samples of the campaign, the 5.02 TeV MC and the
    data are consistent. Validated on DYJetsToMuMu (500 events, with the `Dimuon` table on): Dimuon CVH/reco mass median -1.9% ->
    0.00%, `Muon_bsConstrainedPt` -0.9% -> -0.01%, PVBS - generated vertex (-353, +274) -> (-1, +3) um.
* **Muon tag-and-probe** (`--tagAndProbe`; `makeNanoV15{MC,Data}TagAndProbe.sh`, Run 2 campaigns
  incl. 2017LowPU5TeV; inputs `dy*_TnP_v15.txt`, `data_*_TnP.txt`, `lowPU*_TnP_UL.txt`): one `PAT,NANO`
  job from AOD with `PhysicsTools/NanoAOD/nanoTP_cff.customizeNANOTP[LowPU]`, era `Run2_20xx`
  with `--procModifiers run2_miniAOD_UL` and deliberately without `run2_nanoAOD_106Xv2`
  (its PUPPI re-clustering / tau re-wiring is circular when PAT runs in the same process).
  Content as in the 10_6 T&P nano: Muon (+ `standaloneExtraIdx`, `innerTrackExtraIdx`,
  `isStandAloneUpdatedAtVtx`, vertex-agnostic isolation), Track (generalTracks pT > 8),
  StandAloneMuon / StandAloneMuonUpdatedAtVtx / MergedStandAloneMuon, IsoTrack, PV/SV,
  TrigObj (with the IsoMu24/IsoTkMu24 bits), L1/HLT; MC adds GenPart/GenVtx/Pileup, the
  grouped LHE weights and the muon gen match. No jets, MET, electrons, photons, taus, no CVH refit.
* **Low-pT muon tag-and-probe** requires the WMass/cmssw version that provides
  `PhysicsTools.NanoAOD.nanoTP_cff.customizeLowPtTnP`. The `--lowPtTnP` option implies
  `--tagAndProbe`. The low-pT mode imposes no pT, eta or ID cut on reconstructed muons,
  including standalone-only candidates. All three standalone track tables remain uncut.
  The only probe table cut is `generalTracks` pT > 1 GeV, with no eta restriction.
  The selection runs after the PAT and NanoAOD customisations. To change only the
  general-track threshold in a generated configuration, after the low-pT call use

  ```python
  from PhysicsTools.NanoAOD.nanoTP_cff import setTnPTrackThreshold
  setTnPTrackThreshold(process, None)  # all general tracks, or give a threshold in GeV
  ```

  For `Muon` (best track), `Track`, `StandAloneMuon`, `StandAloneMuonUpdatedAtVtx` and
  `MergedStandAloneMuon` this adds four signed impact parameters in cm. `dxyPV` and
  `dzPV` reference the first vertex of the Nano PV source. `dxyBS` uses the tilted
  beam line at the track vz, and `dzBS` uses the beam spot center (x0, y0, z0).
  The producer assigns -999 to unavailable values. `BeamSpot_x`, `y`, `dxdz` and
  `dydz` complement the existing z. Keep using the original PAT `Muon_dxybs` to
  reproduce a selection defined with that exact field and precision. The legacy
  track `dxy` and `dz` reference the origin. Join inner tracks by the per-event
  `Muon_innerTrackExtraIdx` and `Track_extraIdx` keys, never by filtered row number.
  IsoTrack cleaning is unchanged. In 2016 the low-pT mode also retains the
  final Upsilon mass-filter objects. In `TrigObj_filterBits` bits 11, 12 and 13
  mark Mu7p5_Track2, Track3p5 and Track7 Upsilon respectively for both the
  muon (ID 13) and trigger track (ID 91). These are bit indices. Existing
  IsoMu24 and IsoTkMu24 bits 4 and 5 are unchanged. Require the HLT path
  decision as well and check trigger bias on the probe.
  RNTuple is the default. Pass `--ttree` for TTree. The generated config, CRAB request
  and dataset tag use `LowPtTagAndProbe` in place of `TagAndProbe`. For a local file, pass
  `--lowPtTnP` to either `makeNanoV15{Data,MC}TagAndProbe.sh` and choose a distinct output name.
  Both modes require AOD or AODSIM for the independent track tables.

  These commands generate UL2016 postVFP configs and CRAB files without submitting jobs.

  ```bash
  scripts/prepareCrab.py --makeConfig --lowPtTnP -v v1 \
      -i inputs/data_postVFP_TnP.txt inputs/muonia_postVFP_TnP.txt
  scripts/prepareCrab.py --makeConfig --lowPtTnP -v v1 \
      -i inputs/dy_TnP_v15.txt inputs/upsilon_TnP_v15.txt -m '/(DYJetsToMuMu_H2|Upsilon)'
  ```

  The filter selects nominal DY and PDFExt from `dy_TnP_v15.txt`, skipping the two low-mass
  DY entries. The MuOnia list uses standard 21Feb2020 AOD and the Upsilon list uses the
  three Pt5 base samples. Check disk replicas before scheduling the latter. Use `--lumiMask`
  for certified data.
* **AlCaReco nano** (`makeNanoV15AlcaReco{MC,Data}.sh`, Run 2 campaigns, taken by `prepareCrab.py` for every
  `.../ALCARECO` input; inputs `alcareco_{data,mc}_postVFP.txt`): the CVH single-track refit of the W-mass
  nano (data: OPERA field; MC: default field, plus the ideal-geometry refit) on the muon tracks of the
  tracker-alignment AlCaReco skims TkAlJpsiMuMu (Charmonium, J/psi MC) and TkAlUpsilonMuMu (MuOnia, Upsilon
  MC). The code is WMass/cmssw `PhysicsTools/NanoAOD/python/alcareco_nano_cff.py`: the NANO step runs its
  `alcarecoNanoSequence[MC]` instead of the stock nano
  (`--step NANO:PhysicsTools/NanoAOD/alcareco_nano_cff.alcarecoNanoSequence[MC]`), and `nanoAOD_alcareco<skim>`
  selects the skim, which `campaign.sh alcareco_skim_of` reads from the dataset name.
  - Muon: one row per AlCaReco track (all muon tracks, by the skim's selection) with the Muon columns of the
    W-mass nano that a track determines, with the same names, types, docs and precisions: kinematics, `ptErr`,
    `tightCharge`, `dxy`/`dz`/`dxybs`/`ip3d`/`sip3d` (pat::Muon definitions), `bsConstrained*`, hit counts,
    `highPurity`, the track algorithm, `VXBS_Cov*`, all `cvh*` columns and the Jacobian payload; MC adds
    `cvhideal*` and `genPartIdx`/`genPartFlav`.
  - Other tables: PV/OtherPV (without the PF-candidate sums), BeamSpot (from the conditions), HLT bits;
    data adds the MET-filter bits of the reconstruction and the LHC info; MC adds GenPart, GenVtx, Pileup,
    Generator, genWeight and GenFilter.
  - Not in the AlCaReco, so not written: muon ID, isolation and standalone-track columns, jets, MET, taus,
    e/gamma, IsoTrack, SV, TrigObj, L1 bits, prefiring weights, gen jets/MET/dressed leptons and LHE.
  - Output tags: `NanoV15<skim>Run<era>Data<label>` and `NanoV15<skim>MC<label>`, e.g.
    `NanoV15TkAlJpsiMuMuRun2016HDataPostVFP`.
  - The calibration version (`--calib`, TkAlJpsiMuMu only; `alcareco_nano_cff` `calib=True`) adds what the
    module-level corrections are derived from, while the default version is what they are applied to:
    - a Dimuon table with the two-track CVH refit of the opposite-sign track pairs (2.6–3.6 GeV), with the common-vertex
      and the J/psi mass constraint;
    - its global-fit payload (the gradient and the factored Hessian wrt the global parameters, their indices,
      d(mass)/d(parms), the per-leg Jacobians) and the selection quantities of the calibration fit;
    - the parameter catalog in the Runs tree (`CvhParm_*`).
    It is read by `aggregategrads.py` of MuonMomentumScaleCalibration. It costs 3.8x (data) and 2.4x (MC) the CPU
    of the default version, and about 37 kB/event (data) and 43 kB/event (MC) instead of 2.1 and 4.4. Output tags
    get `Calib`, e.g. `NanoV15TkAlJpsiMuMuCalibRun2016HDataPostVFP`.
  - The central AlCaReco files store the strip clusters at split level 99; the cmssw branch reads them
    correctly (3000 Run2016F events: all 652 branches bit-identical to the output from a split-1 copy).

* **AlCaReco nano of unpublished ALCARECOs** (`files:` lines of an input list, `makeNanoV15AlcaReco{MC,Data}.sh` with
  an explicit customise): the ALCARECO of WMass/cmssw#54 (`nanoAOD_alcarecoWMass<skim>[Calib]`: TrigObj with the
  quarkonium path bits, L1 bits, the MiniAOD Muon table on the relinked muons, the stored beam spot, the MiniAOD
  generator record; inputs `alcareco_wmass_postVFP.txt`, the review pilots of issue #41) and the MuKPiGun gun
  ALCARECO (`nanoAOD_alcareco{MuGun,PiGun,KGun}`: a `Track` table with the per-species refit; inputs
  `alcareco_gun_postVFP.txt`, issue #38, and `alcareco_gun_postVFP_test.txt`). A line reads
  ```
  files:<glob under /ceph/submit/data/group/cms/store> campaign=<campaign> sample=<data|mc> customise=<f1[,f2]> tag=<name> primary=<dataset> [cpu=<type>] [eventsPerFile=<n>]
  ```
  with `customise` the `alcareco_nano_cff` functions (e.g. `nanoAOD_alcarecoWMassTkAlJpsiMuMu,nanoAOD_alcarecoFullGen`),
  `tag` the output name (`NanoV15<tag>Data<label>`, `NanoV15<tag>MC<label>`), `primary` the CRAB output primary
  dataset, and `cpu` the sample type of `campaign.sh cpu_per_event_of` (`alcareco`, `alcarecocalib`, `alcarecogun`).
  `prepareCrab.py` expands the glob at submit time into `crab_submit/inputfiles_<outname>.txt` with the URLs of the
  MIT xrootd doors through their round-robin alias (`root://submit-xrootd.mit.edu:1094//store/...`: MIT is not in AAA,
  so the LFNs would not resolve), and
  writes a submit file from `Templates/submitCrabNanoV15FilesTemplate`: `userInputFiles`, FileBased jobs sized by
  `--cpuHoursPerJob` (or `--filesPerJob`), the US T2 sites of `--siteWhitelist`, no publication. Without a lumi
  list there is no lumi mask: apply the golden JSON to data in the analysis.

The scripts accept `file:/path/to.root` and `root://...` inputs for local tests.

Example: `./scripts/prepareCrab.py --makeConfig -i inputs/dyMC_v15.txt -v v1 --dryRun`

## Input lists and known issues (2026-10-03)

The lists in `inputs/` were rebuilt from DAS on 2026-10-03; `inputs/INVENTORY_261003.md` has
per-dataset events/sizes, the choices and the alternatives. Lines starting with `#` are comments.

* Run 2 low-PU data: only `SingleMuon/...UL2017_MiniAODv2_GT36-v2` keeps the muon tracker hits;
  DoubleMuon and HighEGJet exist only without GT36 (nano fine, no CVH values).
* Run 3 strip clusters: every 15_X re-MINI of an AOD from an older release has EMPTY muon strip
  clusters on disk (no amplitudes, first strip 0, charge 0): the 15_X job read the old clusters
  (SiStripCluster v12/v13, split 99 in AOD) through read rules ROOT does not feed for split > 1
  (root-project/root#19773). Measured (one file each, 2026-10-03): broken are the 2024 MiniAODv6
  (data MINIv6NANOv15, RunIII2024Summer24MiniAODv6 MC, 15_0_2) and the Run3Winter25 MiniAODv6
  re-MINIs of the 2025 MC (15_0_6 from 14_2 AODSIM); fine on disk are 2022/2023 (MiniAODv4, 13_0),
  2024 PromptReco/CDE/140X MC (14_0), 2024J (14_1), 2025 PromptReco data and the end-to-end 15_0
  Run3Winter26MiniAODv6 MC. CMSSW_16_0_11 includes the SiStripCluster read-rule fix needed to read the
  split-99 MiniAOD (2024 and 2024J PromptReco).
  The CVH refit diverges on files with empty clusters, so the 2024 lists use the 14_0 MiniAOD
  instead (PromptReco B, F-I; 2024CDEReprocessing C-E; 140X Summer24 MC). 13 2024 MC samples exist
  only as MiniAODv6 (incl. MiNNLO DY->mumu) and are commented out in `mc_2024.txt`, as is the 2025
  J/psi gun (`mc_2025.txt`, only a Run3Winter25 MiniAODv6, AODSIM on tape); they would need a
  re-MINI with the fixed release.
* 2024 lumi mask: `campaign.sh` restricts 2024 to the golden JSON
  `Collisions24/latest/Cert_Collisions2024_378981_386951_Golden.json`. Besides the uncertified runs it
  drops the lumisections without tracker data (tracker HV not ready at the start of a fill, no stable
  beams, e.g. runs 381984-382216), whose MiniAOD has empty muon-track cluster collections: the AOD has no
  tracker clusters or tracks there, so no re-MINI can recover them. A scan of all 709 runs of 2024 Muon0
  (2026-10-09) found no golden lumisection affected. The mask also removes the 2024 low-PU runs.
* 2024 Muon0 run 381164: `Run2024E-2024CDEReprocessing-v1` holds only 690 of its 1192 lumisections; the
  498 golden ones it lacks are taken from `Run2024E-PromptReco-v1` with a lumi mask of that dataset alone
  (`scripts/campaign.sh` `dataset_lumi_mask_of`, `inputs/lumimasks/`). Muon1 is complete in the CDE
  reprocessing.
* 2024 pp reference (2024J): 14_1 PromptReco, read correctly with the read-rule fix; not every run
  has muon inner tracks (run 387396 has none).
* 2025LowPU: the certified low-pileup physics runs 398682-398803 of Run2025G with
  `Collisions25/latest/2025_lowPU_updated.json` (set by `campaign.sh`); run with
  `--campaign 2025LowPU`. No MC with the 2025 low-PU conditions exists (`mc_2025LowPU.txt` is the
  closest available).
* 2026 low PU (`*_2026LowPU*.txt`, ~2.1 fb-1, own MC campaign RunIII2026LowPUSummer26): data and
  MC were produced with CMSSW_16_0. These are reference lists. The configured campaigns end at 2025.
* Tag-and-probe nano: Run 2 campaigns only, without the CVH refit.
* AlCaReco lists (`inputs/alcareco_{data,mc}_postVFP.txt`; events, sizes and replicas in
  `inputs/INVENTORY_ALCARECO_261016.md`): the 2016 postVFP samples of AN-21-131.
  - Data: Charmonium 2016F-H (`21Feb2020_UL2016`, TkAlJpsiMuMu) and MuOnia 2016F-H (the
    `31Aug2023_UL2016_WMass` re-reco, TkAlUpsilonMuMu).
  - MC: the UL16 J/psi samples (Pt0to8, Pt8toInf, with their extensions) and the multi-resonance-filter Upsilon
    samples (Pt0to8, Pt8to13, Pt13toInf).
  - Replicas (2026-10-16): Charmonium and the J/psi MC are on disk at T2_CH_CERN. MuOnia and the Upsilon MC are
    on tape only, and CRAB reads only from disk: they need a recall to a disk site before submission.

# Versions and productions

A production version is a tag of the same name in both repositories (WMass/cmssw and this one), `NanoV15_vX.Y`:
- **X** changes when the output changes (a bug fix, an improvement of the track fit);
- **Y** changes when existing outputs stay valid (e.g. new datasets or new scripts).

The CRAB label is `vXpY` (`prepareCrab.py -v v1p0`), so the output tags read `NanoV15MCPostVFP_v1p0`. Set up an area
at a version with `CMSSW_TOPIC=WMass:<tag> PROD_BRANCH=<tag>` in front of the clone script from that tag. Each production has a
runbook and handoffs in `production/<tag>/`.

| tag | date | content |
|---|---|---|
| `NanoV15_v1.0` | 2026-10-16 | 2016 postVFP data and MC; [`production/NanoV15_v1.0/`](production/NanoV15_v1.0/README.md), issue #26 |
| `NanoV15_v1.1` | 2026-10-20 | data jobs across run boundaries no longer crash; outputs unchanged |
| `NanoV15_v1.2` | 2026-11-06 | AlCaReco nano of the central 2016 postVFP J/psi and Upsilon AlCaRecos, and its calibration version (WMass/cmssw#51, #31); runbook on the branch `production-NanoV15_v1.2_AlCaReco` |
| `NanoV15_v1.3` | 2026-11-06 | AlCaReco nano of the ALCARECO of WMass/cmssw#54 and of the gun ALCARECO, `files:` inputs (WMass/cmssw#55); [`production/NanoV15_v1.3_AlCaReco/`](production/NanoV15_v1.3_AlCaReco/README.md) |
| `NanoV15_v1.4` | 2026-11-09 | `files:` inputs without CRAB overflow outside the whitelist (cmssw as v1.3); the gun AlCaReco nano production, issue #42 |
| `NanoV15_v1.5` | 2026-11-26 | CMSSW_16_0_11 (WMass/cmssw `WmassNanoProd_16_0_11`, `setup/clone_16_0.sh`) and the RNTuple output (the default there; `--ttree` for TTree); validated against v1.4 on 2016 DY MC and Run2016H data: CVH muons of good fits agree to 1e-7 (MC) / 8e-6 rms (data), stock content changes of 16_0 (`TrackGenJetAK4`, `GenProton`) |
| `NanoV15_v1.6` | 2026-12-22 | Opt-in low-pT muon T&P with track and muon impact parameters and the 2016 Upsilon trigger legs. [MuOnia runbook](production/NanoV15_v1.6/README.md) |

# To clone with CMSSW setup

On an el9 host (`SCRAM_ARCH=el9_amd64_gcc13`), run

```sh
bash <(curl -s https://raw.githubusercontent.com/WMass/WMassNanoProduction/main/setup/clone_16_0.sh)

cd CMSSW_16_0_11/src/Configuration/WMassNanoProduction
cmsenv
```
The clone script checks out and builds only the packages the cmssw branch modifies, not their
dependents (see the comment in the script). `CMSSW_TOPIC=user:branch`, `PROD_REPO` and `PROD_BRANCH`
override the checkout defaults (e.g. to test a pull request). `setup/sparse-checkout_16_0` lists
the modified packages.

# Running

Once per build, before `prepareCrab.py` (after `cmsenv`): ```./scripts/prepareSandbox.sh```
(`crab submit` loads the configs locally, and the data configs check that the field tables are found).
It puts the OPERA 170812 field tables of the CVH refit of data into `$CMSSW_BASE/external` (shipped by
CRAB with `sendExternalFolder`; downloaded from cms-data/MagneticField-Interpolation#5 at a pinned
commit, or copied from a directory given as argument, sha1-checked), keeps the 90 MB resolution-model
tables of the CVH development (`TrackPropagation/Geant4e/data/cvhcf_*.bin`, not used by the nano) out of
the work tree with a sparse-checkout exclusion, and strips the debug information of the libraries, so
that the sandbox stays below CRAB's 120 MB limit (it prints the estimate).

Ex: ```./scripts/prepareCrab.py --makeConfig -i inputs/data_postVFP.txt -v v1```

Will make all the crab submit files for the data samples in that text file. ```--makeConfig``` generates the configs from the cmsDriver scripts in the scripts directory, in order to ensure things are up to date.  `-j` sets the threads per job (default 4; the CVH refit is multithreaded). The job size is set by a CPU budget, see "Job size" below.
Add ```--submit X Y``` to split the submission into X pieces and submit every Y sample. For example, to divide production between 3 people, ./scripts/prepareCrab.py inputs/data.txt --submit 3 i for i = 1,2,3 for the 3 different people.

After you submit, a file named ```history/<dataset>_<date>_<submitArgs>_<username>.txt``` is created. Commit this back to this repo for bookkeeping.

## RNTuple output

**NanoAOD uses RNTuple by default.** CMSSW_16_0_11 provides ROOT 6.36. The WMass branch includes
the `NanoAODRNTupleOutputModule` from cms-sw/cmssw#51798 and #51832 (cmsDriver `--rntuple_out`)
and support for the grouped LHE weight tables (`std::vector<nanoaod::FlatTable>`).
Use `--ttree` or `--rntuple` with `prepareCrab.py` or any `scripts/makeNanoV15*.sh`
script to select the output format explicitly.

- The cmsDriver of the cmssw branch keeps its `.root` name (stock cmsDriver would call it `.rntpl`) and compresses it
  with ZSTD level 9 (the TTree output keeps LZMA 9); ROOT (>= 6.34) and uproot (>= 5.7) read it. Same events, 2000 per sample, 2016/2024/2025LowPU
  data and MC, size of `Events` relative to the v1.4 TTree (LZMA 9): RNTuple ZSTD 9 0.64-0.76 (LZMA 9 0.67-0.76),
  TTree ZSTD 9 1.09-1.13; reading every column takes about half the CPU of RNTuple LZMA and a third of the TTree.
- The config gets `_RNTuple`, the request and output names `_RNTuple`, and the dataset tag `RNTuple`
  (`NanoV15MCPostVFPRNTuple_<version>`), so an RNTuple and a TTree production of the same samples do not collide;
  the TTree output keeps the names of the earlier productions.
- Content: identical to the TTree output of the same job for every column it writes (checked on 2016 DY MC and
  Run2016H data, incl. the CVH columns). The `n<Collection>` counters are projected from the collection sizes (as in the TTree, but
  unsigned: `std::uint32_t` instead of `Int_t`). Until the fix announced on #51832 is in, it does not write the HLT
  paths kept by the `Scouting` rule (`DST_*`, `Dataset_*Scouting*`, ...).
- Not yet run on the grid: submit one pilot task first and check the stage-out and the publication (the job
  report names the module `NanoAODRNTupleOutputModule`).

## Job size

The jobs are sized by CPU time. Each task uses `EventAwareLumiBased` splitting, with the number of events that
fills `--cpuHoursPerJob` CPU hours (default 8, all threads together) at the campaign's grid CPU time per event
(`scripts/campaign.sh cpu_per_event_of`). For each task, prepareCrab.py prints:
- the events per job and the expected CPU and wall time;
- if DAS answers, the number of jobs. CRAB takes at most 10000 jobs per task; above that it warns, and you raise
  `--cpuHoursPerJob` or split the dataset with `--runRange`.

Other job sizes:
- `--eventsPerJob` sets the events per job directly.
- `--lumisPerJob` (data) and `--filesPerJob` (MC) switch to fixed `LumiBased` / `FileBased` jobs, e.g. for
  recovery tasks.
- The tag-and-probe nano (`--tagAndProbe`: PAT from AOD, no CVH refit) has not been timed. It keeps fixed jobs of
  10 × threads lumis (data) and 2 × threads files (MC) unless one of these options is given.

8 CPU hours are about 2.2 h of wall time with 4 threads at 90 % efficiency. This leaves room for the tails seen in
the 2017G production:
- 90 % of the jobs took less than 1.8x the median CPU time;
- jobs with expensive lumisections took up to 6x;
- CRAB kills jobs at 20.8 h of wall time.

| campaigns | data [s CPU/event] | MC [s CPU/event] | events/job (data / MC) |
|---|---|---|---|
| 2017LowPU5TeV | 0.094 | 0.19 | 306k / 152k |
| other Run 2 (2016preVFP, 2016postVFP, 2017, 2017LowPU, 2018) | 0.20 | 0.23 | 144k / 125k |
| Run 3 | 0.24 | 0.27 | 120k / 107k |
| AlCaReco nano (Run 2) | 0.09 | 0.19 | 320k / 152k |
| AlCaReco nano, calibration version (J/psi) | 0.34 | 0.46 | 85k / 63k |

How the table was obtained (all on submit82 with 4 threads; the timing runs are in
`prevalid_nanoV15_261012/jobsize/` of the validation area):
- Measured on submit82 in CMSSW_15_0_19_patch2: 2016H data 0.12, 2016 DY→μμ MC 0.135, 2017G data 0.055,
  2017G DY→μμ MC 0.11 and 2024G data 0.143 s/event.
- Scaled to the grid by 1.7. The 2017G production code was timed on the same inputs on submit82 and compared with
  its grid mean: 0.643 s/event for DY→μμ MC (factor 1.7) and 0.0705 s/event for data (factor 0.8). The larger
  factor is taken for both, so data jobs may come out up to 2x shorter than the budget.
- Campaigns that were not measured get the numbers of the more expensive class:
  - 2017LowPU uses the other Run 2 values.
  - Run 3 MC is 2016 DY × 2024/2016 data; the MiniAODv6 MC of Run 3 has no usable strip clusters.
- AlCaReco nano: J/psi 2016H 0.050, J/psi 2017C 0.052 and Upsilon 2017C 0.045 s/event (data), UL16 J/psi Pt0to8
  0.111 and Pt8toInf 0.098 s/event (MC, nominal and ideal-geometry refits), from central files on submit82
  (timing runs in `alcareco_nano_261016/jobsize/` of the validation area); two refitted muons per event,
  1.7–2.1 GB at 4 threads.
- AlCaReco nano, calibration version: 3.8x the AlCaReco nano on the same 2281 J/psi 2016H events (0.137 vs
  0.036 s/event on submit82) and 2.41x on the same 2000 UL16 J/psi Pt8toInf events (0.184 vs 0.076 s/event), timing
  runs in `alcareco_calib_261022/` of the validation area; 2.1–2.2 GB at 4 threads.

The MC values are for DY→μμ, the sample with the most refitted muons; other MC samples get shorter jobs. With the
2017G production code, W→μν took 0.5–0.6x and the samples without muons 0.2x of DY→μμ. After the first task of a
campaign, update its values with the median CPU per job over the events per job from `crab status --long`.
