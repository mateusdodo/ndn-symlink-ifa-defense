import pathlib

SCN = 'sim/scenarios/ifa-arms.cpp'

def sub(old, new):
    p = pathlib.Path(SCN)
    s = p.read_text(encoding='utf-8')
    n = s.count(old)
    assert n == 1, f"{SCN}: trecho encontrado {n}x (esperado 1): {old.strip()[:60]!r}"
    p.write_text(s.replace(old, new), encoding='utf-8')

if 'faceBId' in pathlib.Path(SCN).read_text(encoding='utf-8'):
    raise SystemExit("correcao ja aplicada; nada foi alterado")

# o id da face de B tem de ser lido ANTES da simulacao: depois de Simulator::Destroy() a tabela de faces ja foi descartada
sub('  auto faceUser = l3->getFaceByNetDevice(dUser.Get(1));\n',
r'''  auto faceUser = l3->getFaceByNetDevice(dUser.Get(1));
  uint64_t faceBId = (nUserB > 0) ? l3->getFaceByNetDevice(dB.Get(1))->getId() : 0;
''')
sub('(nUserB > 0 ? l3->getFaceByNetDevice(dB.Get(1))->getId() : 0)', 'faceBId')
print("correcao do faceB aplicada")
