import pathlib, re

def sub(path, old, new):
    p = pathlib.Path(path)
    s = p.read_text(encoding='utf-8')
    n = s.count(old)
    assert n == 1, f"{path}: trecho encontrado {n}x (esperado 1): {old.strip()[:60]!r}"
    p.write_text(s.replace(old, new), encoding='utf-8')

HPP = 'sim/extensions/quarantine-strategy.hpp'
CPP = 'sim/extensions/quarantine-strategy.cpp'
SCN = 'sim/scenarios/ifa-arms.cpp'

if 's_actDrops' in pathlib.Path(HPP).read_text(encoding='utf-8'):
    raise SystemExit("patch ja aplicado; nada foi alterado")

# 1) declaracoes no .hpp, logo apos s_qWin (RateWin ja esta declarado ali)
h = pathlib.Path(HPP)
L = h.read_text(encoding='utf-8').split('\n')
idx = [i for i, l in enumerate(L) if 's_qWin' in l]
assert len(idx) == 1, f"{HPP}: s_qWin em {len(idx)} linhas"
ind = re.match(r'\s*', L[idx[0]]).group(0)
L[idx[0]+1:idx[0]+1] = [
    ind + 'static int s_action;        // acao sobre face suspeita: 0 desvia (padrao), 1 limita, 2 descarta',
    ind + 'static double s_actLimit;   // acao 1: limite por face suspeita (Interests/s); 0 = sem limite',
    ind + 'static bool s_noHint;       // A4s: desvia sem Forwarding Hint',
    ind + 'static std::map<FaceId, RateWin> s_actWin;',
    ind + 'static uint64_t s_actDrops;',
]
h.write_text('\n'.join(L), encoding='utf-8')

# 2) definicoes no .cpp
sub(CPP, 'uint64_t QuarantineStrategy::s_bytesNormal = 0;\n',
r'''uint64_t QuarantineStrategy::s_bytesNormal = 0;
int QuarantineStrategy::s_action = 0;
double QuarantineStrategy::s_actLimit = 0;
bool QuarantineStrategy::s_noHint = false;
std::map<FaceId, QuarantineStrategy::RateWin> QuarantineStrategy::s_actWin;
uint64_t QuarantineStrategy::s_actDrops = 0;
''')

# 3) acao alternativa: a face suspeita e limitada ou descartada em vez de desviada
sub(CPP, '  if (s_quarantineFace != nullptr && suspect) {\n',
r'''  if (suspect && s_action != 0) {   // A4L/A5L/A6L (limita) e variante de descarte
    if (s_action == 2) {
      ++s_actDrops;
      this->rejectPendingInterest(pitEntry);
      return;
    }
    if (s_actLimit > 0) {
      double now = ns3::Simulator::Now().GetSeconds();
      RateWin& w = s_actWin[ingress.face.getId()];
      if (now - w.start >= 1.0) { w.start = now; w.n = 0; }
      if (++w.n > s_actLimit) {
        ++s_actDrops;
        this->rejectPendingInterest(pitEntry);
        return;
      }
    }
    suspect = false;   // dentro do limite: segue o ramo normal (FIB), sem desvio
  }
  if (s_quarantineFace != nullptr && suspect) {
''')

# 4) A4s: sem hint
sub(CPP, '    copy->setForwardingHint(hint);\n',
    '    if (!s_noHint) copy->setForwardingHint(hint);   // A4s: envio direto pela face de Q\n')

# 5) cenario: variaveis, opcoes de linha de comando e validacao
sub(SCN, '  double fcPeak = 0.0, fcStart = 10.0, fcStop = 25.0, markAt = 10.0, qFrac = 0.0;\n',
r'''  double fcPeak = 0.0, fcStart = 10.0, fcStop = 25.0, markAt = 10.0, qFrac = 0.0;
  uint32_t action = 0, noHint = 0;
  double actFrac = 0.5;
''')
sub(SCN, '  cmd.Parse(argc, argv);\n',
r'''  cmd.AddValue("action", "acao sobre face suspeita: 0=desvia, 1=limita a actFrac*C por face, 2=descarta", action);
  cmd.AddValue("actFrac", "action=1: limite por face suspeita = actFrac x capacidade (0 = sem limite)", actFrac);
  cmd.AddValue("noHint", "A4s: desvia para Q sem Forwarding Hint", noHint);
  cmd.Parse(argc, argv);
  if (action > 2) { std::cerr << "action invalida (0, 1 ou 2)\n"; return 2; }
''')
sub(SCN, '  QuarantineStrategy::s_qLimit = qFrac * capacityHz;\n',
r'''  QuarantineStrategy::s_qLimit = qFrac * capacityHz;
  QuarantineStrategy::s_action = (int)action;
  QuarantineStrategy::s_actLimit = actFrac * capacityHz;
  QuarantineStrategy::s_noHint = (noHint != 0);
''')
sub(SCN, '<< "\\nqFrac=" << qFrac',
r'''<< "\naction=" << action << "\nactFrac=" << actFrac << "\nactDrops=" << QuarantineStrategy::s_actDrops << "\nnoHint=" << noHint
       << "\nqFrac=" << qFrac''')
print("patch aplicado")
