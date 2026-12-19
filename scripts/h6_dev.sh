#!/usr/bin/env bash
# Calibracao do theta6 (H6) com sementes de DESENVOLVIMENTO 1-3.
set -u
cd "$(dirname "$0")/../sim" || exit 1
COMMIT=$(git rev-parse --short HEAD)
docker ps --format '{{.Names}}' | grep -qx ndn-ifa || { echo "ndn-ifa parado"; exit 1; }
run() { d=$1; shift; mkdir -p "$d"
  docker exec -w "/simulation/$d" -e LD_LIBRARY_PATH=/usr/local/lib ndn-ifa \
    /simulation/build/ifa-arms "$@" --commit="$COMMIT"; }
H=results/dev/act/h6
for s in 1 2 3; do for p in 40 60 80; do
  run $H/s_a0_p${p}_s$s      --arm=0 --fcPeak=$p --RngRun=$s
  run $H/s_a6_q0_p${p}_s$s   --arm=6 --rho=0 --fcPeak=$p --RngRun=$s
  run $H/s_a6_q0.5_p${p}_s$s --arm=6 --rho=0 --fcPeak=$p --qFrac=0.5 --RngRun=$s
  run $H/w_a4_p${p}_s$s      --arm=4 --rho=2 --fcPeak=$p --RngRun=$s
  run $H/w_a6_q0.5_p${p}_s$s --arm=6 --rho=2 --fcPeak=$p --qFrac=0.5 --RngRun=$s
  for a in 0.25 0.5 1.0; do
    run $H/s_a6L_${a}_p${p}_s$s --arm=6 --rho=0 --fcPeak=$p --action=1 --actFrac=$a --RngRun=$s
    run $H/w_a6L_${a}_p${p}_s$s --arm=6 --rho=2 --fcPeak=$p --action=1 --actFrac=$a --RngRun=$s
  done
done; done
echo "h6 pronto"
