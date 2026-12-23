#!/usr/bin/env bash
# Validacao do simulador em topo=2 (V1 a V5 da Secao 4.3.5), prometida no protocolo para o E5. Sementes de DESENVOLVIMENTO 1-3.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/sim" || exit 1
COMMIT=$(git rev-parse --short HEAD)
docker ps --format '{{.Names}}' | grep -qx ndn-ifa || { echo "ndn-ifa parado"; exit 1; }
run() { d=$1; shift; mkdir -p "$d"
  docker exec -w "/simulation/$d" -e LD_LIBRARY_PATH=/usr/local/lib ndn-ifa \
    /simulation/build/ifa-arms "$@" --commit="$COMMIT"; }
V=results/dev/val2
for s in 1 2 3; do
  run $V/a0_s$s --arm=0 --topo=2 --RngRun=$s
  run $V/a1_s$s --arm=1 --rho=2 --topo=2 --RngRun=$s
done
run $V/a1_rep --arm=1 --rho=2 --topo=2 --RngRun=1
cd "$ROOT"
python3 - <<'PY'
import csv, hashlib
B = 'sim/results/dev/val2'
def win(d):
    sent = dl = anyr = 0; ds = 0.0
    for r in csv.DictReader(open(f'{d}/isr.csv')):
        if 10 <= int(r['sec']) < 25:
            sent += int(r['sent']); dl += int(r['recvDl']); anyr += int(r['recvAny']); ds += float(r['delaySum'])
    return dl / sent, (ds / anyr if anyr else float('nan'))
def meta(d):
    return dict(l.strip().split('=', 1) for l in open(f'{d}/meta.txt') if '=' in l)
def pit(d, lo=13, hi=24):
    v = {}
    nn = 0
    for r in csv.DictReader(open(f'{d}/faces.csv')):
        t = float(r['t']); nn = max(nn, int(r['inN']), int(r['outN']))
        if lo <= t <= hi: v[t] = int(r['pit'])
    return sum(v.values()) / len(v), nn
C = 50000 / (8 * 32)
lo2, hi2 = (C - 20) * 15 * 0.85, (C - 20) * 15 * 1.15
lo3, hi3 = 2 * 2 * C * 0.8, 2 * 2 * C * 1.2
ok = True
for s in (1, 2, 3):
    i0, d0 = win(f'{B}/a0_s{s}')
    p = int(meta(f'{B}/a1_s{s}')['blackhole_prod'])
    pa1, n1 = pit(f'{B}/a1_s{s}'); pa0, n0 = pit(f'{B}/a0_s{s}')
    r = [('V1 ISR>=0,98 e atraso<=0,1 s (A0)', i0 >= 0.98 and d0 <= 0.1, f'{i0:.3f}, {d0:.3f} s'),
         (f'V2 /fake no produtor em [{lo2:.0f}, {hi2:.0f}] (A1)', lo2 <= p <= hi2, f'{p}'),
         (f'V3 PIT sob ataque em [{lo3:.0f}, {hi3:.0f}]; A0 <= 5', lo3 <= pa1 <= hi3 and pa0 <= 5, f'{pa1:.0f}; {pa0:.1f}'),
         ('V4 NACK = 0 (A0 e A1)', n0 == 0 and n1 == 0, f'{n0}, {n1}')]
    for name, good, val in r:
        ok &= good
        print(f'semente {s}: {name}: {"ok" if good else "FALHOU"} ({val})')
h = lambda d: hashlib.md5(open(f'{d}/isr.csv', 'rb').read()).hexdigest()
v5a = h(f'{B}/a1_s1') == h(f'{B}/a1_rep')
v5b = len({h(f'{B}/a1_s{s}') for s in (1, 2, 3)}) == 3
ok &= v5a and v5b
print('V5 mesma semente = mesma saida:', 'ok' if v5a else 'FALHOU', '| sementes diferentes = saidas diferentes:', 'ok' if v5b else 'FALHOU')
print('\nVALIDACAO topo=2:', 'todas as verificacoes passaram' if ok else 'HA FALHAS')
PY
