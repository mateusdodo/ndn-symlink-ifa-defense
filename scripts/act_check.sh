#!/usr/bin/env bash
# Uso: bash scripts/act_check.sh build | reg | smoke   (de qualquer pasta)
set -u
cd "$(dirname "$0")/../sim" || exit 1
COMMIT=$(git rev-parse --short HEAD)
docker ps --format '{{.Names}}' | grep -qx ndn-ifa || { echo "ndn-ifa parado: rode 'bash start-docker.sh' dentro de sim/"; exit 1; }
run() { d=$1; shift; mkdir -p "$d"
  docker exec -w "/simulation/$d" -e LD_LIBRARY_PATH=/usr/local/lib ndn-ifa \
    /simulation/build/ifa-arms "$@" --commit="$COMMIT"; }
B=results/dev/act
case "${1:-}" in
build)
  docker exec -w /simulation ndn-ifa ./waf build 2>&1 | tail -25 ;;
reg)
  n=0; for d in $B/before/*; do [ -s "$d/isr.csv" ] && n=$((n+1)); done
  [ "$n" -eq 9 ] || { echo "baseline incompleto em $B/before ($n de 9)"; exit 1; }
  for s in 1 2 3; do
    run $B/after/a4_s$s --arm=4 --rho=2 --RngRun=$s
    run $B/after/a6_s$s --arm=6 --rho=0 --fcPeak=60 --qFrac=0.5 --RngRun=$s
    run $B/after/a2_s$s --arm=2 --rho=2 --rlFrac=0.5 --RngRun=$s
  done
  bad=0
  for d in $B/before/*; do b=$(basename "$d")
    for f in isr.csv faces.csv; do
      cmp -s "$d/$f" "$B/after/$b/$f" || { echo "DIVERGE: $b/$f"; bad=1; }
    done
  done
  [ $bad -eq 0 ] && echo "REGRESSAO OK: 9 execucoes identicas" ;;
smoke)
  run $B/t1 --arm=4 --rho=2 --action=1 --actFrac=0.5 --RngRun=1
  run $B/t2 --arm=6 --rho=0 --fcPeak=60 --action=1 --actFrac=0.25 --RngRun=1
  run $B/t3 --arm=6 --rho=0 --fcPeak=60 --action=1 --actFrac=0 --RngRun=1
  run $B/t3ref --arm=0 --fcPeak=60 --RngRun=1
  if cmp -s $B/t3/isr.csv $B/t3ref/isr.csv && cmp -s $B/t3/faces.csv $B/t3ref/faces.csv; then echo "T3 OK"; else echo "T3 DIVERGE"; fi
  run $B/t4 --arm=6 --rho=0 --action=2 --RngRun=1
  run $B/t5 --arm=4 --rho=2 --noHint=1 --RngRun=1
  for t in t1 t2 t4 t5; do echo "== $t"
    grep -E '^(action|actFrac|actDrops|noHint|hintSent|normalSent|blackhole_q|nHint|bytesHint)=' $B/$t/meta.txt; done
  echo "== t4: isr.csv, segundos 10 a 14"; sed -n '12,16p' $B/t4/isr.csv ;;
*) echo "uso: build | reg | smoke" ;;
esac
