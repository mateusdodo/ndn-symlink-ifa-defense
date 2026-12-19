#!/usr/bin/env bash
# Atividade 9: A5 (e A5L) no simulador contra o Python. Sementes de DESENVOLVIMENTO (6).
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/sim" || exit 1
COMMIT=$(git rev-parse --short HEAD)
docker ps --format '{{.Names}}' | grep -qx ndn-ifa || { echo "ndn-ifa parado: rode 'bash start-docker.sh' dentro de sim/"; exit 1; }
run() { d=$1; shift; mkdir -p "$d"
  docker exec -w "/simulation/$d" -e LD_LIBRARY_PATH=/usr/local/lib ndn-ifa \
    /simulation/build/ifa-arms "$@" --commit="$COMMIT"; }
D=results/dev/det
run $D/c1 --arm=5 --rho=2 --RngRun=6
run $D/c2 --arm=5 --rho=0 --fcPeak=60 --RngRun=6
run $D/c3 --arm=5 --rho=2 --nAtk=8 --RngRun=6
run $D/c4 --arm=5 --rho=2 --action=1 --actFrac=0.5 --RngRun=6
cd "$ROOT"
python3 ml/check_sim_vs_py.py sim/results/dev/det/c1 sim/results/dev/det/c2 sim/results/dev/det/c3 sim/results/dev/det/c4
for c in c1 c2 c3 c4; do echo "== $c"
  grep -E '^(kWin|tMin|detFirst|action|actDrops|hintSent)=' sim/results/dev/det/$c/meta.txt; done
