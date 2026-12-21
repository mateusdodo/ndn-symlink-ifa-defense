#!/usr/bin/env python3
"""Gera DADOS SINTETICOS (nao sao resultados) com a estrutura de sim/results/confirm, para testar analysis/analyze.py.
Uso (raiz do repo): python3 analysis/make_synthetic.py /tmp/sintetico [--drop 0.02]"""
import argparse, csv, os, random
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('out')
ap.add_argument('--drop', type=float, default=0.0, help='fracao de execucoes sem done (simula falta)')
a = ap.parse_args()
rng = np.random.default_rng(7)
random.seed(7)

def seed_effect(seed):
    return np.random.default_rng(seed).normal(0, 0.02)     # efeito comum da semente: gera pareamento real

def isr_of(arg):
    arm = int(arg['arm']); rho = float(arg.get('rho', 0)); pk = int(arg.get('fcPeak', 20)); n = int(arg.get('nAtk', 1))
    act = int(arg.get('action', 0)); af = float(arg.get('actFrac', 0)); q = float(arg.get('qFrac', 0)); rl = float(arg.get('rlFrac', 0))
    nh = int(arg.get('noHint', 0)); topo = int(arg.get('topo', 1))
    if arm == 0 or rho == 0 and arm in (2, 5): return 1.0 if not (arm == 2 and rl < pk / 195.0) else 0.97
    if arm == 1: return 0.43
    if arm == 2: return 1.0 if (n == 1 and rl <= 0.5) else (0.93 if n == 1 else 0.43)
    if arm == 4:
        if topo == 2 and nh and q == 0: return 0.43
        return 1.0
    if arm == 5:
        if act and n >= 8 and af >= 0.5: return 0.45
        return 0.98
    if arm == 6:
        if act: return 1.0 - (0.012 * (pk - 20) if af < 0.5 else 0.002 * (pk - 20)) if rho == 0 else 1.0 - 0.0006 * (pk - 20) * (1 + 3 * (af >= 1))
        if nh: return 1.0 - 0.0005 * (pk - 20)
        return 1.0 - 0.0035 * (pk - 20) if rho else 1.0
    return 1.0

rows = list(csv.DictReader(open('docs/matrix_v1.csv')))
for r in rows:
    d = os.path.join(a.out, r['id']); os.makedirs(d, exist_ok=True)
    arg = dict(t[2:].split('=', 1) for t in r['args'].split())
    seed = int(arg['RngRun']); arm = int(arg['arm']); rho = float(arg.get('rho', 0)) if arm != 0 else 0.0
    pk = int(arg.get('fcPeak', 20)); ub = int(arg.get('nUserB', 0))
    p = float(np.clip(isr_of(arg) + seed_effect(seed) + rng.normal(0, 0.004), 0.05, 1.0))
    def isr_file(path, rate, pp):
        with open(path, 'w') as f:
            f.write('sec,sent,recvDl,recvAny,delaySum\n')
            for s in range(31):
                sent = int(round(rate)) if 10 <= s < 25 else 20
                dl = int(round(sent * pp)) if 10 <= s < 25 else sent
                f.write(f'{s},{sent},{dl},{dl},{dl * (0.03 if pp > 0.9 else 2.0):.3f}\n')
    isr_file(os.path.join(d, 'isr.csv'), pk, p)
    if ub:
        isr_file(os.path.join(d, 'isrB.csv'), float(arg['userBHz']), float(np.clip(p - 0.001, 0, 1)))
        if arm == 2 and float(arg.get('rlFrac', 1)) < 0.3 and float(arg['userBHz']) > 40:   # A2 limita B a 60 Hz
            isr_file(os.path.join(d, 'isrB.csv'), 46.0, 1.0)
    n = int(arg.get('nAtk', 1)); att = [258] + [270 + i for i in range(n - 1)]
    meta = ['arm=%d' % arm, 'attFaces=' + ';'.join(map(str, att)), 'detFirst=none']
    if arm == 5:
        first = ';'.join(f'{f}:11' for f in att) if rho > 0 else 'none'
        meta[2] = 'detFirst=' + first
        with open(os.path.join(d, 'detector.csv'), 'w') as f:
            f.write('k,face,dInI,dOutD,ratio,pos,flagged\n')
            for k in range(1, 31):
                f.write(f'{k},257,20,15,0.75,{1 if rng.random() < 0.01 else 0},0\n')
                if rho > 0 and 11 <= k <= 25:
                    for fa in att: f.write(f'{k},{fa},200,0,0,1,1\n')
    open(os.path.join(d, 'meta.txt'), 'w').write('\n'.join(meta) + '\n')
    open(os.path.join(d, 'faces.csv'), 'w').write('t,face\n')
    if rng.random() >= a.drop: open(os.path.join(d, 'done'), 'w').write('ok\n')
print('sintetico gerado em', a.out, '(', len(rows), 'execucoes )')
