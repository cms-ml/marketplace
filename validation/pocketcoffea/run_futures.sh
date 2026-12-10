#!/bin/bash
# Run on lxplus from the validation dir: full futures run of the 6 files; output on EOS.
IMG=/cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/cms-analysis/general/pocketcoffea:lxplus-el9-latest
OUT=/eos/user/${USER:0:1}/$USER/pocketcoffea-validation/output_futures
# /run/user/<uid> holds the Kerberos cache: without it EOS is read-only inside the image
apptainer exec -B /afs -B /cvmfs -B /eos -B /run/user/$(id -u) $IMG \
  pocket-coffea run --cfg config.py -o $OUT -e futures -s 8 -ro run_options.yaml
