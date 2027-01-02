#!/usr/bin/env bash
# Reproduce the measurement. run_all.sh [STAGE ...]; stages in order: selftest inputs wp closures data systematics final (default: all).
# Environment: LCG_109 (set up below). WORK (caches, logs; default ../work/run3), NPROC parallel processes (default 3), SKIMS, QCD.
# Memory: below about 7 GB with 3 processes. A cache is always built by one process before others read it.
# Script exit codes: 0 ok, 1 bad fits, 3 one-sided or refused bins (all are results). A Traceback or a missing OUT= is a failure.
cd "$(dirname "$0")" || exit 2
set +u; source /cvmfs/sft.cern.ch/lcg/views/LCG_109/x86_64-el9-gcc15-opt/setup.sh; export OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
WORK=${WORK:-$(cd .. && pwd)/work/run3}; NPROC=${NPROC:-3}; SKIMS=${SKIMS:-../work/skim}; QCD=${QCD:-../work/qcd}
mkdir -p "$WORK/logs" results plots/fits
SK=../../../plugins/jet-calibration/skills; J=$SK/jet-tagging-sf/scripts
A="--skims $SKIMS --samples ../condor/samples.json --golden ../work/golden.json --lumi-csv ../work/lumibyls.csv"
WT="python3 $SK/boosted-wtop-sf/scripts/wtop_sf.py $A"
BT="python3 $SK/btag-sf-ttbar/scripts/btag_ttbar_sf.py $A"
WPS="W:5p0:0.668 W:1p0:0.934 W:0p5:0.974 WMD:2p5:0.642 WMD:1p0:0.842 WMD:0p5:0.907 Top:1p0:0.495 Top:0p5:0.733 Top:0p1:0.958"
BWPS="L M T"

run() { # NAME COMMAND...
  local name=$1 log=$WORK/logs/$1.log; shift
  "$@" >"$log" 2>&1; local code=$?
  echo "EXIT=$code" >>"$log"
  if grep -q '^Traceback' "$log" || ! grep -q '^OUT=' "$log"; then echo "FAILED $name exit $code (see $log)"; echo "$name" >>"$WORK/logs/FAILED"; else echo "done $name exit $code"; fi
}
par() { while [ "$(jobs -rp | wc -l)" -ge "$NPROC" ]; do wait -n; done; run "$@" & }
# data and simulation fits share the helper: wt NAME TAGGER WP CUT OPTIONS...
wt() { local how=$1 name=$2 t=$3 w=$4 c=$5; shift 5; $how "$name" $WT --tagger "$t" --wp-name "$w" --cut "$c" --out "results/$name.json" "$@"; }
bt() { local how=$1 name=$2 w=$3; shift 3; $how "$name" $BT --wp "$w" --out "results/$name.json" "$@"; }

selftest() {
  python3 $J/sf_fit.py --selftest --toys 100 >"$WORK/logs/selftest_fit.log" 2>&1; echo "sf_fit selftest EXIT=$?"
  python3 $J/combine_shifts.py --selftest >"$WORK/logs/selftest_combine.log" 2>&1; echo "combine_shifts selftest EXIT=$?"
}
inputs() { run check_inputs python3 check_inputs.py; cp "$WORK/logs/check_inputs.log" results/; run controls sh -c "python3 controls.py --work $WORK && echo OUT=controls.json"; }
wp() { run wp_check python3 $SK/boosted-wtop-sf/scripts/derive_wp.py --dir $QCD --xsec $QCD/xsec.json --check ../wp_official.json --out results/wp_check_derived.json; cp "$WORK/logs/wp_check.log" results/; }

closures() {
  local C="--closure 0.9 --closure-mode both --split-seeds 1-8 --closure-lumi 12 --cache $WORK/w_closure.npz"
  local B="--closure 0.95 --closure-mode both --split-seeds 1-8 --closure-lumi 12 --cache $WORK/b_closure.npz"
  local first=run x t w c
  for x in $WPS; do IFS=: read -r t w c <<<"$x"; wt $first "closure_${t}_$w" "$t" "$w" "$c" $C; first=par; done
  bt run closure_b_L L $B
  for w in M T; do bt par "closure_b_$w" $w $B; done
  for w in $BWPS; do for f in 1.3 0.7 1.0; do bt par "stress_b_${w}_$f" $w --closure 0.95 --closure-light $f --closure-lumi 12 --cache "$WORK/b_closure.npz"; done; done
  wait
}

data() {
  local first=run x t w c
  for x in $WPS; do IFS=: read -r t w c <<<"$x"; wt $first "data_${t}_$w" "$t" "$w" "$c" --cache "$WORK/w_data.npz" --plots plots/fits; first=par; done
  bt run data_b_L L --cache "$WORK/b_data.npz" --plots plots/fits
  for w in M T; do bt par "data_b_$w" $w --cache "$WORK/b_data.npz" --plots plots/fits; done
  wait
}

systematics() {
  local x t w c e first
  # each new selection builds its cache with one process first
  wt run eraG_W_1p0 W 1p0 0.934 --era G --cache "$WORK/w_G.npz"
  wt run eraH_W_1p0 W 1p0 0.934 --era H --cache "$WORK/w_H.npz"
  wt run mu30_W_1p0 W 1p0 0.934 --mu-pt 30 --cache "$WORK/w_mu30.npz"
  bt run eraG_b_M M --era G --cache "$WORK/b_G.npz"
  bt run eraH_b_M M --era H --cache "$WORK/b_H.npz"
  for x in $WPS; do IFS=: read -r t w c <<<"$x"
    wt par "r005_${t}_$w" "$t" "$w" "$c" --ratio-prior 0.05 --cache "$WORK/w_data.npz"
    wt par "r040_${t}_$w" "$t" "$w" "$c" --ratio-prior 0.4 --cache "$WORK/w_data.npz"
    wt par "mrange_${t}_$w" "$t" "$w" "$c" --mrange 60 200 --cache "$WORK/w_data.npz"
    if [ "$t:$w" != "W:1p0" ]; then
      wt par "eraG_${t}_$w" "$t" "$w" "$c" --era G --cache "$WORK/w_G.npz"
      wt par "eraH_${t}_$w" "$t" "$w" "$c" --era H --cache "$WORK/w_H.npz"
      wt par "mu30_${t}_$w" "$t" "$w" "$c" --mu-pt 30 --cache "$WORK/w_mu30.npz"
    fi
  done
  for w in $BWPS; do
    bt par "r005_b_$w" $w --ratio-prior 0.05 --cache "$WORK/b_data.npz"
    bt par "r040_b_$w" $w --ratio-prior 0.4 --cache "$WORK/b_data.npz"
    bt par "lbins7_b_$w" $w --lbins 7 --cache "$WORK/b_data.npz"
    if [ "$w" != M ]; then
      bt par "eraG_b_$w" $w --era G --cache "$WORK/b_G.npz"
      bt par "eraH_b_$w" $w --era H --cache "$WORK/b_H.npz"
    fi
    for f in 0 0.3 0.7; do par "qcd_b_${w}_$f" python3 ../inject_qcd.py $f $A --wp $w --closure 0.95 --split-seeds 1-8 --closure-lumi 12 --cache "$WORK/b_closure.npz" --out "results/qcd_b_${w}_$f.json"; done
  done
  wait
}

final() {
  local t w
  for t in W WMD Top b; do
    local files=() clos=()
    case $t in W) ws="5p0 1p0 0p5";; WMD) ws="2p5 1p0 0p5";; Top) ws="1p0 0p5 0p1";; b) ws="L M T";; esac
    for w in $ws; do files+=("results/data_${t}_$w.json"); clos+=("results/closure_${t}_$w.json"); done
    python3 $J/judge_bins.py --out "results/final_$t.json" --closure "${clos[@]}" -- "${files[@]}" >"$WORK/logs/judge_$t.log" 2>&1; echo "judge $t EXIT=$?"
    for w in $ws; do
      if [ "$t" = b ]; then
        python3 $J/combine_shifts.py same "results/data_b_$w.json" "results/r005_b_$w.json" "results/r040_b_$w.json" --out "results/shift_ratio_b_$w.json"
        python3 $J/combine_shifts.py nested "results/data_b_$w.json" "results/lbins7_b_$w.json" --out "results/shift_binning_b_$w.json"
      else
        python3 $J/combine_shifts.py same "results/data_${t}_$w.json" "results/r005_${t}_$w.json" "results/r040_${t}_$w.json" --out "results/shift_ratio_${t}_$w.json"
        python3 $J/combine_shifts.py nested "results/data_${t}_$w.json" "results/mrange_${t}_$w.json" --out "results/shift_range_${t}_$w.json"
        python3 $J/combine_shifts.py nested "results/data_${t}_$w.json" "results/mu30_${t}_$w.json" --out "results/shift_mupt_${t}_$w.json"
      fi
      python3 $J/combine_shifts.py era "results/eraG_${t}_$w.json" "results/eraH_${t}_$w.json" --out "results/shift_era_${t}_$w.json"
    done >"$WORK/logs/shifts_$t.log" 2>&1
    grep -E 'error|Traceback' "$WORK/logs/shifts_$t.log"
  done
  python3 make_summary.py && python3 make_plots.py && python3 check_results.py
}

[ $# -eq 0 ] && set -- selftest inputs wp closures data systematics final
rm -f "$WORK/logs/FAILED"
for s in "$@"; do echo "== $s $(date +%T)"; "$s"; done
[ -e "$WORK/logs/FAILED" ] && { echo "FAILED JOBS:"; cat "$WORK/logs/FAILED"; exit 1; }
exit 0
