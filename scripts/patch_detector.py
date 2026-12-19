import pathlib

SCN = 'sim/scenarios/ifa-arms.cpp'

def sub(old, new):
    p = pathlib.Path(SCN)
    s = p.read_text(encoding='utf-8')
    n = s.count(old)
    assert n == 1, f"{SCN}: trecho encontrado {n}x (esperado 1): {old.strip()[:60]!r}"
    p.write_text(s.replace(old, new), encoding='utf-8')

if 'g_det' in pathlib.Path(SCN).read_text(encoding='utf-8'):
    raise SystemExit("patch do detector ja aplicado; nada foi alterado")

# 1) include do detector (depois de quarantine-strategy.hpp) e ponteiro global
sub('#include "quarantine-strategy.hpp"\n',
    '#include "quarantine-strategy.hpp"\n#include "rf-detector.hpp"\n#include <memory>\n')
sub('static Ptr<Node> g_r1;\n',
    'static Ptr<Node> g_r1;\nstatic ifa::Detector* g_det = nullptr;   // A5: detector por face (arm=5)\n')

# 2) gancho no amostrador de faces: o detector le os mesmos contadores gravados no faces.csv
old = r'<< fw->getPit().size() << "\n";' + '\n'
sub(old, old +
    '    if (g_det) g_det->OnSample(t, f.getId(), static_cast<double>(static_cast<uint64_t>(c.nInInterests)),\n'
    '                               static_cast<double>(static_cast<uint64_t>(c.nOutData)));\n')

# 3) parametros
sub('  uint32_t action = 0, noHint = 0;\n  double actFrac = 0.5;\n',
    '  uint32_t action = 0, noHint = 0;\n  double actFrac = 0.5;\n  uint32_t kWin = 2;   // A5: janelas positivas consecutivas (a calibrar nas sementes 6-10)\n  double tMin = 5.0;   // A5: tempo minimo marcada antes de reavaliar, em s (a calibrar nas sementes 6-10)\n')
sub('  cmd.AddValue("noHint", "A4s: desvia para Q sem Forwarding Hint", noHint);\n',
    '  cmd.AddValue("noHint", "A4s: desvia para Q sem Forwarding Hint", noHint);\n'
    '  cmd.AddValue("kWin", "A5: janelas positivas consecutivas para marcar a face", kWin);\n'
    '  cmd.AddValue("tMin", "A5: tempo minimo (s) marcada antes de reavaliar", tMin);\n')
sub('0=A0 1=A1 2=A2 4=A4 6=A6', '0=A0 1=A1 2=A2 4=A4 5=A5 (detector) 6=A6')

# 4) construcao do detector: avalia as faces de consumo (usuario e atacantes), nao as de Q e do produtor
sub('  if (arm == 2) QuarantineStrategy::s_rlLimit = rlFrac * capacityHz;\n',
r'''  if (arm == 2) QuarantineStrategy::s_rlLimit = rlFrac * capacityHz;
  std::unique_ptr<ifa::Detector> det;
  if (arm == 5) {
    det.reset(new ifa::Detector(kWin, tMin, outDir + "/detector.csv"));
    det->AddFace(faceUser->getId());
    det->AddFace(faceAtt->getId());
    for (auto& f : faceExt) det->AddFace(f->getId());
    g_det = det.get();
  }
''')

# 5) metadados
sub('<< "\\naction=" << action << "\\nactFrac="',
r'''<< "\nkWin=" << kWin << "\ntMin=" << tMin << "\ndetFirst=" << (det ? det->Summary() : std::string("none"))
       << "\naction=" << action << "\nactFrac="''')
print("patch do detector aplicado")
