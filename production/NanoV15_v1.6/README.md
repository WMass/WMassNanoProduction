# MuOnia low-pT tag and probe for 2016 postVFP

Use the matching NanoV15_v1.6 tags of WMass/cmssw and WMass/WMassNanoProduction
on CMSSW_16_0_11. Use an el9 worker with x86-64-v3 support. Build and run
`scripts/prepareSandbox.sh` as described in the main README. Use a valid CMS proxy
and the production CRAB client.

The independent general and standalone tracks require AOD. The input list
selects ordinary 21Feb2020 UL2016 MuOnia AOD, runs F, G and H. As for the
SingleMuon production, apply certified luminosity sections in analysis.
There is no online selection added to the events. This is a full-stream nano.
For each of the three 2016 muon plus track Upsilon paths, check both HLT and
the corresponding TrigObj bit. Tag and track objects in one event do not
uniquely identify a pair. Account for the HLT track leg in the denominator.

From `$CMSSW_BASE/src/Configuration/WMassNanoProduction`, generate the
configuration and inspect the three CRAB request files without submitting.

```bash
scripts/prepareCrab.py --makeConfig --lowPtTnP --rntuple -v v1p6 -j 4 \
    -i inputs/muonia_postVFP_TnP.txt --site T3_US_MIT --storage /store/group/zmass/NanoAOD
```

Check the direct RNTuple output module, the empty PAT and final muon selectors,
the 1 GeV general-track cut, the five impact-parameter tables and the Upsilon
trigger object selections. Check the CRAB sandbox, storage access and that
no task is already active under each request name.

For a first task, repeat the command with `-m '/MuOnia/Run2016F-'` and
`--submit 1 1`. Record the task ID from the CRAB output. Check the first
transferred file, its Events, Runs and LuminosityBlocks RNTuples, and DBS
publication. Select the remaining eras with `-m '/MuOnia/Run2016[GH]-'`.
Check each task individually and retain the submission history. Use the
original task for resubmissions.
