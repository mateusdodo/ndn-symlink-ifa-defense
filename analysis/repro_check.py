#!/usr/bin/env python3
"""Reprodutibilidade: re-executa (isoladamente) N execucoes sorteadas da confirmacao e compara os arquivos de saida
com o manifesto SHA-256 (docs/manifest_confirm.sha256). Uso (raiz do repo): python3 analysis/repro_check.py [N]"""
import csv, hashlib, os, random, subprocess, sys

N = int(sys.argv[1]) if len(sys.argv) > 1 else 40
rows = list(csv.DictReader(open('docs/matrix_v1.csv')))
random.Random(2026).shuffle(rows)
man = {}
for l in open('docs/manifest_confirm.sha256'):
    h, p = l.split(None, 1)
    man[p.strip()] = h
bad = checked = 0
for r in rows[:N]:
    rel = f"results/repro/{r['id']}"
    d = f'sim/{rel}'
    os.makedirs(d, exist_ok=True)
    p = subprocess.run(['docker', 'exec', '-w', '/simulation/' + rel, '-e', 'LD_LIBRARY_PATH=/usr/local/lib', 'ndn-ifa',
                        '/simulation/build/ifa-arms', *r['args'].split(), '--commit=repro'], capture_output=True, text=True)
    if p.returncode != 0:
        print('FALHOU a execucao', r['id'], r['args']); bad += 1; continue
    for f in ('isr.csv', 'isrB.csv', 'faces.csv', 'detector.csv'):
        k = f"confirm/{r['id']}/{f}"
        if k in man:
            checked += 1
            if hashlib.sha256(open(os.path.join(d, f), 'rb').read()).hexdigest() != man[k]:
                bad += 1; print('DIFERE', r['id'], f, r['args'])
print(f'{N} execucoes re-executadas, {checked} arquivos comparados com o manifesto; divergencias: {bad}')
