#!/usr/bin/env bash
# Portao de decisao do E6: em topo=2 (onde o hint e necessario), o custo do falso positivo com atacante junto reaparece?
# Sementes de DESENVOLVIMENTO 1-3.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/sim" || exit 1
COMMIT=$(git rev-parse --short HEAD)
docker ps --format '{{.Names}}' | grep -qx ndn-ifa || { echo "ndn-ifa parado"; exit 1; }
run() { d=$1; shift; mkdir -p "$d"
  docker exec -w "/simulation/$d" -e LD_LIBRARY_PATH=/usr/local/lib ndn-ifa \
    /simulation/build/ifa-arms "$@" --commit="$COMMIT"; }
G=results/dev/gate
for s in 1 2 3; do
  run $G/a4_s$s  --arm=4 --rho=2 --fcPeak=60 --topo=2 --qFrac=0.5 --RngRun=$s
  run $G/a6_s$s  --arm=6 --rho=2 --fcPeak=60 --topo=2 --qFrac=0.5 --RngRun=$s
  run $G/a6l_s$s --arm=6 --rho=2 --fcPeak=60 --topo=2 --action=1 --actFrac=0.5 --RngRun=$s
done
cd "$ROOT"
python3 - <<'PY'
import csv
def isr(d):
    sent = dl = 0
    for r in csv.DictReader(open(f'{d}/isr.csv')):
        if 10 <= int(r['sec']) < 25:
            sent += int(r['sent']); dl += int(r['recvDl'])
    return 100.0 * dl / sent
base = 'sim/results/dev/gate'
avg = {a: sum(isr(f'{base}/{a}_s{s}') for s in (1, 2, 3)) / 3 for a in ('a4', 'a6', 'a6l')}
c6, c6l = avg['a6'] - avg['a4'], avg['a6l'] - avg['a4']
print(f"topo=2, rho=2, pico 60 Hz, qFrac 0,5 (media de 3 sementes): ISR A4 {avg['a4']:.1f} | A6 {avg['a6']:.1f} | A6L {avg['a6l']:.1f}")
print(f"CFP(A6) = {c6:+.1f} p.p.; CFP(A6L) = {c6l:+.1f} p.p.; A6 - A6L = {c6 - c6l:+.1f} p.p.")
print('PORTAO:', 'PASSA (a lacuna existe quando o hint e obrigatorio: o E6 se justifica)' if c6 - c6l <= -5 else 'NAO PASSA (sem lacuna relevante: foque na escrita)')
PY
