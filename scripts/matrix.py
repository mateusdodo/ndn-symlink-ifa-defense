#!/usr/bin/env python3
"""Gera a matriz de confirmacao (docs/matrix_v1.csv): uma linha por execucao (experimento x braco x cenario x semente).
Uso (raiz do repo): python3 scripts/matrix.py
Execucoes com argumentos identicos em mais de um experimento sao deduplicadas (a coluna exps lista todos)."""
import csv, itertools, collections

SEEDS = range(101, 131)
RL = [0.25, 0.5, 1.0]            # rlFrac (A2) e actFrac (A4L, A5L, A6L)
Q05 = 0.5                        # qFrac dos bracos A4, A5 e A6 na confirmacao

def fmt(v):
    return ('%g' % v) if isinstance(v, float) else str(v)

def cell(exp, label, **kw):
    """kw: argumentos do ifa-arms.cpp; pk = pico do usuario A (20 = sem pico)."""
    pk = kw.pop('pk', 20)
    if pk > 20:
        kw['fcPeak'] = pk
    if kw.get('arm') == 5:
        kw.setdefault('kWin', 1)
        kw.setdefault('tMin', 5)
    return (exp, label, tuple(sorted((k, fmt(v)) for k, v in kw.items())))

rows = []
def add(*a, **k): rows.append(cell(*a, **k))

# ---------------- E1: ataque local e pico legitimo
for rho, pk in itertools.product([1, 2, 3], [20, 40, 60, 80]):
    add('E1', 'A1', arm=1, rho=rho, pk=pk)
    for r in RL: add('E1', 'A2', arm=2, rho=rho, pk=pk, rlFrac=r)
    add('E1', 'A4', arm=4, rho=rho, pk=pk, qFrac=Q05)
    add('E1', 'A5', arm=5, rho=rho, pk=pk, qFrac=Q05)
for pk in [20, 40, 60, 80]:
    for a in RL: add('E1', 'A5L', arm=5, rho=2, pk=pk, action=1, actFrac=a)
add('E1', 'A1', arm=1, rho=5, pk=20)
for r in RL: add('E1', 'A2', arm=2, rho=5, pk=20, rlFrac=r)
add('E1', 'A4', arm=4, rho=5, pk=20, qFrac=Q05)
add('E1', 'A5', arm=5, rho=5, pk=20, qFrac=Q05)
for pk in [20, 40, 60, 80]: add('E1', 'A0', arm=0, pk=pk)
for pk in [40, 60, 80]:
    for r in RL: add('E1', 'A2', arm=2, rho=0, pk=pk, rlFrac=r)
    add('E1', 'A5', arm=5, rho=0, pk=pk, qFrac=Q05)
    for a in RL: add('E1', 'A5L', arm=5, rho=0, pk=pk, action=1, actFrac=a)
add('E1', 'A4s', arm=4, rho=2, pk=20, qFrac=Q05, noHint=1)
for a in RL: add('E1', 'A4L', arm=4, rho=2, pk=20, action=1, actFrac=a)

# ---------------- E2: custo do falso positivo (A6) com referencias
for rho, pk, q, qb in itertools.product([0, 2], [40, 60, 80], [0.0, 0.1, 0.2, 0.5], ['50Kbps', '100Kbps']):
    extra = {} if qb == '50Kbps' else {'qbw': qb}
    add('E2', 'A6', arm=6, rho=rho, pk=pk, qFrac=q, **extra)
    if rho == 2: add('E2', 'A4', arm=4, rho=2, pk=pk, qFrac=q, **extra)   # referencia: mesma qFrac e mesma Q do A6
for rho, pk, a in itertools.product([0, 2], [40, 60, 80], RL):
    add('E2', 'A6L', arm=6, rho=rho, pk=pk, action=1, actFrac=a)
for pk in [40, 60, 80]:
    add('E2', 'A6s', arm=6, rho=2, pk=pk, qFrac=Q05, noHint=1)
    add('E2', 'A0', arm=0, pk=pk)

# ---------------- E2B: colateral (usuario B)
for (bhz, pk) in [(10, 20), (10, 40), (10, 60), (60, 20)]:
    b = dict(nUserB=1, userBHz=bhz, pk=pk)
    add('E2B', 'A0', arm=0, **b)
    add('E2B', 'A1', arm=1, rho=2, **b)
    add('E2B', 'A4', arm=4, rho=2, qFrac=Q05, **b)
    for rho in [0, 2]:
        for r in RL: add('E2B', 'A2', arm=2, rho=rho, rlFrac=r, **b)
        add('E2B', 'A5', arm=5, rho=rho, qFrac=Q05, **b)
        for a in RL: add('E2B', 'A5L', arm=5, rho=rho, action=1, actFrac=a, **b)
        add('E2B', 'A6', arm=6, rho=rho, qFrac=Q05, **b)
        for a in RL: add('E2B', 'A6L', arm=6, rho=rho, action=1, actFrac=a, **b)

# ---------------- E3: ataque distribuido
for n, pk in itertools.product([4, 8, 16, 32], [20, 60]):
    add('E3', 'A1', arm=1, rho=2, nAtk=n, pk=pk)
    for r in RL: add('E3', 'A2', arm=2, rho=2, nAtk=n, pk=pk, rlFrac=r)
    add('E3', 'A4', arm=4, rho=2, nAtk=n, pk=pk, qFrac=Q05)
    add('E3', 'A5', arm=5, rho=2, nAtk=n, pk=pk, qFrac=Q05)
    for a in RL: add('E3', 'A5L', arm=5, rho=2, nAtk=n, pk=pk, action=1, actFrac=a)

# ---------------- E5: roteador intermediario (topo = 2)
t = dict(topo=2, pk=20)
add('E5', 'A0', arm=0, **t)
add('E5', 'A1', arm=1, rho=2, **t)
for q in [0.0, 0.5]:
    add('E5', 'A4', arm=4, rho=2, qFrac=q, **t)
    add('E5', 'A4s', arm=4, rho=2, qFrac=q, noHint=1, **t)
add('E5', 'A5', arm=5, rho=2, qFrac=Q05, **t)
add('E5', 'A5L', arm=5, rho=2, action=1, actFrac=0.5, **t)

# ---------------- deduplica e expande por semente
uniq = collections.OrderedDict()
for exp, label, args in rows:
    d = uniq.setdefault(args, {'labels': [], 'exps': []})
    if label not in d['labels']: d['labels'].append(label)
    if exp not in d['exps']: d['exps'].append(exp)

with open('docs/matrix_v1.csv', 'w', newline='') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['id', 'exps', 'labels', 'seed', 'args'])
    n = 0
    for args, d in uniq.items():
        a = ' '.join(f'--{k}={v}' for k, v in args)
        for s in SEEDS:
            n += 1
            w.writerow([f'r{n:05d}', '+'.join(d['exps']), '+'.join(d['labels']), s, f'{a} --RngRun={s}'])

per = collections.Counter()
for args, d in uniq.items():
    per[d['exps'][0]] += 1
print('configuracoes por semente (por experimento de origem):', dict(per))
print('total de configuracoes unicas:', len(uniq), '| execucoes (x%d sementes): %d' % (len(SEEDS), len(uniq) * len(SEEDS)))
print('linhas antes da deduplicacao:', len(rows), '| duplicadas removidas:', len(rows) - len(uniq))
