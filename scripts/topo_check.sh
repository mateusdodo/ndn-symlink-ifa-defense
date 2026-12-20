#!/usr/bin/env bash
# Testes de fumaça de --topo=2 e --nUserB (sementes de DESENVOLVIMENTO, semente 1).
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/sim" || exit 1
COMMIT=$(git rev-parse --short HEAD)
docker ps --format '{{.Names}}' | grep -qx ndn-ifa || { echo "ndn-ifa parado"; exit 1; }
run() { d=$1; shift; mkdir -p "$d"
  docker exec -w "/simulation/$d" -e LD_LIBRARY_PATH=/usr/local/lib ndn-ifa \
    /simulation/build/ifa-arms "$@" --commit="$COMMIT"; }
T=results/dev/topo
run $T/t0_a0  --arm=0 --topo=2 --RngRun=1
run $T/t1_a1  --arm=1 --rho=2 --topo=2 --RngRun=1
run $T/t2_a4  --arm=4 --rho=2 --topo=2 --qFrac=0.5 --RngRun=1
run $T/t3_a4s --arm=4 --rho=2 --topo=2 --qFrac=0.5 --noHint=1 --RngRun=1
run $T/t4_a5  --arm=5 --rho=2 --topo=2 --qFrac=0.5 --kWin=1 --RngRun=1
run $T/u0_a0  --arm=0 --nUserB=1 --userBHz=10 --RngRun=1
run $T/u1_a1  --arm=1 --rho=2 --nUserB=1 --userBHz=10 --RngRun=1
run $T/u2_a4  --arm=4 --rho=2 --nUserB=1 --userBHz=10 --qFrac=0.5 --RngRun=1
run $T/u3_a0  --arm=0 --nUserB=1 --userBHz=60 --RngRun=1
run $T/u4_a2  --arm=2 --rho=0 --rlFrac=0.25 --nUserB=1 --userBHz=60 --RngRun=1
cd "$ROOT"
python3 scripts/isr_quick.py sim/$T/t0_a0 sim/$T/t1_a1 sim/$T/t2_a4 sim/$T/t3_a4s sim/$T/t4_a5 sim/$T/u0_a0 sim/$T/u1_a1 sim/$T/u2_a4 sim/$T/u3_a0 sim/$T/u4_a2
