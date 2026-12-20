import glob, re
import pandas as pd

C = 'sim/results/dev/calib'
rows = []
for d in sorted(glob.glob(f'{C}/k*_t*_rho*_p*_s*')):
    k, t, rho, p, s = map(int, re.search(r'k(\d+)_t(\d+)_rho(\d+)_p(\d+)_s(\d+)$', d).groups())
    meta = dict(l.strip().split('=', 1) for l in open(f'{d}/meta.txt') if '=' in l)
    att = {int(x) for x in meta['attFaces'].split(';')}
    first = {} if meta['detFirst'] == 'none' else {int(a): float(b) for a, b in (x.split(':') for x in meta['detFirst'].split(';'))}
    det = pd.read_csv(f'{d}/detector.csv')
    unflags = {int(face): int((g.sort_values('k').flagged.diff() == -1).sum()) for face, g in det.groupby('face')}
    att_det = [first[f] - 10 for f in att if f in first]
    rows.append(dict(k=k, t=t, rho=rho, pico=p, seed=s,
                     user_marcado=int(any(f not in att for f in first)),
                     atac_detectados=len(att_det), atac_total=len(att) if rho > 0 else 0,
                     t_detec=min(att_det) if att_det else float('nan'),
                     desmarc_atac=sum(n for f, n in unflags.items() if f in att),
                     desmarc_user=sum(n for f, n in unflags.items() if f not in att)))
df = pd.DataFrame(rows)
pd.set_option('display.width', 200)
print("== rho=0: execucoes com face de USUARIO marcada (de N), por kWin e tMin")
r0 = df[df.rho == 0].groupby(['k', 't']).agg(execucoes=('seed', 'count'), user_marcado=('user_marcado', 'sum'),
                                           desmarc_user=('desmarc_user', 'sum')).reset_index()
print(r0.to_string(index=False))
print("\n== rho=2, pico 20 Hz: deteccao e oscilacao, por kWin e tMin")
r2 = df[df.rho == 2].groupby(['k', 't']).agg(execucoes=('seed', 'count'), t_detec_medio=('t_detec', 'mean'),
                                           sem_deteccao=('atac_detectados', lambda x: int((x == 0).sum())),
                                           user_marcado=('user_marcado', 'sum'),
                                           desmarc_atac=('desmarc_atac', 'sum')).reset_index()
print(r2.round(2).to_string(index=False))
