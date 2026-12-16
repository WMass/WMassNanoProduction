# TkAlUpsilonMuMu ALCARECO, 2016 postVFP data (RAW → ALCARECO)

The Υ → μμ tracker-alignment ALCARECO of [WMass/cmssw#59](https://github.com/WMass/cmssw/pull/59) on
MuOnia RAW: the TkAlJpsiMuMu content after WMass/cmssw#54 (relinked muons, candidate muon legs that link to
them, dE/dx, the MiniAOD trigger objects, Stage-2 L1, beam spot), an 8.5-11.4 GeV window, loose muons, and
same-sign pairs kept. The MC chain lives in CMSSW, under
`Generation/Upsilon/Production/Upsilon_MultiResonanceFilter_UL16_privateMC_to_ALCARECO_v1/reference/`.
This directory covers the data production only.

Scope: the 2016 postVFP part of the analysis: Run2016F postVFP (runs 278769-278808), Run2016G and Run2016H.

## Inputs

| Dataset | Part | Size |
|---|---|---|
| `/MuOnia/Run2016G-v1/RAW` | all 23 blocks | 22.63 TB |
| `/MuOnia/Run2016H-v1/RAW` | all 62 blocks | 20.64 TB |
| `/MuOnia/Run2016F-v1/RAW#b11c7fd6-61ab-11e6-a7bb-001e67ac06a0` | runs 278803-278808 | 0.92 TB |
| `/MuOnia/Run2016F-v1/RAW#d30d81e6-60e1-11e6-a7bb-001e67ac06a0` | runs 278761-278808, preVFP 278761/278765 removed by the lumi mask | 0.65 TB |

These are the only two Run2016F blocks with postVFP runs (DAS, run by run, 2026-12-03). The RAW is on tape
only (T0_CH_CERN_Tape, T1_US_FNAL_Tape). It is being copied to T2_US_MIT by User AutoApprove rules (account
`dwalter`, created 2026-12-03, expiring 2027-06-01):

| Rule | DID |
|---|---|
| `a881c277a95244b3a548d64bc4ea0451` | `cms:/MuOnia/Run2016G-v1/RAW` |
| `f3f31cafe2d74a6ea0a048efe116ce8a` | `cms:/MuOnia/Run2016H-v1/RAW` |
| `d64e6ca8341f4b04a5c45de87708a597` | `cms:/MuOnia/Run2016F-v1/RAW#b11c7fd6-61ab-11e6-a7bb-001e67ac06a0` |
| `793dde92f46344018b48007784938a89` | `cms:/MuOnia/Run2016F-v1/RAW#d30d81e6-60e1-11e6-a7bb-001e67ac06a0` |

Follow them with `rucio rule-info <id>` (or `rucio list-rules --account dwalter | grep MuOnia`). Extend
them with `rucio rule update --lifetime <s> <id>` if the production runs past June 2027.

Lumi mask: the Legacy2016 golden JSON `Cert_271036-284044_13TeV_Legacy2016_Collisions16_JSON.txt`, restricted
to the postVFP runs (Run F: ≥ 278769), as for the J/ψ lanes of #51.

Reference: the previous UL2016 Υ ALCARECO,
`/MuOnia/Run2016{F,G,H}-TkAlUpsilonMuMu-31Aug2023_UL2016_WMass-v1/ALCARECO`. It was a PdmV ReReco in
CMSSW_10_6_17_patch1 with `106X_dataRun2_v27`, RecoTLR `customisePostEra_Run2_2016`, and the legacy stream
with its window widened to 8.5-11.4 GeV by customise commands.

## Recipe

1. **Build** (inside `cmssw-el7`; the native el9 build of this area is not supported):

       cmssw-el7 -B /work -B /cvmfs -B /home/submit -- bash build_area.sh <parent dir> [commit]

   The default commit is the head of WMass/cmssw#59. The checkout is sparse: Alignment/CommonAlignmentProducer,
   Alignment/AlCaRecoMuons, Configuration/{AlCa,EventContent,StandardSequences}.
2. **Pset** (after `cmsenv` in that area, inside `cmssw-el7`):

       bash generate_data_config.sh crab_recoskim_prod.py <any MuOnia RAW LFN> -1

   This runs RAW2DIGI,L1Reco,RECO,ALCA:TkAlUpsilonMuMu, `106X_dataRun2_v27`, Run2_2016, RecoTLR
   `customisePostEra_Run2_2016`, the ALCARECO split level 1 (`alcarecoSplitLevel.setAlcaRecoSplitLevel`, for
   readability in CMSSW ≥ 15_0), 4 threads. It writes one output, `TkAlUpsilonMuMu.root`.
3. **CRAB** (inside `cmssw-el7`, `source /cvmfs/cms.cern.ch/common/crab-setup.sh`):
   - `crab_pilot.py`: two Run2016H files at T2_US_MIT, FileBased, whitelist T2_US_MIT, output to
     `T3_US_MIT:/store/group/zmass/TkAlUpsilonMuMu_2016PostVFP_pilot_20261203/pietro`, no publication.
   - Production: one task per run era on the dataset (or its blocks), with `Data.lumiMask`,
     `EventAwareLumiBased`, the CRAB settings of the #51 lanes (4 cores, 6000 MB, 720 min,
     `allowUndistributedCMSSW`), once the rules above are OK. This is to be set up in the production issue.

Validation of the output: `check_alcareco.py` (FWLite, CMSSW_10_6, python2):

    python check_alcareco.py out.json [--mc] TkAlUpsilonMuMu_*.root

It checks the candidates and their muon legs, the relinked muons, dE/dx, trigger and L1, and, with `--mc`, the
MC truth. It writes the evidence and a per-check verdict to `out.json`.

## Notes

- The 10_6 xrootd client in `cmssw-el7` on submit82 cannot open files on the MIT T2 xrootd servers
  ("[FATAL] Auth failed"). Hence the pilot runs through CRAB at T2_US_MIT, which also tests the production
  read path.
- Event size of the stream: about 13 kB/event in data (relinked muons and their cloned tracks 4 kB, trigger + L1
  3 kB).

## Pilot result (2026-12-04)

The pilot ran on the earlier head of WMass/cmssw#59 (`b934c51`), with the track pT cut at 2 GeV; #59 now uses 0.8 GeV, as TkAlJpsiMuMu.

`crab_pilot.py`, task `261204_000408:plugato_crab_TkAlUpsilonMuMu_2016PostVFP_pilot_Run2016H_20261203`, on
`/store/data/Run2016H/MuOnia/RAW/v1/000/283/308/00000/3870AE99-CF93-E611-9123-FA163EC696C7.root` (7546 events),
run and read at T2_US_MIT:

- the job: 1 h 39 min with 4 threads (CPU efficiency 93%), 2.3 GB RSS; 35.3 MB output.
  The jobs waited 3.5-5 h to match with 4 cores and 6000 MB; ask for about 3000 MB in production.
- the output: 3454 events (46% of the input), 3805 candidates (3535 OS, 270 SS), no event without a
  candidate. 7610/7610 muon legs are shallow clones of the relinked muons, with the stored track and
  trackToMuon agreeing; 7238/7238 muons have their inner track among the stored tracks.
  - tight id + isolation recomputable on 7447/7610 legs (641 candidates with both legs passing, i.e. what
    the stock selection would keep);
  - dE/dx mean 3.19 (rms 0.34);
  - 8 Upsilon HLT paths fired in 3350 events; L1 decisions and trigger objects in every event;
  - Upsilon(1S, 2S, 3S) peaks on the sidebands (0.1 GeV bins, 8.5-11.5 GeV):
    `81 104 88 99 83 118 107 150 274 457 246 120 108 137 187 203 152 143 157 115 89 83 63 76 70 64 79 81 71`;
  - about 10 kB/event.

Scale: about 3.1 core-s per RAW event, i.e. about 65k core-hours for the about 75M events of the four inputs.
