#!/usr/bin/env bash
# Emenda da calibracao: kWin 1 e 2 sob ataque com pico e distribuido. Sementes de DESENVOLVIMENTO 6-10.
set -u
cd "$(dirname "$0")/../sim" || exit 1
COMMIT=$(git rev-parse --short HEAD)
docker ps --format '{{.Names}}' | grep -qx ndn-ifa || { echo "ndn-ifa parado"; exit 1; }
run() { d=$1; shift; mkdir -p "$d"
  docker exec -w "/simulation/$d" -e LD_LIBRARY_PATH=/usr/local/lib ndn-ifa \
    /simulation/build/ifa-arms "$@" --commit="$COMMIT"; }
S=results/dev/stress
one_seed() { s=$1
  for K in 1 2; do for N in 1 8 32; do for p in 40 60 80; do
    run $S/k${K}_n${N}_p${p}_s$s --arm=5 --rho=2 --nAtk=$N --fcPeak=$p --kWin=$K --tMin=5 --qFrac=0.5 --RngRun=$s
  done; done; done
}
for s in 6 7 8 9 10; do one_seed $s & done
wait
echo "stress pronto"
