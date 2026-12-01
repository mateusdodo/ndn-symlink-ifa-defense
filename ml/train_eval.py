#!/usr/bin/env python3
# Uso (raiz do repo): python3 ml/train_eval.py ml/dataset_dev.csv
import sys
import numpy as np, pandas as pd, sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FEATS = ["dInI", "dOutD", "unsat", "ratio"]
SEED = 42
df = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "ml/dataset_dev.csv")
print("versoes: sklearn", sklearn.__version__, "pandas", pd.__version__, "numpy", np.__version__)
print("linhas", len(df), "| positivas", int(df.label.sum()), "| execucoes", df.run.nunique())

def f1_of(p, y):
    tp = (p & (y == 1)).sum(); fp = (p & (y == 0)).sum(); fn = ((~p) & (y == 1)).sum()
    return 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) > 0 else 0.0

def fit_majority(X, y):
    c = int(round(y.mean()))
    return lambda Z: np.full(len(Z), c)

def fit_threshold(X, y):
    x = X["unsat"].values
    cands = np.unique(x)
    thr = max(cands, key=lambda c: f1_of(x >= c, y))
    return lambda Z: (Z["unsat"].values >= thr).astype(int)

def fit_lr(X, y):
    m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, random_state=SEED))
    m.fit(X[FEATS], y)
    return lambda Z: m.predict(Z[FEATS])

def fit_rf(X, y):
    m = RandomForestClassifier(n_estimators=50, max_depth=5, min_samples_leaf=5, random_state=SEED, n_jobs=1)
    m.fit(X[FEATS], y)
    return lambda Z: m.predict(Z[FEATS])

SCHEMES = {"majoritaria": fit_majority, "limiar_unsat": fit_threshold, "reg_logistica": fit_lr, "random_forest": fit_rf}

def splits():
    runs = df.run.values
    for tr, te in GroupKFold(5).split(df, df.label, runs):
        yield "groupkfold_run", tr, te
    for r in (1, 2, 3):
        te = np.where(df.rho == r)[0]; tr = np.where(df.rho != r)[0]
        yield "leave_rho_out", tr, te
    for p in (0, 40, 60, 80):
        te = np.where(df.pk == p)[0]; tr = np.where(df.pk != p)[0]
        yield "leave_pk_out", tr, te

acc = {}
for kind, tr, te in splits():
    Xtr, ytr, Xte, yte = df.iloc[tr], df.label.values[tr], df.iloc[te], df.label.values[te]
    for name, fit in SCHEMES.items():
        p = fit(Xtr, ytr)(Xte).astype(bool)
        a = acc.setdefault((kind, name), dict(tp=0, fp=0, tn=0, fn=0, f1s=[]))
        a["tp"] += int((p & (yte == 1)).sum()); a["fp"] += int((p & (yte == 0)).sum())
        a["tn"] += int(((~p) & (yte == 0)).sum()); a["fn"] += int(((~p) & (yte == 1)).sum())
        if (yte == 1).any():
            a["f1s"].append(f1_of(p, yte))

rows = []
for (kind, name), a in acc.items():
    tp, fp, tn, fn = a["tp"], a["fp"], a["tn"], a["fn"]
    rows.append(dict(validacao=kind, modelo=name,
                     precisao=tp / (tp + fp) if tp + fp else np.nan,
                     recall=tp / (tp + fn) if tp + fn else np.nan,
                     f1=2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else np.nan,
                     fpr=fp / (fp + tn) if fp + tn else np.nan,
                     f1_pior_fold=min(a["f1s"]) if a["f1s"] else np.nan, TP=tp, FP=fp, TN=tn, FN=fn))
res = pd.DataFrame(rows)
pd.set_option("display.width", 200)
print(res.round(4).to_string(index=False))
res.to_csv("ml/results_dev.csv", index=False)

m = RandomForestClassifier(n_estimators=50, max_depth=5, min_samples_leaf=5, random_state=SEED).fit(df[FEATS], df.label)
print("importancias (descritivo; features correlacionadas dividem importancia):",
      dict(zip(FEATS, m.feature_importances_.round(3))))
