#pragma once
// Detector por face para o braco A5 (e A5L). Incluir DEPOIS de quarantine-strategy.hpp.
// A cada segundo inteiro, para cada face de consumo com dInI > 0 na janela (k-1, k]:
//   ratio = dOutD / dInI  ->  Random Forest (rf-predict.hpp)  ->  janela positiva ou negativa.
// A face e marcada suspeita apos kWin janelas positivas consecutivas, e so e reavaliada
// depois de tMin segundos marcada; se a janela reavaliada for negativa, volta ao normal.
#include "rf-predict.hpp"

#include <cmath>
#include <fstream>
#include <iomanip>
#include <map>
#include <set>
#include <sstream>
#include <string>

namespace ifa {

class Detector {
public:
  Detector(unsigned kWin, double tMin, const std::string& logPath)
    : m_k(kWin), m_tMin(tMin), m_log(logPath.c_str())
  {
    m_log << "k,face,dInI,dOutD,ratio,pos,flagged\n";
  }

  void AddFace(nfd::FaceId id) { m_eval.insert(id); }

  // contadores acumulados da face no instante t (chamado a cada 0,1 s, logo apos gravar o faces.csv)
  void OnSample(double t, nfd::FaceId face, double inI, double outD)
  {
    double kr = std::floor(t + 0.5);
    if (kr < 1.0 || std::fabs(t - kr) > 1e-6 || m_eval.count(face) == 0) return;

    State& s = m_st[face];
    double dIn = inI - s.pIn, dOut = outD - s.pOut;
    s.pIn = inI;
    s.pOut = outD;
    if (dIn <= 0) return;                       // face sem Interest na janela: nao avaliada

    double ratio = dOut / dIn;
    float x = static_cast<float>(ratio);
    bool pos = RfPositive(&x);

    auto& susp = nfd::fw::QuarantineStrategy::s_suspects;
    if (!s.flagged) {
      s.streak = pos ? s.streak + 1 : 0;
      if (s.streak >= m_k) {
        s.flagged = true;
        s.at = kr;
        susp.insert(face);
        if (m_first.count(face) == 0) m_first[face] = kr;
      }
    } else if (kr - s.at >= m_tMin && !pos) {
      s.flagged = false;
      s.streak = 0;
      susp.erase(face);
    }

    m_log << static_cast<long long>(kr) << "," << face << "," << static_cast<long long>(dIn) << ","
          << static_cast<long long>(dOut) << "," << std::setprecision(17) << ratio << ","
          << (pos ? 1 : 0) << "," << (s.flagged ? 1 : 0) << "\n";
  }

  // "face:instante;face:instante" da primeira marcacao de cada face, ou "none"
  std::string Summary() const
  {
    if (m_first.empty()) return "none";
    std::ostringstream o;
    bool first = true;
    for (const auto& kv : m_first) {
      if (!first) o << ";";
      o << kv.first << ":" << kv.second;
      first = false;
    }
    return o.str();
  }

private:
  struct State { double pIn = 0, pOut = 0; unsigned streak = 0; bool flagged = false; double at = 0; };
  unsigned m_k;
  double m_tMin;
  std::ofstream m_log;
  std::set<nfd::FaceId> m_eval;
  std::map<nfd::FaceId, State> m_st;
  std::map<nfd::FaceId, double> m_first;
};

}  // namespace ifa
