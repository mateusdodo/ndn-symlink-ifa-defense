import glob, re
import pandas as pd

S = 'sim/results/dev/stress'
rows = []
for d in sorted(glob.glob(f'{S}/k*_n*_p*_s*')):
    k, n, p, s = map(int, re.search(r'k(\d+)_n(\d+)_p(\d+)_s(\d+)$', d).groups())
    meta = dict(l.strip().split('=', 1) for l in open(f'{d}/meta.txt') if '=' in l)
    att = {int(x) for x in meta['attFaces'].split(';')}
    first = {} if meta['detFirst'] == 'none' else {int(a): float(b) for a, b in (x.split(':') for x in meta['detFirst'].split(';'))}
    det = [first[f] - 10 for f in att if f in first]
    rows.append(dict(k=k, nAtk=n, pico=p, seed=s, user_marcado=int(any(f not in att for f in first)),
                     atac_detectados=len(det), atac_total=len(att), t_detec=max(det) if det else float('nan')))
df = pd.DataFrame(rows)
pd.set_option('display.width', 200)
print(df.groupby(['k', 'nAtk', 'pico']).agg(execucoes=('seed', 'count'), user_marcado=('user_marcado', 'sum'),
                                          atac_detectados=('atac_detectados', 'sum'), atac_total=('atac_total', 'sum'),
                                          t_detec_max=('t_detec', 'max')).reset_index().to_string(index=False))
