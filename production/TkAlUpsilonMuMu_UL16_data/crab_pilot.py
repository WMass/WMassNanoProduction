# CRAB pilot of the TkAlUpsilonMuMu data ALCARECO (WMass/cmssw#59) on MuOnia Run2016H RAW already
# replicated to T2_US_MIT (rule f3f31cafe2d74a6ea0a048efe116ce8a, see README.md): checks that the
# pinned 10_6_17_patch1 build runs at the site that holds the RAW and reads it there.
#   crab submit -c crab_pilot.py
import os
from CRABClient.UserUtilities import config as crab_config

here = os.path.dirname(os.path.abspath(__file__))

config = crab_config()
config.General.requestName = "TkAlUpsilonMuMu_2016PostVFP_pilot_Run2016H_20261203"
config.General.workArea = "/work/submit/pmlugato/UpsilonAlca2016/crab_projects"
config.General.transferOutputs = True
config.General.transferLogs = True

config.JobType.pluginName = "Analysis"
config.JobType.psetName = os.path.join(here, "crab_recoskim_prod.py")
config.JobType.disableAutomaticOutputCollection = True
config.JobType.outputFiles = ["TkAlUpsilonMuMu.root"]
# CMSSW_10_6_17_patch1 is not in CRAB's list of distributed releases (as the #51 lanes)
config.JobType.allowUndistributedCMSSW = True
config.JobType.numCores = 4
config.JobType.maxMemoryMB = 6000
config.JobType.maxJobRuntimeMin = 720

# two files of different runs, among the first replicated to T2_US_MIT
config.Data.userInputFiles = [
    "/store/data/Run2016H/MuOnia/RAW/v1/000/283/270/00000/30A0435D-5993-E611-8583-FA163EF7604B.root",
    "/store/data/Run2016H/MuOnia/RAW/v1/000/283/308/00000/3870AE99-CF93-E611-9123-FA163EC696C7.root",
]
config.Data.outputPrimaryDataset = "MuOnia"
config.Data.splitting = "FileBased"
config.Data.unitsPerJob = 1
config.Data.publication = False
config.Data.outLFNDirBase = "/store/group/zmass/TkAlUpsilonMuMu_2016PostVFP_pilot_20261203/pietro"

config.Site.storageSite = "T3_US_MIT"
# read the RAW where it is: userInputFiles carry no locality, so pin the jobs to the site
config.Site.whitelist = ["T2_US_MIT"]
