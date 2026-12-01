#!/usr/bin/env python3
# Uso (raiz do repo): python3 ml/ablation.py ml/dataset_dev.csv
import sys
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

df = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "ml/dataset_dev.csv")
SEED = 42
SETS = {"todas": ["dInI", "dOutD", "unsat", "ratio"], "so_ratio": ["ratio"],
        "so_dInI": ["dInI"], "so_unsat": ["unsat"]}

print("== atacante (positivas) por rho: dInI, unsat e ratio")
print(df[df.label == 1].groupby("rho")[["dInI", "unsat", "ratio"]].agg(["min", "median", "max"]).round(2).to_string())
neg = df[(df.label == 0) & (df.rho > 0)]
print("\n== usuario (negativas) em runs com ataque: dInI, unsat e ratio")
print(neg[["dInI", "unsat", "ratio"]].agg(["min", "median", "max"]).round(2).to_string())

def f1(tp, fp, fn):
    return 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else float("nan")

rows = []
for r in (1, 2, 3):
    tr, te = df[df.rho != r], df[df.rho == r]
    y = te.label.values
    for sname, feats in SETS.items():
        for mname in ("reg_logistica", "random_forest"):
            if mname == "reg_logistica":
                m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, random_state=SEED))
            else:
                m = RandomForestClassifier(n_estimators=50, max_depth=5, min_samples_leaf=5, random_state=SEED, n_jobs=1)
            m.fit(tr[feats], tr.label)
            p = m.predict(te[feats]).astype(bool)
            tp = int((p & (y == 1)).sum()); fp = int((p & (y == 0)).sum()); fn = int(((~p) & (y == 1)).sum())
            rows.append(dict(rho_fora=r, atributos=sname, modelo=mname, recall=tp / (tp + fn) if tp + fn else np.nan,
                             FP=fp, FN=fn, f1=f1(tp, fp, fn)))
res = pd.DataFrame(rows)
print("\n== por fold (rho deixado de fora)")
print(res.round(3).to_string(index=False))
res.to_csv("ml/ablation_dev.csv", index=False)
