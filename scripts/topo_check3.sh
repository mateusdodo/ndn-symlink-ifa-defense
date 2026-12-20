#!/usr/bin/env bash
# P20, parte A6/A6L, no desenho previsto: A em 20 Hz + B em 60 Hz, sem ataque. Semente de DESENVOLVIMENTO 1.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/sim" || exit 1
COMMIT=$(git rev-parse --short HEAD)
docker ps --format '{{.Names}}' | grep -qx ndn-ifa || { echo "ndn-ifa parado"; exit 1; }
run() { d=$1; shift; mkdir -p "$d"
  docker exec -w "/simulation/$d" -e LD_LIBRARY_PATH=/usr/local/lib ndn-ifa \
    /simulation/build/ifa-arms "$@" --commit="$COMMIT"; }
T=results/dev/topo
run $T/x1_a6  --arm=6 --rho=0 --nUserB=1 --userBHz=60 --RngRun=1
run $T/x2_a6L --arm=6 --rho=0 --nUserB=1 --userBHz=60 --action=1 --actFrac=0.25 --RngRun=1
cd "$ROOT"
python3 scripts/isr_quick.py sim/$T/u3_a0 sim/$T/u4_a2 sim/$T/x1_a6 sim/$T/x2_a6L
