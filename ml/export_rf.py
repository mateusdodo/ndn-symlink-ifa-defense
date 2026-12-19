#!/usr/bin/env python3
# Uso (raiz do repo): python3 ml/export_rf.py ml/dataset_dev.csv
# Treina o Random Forest final (atributo: ratio) e o exporta para C++ (sim/extensions/rf-model.hpp).
import sys, hashlib
import joblib, numpy as np, pandas as pd, sklearn
from sklearn.ensemble import RandomForestClassifier

FEATS = ["ratio"]
SEED = 42
src = sys.argv[1] if len(sys.argv) > 1 else "ml/dataset_dev.csv"
df = pd.read_csv(src)
m = RandomForestClassifier(n_estimators=50, max_depth=5, min_samples_leaf=5,
                           random_state=SEED, n_jobs=1).fit(df[FEATS], df.label)
joblib.dump(m, "ml/model_rf_ratio.joblib")

roots, feat, left, right, thr, p0, p1 = [], [], [], [], [], [], []
off = 0
for est in m.estimators_:
    t = est.tree_
    v = t.value[:, 0, :]
    tot = v.sum(axis=1)
    roots.append(off)
    for i in range(t.node_count):
        leaf = int(t.children_left[i]) == -1
        feat.append(-1 if leaf else int(t.feature[i]))
        left.append(-1 if leaf else off + int(t.children_left[i]))
        right.append(-1 if leaf else off + int(t.children_right[i]))
        thr.append(0.0 if leaf else float(t.threshold[i]))
        pp = v[i] / tot[i]            # mesma conta do predict_proba da arvore (float64)
        p0.append(float(pp[0])); p1.append(float(pp[1]))
    off += t.node_count

def ints(a): return ", ".join(str(x) for x in a)
def dbls(a): return ", ".join("%.17g" % x for x in a)

with open("sim/extensions/rf-model.hpp", "w") as f:
    f.write("// GERADO por ml/export_rf.py. Nao edite.\n")
    f.write("// dados: %s (%d linhas, md5 %s)\n" % (src, len(df), hashlib.md5(open(src, 'rb').read()).hexdigest()))
    f.write("// atributos: %s | sklearn %s | n_estimators=50 max_depth=5 min_samples_leaf=5 random_state=%d\n" % (FEATS, sklearn.__version__, SEED))
    f.write("#pragma once\nnamespace ifa {\n")
    f.write("static const int kNTrees = %d;\nstatic const int kNFeat = %d;\n" % (len(roots), len(FEATS)))
    f.write("static const int kRoot[] = {%s};\n" % ints(roots))
    f.write("static const int kFeat[] = {%s};   // -1 = folha\n" % ints(feat))
    f.write("static const int kLeft[] = {%s};\n" % ints(left))
    f.write("static const int kRight[] = {%s};\n" % ints(right))
    f.write("static const double kThr[] = {%s};\n" % dbls(thr))
    f.write("static const double kP0[] = {%s};\n" % dbls(p0))
    f.write("static const double kP1[] = {%s};\n" % dbls(p1))
    f.write("}\n")
print("modelo exportado:", len(roots), "arvores,", off, "nos -> sim/extensions/rf-model.hpp e ml/model_rf_ratio.joblib")
