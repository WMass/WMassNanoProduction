#!/bin/bash
# Pinned CMSSW_10_6_17_patch1 build for the TkAlUpsilonMuMu data ALCARECO: the release plus the
# WMass/cmssw commit given as argument (default: the head of WMass/cmssw#59), sparse-checked out
# to the ALCARECO packages only, as the J/psi lanes of issue #51. Run inside cmssw-el7.
#   usage: build_area.sh <parent dir> [commit]
set -euo pipefail
PARENT=$1
COMMIT=${2:-b934c517f2887d8154345e88fb51a26daaae99a4}
export SCRAM_ARCH=slc7_amd64_gcc700
source /cvmfs/cms.cern.ch/cmsset_default.sh
cd "$PARENT"
scram project CMSSW CMSSW_10_6_17_patch1
cd CMSSW_10_6_17_patch1/src
eval "$(scram runtime -sh)"
git cms-init -y
git remote add fork https://github.com/pmlugato/cmssw.git
git fetch fork upsilon-alcareco-catchup
# Alignment/AlCaRecoMuons is new on the branch, so cms-addpkg rejects it: add it to the sparse checkout directly
git cms-addpkg Alignment/CommonAlignmentProducer Configuration/AlCa Configuration/EventContent Configuration/StandardSequences
echo "/Alignment/AlCaRecoMuons/" >> .git/info/sparse-checkout
git checkout -b upsilon-prod "$COMMIT"
git log -1 --oneline
scram b -j "${SLURM_CPUS_PER_TASK:-8}"
echo BUILD_DONE
