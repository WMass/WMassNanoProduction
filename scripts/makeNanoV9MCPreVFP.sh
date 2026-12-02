#!/bin/bash

if [[ $# -ne 3 ]]; then
    echo "Usage: $0 <das_path> <name> <nthreads>" >&2
    exit 1
fi

das_name=$1
name=$2
nThreads=$3
nevents=1000

cmsDriver.py RECO --conditions 106X_mcRun2_asymptotic_preVFP_v11 \
    --datatier NANOAODSIM --eventcontent NANOAODSIM \
    --era Run2_2016_HIPM,run2_nanoAOD_106Xv2 \
    --customise Configuration/DataProcessing/Utils.addMonitoring,PhysicsTools/NanoAOD/nano_cff.nanoGenWmassCustomize \
    --filein "dbs:${das_name}" --fileout "file:${name}.root" --nThreads "${nThreads}" --no_exec \
    --python_filename "configs/${name}_cfg.py" --mc \
    --scenario pp --step NANO -n "$nevents"
