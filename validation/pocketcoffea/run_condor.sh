#!/bin/bash
# Run on lxplus from the validation dir: prepare (DRY=1) or submit the 2 condor@lxplus jobs.
IMG=/cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/cms-analysis/general/pocketcoffea:lxplus-el9-latest
OUT=/eos/user/${USER:0:1}/$USER/pocketcoffea-validation/output_condor
RO=run_options_condor.yaml
if [ "$DRY" = "1" ]; then cp run_options_condor.yaml logs/ro_dry.yaml; echo "dry-run: true" >> logs/ro_dry.yaml; RO=logs/ro_dry.yaml; fi
apptainer exec -B /afs -B /cvmfs -B /eos -B /run/user/$(id -u) $IMG \
  pocket-coffea run --cfg config.py -o $OUT -e condor@lxplus -s 2 -ro $RO
