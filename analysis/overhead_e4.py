#!/usr/bin/env python3
"""E4 final (sementes 201-205): M1 (FIB), M2 (bytes) e M3 (ns por chamada), com a configuracao sem hint.
Uso (raiz do repo): python3 analysis/overhead_e4.py [sim/results/e4]"""
import glob, hashlib, os, statistics as st, sys

root = sys.argv[1] if len(sys.argv) > 1 else 'sim/results/e4'
rows = {}
for m in sorted(glob.glob(f'{root}/*/meta.txt')):
    d0 = os.path.dirname(m)
    if not os.path.exists(os.path.join(d0, 'done')):
        continue
    d = dict(l.strip().split('=', 1) for l in open(m) if '=' in l)
    d['_dir'] = d0
    rows.setdefault((int(d['arm']), int(d['fibN']), int(d['suspN']), int(d.get('noHint', 0))), []).append(d)

def per(rs, ns, n):
    return [int(r[ns]) / int(r[n]) for r in rs if int(r[n]) > 0]

def med(v):
    return st.median(v) if v else float('nan')

def fmt(v):
    return f'{med(v):7.0f} ({min(v):.0f}-{max(v):.0f})' if v else '      -'

print('(arm,fibN,suspN,noHint) reps | ramo desvio ns/chamada | ramo normal ns/chamada | B desvio | B normal | FIB igual')
for k in sorted(rows):
    rs = rows[k]
    h, n = per(rs, 'nsHint', 'nHint'), per(rs, 'nsNormal', 'nNormal')
    bh, bn = per(rs, 'bytesHint', 'nHint'), per(rs, 'bytesNormal', 'nNormal')
    same = all(r['fibBefore'] == r['fibAfter'] for r in rs)
    print(k, len(rs), '|', fmt(h), '|', fmt(n), '|', f'{med(bh):.1f}' if bh else '-', '|', f'{med(bn):.1f}' if bn else '-', '|', same)

base = rows.get((4, 0, 0, 0))
if base:
    h0, n0 = med(per(base, 'nsHint', 'nHint')), med(per(base, 'nsNormal', 'nNormal'))
    print("\nrazao da mediana contra (4,0,0,0); 'constante' = dentro de [0.8, 1.25]")
    for k in sorted(rows):
        if k[0] != 4 or k[3] != 0 or k == (4, 0, 0, 0):
            continue
        rs = rows[k]
        rh, rn = med(per(rs, 'nsHint', 'nHint')) / h0, med(per(rs, 'nsNormal', 'nNormal')) / n0
        tag = lambda r: 'constante' if 0.8 <= r <= 1.25 else 'cresce' if r > 1.25 else 'cai'
        print(k, f'desvio x{rh:.2f} ({tag(rh)})', f'normal x{rn:.2f} ({tag(rn)})')

nh = rows.get((4, 0, 0, 1))
if base and nh:
    b_hint, b_nohint = med(per(base, 'bytesHint', 'nHint')), med(per(nh, 'bytesHint', 'nHint'))
    print(f'\nM2: Interest desviado com hint {b_hint:.1f} B; sem hint {b_nohint:.1f} B (mesmos nomes); o hint acrescenta {b_hint - b_nohint:.1f} B')

allfib = all(r['fibBefore'] == r['fibAfter'] for rs in rows.values() for r in rs)
print('\nM1: FIB identica antes e depois em todas as execucoes:', allfib)
seeds = {}
for k, rs in rows.items():
    if k[0] == 4 and k[3] == 0:
        for r in rs:
            run = r['_dir'].rsplit('_run', 1)[1]
            seeds.setdefault(run, set()).add(hashlib.md5(open(os.path.join(r['_dir'], 'isr.csv'), 'rb').read()).hexdigest())
print('mesma decisao de encaminhamento (isr.csv identico entre as configuracoes do A4 por semente):',
      {run: len(h) == 1 for run, h in sorted(seeds.items())})
