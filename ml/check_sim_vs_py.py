#!/usr/bin/env python3
# Atividade 9: as decisoes do simulador coincidem com as do Python nas mesmas janelas?
# Uso (raiz do repo): python3 ml/check_sim_vs_py.py sim/results/dev/det/c1 [...]
import os, sys
import joblib, pandas as pd

m = joblib.load("ml/model_rf_ratio.joblib")
total_bad = 0
for d in sys.argv[1:]:
    sim = pd.read_csv(os.path.join(d, "detector.csv"))
    fx = pd.read_csv(os.path.join(d, "faces.csv"))
    fx["t"] = fx["t"].round(1)
    rows = []
    for face in sorted(sim.face.unique()):
        f = fx[fx.face == face].set_index("t")
        for k in range(1, 31):
            if float(k) not in f.index:
                continue
            cur = f.loc[float(k)]
            prev = f.loc[float(k - 1)] if float(k - 1) in f.index else None
            dIn = cur.inI - (prev.inI if prev is not None else 0)
            dOut = cur.outD - (prev.outD if prev is not None else 0)
            if dIn <= 0:
                continue
            rows.append(dict(k=k, face=int(face), dInI=int(dIn), dOutD=int(dOut), ratio=dOut / dIn))
    py = pd.DataFrame(rows)
    py["pos_py"] = m.predict(py[["ratio"]]).astype(int) if len(py) else []
    j = py.merge(sim, on=["k", "face"], how="outer", suffixes=("_py", "_sim"), indicator=True)
    falta = j[j._merge != "both"]
    ambos = j[j._merge == "both"]
    dif_cont = ambos[(ambos.dInI_py != ambos.dInI_sim) | (ambos.dOutD_py != ambos.dOutD_sim)]
    dif_pos = ambos[ambos.pos_py != ambos.pos]
    bad = len(falta) + len(dif_cont) + len(dif_pos)
    total_bad += bad
    prim = sim[sim.flagged == 1].groupby("face").k.min().to_dict()
    print(f"{d}: janelas comparadas={len(ambos)} | so em um dos lados={len(falta)} | contadores diferentes={len(dif_cont)} | decisoes diferentes={len(dif_pos)} | primeira marcacao={prim or 'nenhuma'}")
print("OK: simulador e Python coincidem" if total_bad == 0 else f"FALHA: {total_bad} divergencias")
sys.exit(1 if total_bad else 0)
