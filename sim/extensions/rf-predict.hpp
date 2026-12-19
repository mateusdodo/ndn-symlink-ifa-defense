#pragma once
// Votacao do RandomForestClassifier.predict do scikit-learn: soma, arvore a arvore e na mesma ordem,
// as probabilidades das folhas, divide por n e escolhe a classe 1 so se p1 > p0 (empate -> classe 0).
// O atributo entra como float (o scikit-learn converte X para float32) e e comparado em double.
// Requer rf-model.hpp (gerado por ml/export_rf.py).
#include "rf-model.hpp"

namespace ifa {

inline bool RfPositive(const float* x) {
  double s0 = 0.0, s1 = 0.0;
  for (int t = 0; t < kNTrees; ++t) {
    int n = kRoot[t];
    while (kFeat[n] >= 0)
      n = (static_cast<double>(x[kFeat[n]]) <= kThr[n]) ? kLeft[n] : kRight[n];
    s0 += kP0[n];
    s1 += kP1[n];
  }
  s0 /= kNTrees;
  s1 /= kNTrees;
  return s1 > s0;
}

}  // namespace ifa
