#!/usr/bin/env python3
"""H3 offline: taxa de falsos positivos por janela do Random Forest com FEATS = ["ratio"], nas tres particoes do protocolo
(agrupada por execucao, deixando um rho fora, deixando um pico fora). Reproduz os modelos e as particoes de ml/train_eval.py
(ml/ esta congelado pela tag protocol-v1); hiperparametros fixos, sem ajuste. Uso (raiz do repo): python3 analysis/h3_offline.py"""
import sys
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold

FEATS, SEED, LIMITE = ["ratio"], 42, 5.0
df = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "ml/dataset_dev.csv")

def rf():
    return RandomForestClassifier(n_estimators=50, max_depth=5, min_samples_leaf=5, random_state=SEED, n_jobs=1)

def parts():
    for tr, te in GroupKFold(5).split(df, df.label, df.run.values):
        yield "agrupada por execucao (5 partes)", tr, te
    for r in (1, 2, 3):
        yield "deixando um rho fora", np.where(df.rho != r)[0], np.where(df.rho == r)[0]
    for p in (0, 40, 60, 80):
        yield "deixando um pico fora", np.where(df.pk != p)[0], np.where(df.pk == p)[0]

acc = {}
for kind, tr, te in parts():
    m = rf().fit(df.iloc[tr][FEATS], df.label.values[tr])
    p = m.predict(df.iloc[te][FEATS]).astype(bool)
    y = df.label.values[te]
    fp, tn = int((p & (y == 0)).sum()), int(((~p) & (y == 0)).sum())
    tp, fn = int((p & (y == 1)).sum()), int(((~p) & (y == 1)).sum())
    a = acc.setdefault(kind, dict(fp=0, tn=0, tp=0, fn=0, folds=[]))
    a["fp"] += fp; a["tn"] += tn; a["tp"] += tp; a["fn"] += fn
    a["folds"].append(100.0 * fp / (fp + tn) if fp + tn else np.nan)

print(f"{'particao':36s} {'FPR %':>7s} {'pior parte %':>13s} {'FP/negativas':>14s} {'recall %':>9s}  H3 (FPR <= {LIMITE:g}%)")
ok = True
for kind, a in acc.items():
    fpr = 100.0 * a["fp"] / (a["fp"] + a["tn"])
    rec = 100.0 * a["tp"] / (a["tp"] + a["fn"]) if a["tp"] + a["fn"] else float("nan")
    worst = np.nanmax(a["folds"])
    verdict = "confirmada" if worst <= LIMITE else "refutada"
    ok &= worst <= LIMITE
    print(f"{kind:36s} {fpr:7.2f} {worst:13.2f} {a['fp']:>6d}/{a['fp'] + a['tn']:<7d} {rec:9.1f}  {verdict}")
print("\nH3 offline:", "confirmada nas tres particoes (pelo pior resultado entre as partes)" if ok else "NAO confirmada em ao menos uma particao")
