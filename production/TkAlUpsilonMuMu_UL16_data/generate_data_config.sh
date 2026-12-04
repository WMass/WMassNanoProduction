#!/usr/bin/env bash
# CRAB pset of the TkAlUpsilonMuMu data ALCARECO: RAW2DIGI,L1Reco,RECO,ALCA:TkAlUpsilonMuMu with the
# post-era customisation of the official UL2016 re-reco (as the J/psi lanes of issue #51) and the
# ALCARECO split level 1 (readable in CMSSW >= 15_0, see Alignment/CommonAlignmentProducer/python/alcarecoSplitLevel.py).
# Run inside cmssw-el7, after cmsenv in the area made by build_area.sh.
#   usage: generate_data_config.sh OUTPUT_CFG INPUT_RAW_FILE MAX_EVENTS
set -euo pipefail
if [[ $# -ne 3 ]]; then
    printf 'Usage: bash %s OUTPUT_CFG INPUT_RAW_FILE MAX_EVENTS\n' "$0" >&2
    exit 2
fi
output_cfg=$1; input_file=$2; max_events=$3
if [[ -z ${CMSSW_BASE:-} || ! -d $CMSSW_BASE/src/Alignment/AlCaRecoMuons ]]; then
    printf 'Run cmsenv in the area made by build_area.sh first.\n' >&2
    exit 2
fi
if [[ -e "$output_cfg" ]]; then
    printf 'Refusing to overwrite %s\n' "$output_cfg" >&2
    exit 2
fi
cmsDriver.py RECO \
    --step RAW2DIGI,L1Reco,RECO,ALCA:TkAlUpsilonMuMu \
    --data --scenario pp --era Run2_2016 \
    --conditions 106X_dataRun2_v27 \
    --customise Configuration/DataProcessing/RecoTLR.customisePostEra_Run2_2016,Alignment/CommonAlignmentProducer/alcarecoSplitLevel.setAlcaRecoSplitLevel \
    --eventcontent ALCARECO --datatier ALCARECO \
    --runUnscheduled --nThreads 4 \
    --filein "$input_file" --fileout file:TkAlUpsilonMuMu.root \
    --customise_commands 'process.options.wantSummary = cms.untracked.bool(True)' \
    --python_filename "$output_cfg" --no_exec -n "$max_events"
