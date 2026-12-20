#!/usr/bin/env bash
# A6s: A6 sem Forwarding Hint (--noHint=1). Sementes de DESENVOLVIMENTO 1-3.
set -u
cd "$(dirname "$0")/../sim" || exit 1
COMMIT=$(git rev-parse --short HEAD)
docker ps --format '{{.Names}}' | grep -qx ndn-ifa || { echo "ndn-ifa parado"; exit 1; }
run() { d=$1; shift; mkdir -p "$d"
  docker exec -w "/simulation/$d" -e LD_LIBRARY_PATH=/usr/local/lib ndn-ifa \
    /simulation/build/ifa-arms "$@" --commit="$COMMIT"; }
H=results/dev/act/h6
for s in 1 2 3; do for p in 40 60 80; do
  run $H/w_a6s_q0.5_p${p}_s$s --arm=6 --rho=2 --fcPeak=$p --qFrac=0.5 --noHint=1 --RngRun=$s
done; done
echo "h6s pronto"
