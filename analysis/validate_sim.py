#!/usr/bin/env python3
# Uso (raiz do repo): python3 analysis/validate_sim.py | tee docs/validacao_dev.txt
import glob, hashlib, os
import pandas as pd

BASE = "sim/results/dev"
ok_all = True

def meta(d):
    m = {}
    for l in open(os.path.join(d, "meta.txt")):
        if "=" in l:
            k, v = l.strip().split("=", 1); m[k] = v
    return m

def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()

def report(name, expected, observed, ok):
    global ok_all
    ok_all = ok_all and bool(ok)
    print("%-34s esperado: %-34s observado: %-30s %s" % (name, expected, observed, "OK" if ok else "FALHA"))

print("== V1: A0, ISR com prazo e atraso (10 s a 25 s)")
for r in (1, 2, 3):
    w = pd.read_csv(f"{BASE}/arms/arm0_run{r}/isr.csv")
    w = w[(w.sec >= 10) & (w.sec < 25)]
    isr = w.recvDl.sum() / w.sent.sum(); dly = w.delaySum.sum() / w.recvAny.sum()
    report(f"A0 semente {r}", "ISR>=0.98 e atraso<=0.1 s", f"ISR={isr:.3f} atraso={dly:.3f}s", isr >= 0.98 and dly <= 0.1)

print("\n== V2: Interests /fake no produtor, A1 rho=2")
for r in (1, 2, 3):
    m = meta(f"{BASE}/arms/arm1_run{r}")
    exp = (float(m["capacityHz"]) - float(m["userHz"])) * (float(m["atkStop"]) - float(m["atkStart"]))
    obs = float(m["blackhole_prod"])
    report(f"A1 semente {r}", f"{exp:.0f} +-15%", f"{obs:.0f} ({100 * (obs / exp - 1):+.1f}%)", abs(obs / exp - 1) <= 0.15)

print("\n== V3: PIT do roteador (contador unico), media em t in [13,24]")
for arm in (0, 1):
    for r in (1, 2, 3):
        d = f"{BASE}/arms/arm{arm}_run{r}"
        f = pd.read_csv(f"{d}/faces.csv"); f["t"] = f["t"].round(1)
        per = f[(f.t >= 13) & (f.t <= 24) & f.face.isin([257, 258])].groupby("face").pit.mean()
        if arm == 0:
            report(f"A0 semente {r}", "PIT medio <= 5", f"max={per.max():.1f}", per.max() <= 5)
        else:
            exp = float(meta(d)["attackHz"]) * 2.0
            report(f"A1 semente {r}", f"{exp:.0f} +-20%", f"{per.max():.0f} (face {int(per.idxmax())})", abs(per.max() / exp - 1) <= 0.20)

print("\n== V4: contadores de NACK")
for arm in (0, 1):
    for r in (1, 2, 3):
        f = pd.read_csv(f"{BASE}/arms/arm{arm}_run{r}/faces.csv")
        n = int(f.inN.sum() + f.outN.sum())
        report(f"A{arm} semente {r}", "0", str(n), n == 0)
paths = glob.glob(f"{BASE}/**/faces.csv", recursive=True)
nz = [p for p in paths if (lambda f: f.inN.sum() + f.outN.sum())(pd.read_csv(p)) > 0]
print(f"informativo: {len(nz)} de {len(paths)} execucoes de desenvolvimento com NACK > 0", nz[:5])

print("\n== V5: reprodutibilidade")
for a, b in [("arms/arm1_run1", "reg4/arm1_run1"), ("arms/arm1_run1", "reg5/arm1_run1"), ("arms/arm4_run1", "reg5/arm4_run1")]:
    pa, pb = f"{BASE}/{a}", f"{BASE}/{b}"
    if not (os.path.isdir(pa) and os.path.isdir(pb)):
        print("ausente:", a, b); continue
    same = all(md5(f"{pa}/{x}") == md5(f"{pb}/{x}") for x in ("isr.csv", "faces.csv"))
    report(f"{a} == {b}", "identico (mesma semente)", "identico" if same else "DIFERENTE", same)
h = [md5(f"{BASE}/arms/arm1_run{r}/isr.csv") for r in (1, 2, 3)]
report("A1 sementes 1, 2, 3", "3 saidas distintas", f"{len(set(h))} distintas", len(set(h)) == 3)

print("\nRESULTADO:", "todas as verificacoes OK" if ok_all else "HA FALHAS (ver acima)")
