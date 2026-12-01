#!/usr/bin/env python3
# Uso (raiz do repo): python3 ml/extract_features.py sim/results/dev/train ml/dataset_dev.csv
import glob, os, re, sys
import pandas as pd

ROOT = sys.argv[1] if len(sys.argv) > 1 else "sim/results/dev/train"
OUT = sys.argv[2] if len(sys.argv) > 2 else "ml/dataset_dev.csv"
USER_FACE, ATT_FACE = 257, 258
ATK_START, ATK_STOP = 10, 25

rows = []
for d in sorted(glob.glob(os.path.join(ROOT, "rho*_pk*_run*"))):
    rho, pk, seed = map(int, re.search(r"rho(\d+)_pk(\d+)_run(\d+)", d).groups())
    df = pd.read_csv(os.path.join(d, "faces.csv"))
    df["t"] = df["t"].round(1)
    last = df[df.t == df.t.max()].set_index("face")
    if rho > 0 and last.loc[ATT_FACE, "inI"] == 0:
        print("AVISO: face do atacante sem trafego em", d)
    for face in (USER_FACE, ATT_FACE):
        f = df[df.face == face].set_index("t")
        for k in range(1, 31):
            if float(k) not in f.index:
                continue
            cur = f.loc[float(k)]
            prev = f.loc[float(k - 1)] if float(k - 1) in f.index else None
            dInI = cur.inI - (prev.inI if prev is not None else 0)
            dOutD = cur.outD - (prev.outD if prev is not None else 0)
            if dInI <= 0:
                continue
            label = int(face == ATT_FACE and rho > 0 and k - 1 >= ATK_START and k <= ATK_STOP)
            rows.append(dict(run=f"rho{rho}_pk{pk}_run{seed}", rho=rho, pk=pk, seed=seed,
                             face=face, k=k, dInI=dInI, dOutD=dOutD,
                             unsat=dInI - dOutD, ratio=dOutD / dInI, label=label))
out = pd.DataFrame(rows)
out.to_csv(OUT, index=False)
print(len(out), "linhas;", int(out.label.sum()), "positivas;", out.run.nunique(), "execucoes ->", OUT)
