#!/usr/bin/env bash
# Wait until every job of a cluster has ended or is held, then copy the skims from EOS to work/skim and list missing jobs in jobs_resubmit.txt.
# Usage: collect.sh <cluster log> [outdir]      Exit 0 complete, 1 jobs missing.
source /cvmfs/sft.cern.ch/lcg/views/LCG_109/x86_64-el9-gcc15-opt/setup.sh >/dev/null 2>&1
cd "$(dirname "$0")"; L=$1; O=${2:-/store/user/$USER/jet-calibration/skim_v1}; D=../work/skim; mkdir -p "$D"
n=$(grep -c '^000' "$L")
while :; do
  e=$(grep -E '^(005|009|012) ' "$L" | awk '{print $2}' | sort -u | wc -l); [ "$e" -ge "$n" ] && break; sleep 60
done
echo "submitted $n; exit codes:"; grep -A2 '^005' "$L" | grep -o 'return value [0-9]*' | sort | uniq -c; echo "held: $(grep -c '^012' "$L")"
xrdfs root://cmseos.fnal.gov ls "$O" | grep npz | xargs -P 4 -I{} sh -c 'f=$(basename {}); [ -s '"$D"'/$f ] || xrdcp -s root://cmseos.fnal.gov/{} '"$D"'/$f'
: > jobs_resubmit.txt
while read -r id rest; do [ -s "$D/output_$id.npz" ] || echo "$id $rest" >> jobs_resubmit.txt; done < jobs.txt
echo "COPIED=$(ls "$D"/*.npz | wc -l) MISSING=$(wc -l < jobs_resubmit.txt) SIZE=$(du -sh "$D" | cut -f1)"; cut -d' ' -f1 jobs_resubmit.txt | tr '\n' ' '
[ ! -s jobs_resubmit.txt ]
