#!/usr/bin/env python3

import argparse
import os
import subprocess
import string
import logging
import hashlib
import getpass
import sys
import datetime
import json
import re
import glob

def fillTemplatedFile(template_file_name, out_file_name, template_dict):
    with open(template_file_name, "r") as templateFile:
        source = string.Template(templateFile.read())
        result = source.substitute(template_dict)
    with open(out_file_name, "w") as outFile:
        outFile.write(result)

_CAMPAIGN_SH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "campaign.sh")

def campaignTable(function, *args):
    """scripts/campaign.sh is the one table of the campaigns (detection, era,
    global tag, customise, label); ask it."""
    return subprocess.check_output(["bash", _CAMPAIGN_SH, function, *args]).decode().strip()

def campaignFromInput(das_path):
    """The campaign of a dataset (--campaign overrides it), as scripts/campaign.sh derives it."""
    if args.campaign:
        return args.campaign
    return campaignTable("campaign_from_input", das_path)

def isAlcaReco(das_path):
    """An AlCaReco input: the AlCaReco nano (makeNanoV15AlcaReco*.sh) refits its muon tracks."""
    return das_path.split(" ")[0].endswith("/ALCARECO")

def isMCInput(das_path):
    """MC: a *SIM tier (of the last dataset of the line: a weight-fix line ends with the MINIAODSIM), or an
    ALCARECO of an MC campaign (the processed datasets of data start with the run era, Run2016F-...)."""
    return "SIM" in das_path[-3:] or (isAlcaReco(das_path) and not re.match(r"Run20\d\d", das_path.split("/")[2]))

def alcarecoSkim(das_path):
    """The AlCaReco skim of the input (TkAlJpsiMuMu, TkAlUpsilonMuMu), whose tracks the AlCaReco nano refits."""
    return campaignTable("alcareco_skim_of", das_path.split(" ")[0])

def nameFromInput(das_path, tagAndProbe=False):
    """Data<label> / MC<label> (+TagAndProbe); 2016 keeps its historical order
    (MCTagAndProbePostVFP)."""
    campaign = campaignFromInput(das_path)
    label = "MC" if isMCInput(das_path) else "Data"
    tnp = "TagAndProbe" if tagAndProbe else ""
    if campaign.startswith("2016"):
        return label + tnp + campaignTable("label_of", campaign)
    return label + campaignTable("label_of", campaign) + tnp

def outputFormat():
    """rntuple or ttree: --rntuple / --ttree, else the default of the CMSSW release (scripts/campaign.sh
    default_output_format: rntuple from CMSSW 16)."""
    if args.rntuple:
        return "rntuple"
    if args.ttree:
        return "ttree"
    return campaignTable("default_output_format")

def rntupleLabel():
    """Marks the RNTuple output in the output dataset tag, NanoV15MCPostVFPRNTuple_<version>; the TTree
    output keeps the names of the earlier productions."""
    return "RNTuple" if outputFormat() == "rntuple" else ""

def gitHash(path):
    return subprocess.check_output(['git', 'log', '-1', '--format="%H"'], cwd=path).decode('UTF-8')

def gitDiff(path):
    return subprocess.check_output(['git', 'diff',], cwd=path).decode('UTF-8')

def scriptCall():
    return ' '.join(sys.argv)

# Crab submit doesn't like names over 100 chars long
# Replace last 5 characters with hash in case of duplicates after truncation
def hashedName(name, bits=5):
    if len(name) < 100:
        return name
    
    h = hashlib.sha256(name.encode('utf-8')).hexdigest()
    return name[:(100-bits)] + h[:bits]

def makeConfig(path, era, das, config_name, nThreads, isData, tagAndProbe, calib=False):
    # one script per (nano/AlCaReco nano, data/MC, nano/tag-and-probe); the campaign selects the
    # conditions inside it, the AlCaReco scripts also the skim, and calib their calibration version
    script = "./scripts/make%s%s%s%s.sh" % (era, "AlcaReco" if isAlcaReco(das) else "", "Data" if isData else "MC",
                                            "TagAndProbe" if tagAndProbe else "")
    cmd = [script, *das.split(" "), config_name, str(nThreads), campaignFromInput(das)] + (["calib"] if calib else [])
    cmd.append("--" + outputFormat())
    print(cmd)
    subprocess.call(cmd, cwd=path)

def makeWhitelist(das):
    out = subprocess.check_output([f'dasgoclient --query="site dataset={das}" -json'], shell=True)
    res = json.loads(out)
    sort = sorted(res, key = lambda x: float(str(x[u'site'][0][u'block_completion']).replace("%", "")), reverse=True)
    whitelist = []
    for r in sort:
        site = r[u'site'][0]
        if (len(whitelist) == 0 or float(str(site[u'block_completion']).strip("%")) > 75) and site[u'kind'] == u'DISK':
            whitelist.append(str(site[u'name']))
    whitelist_text = f"config.Site.whitelist = {whitelist}"
    whitelist_text += "\nconfig.section_('Debug')\nconfig.Debug.extraJDL = ['+CMS_ALLOW_OVERFLOW=False']"
    return whitelist_text

# CRAB refuses tasks with more jobs than this
_MAX_JOBS_PER_TASK = 10000

def logJobSize(das, eventsPerJob, cpuPerEvent, dbs):
    """Print the job size and, if DAS answers, the number of jobs of the whole dataset (a lumi
    mask or run range makes it smaller)."""
    hours = eventsPerJob*cpuPerEvent/3600.
    msg = "%s: %d events/job at %.3g s CPU/event = %.1f h CPU (%.1f h wall with %d threads at 90%% efficiency)" % (
        das, eventsPerJob, cpuPerEvent, hours, hours/(0.9*args.nThreads), args.nThreads)
    try:
        query = "summary dataset=%s" % das + (" instance=prod/phys03" if dbs == "phys03" else "")
        out = subprocess.check_output(["dasgoclient", "--query", query], stderr=subprocess.DEVNULL)
        nevents = json.loads(out)[0]["nevents"]
        njobs = -(-nevents//eventsPerJob)
        msg += "; dataset %d events, at most ~%d jobs" % (nevents, njobs)
        if njobs > _MAX_JOBS_PER_TASK:
            logging.warning("%s: ~%d jobs, more than CRAB's %d per task: raise --cpuHoursPerJob or split the "
                            "dataset with --runRange" % (das, njobs, _MAX_JOBS_PER_TASK))
    except Exception:
        pass
    logging.info(msg)

def submitCrab(outfile, history_file, dryRun):
    # run crab from the submit-file directory without changing this process's working
    # directory (an os.chdir here broke relative paths of the next input file)
    submit_dir = os.path.dirname(outfile)
    command = ["crab", "submit", outfile]
    if dryRun:
        command.insert(0, "echo")
    output = ["\nRunning command: %s" % " ".join(command)]
    try:
        out = subprocess.check_output(command, cwd = submit_dir).decode("UTF-8")
        sys.stdout.write(out)
    except subprocess.CalledProcessError as e:
        out = "--> Failed to submit file %s" % outfile
        logging.warning(out)
    output.append(out)
    with open(history_file, "a") as f:
        f.write("\n".join(output))

def writeHistory(path, history_file, inputFile):
    cmssw_dir = os.environ["CMSSW_BASE"]+"/src"
    # append: a second submission from the same input list on the same day must not
    # overwrite the record of the first
    with open(history_file, "a") as f:
        f.write("Submit log for inputs: %s\n" % inputFile)
        f.write("Auto-generated with command %s\n" % scriptCall())
        f.write("Script ran at %s\n" % str(datetime.datetime.now()))
        f.write("Git hash of scripts is %s" % gitHash(path))
        f.write("Git hash of CMSSW is %s\n" % gitHash(cmssw_dir))
        f.write("Git diff of scripts is \n%s\n" % gitDiff(path))
        f.write("Git diff of CMSSW is \n%s\n" % gitDiff(cmssw_dir))
        f.write("-"*80+"\n")

# files: inputs: unpublished files on the MIT ceph (e.g. the WMass ALCARECO of WMass/cmssw#54 and the gun
# ALCARECO), read by the grid jobs through the MIT xrootd door (MIT is not in AAA, so LFNs do not resolve)
_CEPH_STORE = "/ceph/submit/data/group/cms/store/"
_MIT_DOOR = "root://%s.mit.edu//data/group/cms/store/"

def doorUrls(files):
    """The xrootd URLs of the files, spread over the doors of --doors in a fixed order (file i of the
    sorted list through door i mod n), so that a task does not load a single door."""
    doors = [d.strip() for d in args.doors.split(",") if d.strip()]
    return [_MIT_DOOR % doors[i % len(doors)] + f[len(_CEPH_STORE):] for i, f in enumerate(files)]
_FILE_INPUT_KEYS = {"campaign", "sample", "customise", "tag", "primary", "cpu", "eventsPerFile"}

def parseFileInput(line):
    """A files: input line, `files:<glob under /ceph/submit/data/group/cms/store> key=value ...`, with
    campaign (scripts/campaign.sh), sample (data or mc), customise (the alcareco_nano_cff functions,
    comma-separated), tag (the output name), primary (the CRAB output primary dataset), and optionally
    cpu (the sample type of scripts/campaign.sh cpu_per_event_of, default alcareco) and eventsPerFile
    (default: counted in the first file)."""
    tokens = line.split()
    pattern = tokens[0][len("files:"):]
    meta = dict(t.split("=", 1) for t in tokens[1:])
    unknown = set(meta) - _FILE_INPUT_KEYS
    missing = {"campaign", "sample", "customise", "tag", "primary"} - set(meta)
    if unknown or missing:
        raise ValueError("%s: unknown keys %s, missing keys %s" % (line, sorted(unknown), sorted(missing)))
    if meta["sample"] not in ("data", "mc"):
        raise ValueError("%s: sample must be data or mc" % line)
    files = sorted(glob.glob(pattern))
    if not files:
        raise RuntimeError("%s: no files match %s" % (line, pattern))
    if not all(f.startswith(_CEPH_STORE) for f in files):
        raise ValueError("%s: the files must be under %s" % (line, _CEPH_STORE))
    return files, meta

def eventsInFile(path):
    out = subprocess.check_output(["edmFileUtil", "file:" + path]).decode()
    return int(re.search(r"(\d+) events", out).group(1))

def makeFileInputSubmit(path, line, nThreads, doConfig, version, storage, site):
    """Config and CRAB submit file of a files: input: userInputFiles through the MIT door, FileBased
    jobs sized by --cpuHoursPerJob (or --filesPerJob), no publication. Returns the submit file."""
    if args.calib or args.tagAndProbe:
        raise ValueError("%s: --calib and --tagAndProbe do not apply to files: inputs (the customise of the "
                         "line selects the version)" % line)
    files, meta = parseFileInput(line)
    isData = meta["sample"] == "data"
    campaign = meta["campaign"]
    label = "Data" if isData else "MC"
    name = args.era + meta["tag"] + label + campaignTable("label_of", campaign) + rntupleLabel()
    urls = doorUrls(files)

    config_name = name
    if doConfig and config_name not in configsMade:
        script = "./scripts/make%sAlcaReco%s.sh" % (args.era, label)
        cmd = [script, urls[0], config_name, str(nThreads), campaign, "", meta["customise"]]
        cmd.append("--" + outputFormat())
        print(cmd)
        subprocess.call(cmd, cwd=path)
        configsMade.append(config_name)
    config_name += "_cfg.py"
    if not os.path.isfile("/".join([path, "configs", config_name])):
        raise RuntimeError("Config file %s does not exist. Rerun with --makeConfig" % config_name)

    outname = "_".join([meta["primary"], meta["tag"], label + campaignTable("label_of", campaign)])
    if outputFormat() == "rntuple":
        outname += "_RNTuple"
    fileList = "inputfiles_%s.txt" % outname
    with open("/".join([path, "crab_submit", fileList]), "w") as f:
        f.write("\n".join(urls) + "\n")

    if args.filesPerJob > 0:
        units = args.filesPerJob
    else:
        eventsPerFile = int(meta.get("eventsPerFile", 0)) or eventsInFile(files[0])
        cpuPerEvent = float(campaignTable("cpu_per_event_of", campaign, meta["sample"], meta.get("cpu", "alcareco")))
        units = max(1, int(round(args.cpuHoursPerJob*3600/(cpuPerEvent*eventsPerFile))))
        logging.info("%s: %d files, %d events/file, %d files/job at %.3g s CPU/event = %.1f h CPU, %d jobs" % (
            meta["tag"], len(files), eventsPerFile, units, cpuPerEvent, units*eventsPerFile*cpuPerEvent/3600.,
            -(-len(files)//units)))
    if -(-len(files)//units) > _MAX_JOBS_PER_TASK:
        raise ValueError("%s: more than %d jobs: raise --cpuHoursPerJob or split the glob" % (line, _MAX_JOBS_PER_TASK))

    outfile = "/".join([path, "crab_submit", "submit" + outname + ".py"])
    fillTemplatedFile("/".join([path, "Templates", "submitCrab%sFilesTemplate" % args.era]), outfile,
        {"era": name, "threads": nThreads, "memory": nThreads*2000, "name": hashedName("_".join([outname, version])),
         "config": config_name, "filelist": fileList, "primary": meta["primary"], "units": units,
         "version": version, "outstorage": storage, "site": site, "whitelist": args.siteWhitelist.split(",")})
    logging.info("Wrote config file %s and %s" % ("/".join(outfile.split("/")[-2:]), fileList))
    return outfile

def makeSubmitFiles(inputFile, nThreads, submit, doConfig, dryRun, match_expr, version, storage, site):
    path = os.environ['CMSSW_BASE']+"/src/Configuration/WMassNanoProduction"
    if not os.path.isfile(inputFile):
        raise ValueError("Could not open file %s" % inputFile)
    inputs = [i.strip() for i in open(inputFile).readlines() if i.strip() and not i.strip().startswith("#")]

    if not inputs:
        raise RuntimeError("The input dataset %s is empty" % input_path)
    
    fname = inputFile.split("/")[-1].split(".")[0]
    date =  datetime.datetime.now().strftime("%y_%m_%d")
    history_file = "/".join([path, "history","_".join([fname, date, "submit{0}{1}_{2}.txt".format(*submit, getpass.getuser())])])
    if submit[0] != 0:
        writeHistory(path, history_file, inputFile)

    era = args.era

    for i, das in enumerate(inputs):
        if match_expr and not re.match(match_expr, das):
            continue

        if das.startswith("files:"):
            outfile = makeFileInputSubmit(path, das, nThreads, doConfig, version, storage, site)
            if submit[0] >= 1 and i % submit[0] == (submit[1]-1):
                submitCrab(outfile, history_file, dryRun)
            continue

        alcareco = isAlcaReco(das)
        if alcareco and args.tagAndProbe:
            raise ValueError("%s: the tag-and-probe nano runs on AOD, not on an AlCaReco" % das)
        if args.calib and not (alcareco and alcarecoSkim(das) == "TkAlJpsiMuMu"):
            raise ValueError("%s: --calib is the calibration version of the J/psi AlCaReco nano (TkAlJpsiMuMu)" % das)
        # the AlCaReco nano: the skim in the config and output names, NanoV15TkAlJpsiMuMuDataPostVFP, and
        # Calib for its calibration version, NanoV15TkAlJpsiMuMuCalibDataPostVFP
        calibLabel = "Calib" if args.calib else ""
        name = era + (alcarecoSkim(das) + calibLabel if alcareco else "") + nameFromInput(das, args.tagAndProbe)
        isData = not isMCInput(das)
        config_name = name 
        das_split = das.split(" ")
        if len(das_split) > 1:
            config_name += "_weightFix"
        # a per-sample fix (scripts/campaign.sh sample_tag/sample_customise) gets its own config
        sampleTag = "" if isData else campaignTable("sample_tag", das_split[0])
        if sampleTag:
            config_name += "_" + sampleTag
        if outputFormat() == "rntuple":
            config_name += "_RNTuple"

        if doConfig and config_name not in configsMade:
            makeConfig(path, era, das, config_name, nThreads, isData, args.tagAndProbe, args.calib)
            configsMade.append(config_name)

        config_name += "_cfg.py"
        config_path = "/".join([path, "configs", config_name])
        if not os.path.isfile(config_path):
            raise RuntimeError("Config file %s does not exist. Rerun with --makeConfig" % config_path)

        outname = "_".join(das.split("/")[1:(3 if isData else 2)])
        if isData:
            if args.campaign:
                # a campaign that shares its datasets with another one (2025LowPU)
                outname += "_" + args.campaign
            if args.tagAndProbe:
                outname += "_TagAndProbe"
            if args.calib:
                outname += "_Calib"
        else:
            if alcareco:
                outname += "_" + alcarecoSkim(das) + calibLabel
            outname += "_"+nameFromInput(das)
            # check if it is extension samples, where we need to add the extension number to the label
            matched = re.search("_ext(\d+)", das.split('/')[2])
            if matched:
                outname += matched.group(0)
            if len(das_split) > 1:
                name += "WeightFix"
                outname += "WeightFix"
            if args.tagAndProbe:
                outname += "TagAndProbe"

        das = das_split[0]

        run_match = re.search("(Run20\d\d[A-Z])", das)
        if isData and run_match:
            name = name.replace("Data", f"{run_match.group(1)}Data")
        # the RNTuple output: its own request, output directory and published dataset
        name += rntupleLabel()
        if outputFormat() == "rntuple":
            outname += "_RNTuple"

        requestName = hashedName("_".join([outname, version]))
        outfile = "/".join([path, "crab_submit", "submit"+outname+".py"])
        
        # job size: EventAwareLumiBased with the events that fill --cpuHoursPerJob CPU hours at the
        # campaign's grid CPU time per event (scripts/campaign.sh cpu_per_event_of); --eventsPerJob
        # sets the events directly, --lumisPerJob (data) and --filesPerJob (MC) switch to fixed
        # LumiBased / FileBased jobs
        if isData and args.lumisPerJob > 0:
            splitting, units = "LumiBased", args.lumisPerJob
        elif not isData and args.filesPerJob > 0:
            splitting, units = "FileBased", args.filesPerJob
        elif args.tagAndProbe and args.eventsPerJob <= 0:
            # the tag-and-probe nano (PAT from AOD, no CVH refit) is not timed: fixed jobs as before
            splitting, units = ("LumiBased", 10*args.nThreads) if isData else ("FileBased", 2*args.nThreads)
        else:
            splitting = "EventAwareLumiBased"
            cpuPerEvent = float(campaignTable("cpu_per_event_of", campaignFromInput(das), "data" if isData else "mc",
                                              ("alcarecocalib" if args.calib else "alcareco") if alcareco else "nano"))
            units = args.eventsPerJob if args.eventsPerJob > 0 else max(1000, int(round(args.cpuHoursPerJob*3600/cpuPerEvent, -3)))
            logJobSize(das, units, cpuPerEvent, "phys03" if len(das_split) > 1 else "global")

        extra = ""
        runRange = args.runRange or (campaignTable("run_range_of", campaignFromInput(das)) if isData else "")
        if isData and runRange:
            extra += f"config.Data.runRange = '{runRange}'\n"
        lumiMask = args.lumiMask or ((campaignTable("dataset_lumi_mask_of", das)
                                      or campaignTable("lumi_mask_of", campaignFromInput(das))) if isData else "")
        if isData and lumiMask:
            extra += f"config.Data.lumiMask = '{lumiMask}'\n"

        fillTemplatedFile("/".join([path, "Templates", "submitCrab%sTemplate" % era]),
            outfile, 
            {"era" : name, "splitting" : splitting,
                "threads" : nThreads, "memory" : nThreads*2000, "name" : requestName, 
                "input" : das, "config" : config_name, "units" : units,
                "dbs" : "global" if len(das_split) == 1 else "phys03",
                "useParent" : "False" if len(das_split) == 1 else "True",
                "version" : version, "outstorage" : storage, "site" : site,
                "extra" : extra
            })
        logging.info("Wrote config file %s" % "/".join(outfile.split("/")[-2:]))
        if submit[0] >= 1 and i % submit[0] == (submit[1]-1):
            submitCrab(outfile, history_file, dryRun)

parser = argparse.ArgumentParser()
parser.add_argument('-v', '--version', type=str, required=True, help='Version label to append to output tag')
parser.add_argument('--dryRun', action='store_true', help='print submit commands rather than executing them')
parser.add_argument('--makeConfig', action='store_true', help='run cmsDriver to build config file')
parser.add_argument('--tagAndProbe', action='store_true', help='Submit tag and probe nano')
parser.add_argument('--calib', action='store_true',
    help='the calibration version of the J/psi AlCaReco nano (TkAlJpsiMuMu inputs only): also the two-track '
         'J/psi refit with the payload from which the module-level corrections are derived; the config, output '
         'tag and request name get Calib')
_format = parser.add_mutually_exclusive_group()
_format.add_argument('--rntuple', action='store_true',
    help='write the NanoAOD as RNTuple (the default from CMSSW 16; fails before): the config gets _RNTuple, the '
         'request and output names _RNTuple and the dataset tag RNTuple')
_format.add_argument('--ttree', action='store_true',
    help='write the NanoAOD as TTree (the default before CMSSW 16), with the names of the earlier productions')
parser.add_argument('-i', '--inputFiles', required=True, type=str, nargs='*', help='inputFiles to process')
parser.add_argument('-m', '--filterExpr', default='', type=str, help='Expression to filter out files from the input list')
parser.add_argument('-s', '--submit', type=int, nargs=2, help='Number of splits to make, which split to submit' \
        ' ex: 1 1 for all, 2 1 for every second file', default=(0,0))
parser.add_argument('-j', '--nThreads', type=int, default=4,
    help="number of threads (make sure its consistent if you're not regenerating configs); the CVH refit is multithreaded in CMSSW_15_0")
parser.add_argument('--cpuHoursPerJob', type=float, default=8,
    help="CPU hours per job (all threads together): the events per job are this over the campaign's grid "
         "CPU time per event (scripts/campaign.sh cpu_per_event_of). Default 8 h, ~2.2 h wall with 4 threads")
parser.add_argument('--eventsPerJob', type=int, default=0,
    help='events per job (EventAwareLumiBased) instead of the CPU budget')
parser.add_argument('--lumisPerJob', type=int, default=0,
    help='fixed lumi sections per job for data (LumiBased) instead of events, e.g. for recovery tasks')
parser.add_argument('--filesPerJob', type=int, default=0,
    help='fixed input files per job for MC (FileBased) instead of events')
parser.add_argument('--era', type=str, default='NanoV15', help='production label: selects scripts/make<era><Sample>.sh and Templates/submitCrab<era>Template')
parser.add_argument('--storage', default='/store/group/cmst3/group/wmass/w-mass-13TeV/NanoAOD', type=str, help='Storage path of output Ntuples(default CERN storage)')
parser.add_argument('--doors', default='submit50', type=str,
    help='MIT xrootd doors that files: inputs are read through, comma-separated (e.g. submit50,submit51,...,submit59); '
         'the files of a task are spread over them in a fixed order (default: submit50)')
parser.add_argument('--site', default='T2_CH_CERN', type=str, help='Site of the output storage(default:T2_CH_CERN)')
parser.add_argument('--campaign', default='', type=str, help='campaign of every input (scripts/campaign.sh), instead of deriving it from the dataset name; needed for 2025LowPU, which shares its datasets with 2025')
parser.add_argument('--runRange', default='', type=str, help='CRAB run range for data (default: the campaign\'s, scripts/campaign.sh run_range_of)')
parser.add_argument('--lumiMask', default='', type=str, help='CRAB lumi mask (JSON file or URL) for data')
parser.add_argument('--siteWhitelist', default='T2_US_MIT,T2_US_Nebraska,T2_US_Wisconsin,T2_US_Purdue,T2_US_UCSD',
    type=str, help='execution sites of files: inputs (comma-separated), which the jobs read through the MIT xrootd door')

args = parser.parse_args()
if args.submit[1] > args.submit[0] or (args.submit[1] == 0 and args.submit[1] != args.submit[0]):
    raise ValueError("Second argument of --submit must be non-zero and less than first argument. " \
                        " Instead found %i %i" % args.submit)

logging.basicConfig(level=logging.INFO)

configsMade = []
for i in args.inputFiles:
    makeSubmitFiles(i, args.nThreads, args.submit, args.makeConfig, args.dryRun, args.filterExpr, args.version, args.storage, args.site)

