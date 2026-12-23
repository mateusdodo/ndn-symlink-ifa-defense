#!/usr/bin/env python3
"""POS-HOC (nao pre-registrado): custo do falso positivo do desvio SEM hint (A6s), isto e, o desvio com 'hint so quando necessario',
comparado ao A6 (com hint) e ao A6L (limitador), todos contra o A4 de mesma qFrac. Usa so a confirmacao ja coletada (sementes 101-130).
Uso (raiz do repo): python3 analysis/posthoc_hint_seletivo.py [pasta_das_execucoes]"""
import sys
sys.path.insert(0, 'analysis')
import numpy as np
import pandas as pd
import analyze as an

root = sys.argv[1] if len(sys.argv) > 1 else 'sim/results/confirm'
df, missing = an.load('docs/matrix_v1.csv', root)
A = an.Analysis(df)

def diff(a, b, label):
    j = pd.concat([a, b], axis=1, join='inner').dropna()
    d = (j.iloc[:, 0] - j.iloc[:, 1]).values
    lo, hi = an.ci_paired(d, label)
    return d.mean(), lo, hi

print('rho = 2, qFrac = 0,5, Q = 50 Kbps; referencia: A4 (so o atacante desviado). Valores em p.p. de ISR, media [IC 95%]')
print(f"{'pico':>5s} | {'CFP A6 (com hint)':>26s} | {'CFP A6s (sem hint)':>26s} | {'CFP A6L (0,5)':>26s} | {'A6s - A6L (0,5)':>22s}")
for pk in (40, 60, 80):
    a4 = A.ser(an.K(arm=4, rho=2, pk=pk, qFrac=0.5), 'isr')
    a6 = A.ser(an.K(arm=6, rho=2, pk=pk, qFrac=0.5), 'isr')
    a6s = A.ser(an.K(arm=6, rho=2, pk=pk, qFrac=0.5, noHint=1), 'isr')
    a6l = A.ser(an.K(arm=6, rho=2, pk=pk, action=1, actFrac=0.5), 'isr')
    cells = [diff(a6, a4, f'ph|a6|{pk}'), diff(a6s, a4, f'ph|a6s|{pk}'), diff(a6l, a4, f'ph|a6l|{pk}'), diff(a6s, a6l, f'ph|s-l|{pk}')]
    print(f'{pk:5d} | ' + ' | '.join(f'{m:+7.2f} [{lo:+6.2f}; {hi:+6.2f}]' for m, lo, hi in cells))
print('\nvazao util, diferenca relativa ao A4:')
for pk in (40, 60, 80):
    g4 = A.ser(an.K(arm=4, rho=2, pk=pk, qFrac=0.5), 'g')
    out = []
    for name, cfg in [('A6', an.K(arm=6, rho=2, pk=pk, qFrac=0.5)), ('A6s', an.K(arm=6, rho=2, pk=pk, qFrac=0.5, noHint=1)),
                      ('A6L', an.K(arm=6, rho=2, pk=pk, action=1, actFrac=0.5))]:
        pct = ((A.ser(cfg, 'g') - g4) / g4 * 100).dropna().values
        out.append(f'{name} {pct.mean():+6.1f}%')
    print(f'{pk:5d} | ' + ' | '.join(out))
