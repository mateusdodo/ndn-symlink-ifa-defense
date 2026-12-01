#!/usr/bin/env python3
# Uso (raiz do repo): python3 ml/eval_e3_dev.py
import os
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SEED, USER_FACE, A0, A1 = 42, 257, 10, 25
tr = pd.read_csv("ml/dataset_dev.csv")

def windows(d):
    meta = dict(l.strip().split("=", 1) for l in open(os.path.join(d, "meta.txt")) if "=" in l)
    att = {int(x) for x in meta["attFaces"].split(";")}
    df = pd.read_csv(os.path.join(d, "faces.csv")); df["t"] = df["t"].round(1)
    rows = []
    for face in sorted(att | {USER_FACE}):
        f = df[df.face == face].set_index("t")
        for k in range(1, 31):
            if float(k) not in f.index: continue
            cur = f.loc[float(k)]; prev = f.loc[float(k - 1)] if float(k - 1) in f.index else None
            dInI = cur.inI - (prev.inI if prev is not None else 0)
            dOutD = cur.outD - (prev.outD if prev is not None else 0)
            if dInI <= 0: continue
            rows.append(dict(face=face, k=k, dInI=dInI, dOutD=dOutD, unsat=dInI - dOutD,
                             ratio=dOutD / dInI, label=int(face in att and k - 1 >= A0 and k <= A1)))
    return rows

def f1(p, y):
    tp = (p & (y == 1)).sum(); fp = (p & (y == 0)).sum(); fn = ((~p) & (y == 1)).sum()
    return 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0

def fit(name, feats):
    X, y = tr[feats], tr.label.values
    if name == "limiar_ratio":
        x = tr["ratio"].values
        c = max(np.unique(x), key=lambda c: f1(x <= c, y))
        return lambda Z: (Z["ratio"].values <= c)
    if name == "reg_logistica":
        m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, random_state=SEED)).fit(X, y)
    else:
        m = RandomForestClassifier(n_estimators=50, max_depth=5, min_samples_leaf=5, random_state=SEED, n_jobs=1).fit(X, y)
    return lambda Z: m.predict(Z[feats]).astype(bool)

ALL = ["dInI", "dOutD", "unsat", "ratio"]
CFG = [("limiar_ratio", ["ratio"]), ("reg_logistica", ALL), ("reg_logistica", ["ratio"]),
       ("random_forest", ALL), ("random_forest", ["ratio"])]
out = []
for n in (4, 8, 16, 32):
    rows = []
    for r in (1, 2, 3):
        rows += windows(f"sim/results/dev/e3/arm1_rl0_n{n}_run{r}")
    te = pd.DataFrame(rows); y = te.label.values
    for name, feats in CFG:
        p = fit(name, feats)(te)
        tp = int((p & (y == 1)).sum()); fp = int((p & (y == 0)).sum()); fn = int(((~p) & (y == 1)).sum()); tn = int(((~p) & (y == 0)).sum())
        out.append(dict(nAtk=n, modelo=name, atributos="ratio" if feats == ["ratio"] else "todas",
                        janelas_atk=tp + fn, recall=tp / (tp + fn), FP=fp, FPR=fp / (fp + tn), F1=f1(p, y)))
res = pd.DataFrame(out)
pd.set_option("display.width", 200)
print(res.round(3).to_string(index=False))
res.to_csv("ml/e3_dev_detector.csv", index=False)
