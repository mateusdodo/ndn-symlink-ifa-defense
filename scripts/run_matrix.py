#!/usr/bin/env python3
"""Executa a matriz (docs/matrix_v1.csv) no conteiner ndn-ifa.
  bench   : as configuracoes da primeira semente do arquivo, rodadas com UMA semente de DESENVOLVIMENTO (padrao 1),
            para estimar o tempo; saida em sim/results/dev/bench
  confirm : a matriz completa (sementes 101-130); exige arvore limpa, tag protocol-v1 e nenhum codigo, modelo ou
            matriz alterado desde a tag
Retomavel: execucoes com o arquivo `done` sao puladas; so as que falharam por problema de infraestrutura sao repetidas.
Uso (raiz do repo): python3 scripts/run_matrix.py bench|confirm [-j 5] [--bench-seed 1] [--limit N]"""
import argparse, collections, concurrent.futures as cf, csv, hashlib, os, shutil, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIM = os.path.join(ROOT, 'sim')


def git(*a):
    return subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True)


def die(msg):
    print('ERRO:', msg)
    sys.exit(1)


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def guards(mode):
    r = subprocess.run(['docker', 'ps', '--format', '{{.Names}}'], capture_output=True, text=True)
    if 'ndn-ifa' not in r.stdout.split():
        die("conteiner ndn-ifa parado (rode 'bash start-docker.sh' dentro de sim/)")
    if mode == 'confirm':
        if git('status', '--porcelain').stdout.strip():
            die('arvore com modificacoes nao registradas; faca commit antes')
        if not git('tag', '--list', 'protocol-v1').stdout.strip():
            die('tag protocol-v1 inexistente')
        if git('merge-base', '--is-ancestor', 'protocol-v1', 'HEAD').returncode != 0:
            die('HEAD nao descende de protocol-v1')
        if git('diff', '--quiet', 'protocol-v1', 'HEAD', '--', 'sim', 'ml', 'docs/matrix_v1.csv', 'scripts/matrix.py').returncode != 0:
            die('codigo, modelo ou matriz mudaram desde a tag protocol-v1')


def run_one(row, out_rel, commit, seed_override):
    d = os.path.join(SIM, out_rel)
    if os.path.exists(os.path.join(d, 'done')):
        return row, 'skip', 0.0
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    args = row['args'].split()
    if seed_override is not None:
        args = [f'--RngRun={seed_override}' if a.startswith('--RngRun=') else a for a in args]
    t0 = time.time()
    p = subprocess.run(['docker', 'exec', '-w', '/simulation/' + out_rel, '-e', 'LD_LIBRARY_PATH=/usr/local/lib',
                        'ndn-ifa', '/simulation/build/ifa-arms', *args, f'--commit={commit}'],
                       capture_output=True, text=True)
    dt = time.time() - t0
    need = ['isr.csv', 'meta.txt', 'faces.csv']
    if '--arm=5' in args: need.append('detector.csv')
    if '--nUserB=1' in args: need.append('isrB.csv')
    ok = p.returncode == 0 and all(os.path.exists(os.path.join(d, f)) and os.path.getsize(os.path.join(d, f)) > 0 for f in need)
    if ok:
        open(os.path.join(d, 'done'), 'w').write('ok\n')
        return row, 'ok', dt
    open(os.path.join(d, 'stderr.txt'), 'w').write(f'returncode={p.returncode}\n{p.stdout}\n{p.stderr}\n')
    return row, 'FAIL', dt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['bench', 'confirm'])
    ap.add_argument('-j', type=int, default=5)
    ap.add_argument('--bench-seed', type=int, default=1)
    ap.add_argument('--limit', type=int, default=0, help='somente para testar o script: primeiras N execucoes')
    a = ap.parse_args()
    if a.mode == 'bench' and not (1 <= a.bench_seed <= 10):
        die('o benchmark so pode usar sementes de desenvolvimento (1 a 10)')

    guards(a.mode)
    rows = list(csv.DictReader(open(os.path.join(ROOT, 'docs', 'matrix_v1.csv'))))
    if a.mode == 'bench':
        first = rows[0]['seed']
        rows = [r for r in rows if r['seed'] == first]
        base, seed_override = 'results/dev/bench', a.bench_seed
    else:
        base, seed_override = 'results/confirm', None
    if a.limit:
        rows = rows[:a.limit]
    commit = git('rev-parse', 'HEAD').stdout.strip()
    os.makedirs(os.path.join(SIM, base), exist_ok=True)

    binp = os.path.join(SIM, 'build', 'ifa-arms')
    env = [f'commit={commit}', f'modo={a.mode}', f'j={a.j}',
           f"matriz_sha256={sha256(os.path.join(ROOT, 'docs', 'matrix_v1.csv'))}",
           f"binario_sha256={sha256(binp) if os.path.exists(binp) else 'ausente'}",
           'imagem=' + subprocess.run(['docker', 'inspect', 'ndn-ifa', '--format', '{{.Image}}'], capture_output=True, text=True).stdout.strip(),
           'inicio=' + time.strftime('%Y-%m-%d %H:%M:%S')]
    open(os.path.join(SIM, base, '_env.txt'), 'a').write('\n'.join(env) + '\n\n')

    log = open(os.path.join(SIM, base, '_log.tsv'), 'a')
    t_start = time.time()
    stat = collections.Counter()
    by_exp = collections.defaultdict(list)
    slow, fails = [], []
    with cf.ThreadPoolExecutor(max_workers=a.j) as ex:
        futs = [ex.submit(run_one, r, f"{base}/{r['id']}", commit, seed_override) for r in rows]
        for n, fu in enumerate(cf.as_completed(futs), 1):
            r, st, dt = fu.result()
            stat[st] += 1
            log.write(f"{r['id']}\t{r['exps']}\t{r['labels']}\t{r['seed']}\t{st}\t{dt:.1f}\n"); log.flush()
            if st == 'ok':
                by_exp[r['exps'].split('+')[0]].append(dt); slow.append((dt, r))
            if st == 'FAIL': fails.append(r['id'])
            if n % 50 == 0 or n == len(futs):
                el = time.time() - t_start
                print(f'[{n}/{len(futs)}] {el/60:.1f} min decorridos; ok={stat["ok"]} skip={stat["skip"]} FAIL={stat["FAIL"]}', flush=True)
    wall = time.time() - t_start
    print(f'\nconcluido em {wall/60:.1f} min | ' + ' '.join(f'{k}={v}' for k, v in stat.items()))
    print('tempo por execucao (s) por experimento de origem: media / maximo / n')
    for k, v in sorted(by_exp.items()):
        print(f'  {k:4s} {sum(v)/len(v):6.1f} / {max(v):6.1f} / {len(v)}')
    print('10 mais lentas:')
    for dt, r in sorted(slow, key=lambda x: -x[0])[:10]:
        txt = r['args'].replace(f"--RngRun={r['seed']}", f"--RngRun={seed_override}") if seed_override else r['args']
        print(f"  {dt:6.1f} s  {r['labels']:8s} {txt}")
    if a.mode == 'bench' and stat['ok']:
        nseeds = len({r['seed'] for r in csv.DictReader(open(os.path.join(ROOT, 'docs', 'matrix_v1.csv')))})
        print(f'\nestimativa para {nseeds} sementes com -j {a.j}: {wall*nseeds/3600:.1f} h (tempo de parede desta fatia x {nseeds})')
    if fails:
        print('FALHAS (veja stderr.txt em cada pasta):', ' '.join(fails[:30]), '...' if len(fails) > 30 else '')
        sys.exit(2)


if __name__ == '__main__':
    main()
