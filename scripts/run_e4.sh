#!/usr/bin/env bash
# E4 (sobrecusto do desvio): sementes 201-205, binario final, execucao SEQUENCIAL com a maquina sem outra carga.
set -u
cd "$(dirname "$0")/../sim" || exit 1
COMMIT=$(git rev-parse --short HEAD)
docker ps --format '{{.Names}}' | grep -qx ndn-ifa || { echo "ndn-ifa parado"; exit 1; }
[ "$(pgrep -fc ifa-arms)" -eq 0 ] || { echo "ha simulacao rodando; espere terminar"; exit 1; }
configs=("4 0 0 0" "4 1000 0 0" "4 10000 0 0" "4 0 100 0" "4 0 10000 0" "4 0 1000000 0" "0 0 0 0" "1 0 0 0" "4 0 0 1")   # arm fibN suspN noHint
seeds=(201 202 203 204 205)
n=${#configs[@]}
for si in "${!seeds[@]}"; do
  run=${seeds[$si]}
  for ((j = 0; j < n; j++)); do
    read -r arm fibN suspN nh <<< "${configs[$(( (j + si) % n ))]}"
    d=results/e4/arm${arm}_fib${fibN}_susp${suspN}_nh${nh}_run${run}
    [ -f "$d/done" ] && continue
    rm -rf "$d"; mkdir -p "$d"
    if docker exec -w /simulation/$d -e LD_LIBRARY_PATH=/usr/local/lib ndn-ifa /simulation/build/ifa-arms \
         --arm=$arm --rho=2 --fibN=$fibN --suspN=$suspN --noHint=$nh --RngRun=$run --commit=$COMMIT && [ -s "$d/meta.txt" ]; then
      touch "$d/done"
    else
      echo "FALHOU $d"
    fi
  done
done
docker exec ndn-ifa chown -R "$(id -u):$(id -g)" /simulation
echo "e4 pronto"
