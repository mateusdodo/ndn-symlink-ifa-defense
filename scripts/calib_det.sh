#!/usr/bin/env bash
# Calibracao de kWin e tMin (A5) nas sementes de DESENVOLVIMENTO 6-10. Regra: docs/PROTOCOL.md.
set -u
cd "$(dirname "$0")/../sim" || exit 1
COMMIT=$(git rev-parse --short HEAD)
docker ps --format '{{.Names}}' | grep -qx ndn-ifa || { echo "ndn-ifa parado"; exit 1; }
run() { d=$1; shift; mkdir -p "$d"
  docker exec -w "/simulation/$d" -e LD_LIBRARY_PATH=/usr/local/lib ndn-ifa \
    /simulation/build/ifa-arms "$@" --commit="$COMMIT"; }
C=results/dev/calib
one_seed() { s=$1
  for K in 1 2 3; do for T in 2 5 10; do
    for p in 0 40 60 80; do
      run $C/k${K}_t${T}_rho0_p${p}_s$s --arm=5 --rho=0 --fcPeak=$p --kWin=$K --tMin=$T --RngRun=$s
    done
    run $C/k${K}_t${T}_rho2_p0_s$s --arm=5 --rho=2 --kWin=$K --tMin=$T --RngRun=$s
  done; done
}
for s in 6 7 8 9 10; do one_seed $s & done
wait
echo "calibracao pronta"
