#!/usr/bin/env python3
"""Analise da matriz de confirmacao conforme a especificacao congelada (docs/PROTOCOL.md, protocol-v1).
Uso (raiz do repo): python3 analysis/analyze.py [--root sim/results/confirm] [--out sim/results/analysis]
Saidas: summary_by_config.csv (tabelas completas), hypotheses.csv (uma linha por comparacao), hypotheses.md e missing.txt.
Decisao pelo IC de 95% (bootstrap percentil das diferencas pareadas por semente, 10.000 reamostragens, semente 12345);
Wilcoxon bilateral com Holm por familia e Cliff's delta como complemento."""
import argparse, csv, os, sys, zlib
import numpy as np
import pandas as pd
from scipy import stats

NBOOT, SEED = 10000, 12345
RL = [0.25, 0.5, 1.0]
Q05 = 0.5
T0 = 10          # inicio do ataque / da janela de medida (s)


# ---------------------------------------------------------------- configuracoes (mesma normalizacao de scripts/matrix.py)
def fmt(v):
    return ('%g' % v) if isinstance(v, float) else str(v)


def K(**kw):
    pk = kw.pop('pk', 20)
    if pk > 20:
        kw['fcPeak'] = pk
    if kw.get('arm') == 5:
        kw.setdefault('kWin', 1)
        kw.setdefault('tMin', 5)
    return tuple(sorted((k, fmt(v)) for k, v in kw.items()))


# ---------------------------------------------------------------- leitura das execucoes
def win(path):
    df = pd.read_csv(path)
    w = df[(df.sec >= T0) & (df.sec < 25)]
    sent, dl, anyr, dsum = w.sent.sum(), w.recvDl.sum(), w.recvAny.sum(), w.delaySum.sum()
    return (100.0 * dl / sent if sent else np.nan), dl / 15.0, (dsum / anyr if anyr else np.nan)


def run_metrics(d, args):
    out = {}
    out['isr'], out['g'], out['delay'] = win(os.path.join(d, 'isr.csv'))
    if os.path.exists(os.path.join(d, 'isrB.csv')):
        out['isr_B'], out['g_B'], out['delay_B'] = win(os.path.join(d, 'isrB.csv'))
    meta = dict(l.strip().split('=', 1) for l in open(os.path.join(d, 'meta.txt')) if '=' in l)
    if dict(args).get('arm') == '5':
        att = {int(x) for x in meta['attFaces'].split(';')}
        det = pd.read_csv(os.path.join(d, 'detector.csv'))
        user = det[~det.face.isin(att)]
        atk = det[det.face.isin(att) & (det.k >= T0 + 1) & (det.k <= 25)]
        out['fp_n'], out['fp_pos'] = len(user), int(user.pos.sum())
        out['tp_n'], out['tp_pos'] = len(atk), int(atk.pos.sum())
        first = {} if meta['detFirst'] == 'none' else {int(a): float(b) for a, b in (x.split(':') for x in meta['detFirst'].split(';'))}
        times = [first[f] - T0 for f in att if f in first]
        out['att_det'], out['att_tot'] = len(times), len(att)
        out['tdet_max'] = max(times) if times else np.nan
    return out


def load(matrix, root):
    rows = list(csv.DictReader(open(matrix)))
    recs, missing = [], []
    for r in rows:
        d = os.path.join(root, r['id'])
        if not os.path.exists(os.path.join(d, 'done')):
            missing.append(r['id'])
            continue
        args = tuple(sorted(tuple(t[2:].split('=', 1)) for t in r['args'].split() if not t.startswith('--RngRun=')))
        recs.append(dict(id=r['id'], seed=int(r['seed']), cfg=args, labels=r['labels'], exps=r['exps'], **run_metrics(d, args)))
    return pd.DataFrame(recs), missing


# ---------------------------------------------------------------- estatistica
def rng_for(label):
    return np.random.default_rng([SEED, zlib.crc32(label.encode())])


def ci_paired(d, label):
    r = rng_for(label)
    idx = r.integers(0, len(d), (NBOOT, len(d)))
    return np.percentile(d[idx].mean(axis=1), [2.5, 97.5])


def ci_unpaired(a, b, fn, label):
    r = rng_for(label)
    ia = r.integers(0, len(a), (NBOOT, len(a)))
    ib = r.integers(0, len(b), (NBOOT, len(b)))
    return np.percentile(fn(a[ia].mean(axis=1), b[ib].mean(axis=1)), [2.5, 97.5])


def wilcoxon_p(d):
    d = d[~np.isnan(d)]
    if len(d) == 0 or np.all(d == 0):
        return 1.0
    try:
        return float(stats.wilcoxon(d).pvalue)
    except ValueError:
        return 1.0


def cliff(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    a, b = a[~np.isnan(a)], b[~np.isnan(b)]
    if len(a) == 0 or len(b) == 0:
        return np.nan
    return float(np.sign(a[:, None] - b[None, :]).mean())


def holm(p):
    p = np.asarray(p, float)
    o = np.argsort(p)
    adj = np.empty(len(p))
    run = 0.0
    for rank, i in enumerate(o):
        run = max(run, (len(p) - rank) * p[i])
        adj[i] = min(1.0, run)
    return adj


def decide(lo, hi, theta, direction):
    if direction == 'ge':
        return 'confirmada' if lo >= theta else ('refutada' if hi < theta else 'inconclusiva')
    if direction == 'gt':
        return 'confirmada' if lo > theta else ('refutada' if hi <= theta else 'inconclusiva')
    if direction == 'le':
        return 'confirmada' if hi <= theta else ('refutada' if lo > theta else 'inconclusiva')
    if direction == 'in':
        a, b = theta
        return 'confirmada' if (lo >= a and hi <= b) else ('refutada' if (hi < a or lo > b) else 'inconclusiva')
    return 'descritiva'


# ---------------------------------------------------------------- analise
class Analysis:
    def __init__(self, df):
        self.S = {cfg: sub.set_index('seed').sort_index() for cfg, sub in df.groupby('cfg')}
        self.rows = []

    def ser(self, cfg, col):
        if cfg not in self.S or col not in self.S[cfg]:
            raise KeyError(f'sem dados: {dict(cfg)} [{col}]')
        return self.S[cfg][col]

    def add(self, family, hyp, cell, n, est, lo, hi, theta, direction, p=np.nan, eff=np.nan, note=''):
        self.rows.append(dict(family=family, hyp=hyp, cell=cell, n=n, estimativa=est, ic_lo=lo, ic_hi=hi, theta=str(theta),
                              direcao=direction, p_wilcoxon=p, cliff_delta=eff, decisao=decide(lo, hi, theta, direction), nota=note))

    def missing(self, family, hyp, cell, why):
        self.rows.append(dict(family=family, hyp=hyp, cell=cell, n=0, estimativa=np.nan, ic_lo=np.nan, ic_hi=np.nan, theta='',
                              direcao='', p_wilcoxon=np.nan, cliff_delta=np.nan, decisao='sem dados', nota=why))

    def paired(self, family, hyp, cell, a_series, b_series, theta, direction, transform=None, note=''):
        """diferenca (ou razao) pareada por semente; decisao pelo IC do valor medio"""
        j = pd.concat([a_series, b_series], axis=1, join='inner').dropna()
        a, b = j.iloc[:, 0].values, j.iloc[:, 1].values
        d = transform(a, b) if transform else a - b
        if len(d) < 2:
            return self.missing(family, hyp, cell, 'menos de 2 sementes pareadas')
        lo, hi = ci_paired(d, f'{family}|{hyp}|{cell}')
        self.add(family, hyp, cell, len(d), float(d.mean()), float(lo), float(hi), theta, direction,
                 wilcoxon_p(a - b), cliff(a, b), note)

    def unpaired(self, family, hyp, cell, a_series, b_series, fn, theta, direction, note=''):
        a, b = a_series.dropna().values, b_series.dropna().values
        if len(a) < 2 or len(b) < 2:
            return self.missing(family, hyp, cell, 'menos de 2 sementes')
        lo, hi = ci_unpaired(a, b, fn, f'{family}|{hyp}|{cell}')
        self.add(family, hyp, cell, min(len(a), len(b)), float(fn(a.mean(), b.mean())), float(lo), float(hi), theta, direction,
                 np.nan, cliff(a, b), note)

    def safe(self, fn, family, hyp, cell):
        try:
            fn()
        except KeyError as e:
            self.missing(family, hyp, cell, str(e))

    def run(self):
        ser = self.ser
        # ---- H1
        self.safe(lambda: self.paired('H1', 'ISR(A5) - ISR(A1) >= 25 p.p.', 'rho=2, pico 20',
                                      ser(K(arm=5, rho=2, qFrac=Q05), 'isr'), ser(K(arm=1, rho=2), 'isr'), 25, 'ge'),
                  'H1', 'ISR(A5) - ISR(A1) >= 25 p.p.', 'rho=2, pico 20')
        # ---- H2 (6 comparacoes)
        for cname, cell in [('E1 rho=2 pico 20', dict(rho=2, pk=20)), ('E3 nAtk=8 pico 20', dict(rho=2, pk=20, nAtk=8))]:
            for r in RL:
                name = f'{cname}, rlFrac={r:g}'
                self.safe(lambda: self.paired('H2', 'ISR(A5) - ISR(A2) >= -5 p.p.', name,
                                              ser(K(arm=5, qFrac=Q05, **cell), 'isr'), ser(K(arm=2, rlFrac=r, **cell), 'isr'), -5, 'ge'),
                          'H2', 'ISR(A5) - ISR(A2) >= -5 p.p.', name)
        # ---- H4
        for pk in (40, 60, 80):
            name = f'rho=2, qFrac=0,5, Q=50 Kbps, pico {pk}'
            self.safe(lambda: self.paired('H4', 'CFP(A6) >= -20 p.p.', name,
                                          ser(K(arm=6, rho=2, pk=pk, qFrac=Q05), 'isr'), ser(K(arm=4, rho=2, pk=pk, qFrac=Q05), 'isr'), -20, 'ge'),
                      'H4', 'CFP(A6) >= -20 p.p.', name)
        # ---- H5 (9 celulas)
        for r in RL:
            for pk in (40, 60, 80):
                name = f'rho=0, rlFrac={r:g}, pico {pk}'

                def h5():
                    g0 = ser(K(arm=0, pk=pk), 'g')
                    cg6 = (ser(K(arm=6, rho=0, pk=pk, qFrac=Q05), 'g') - g0) / g0 * 100
                    cg2 = (ser(K(arm=2, rho=0, pk=pk, rlFrac=r), 'g') - g0) / g0 * 100
                    self.paired('H5', 'CG_FP(A6) - CG_FP(A2) > 0', name, cg6, cg2, 0, 'gt')
                self.safe(h5, 'H5', 'CG_FP(A6) - CG_FP(A2) > 0', name)
        # ---- H6 (18 celulas)
        for rho in (0, 2):
            for a in RL:
                for pk in (40, 60, 80):
                    name = f'rho={rho}, actFrac={a:g}, pico {pk}'

                    def h6():
                        c6, c6l = K(arm=6, rho=rho, pk=pk, qFrac=Q05), K(arm=6, rho=rho, pk=pk, action=1, actFrac=a)
                        gd = float((ser(c6, 'g') - ser(c6l, 'g')).mean())
                        self.paired('H6', 'ISR(A6) - ISR(A6L) > 1 p.p.', name, ser(c6, 'isr'), ser(c6l, 'isr'), 1, 'gt',
                                    note=f'vazao: A6 - A6L = {gd:+.2f} Data/s')
                    self.safe(h6, 'H6', 'ISR(A6) - ISR(A6L) > 1 p.p.', name)
        # ---- P18
        for n in (8, 16, 32):
            for a in (0.5, 1.0):
                name = f'nAtk={n}, pico 20, actFrac={a:g}'
                self.safe(lambda: self.paired('P18', 'ISR(A5) - ISR(A5L) >= 20 p.p.', name,
                                              ser(K(arm=5, rho=2, nAtk=n, qFrac=Q05), 'isr'),
                                              ser(K(arm=5, rho=2, nAtk=n, action=1, actFrac=a), 'isr'), 20, 'ge'),
                          'P18', 'ISR(A5) - ISR(A5L) >= 20 p.p.', name)
        # ---- P17
        for pk in (60, 80):
            name = f'rho=2, qFrac=0,5, pico {pk}'
            self.safe(lambda: self.paired('P17', 'ISR(A6s) - ISR(A6) >= 5 p.p.', name,
                                          ser(K(arm=6, rho=2, pk=pk, qFrac=Q05, noHint=1), 'isr'),
                                          ser(K(arm=6, rho=2, pk=pk, qFrac=Q05), 'isr'), 5, 'ge'),
                      'P17', 'ISR(A6s) - ISR(A6) >= 5 p.p.', name)
        # ---- P19 (usuario B a 10 Hz): ISR_B de cada braco com defesa a ate 2 p.p. do A0
        for pk in (20, 40, 60):
            b = dict(nUserB=1, userBHz=10, pk=pk)
            ref = K(arm=0, **b)
            arms = [('A4', K(arm=4, rho=2, qFrac=Q05, **b))]
            for rho in (0, 2):
                arms += [(f'A2 rl={r:g} rho={rho}', K(arm=2, rho=rho, rlFrac=r, **b)) for r in RL]
                arms += [(f'A5 rho={rho}', K(arm=5, rho=rho, qFrac=Q05, **b)), (f'A6 rho={rho}', K(arm=6, rho=rho, qFrac=Q05, **b))]
                arms += [(f'A5L a={a:g} rho={rho}', K(arm=5, rho=rho, action=1, actFrac=a, **b)) for a in RL]
                arms += [(f'A6L a={a:g} rho={rho}', K(arm=6, rho=rho, action=1, actFrac=a, **b)) for a in RL]
            for lab, cfg in arms:
                name = f'B=10 Hz, pico {pk}, {lab}'
                self.safe(lambda: self.unpaired('P19', 'ISR_B(X) - ISR_B(A0) em [-2, +2] p.p.', name,
                                                ser(cfg, 'isr_B'), ser(ref, 'isr_B'), lambda x, y: x - y, (-2, 2), 'in'),
                          'P19', 'ISR_B(X) - ISR_B(A0) em [-2, +2] p.p.', name)
        # ---- P20 (B a 60 Hz, A a 20 Hz, rho=0): razao de G_B ao A0
        b = dict(nUserB=1, userBHz=60, pk=20)
        ref = K(arm=0, **b)
        for lab, cfg, theta, d in [('A2 rl=0,25', K(arm=2, rho=0, rlFrac=0.25, **b), 0.85, 'le'),
                                    ('A2 rl=0,5', K(arm=2, rho=0, rlFrac=0.5, **b), None, 'descritiva'),
                                    ('A2 rl=1', K(arm=2, rho=0, rlFrac=1.0, **b), None, 'descritiva'),
                                    ('A6', K(arm=6, rho=0, qFrac=Q05, **b), (0.98, 1.02), 'in')] + \
                                   [(f'A6L a={a:g}', K(arm=6, rho=0, action=1, actFrac=a, **b), (0.98, 1.02), 'in') for a in RL]:
            self.safe(lambda: self.paired('P20', 'G_B(X) / G_B(A0)', lab, ser(cfg, 'g_B'), ser(ref, 'g_B'), theta, d,
                                          transform=lambda x, y: x / y),
                      'P20', 'G_B(X) / G_B(A0)', lab)
        # ---- P21 (E5, topo=2)
        t = dict(topo=2, pk=20)
        for q in (0.0, 0.5):
            tag = f'qFrac={q:g}'
            self.safe(lambda: self.unpaired('P21', f'ISR(A4) / ISR(A0) >= 0,95 ({tag})', 'topo=2',
                                            ser(K(arm=4, rho=2, qFrac=q, **t), 'isr'), ser(K(arm=0, **t), 'isr'),
                                            lambda x, y: x / y, 0.95, 'ge'), 'P21', f'ISR(A4) / ISR(A0) >= 0,95 ({tag})', 'topo=2')
            self.safe(lambda: self.unpaired('P21', f'ISR(A4s) / ISR(A0) ({tag})', 'topo=2',
                                            ser(K(arm=4, rho=2, qFrac=q, noHint=1, **t), 'isr'), ser(K(arm=0, **t), 'isr'),
                                            lambda x, y: x / y, 0.95, 'ge' if q == 0.5 else 'descritiva'),
                      'P21', f'ISR(A4s) / ISR(A0) ({tag})', 'topo=2')
        self.safe(lambda: self.paired('P21', 'ISR(A4s) - ISR(A1) <= 5 p.p. (qFrac=0)', 'topo=2',
                                      ser(K(arm=4, rho=2, qFrac=0.0, noHint=1, **t), 'isr'), ser(K(arm=1, rho=2, **t), 'isr'), 5, 'le'),
                  'P21', 'ISR(A4s) - ISR(A1) <= 5 p.p. (qFrac=0)', 'topo=2')
        self.safe(lambda: self.paired('P21', 'atraso(A4s) / atraso(A4) >= 3 (qFrac=0,5)', 'topo=2',
                                      ser(K(arm=4, rho=2, qFrac=Q05, noHint=1, **t), 'delay'), ser(K(arm=4, rho=2, qFrac=Q05, **t), 'delay'),
                                      3, 'ge', transform=lambda x, y: x / y),
                  'P21', 'atraso(A4s) / atraso(A4) >= 3 (qFrac=0,5)', 'topo=2')
        # ---- Exp. 3 de 2026-11-24: A2 (rlFrac 0,5) com nAtk >= 4 fica abaixo de 70% de ISR
        for n in (4, 8, 16, 32):
            for pk in (20, 60):
                name = f'nAtk={n}, pico {pk}'

                def e3():
                    x = ser(K(arm=2, rho=2, nAtk=n, pk=pk, rlFrac=0.5), 'isr').dropna().values
                    lo, hi = ci_paired(x, f'E3|{name}')
                    self.add('E3-2026-11-24', 'ISR(A2, rlFrac=0,5) < 70%', name, len(x), float(x.mean()), float(lo), float(hi), 70, 'le')
                self.safe(e3, 'E3-2026-11-24', 'ISR(A2, rlFrac=0,5) < 70%', name)
        # ---- H3 online
        a5 = [c for c in self.S if dict(c).get('arm') == '5' and 'fp_n' in self.S[c]]
        if a5:
            fp = pd.concat([self.S[c][['fp_n', 'fp_pos']] for c in a5])
            fp = fp[fp.fp_n > 0]
            per_run = (100.0 * fp.fp_pos / fp.fp_n).values
            lo, hi = ci_paired(per_run, 'H3-online') if len(per_run) > 1 else (np.nan, np.nan)
            self.add('H3-online', 'FPR por janela (faces de usuario) <= 5%', 'todas as execucoes A5/A5L', len(per_run),
                     float(100.0 * fp.fp_pos.sum() / fp.fp_n.sum()), float(lo), float(hi), 5, 'le',
                     note=f'janelas de usuario: {int(fp.fp_n.sum())}; positivas: {int(fp.fp_pos.sum())}')
        # ---- Holm por familia
        R = pd.DataFrame(self.rows)
        R['p_holm'] = np.nan
        for fam, idx in R.groupby('family').groups.items():
            p = R.loc[idx, 'p_wilcoxon'].values
            ok = ~np.isnan(p)
            if ok.any():
                adj = np.full(len(p), np.nan)
                adj[ok] = holm(p[ok])
                R.loc[idx, 'p_holm'] = adj
        return R


def summary_table(df):
    rows = []
    cols = [c for c in ['isr', 'g', 'delay', 'isr_B', 'g_B', 'delay_B', 'tdet_max'] if c in df]
    for cfg, sub in df.groupby('cfg'):
        r = dict(exps=sub.exps.iloc[0], labels=sub.labels.iloc[0], args=' '.join(f'--{k}={v}' for k, v in cfg), n=len(sub))
        for c in cols:
            x = sub[c].dropna().values
            if len(x) > 1:
                lo, hi = ci_paired(x, f'sum|{r["args"]}|{c}')
                r.update({c: x.mean(), c + '_lo': lo, c + '_hi': hi})
            elif len(x) == 1:
                r[c] = x[0]
        if 'fp_n' in sub and sub.fp_n.notna().any():
            r['fpr_online_%'] = 100.0 * sub.fp_pos.sum() / max(1, sub.fp_n.sum())
            r['att_detectados'] = f'{int(sub.att_det.sum())}/{int(sub.att_tot.sum())}'
        rows.append(r)
    return pd.DataFrame(rows).sort_values(['exps', 'labels', 'args'])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='sim/results/confirm')
    ap.add_argument('--matrix', default='docs/matrix_v1.csv')
    ap.add_argument('--out', default='sim/results/analysis')
    a = ap.parse_args()
    df, missing = load(a.matrix, a.root)
    os.makedirs(a.out, exist_ok=True)
    open(os.path.join(a.out, 'missing.txt'), 'w').write('\n'.join(missing) + ('\n' if missing else ''))
    print(f'execucoes lidas: {len(df)} | ausentes (sem done): {len(missing)}')
    if df.empty:
        sys.exit('nenhuma execucao encontrada')
    summary_table(df).to_csv(os.path.join(a.out, 'summary_by_config.csv'), index=False, float_format='%.4f')
    R = Analysis(df).run()
    R.to_csv(os.path.join(a.out, 'hypotheses.csv'), index=False, float_format='%.4f')
    with open(os.path.join(a.out, 'hypotheses.md'), 'w') as f:
        for fam, g in R.groupby('family', sort=False):
            f.write(f'\n## {fam}\n\n| hipotese | celula | n | estimativa | IC 95% | theta | p (Holm) | Cliff | decisao |\n|---|---|---|---|---|---|---|---|---|\n')
            for _, r in g.iterrows():
                f.write(f"| {r.hyp} | {r.cell} | {r.n} | {r.estimativa:.2f} | [{r.ic_lo:.2f}, {r.ic_hi:.2f}] | {r.theta} | "
                        f"{'' if np.isnan(r.p_holm) else format(r.p_holm, '.3g')} | {'' if np.isnan(r.cliff_delta) else format(r.cliff_delta, '.2f')} | {r.decisao} |\n")
    print('\ndecisoes por familia:')
    print(R.groupby(['family', 'decisao']).size().unstack(fill_value=0).to_string())
    print(f'\nsaidas em {a.out}/')


if __name__ == '__main__':
    main()
