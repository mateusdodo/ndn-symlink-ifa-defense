#!/usr/bin/env bash
# Segunda rodada: qFrac = 0 em topo = 2 (controle do hint) e A6/A6L com usuario B. Sementes de DESENVOLVIMENTO (semente 1).
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/sim" || exit 1
COMMIT=$(git rev-parse --short HEAD)
docker ps --format '{{.Names}}' | grep -qx ndn-ifa || { echo "ndn-ifa parado"; exit 1; }
run() { d=$1; shift; mkdir -p "$d"
  docker exec -w "/simulation/$d" -e LD_LIBRARY_PATH=/usr/local/lib ndn-ifa \
    /simulation/build/ifa-arms "$@" --commit="$COMMIT"; }
T=results/dev/topo2
run $T/v1_a4q0  --arm=4 --rho=2 --topo=2 --RngRun=1
run $T/v2_a4sq0 --arm=4 --rho=2 --topo=2 --noHint=1 --RngRun=1
run $T/w1_a6    --arm=6 --rho=0 --fcPeak=40 --nUserB=1 --userBHz=60 --RngRun=1
run $T/w2_a6L   --arm=6 --rho=0 --fcPeak=40 --nUserB=1 --userBHz=60 --action=1 --actFrac=0.25 --RngRun=1
run $T/w3_a2    --arm=2 --rho=0 --fcPeak=40 --nUserB=1 --userBHz=60 --rlFrac=0.25 --RngRun=1
run $T/w4_a0    --arm=0 --fcPeak=40 --nUserB=1 --userBHz=60 --RngRun=1
cd "$ROOT"
python3 scripts/isr_quick.py sim/$T/v1_a4q0 sim/$T/v2_a4sq0 sim/$T/w1_a6 sim/$T/w2_a6L sim/$T/w3_a2 sim/$T/w4_a0
