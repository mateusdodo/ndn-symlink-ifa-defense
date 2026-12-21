// Bracos: --arm=0 (A0 sem ataque) 1 (A1 sem defesa) 2 (A2 rate-limit) 4 (A4 oraculo + desvio)
#include "ns3/core-module.h"
#include "ns3/network-module.h"
#include "ns3/point-to-point-module.h"
#include "ns3/ndnSIM-module.h"
#include "ns3/ndnSIM/apps/ndn-producer.hpp"
#include "ns3/ndnSIM/model/ndn-l3-protocol.hpp"
#include "ns3/ndnSIM/NFD/daemon/fw/forwarder.hpp"

#include "quarantine-strategy.hpp"
#include "rf-detector.hpp"
#include <memory>

#include <algorithm>
#include <fstream>
#include <functional>
#include <vector>
#include <map>
#include <set>

namespace ns3 {
namespace ndn {

class BlackholeProducer : public Producer {
public:
  static TypeId GetTypeId() {
    static TypeId tid = TypeId("ns3::ndn::BlackholeProducer")
                          .SetGroupName("Ndn")
                          .SetParent<Producer>()
                          .AddConstructor<BlackholeProducer>();
    return tid;
  }
  virtual void OnInterest(std::shared_ptr<const Interest> interest) override {
    App::OnInterest(interest);
    ++s_received[GetNode()->GetId()];
  }
  static std::map<uint32_t, uint64_t> s_received;
};
std::map<uint32_t, uint64_t> BlackholeProducer::s_received;
NS_OBJECT_ENSURE_REGISTERED(BlackholeProducer);

}

static std::map<std::string, double> g_sentTime;
static std::set<std::string> g_received;
static std::map<int, uint64_t> g_sent, g_recvDl, g_recvAny;
static std::map<int, double> g_delaySum;
static double g_deadline = 1.0;
static std::ofstream g_faces;
static Ptr<Node> g_r1;
static ifa::Detector* g_det = nullptr;   // A5: detector por face (arm=5)

// M1: resumo da FIB (numero de entradas : hash de prefixo|face:custo)
static std::string FibSnapshot(Ptr<Node> n) {
  auto fw = n->GetObject<ndn::L3Protocol>()->getForwarder();
  std::vector<std::string> v;
  for (const auto& e : fw->getFib()) {
    std::string s = e.getPrefix().toUri();
    for (const auto& nh : e.getNextHops())
      s += "|" + std::to_string(nh.getFace().getId()) + ":" + std::to_string(nh.getCost());
    v.push_back(s);
  }
  std::sort(v.begin(), v.end());
  std::string all;
  for (const auto& s : v) all += s + "\n";
  return std::to_string(v.size()) + ":" + std::to_string(std::hash<std::string>()(all));
}

static void MarkSuspect(nfd::FaceId id) {
  nfd::fw::QuarantineStrategy::s_suspects.insert(id);
}

static void OnUserTx(std::shared_ptr<const ndn::Interest> i, Ptr<ndn::App>, std::shared_ptr<ndn::Face>) {
  std::string n = i->getName().toUri();
  if (g_sentTime.count(n)) return;
  double t = Simulator::Now().GetSeconds();
  g_sentTime[n] = t;
  g_sent[(int)t]++;
}

static void OnUserRx(std::shared_ptr<const ndn::Data> d, Ptr<ndn::App>, std::shared_ptr<ndn::Face>) {
  std::string n = d->getName().toUri();
  auto it = g_sentTime.find(n);
  if (it == g_sentTime.end() || g_received.count(n)) return;
  g_received.insert(n);
  double delay = Simulator::Now().GetSeconds() - it->second;
  int bin = (int)it->second;
  g_recvAny[bin]++;
  g_delaySum[bin] += delay;
  if (delay <= g_deadline) g_recvDl[bin]++;
}

// Usuario B (colateral): mesmo calculo da ISR com prazo do usuario A, com mapas proprios
static std::map<std::string, double> g_sentTimeB;
static std::set<std::string> g_receivedB;
static std::map<int, uint64_t> g_sentB, g_recvDlB, g_recvAnyB;
static std::map<int, double> g_delaySumB;

static void OnUserBTx(std::shared_ptr<const ndn::Interest> i, Ptr<ndn::App>, std::shared_ptr<ndn::Face>) {
  std::string n = i->getName().toUri();
  if (g_sentTimeB.count(n)) return;
  double t = Simulator::Now().GetSeconds();
  g_sentTimeB[n] = t;
  g_sentB[(int)t]++;
}

static void OnUserBRx(std::shared_ptr<const ndn::Data> d, Ptr<ndn::App>, std::shared_ptr<ndn::Face>) {
  std::string n = d->getName().toUri();
  auto it = g_sentTimeB.find(n);
  if (it == g_sentTimeB.end() || g_receivedB.count(n)) return;
  g_receivedB.insert(n);
  double delay = Simulator::Now().GetSeconds() - it->second;
  int bin = (int)it->second;
  g_recvAnyB[bin]++;
  g_delaySumB[bin] += delay;
  if (delay <= g_deadline) g_recvDlB[bin]++;
}

static void SampleFaces(double period) {
  auto l3 = g_r1->GetObject<ndn::L3Protocol>();
  auto fw = l3->getForwarder();
  double t = Simulator::Now().GetSeconds();
  for (const auto& f : l3->getFaceTable()) {
    const auto& c = f.getCounters();
    g_faces << t << "," << f.getId() << ","
            << static_cast<uint64_t>(c.nInInterests) << ","
            << static_cast<uint64_t>(c.nOutInterests) << ","
            << static_cast<uint64_t>(c.nInData) << ","
            << static_cast<uint64_t>(c.nOutData) << ","
            << static_cast<uint64_t>(c.nInNacks) << ","
            << static_cast<uint64_t>(c.nOutNacks) << ","
            << fw->getPit().size() << "\n";
    if (g_det) g_det->OnSample(t, f.getId(), static_cast<double>(static_cast<uint64_t>(c.nInInterests)),
                               static_cast<double>(static_cast<uint64_t>(c.nOutData)));
  }
  Simulator::Schedule(Seconds(period), &SampleFaces, period);
}

int run(int argc, char* argv[]) {
  int arm = 1;
  double rho = 2.0, duration = 30.0, atkStart = 10.0, atkStop = 25.0, userHz = 20.0, rlFrac = 0.5;
  double fcPeak = 0.0, fcStart = 10.0, fcStop = 25.0, markAt = 10.0, qFrac = 0.0;
  uint32_t action = 0, noHint = 0;
  double actFrac = 0.5;
  uint32_t kWin = 2;   // A5: janelas positivas consecutivas (a calibrar nas sementes 6-10)
  double tMin = 5.0; uint32_t topo = 1, nUserB = 0; double userBHz = 10.0;   // A5: tempo minimo marcada antes de reavaliar, em s (a calibrar nas sementes 6-10)
  uint32_t interestBytes = 32, payload = 32;
  uint32_t fibN = 0, suspN = 0, nAtk = 1, shared = 0, byPrefix = 0;
  std::string bw = "50Kbps", qbw = "50Kbps", outDir = ".", commit = "unknown";

  CommandLine cmd;
  cmd.AddValue("arm", "0=A0 1=A1 2=A2 4=A4 5=A5 (detector) 6=A6", arm);
  cmd.AddValue("fcPeak", "taxa total do usuario no flash crowd (Hz); 0 = sem flash crowd", fcPeak);
  cmd.AddValue("fcStart", "inicio do flash crowd (s)", fcStart);
  cmd.AddValue("fcStop", "fim do flash crowd (s)", fcStop);
  cmd.AddValue("qFrac", "Exp.2: limite por face sobre trafego desviado = qFrac x capacidade (0 = off)", qFrac);
  cmd.AddValue("markAt", "A6: instante em que a face do usuario e marcada (falso positivo)", markAt);
  cmd.AddValue("rho", "carga do ataque / capacidade do gargalo", rho);
  cmd.AddValue("rlFrac", "A2: limite por face = rlFrac x capacidade (Interests/s)", rlFrac);
  cmd.AddValue("bw", "capacidade do enlace R1-produtor", bw);
  cmd.AddValue("qbw", "capacidade do enlace R1-Q", qbw);
  cmd.AddValue("interestBytes", "tamanho medio do Interest", interestBytes);
  cmd.AddValue("payload", "tamanho do Data (bytes)", payload);
  cmd.AddValue("userHz", "taxa do usuario legitimo (Poisson)", userHz);
  cmd.AddValue("duration", "duracao (s)", duration);
  cmd.AddValue("atkStart", "inicio do ataque (s)", atkStart);
  cmd.AddValue("atkStop", "fim do ataque (s)", atkStop);
  cmd.AddValue("deadline", "prazo (s) do ISR", g_deadline);
  cmd.AddValue("outDir", "diretorio de saida (precisa existir)", outDir);
  cmd.AddValue("commit", "commit git", commit);
  cmd.AddValue("nAtk", "Exp.3: numero de atacantes (faces distintas); taxa total rho dividida igualmente", nAtk);
  cmd.AddValue("shared", "S1: atacante no mesmo no do usuario (face compartilhada em R1)", shared);
  cmd.AddValue("byPrefix", "A4p: oraculo por prefixo (/fake) em vez de por face", byPrefix);
  cmd.AddValue("fibN", "Exp.4: entradas falsas na FIB de R1", fibN);
  cmd.AddValue("suspN", "Exp.4: faces suspeitas falsas no conjunto da estrategia", suspN);
  cmd.AddValue("action", "acao sobre face suspeita: 0=desvia, 1=limita a actFrac*C por face, 2=descarta", action);
  cmd.AddValue("actFrac", "action=1: limite por face suspeita = actFrac x capacidade (0 = sem limite)", actFrac);
  cmd.AddValue("noHint", "A4s: desvia para Q sem Forwarding Hint", noHint);
  cmd.AddValue("kWin", "A5: janelas positivas consecutivas para marcar a face", kWin);
  cmd.AddValue("tMin", "A5: tempo minimo (s) marcada antes de reavaliar", tMin);
  cmd.AddValue("topo", "1 = R1 liga produtor e Q (padrao); 2 = R1-R2, com R2 ligado ao produtor e a Q", topo);
  cmd.AddValue("nUserB", "0 ou 1: segundo usuario legitimo (B), face propria em R1, nunca marcado de proposito", nUserB);
  cmd.AddValue("userBHz", "taxa do usuario B (Poisson)", userBHz);
  cmd.Parse(argc, argv);
  if (action > 2) { std::cerr << "action invalida (0, 1 ou 2)\n"; return 2; }
  if (topo != 1 && topo != 2) { std::cerr << "topo invalida (1 ou 2)\n"; return 2; }
  if (nUserB > 1) { std::cerr << "nUserB invalido (0 ou 1)\n"; return 2; }

  if (arm == 0) rho = 0;
  double capacityHz = DataRate(bw).GetBitRate() / 8.0 / interestBytes;
  double attackHz = rho * capacityHz;

  NodeContainer nodes;
  nodes.Create(5);
  Ptr<Node> user = nodes.Get(0), att = nodes.Get(1), r1 = nodes.Get(2), prod = nodes.Get(3), q = nodes.Get(4);
  g_r1 = r1;
  Ptr<Node> r2;              // topo=2: roteador intermediario entre R1 e (produtor, Q)
  NetDeviceContainer dR12;   // topo=2: enlace R1-R2 (Get(0) esta em R1)

  PointToPointHelper fast, bottleneck, qlink;
  fast.SetDeviceAttribute("DataRate", StringValue("10Mbps"));
  fast.SetChannelAttribute("Delay", StringValue("1ms"));
  bottleneck.SetDeviceAttribute("DataRate", StringValue(bw));
  bottleneck.SetChannelAttribute("Delay", StringValue("1ms"));
  qlink.SetDeviceAttribute("DataRate", StringValue(qbw));
  qlink.SetChannelAttribute("Delay", StringValue("1ms"));

  NetDeviceContainer dUser = fast.Install(user, r1);   // Get(1) esta em R1
  NetDeviceContainer dAtt = fast.Install(att, r1);   // Get(1) esta em R1
  if (topo == 2) {
    r2 = CreateObject<Node>();
    dR12 = fast.Install(r1, r2);        // Get(0) esta em R1
    bottleneck.Install(r2, prod);       // o gargalo passa a ficar entre R2 e o produtor
  } else {
    bottleneck.Install(r1, prod);
  }
  NetDeviceContainer dQ = (topo == 2) ? qlink.Install(r2, q) : qlink.Install(r1, q);      // Get(0) esta em R1

  NodeContainer ext;   // Exp.3: atacantes extras, ligados ao R1 depois dos enlaces originais
  ext.Create(nAtk > 1 ? nAtk - 1 : 0);
  std::vector<NetDeviceContainer> dExt;
  for (uint32_t i = 0; i < ext.GetN(); ++i) dExt.push_back(fast.Install(ext.Get(i), r1));

  NodeContainer bn;          // usuario B: face propria em R1
  NetDeviceContainer dB;
  if (nUserB > 0) {
    bn.Create(1);
    dB = fast.Install(bn.Get(0), r1);   // Get(1) esta em R1
  }

  ndn::StackHelper ndnHelper;
  ndnHelper.SetDefaultRoutes(false);
  ndnHelper.setCsSize(0);
  ndnHelper.InstallAll();

  ndn::StrategyChoiceHelper::Install<nfd::fw::QuarantineStrategy>(r1, "/data");
  ndn::StrategyChoiceHelper::Install<nfd::fw::QuarantineStrategy>(r1, "/fake");

  ndn::FibHelper::AddRoute(user, "/data", r1, 1);
  if (nUserB > 0) ndn::FibHelper::AddRoute(bn.Get(0), "/data", r1, 1);
  ndn::FibHelper::AddRoute(att, "/fake", r1, 1);
  if (shared) ndn::FibHelper::AddRoute(user, "/fake", r1, 1);
  for (uint32_t i = 0; i < ext.GetN(); ++i) ndn::FibHelper::AddRoute(ext.Get(i), "/fake", r1, 1);
  ndn::FibHelper::AddRoute(r1, "/data", (topo == 2 ? r2 : prod), 1);
  ndn::FibHelper::AddRoute(r1, "/fake", (topo == 2 ? r2 : prod), 1);
  if (topo == 2) {   // R2 manda /data e /fake ao produtor; so o hint /quarentena leva a Q (R1 nao tem rota para ele)
    ndn::FibHelper::AddRoute(r2, "/data", prod, 1);
    ndn::FibHelper::AddRoute(r2, "/fake", prod, 1);
    ndn::FibHelper::AddRoute(r2, "/quarentena", q, 1);
  }

  NodeContainer qc;
  qc.Add(q);
  ndn::NetworkRegionTableHelper::AddRegionName(qc, ndn::Name("/quarentena"));

  auto l3 = r1->GetObject<ndn::L3Protocol>();
  auto faceAtt = l3->getFaceByNetDevice(dAtt.Get(1));
  auto faceQ = l3->getFaceByNetDevice(topo == 2 ? dR12.Get(0) : dQ.Get(0));   // topo=2: a face que leva a Q e a que leva a R2
  auto faceUser = l3->getFaceByNetDevice(dUser.Get(1));
  uint64_t faceBId = (nUserB > 0) ? l3->getFaceByNetDevice(dB.Get(1))->getId() : 0;
  std::vector<decltype(faceAtt)> faceExt;
  for (auto& d : dExt) faceExt.push_back(l3->getFaceByNetDevice(d.Get(1)));
  std::string attFacesStr = std::to_string(shared ? faceUser->getId() : faceAtt->getId());
  for (auto& f : faceExt) attFacesStr += ";" + std::to_string(f->getId());
  using nfd::fw::QuarantineStrategy;
  QuarantineStrategy::s_quarantineFace = faceQ.get();
  auto attFaceId = shared ? faceUser->getId() : faceAtt->getId();
  if (arm == 4 && byPrefix) QuarantineStrategy::s_suspectPrefixes.push_back(ndn::Name("/fake"));
  if (arm == 4 && !byPrefix) QuarantineStrategy::s_suspects.insert(attFaceId);
  if (arm == 4 && !byPrefix) for (auto& f : faceExt) QuarantineStrategy::s_suspects.insert(f->getId());
  if (arm == 6) {   // A6: face do usuario marcada por engano; atacante (se houver) tambem desviado
    if (rho > 0) QuarantineStrategy::s_suspects.insert(attFaceId);
    if (rho > 0) for (auto& f : faceExt) QuarantineStrategy::s_suspects.insert(f->getId());
    Simulator::Schedule(Seconds(markAt), &MarkSuspect, faceUser->getId());
  }
  if (arm == 2) QuarantineStrategy::s_rlLimit = rlFrac * capacityHz;
  std::unique_ptr<ifa::Detector> det;
  if (arm == 5) {
    det.reset(new ifa::Detector(kWin, tMin, outDir + "/detector.csv"));
    det->AddFace(faceUser->getId());
    det->AddFace(faceAtt->getId());
    for (auto& f : faceExt) det->AddFace(f->getId());
    if (nUserB > 0) det->AddFace(l3->getFaceByNetDevice(dB.Get(1))->getId());
    g_det = det.get();
  }
  QuarantineStrategy::s_qLimit = qFrac * capacityHz;
  QuarantineStrategy::s_action = (int)action;
  QuarantineStrategy::s_actLimit = actFrac * capacityHz;
  QuarantineStrategy::s_noHint = (noHint != 0);
  for (uint32_t i = 0; i < fibN; ++i)
    ndn::FibHelper::AddRoute(r1, ndn::Name("/dummy/" + std::to_string(i)), (topo == 2 ? r2 : prod), 1);
  for (uint32_t i = 0; i < suspN; ++i)
    QuarantineStrategy::s_suspects.insert(100000 + i);

  ndn::AppHelper pApp("ns3::ndn::Producer");
  pApp.SetPrefix("/data");
  pApp.SetAttribute("PayloadSize", UintegerValue(payload));
  pApp.Install(prod);
  pApp.Install(q);                                   // replica do conteudo em Q
  ndn::AppHelper bApp("ns3::ndn::BlackholeProducer");
  bApp.SetPrefix("/fake");
  bApp.Install(prod);
  bApp.Install(q);                                   // Q tambem nao responde /fake

  ndn::AppHelper uApp("ns3::ndn::ConsumerCbr");
  uApp.SetPrefix("/data");
  uApp.SetAttribute("Frequency", DoubleValue(userHz));
  uApp.SetAttribute("Randomize", StringValue("exponential"));
  ApplicationContainer uc = uApp.Install(user);
  uc.Start(Seconds(0.5));
  uc.Stop(Seconds(duration));
  uc.Get(0)->TraceConnectWithoutContext("TransmittedInterests", MakeCallback(&OnUserTx));
  uc.Get(0)->TraceConnectWithoutContext("ReceivedDatas", MakeCallback(&OnUserRx));

  if (rho > 0) {
    ndn::AppHelper aApp("ns3::ndn::ConsumerCbr");
    aApp.SetPrefix(nAtk > 1 ? "/fake/a0" : "/fake");
    aApp.SetAttribute("Frequency", DoubleValue(attackHz / nAtk));
    aApp.SetAttribute("Randomize", StringValue("exponential"));
    aApp.SetAttribute("RetxTimer", StringValue("1000s"));
    ApplicationContainer ac = aApp.Install(shared ? user : att);
    ac.Start(Seconds(atkStart));
    ac.Stop(Seconds(atkStop));
  }

  if (fcPeak > userHz) {   // flash crowd: trafego legitimo extra, prefixo proprio
    ndn::AppHelper fApp("ns3::ndn::ConsumerCbr");
    fApp.SetPrefix("/data/fc");
    fApp.SetAttribute("Frequency", DoubleValue(fcPeak - userHz));
    fApp.SetAttribute("Randomize", StringValue("exponential"));
    ApplicationContainer fc = fApp.Install(user);
    fc.Start(Seconds(fcStart));
    fc.Stop(Seconds(fcStop));
    fc.Get(0)->TraceConnectWithoutContext("TransmittedInterests", MakeCallback(&OnUserTx));
    fc.Get(0)->TraceConnectWithoutContext("ReceivedDatas", MakeCallback(&OnUserRx));
  }

  if (rho > 0) {   // Exp.3: atacantes extras, prefixo proprio por atacante
    for (uint32_t i = 0; i < ext.GetN(); ++i) {
      ndn::AppHelper xApp("ns3::ndn::ConsumerCbr");
      xApp.SetPrefix("/fake/a" + std::to_string(i + 1));
      xApp.SetAttribute("Frequency", DoubleValue(attackHz / nAtk));
      xApp.SetAttribute("Randomize", StringValue("exponential"));
      xApp.SetAttribute("RetxTimer", StringValue("1000s"));
      ApplicationContainer xc = xApp.Install(ext.Get(i));
      xc.Start(Seconds(atkStart));
      xc.Stop(Seconds(atkStop));
    }
  }

  if (nUserB > 0) {   // usuario B: trafego legitimo estavel, prefixo proprio, face propria em R1
    ndn::AppHelper bUApp("ns3::ndn::ConsumerCbr");
    bUApp.SetPrefix("/data/ub");
    bUApp.SetAttribute("Frequency", DoubleValue(userBHz));
    bUApp.SetAttribute("Randomize", StringValue("exponential"));
    ApplicationContainer bc = bUApp.Install(bn.Get(0));
    bc.Start(Seconds(0.5));
    bc.Stop(Seconds(duration));
    bc.Get(0)->TraceConnectWithoutContext("TransmittedInterests", MakeCallback(&OnUserBTx));
    bc.Get(0)->TraceConnectWithoutContext("ReceivedDatas", MakeCallback(&OnUserBRx));
  }

  std::string fibBefore = FibSnapshot(r1);
  g_faces.open(outDir + "/faces.csv");
  g_faces << std::unitbuf;
  g_faces << "t,face,inI,outI,inD,outD,inN,outN,pit\n";
  Simulator::Schedule(Seconds(0.1), &SampleFaces, 0.1);

  Simulator::Stop(Seconds(duration));
  Simulator::Run();
  std::string fibAfter = FibSnapshot(r1);
  Simulator::Destroy();
  g_faces.close();

  std::ofstream isr(outDir + "/isr.csv");
  isr << "sec,sent,recvDl,recvAny,delaySum\n";
  for (int s = 0; s <= (int)duration; ++s) {
    isr << s << "," << g_sent[s] << "," << g_recvDl[s] << "," << g_recvAny[s] << "," << g_delaySum[s] << "\n";
  }

  if (nUserB > 0) {
    std::ofstream isrB(outDir + "/isrB.csv");
    isrB << "sec,sent,recvDl,recvAny,delaySum\n";
    for (int s = 0; s <= (int)duration; ++s) {
      isrB << s << "," << g_sentB[s] << "," << g_recvDlB[s] << "," << g_recvAnyB[s] << "," << g_delaySumB[s] << "\n";
    }
  }

  std::ofstream meta(outDir + "/meta.txt");
  meta << "arm=" << arm << "\nrho=" << rho << "\nattackHz=" << attackHz
       << "\ncapacityHz=" << capacityHz << "\nrlFrac=" << rlFrac
       << "\nrlLimit=" << QuarantineStrategy::s_rlLimit
       << "\nrlDrops=" << QuarantineStrategy::s_rlDrops
       << "\nhintSent=" << QuarantineStrategy::s_hintSent
       << "\nnormalSent=" << QuarantineStrategy::s_normalSent
       << "\nblackhole_prod=" << ndn::BlackholeProducer::s_received[prod->GetId()]
       << "\nblackhole_q=" << ndn::BlackholeProducer::s_received[q->GetId()]
       << "\nnAtk=" << nAtk << "\nshared=" << shared << "\nbyPrefix=" << byPrefix << "\nattFaces=" << attFacesStr << "\nfibN=" << fibN << "\nsuspN=" << suspN<< "\nfibBefore=" << fibBefore << "\nfibAfter=" << fibAfter<< "\nnsHint=" << QuarantineStrategy::s_nsHint << "\nnHint=" << QuarantineStrategy::s_nHint<< "\nnsNormal=" << QuarantineStrategy::s_nsNormal << "\nnNormal=" << QuarantineStrategy::s_nNormal<< "\nbytesHint=" << QuarantineStrategy::s_bytesHint << "\nbytesNormal=" << QuarantineStrategy::s_bytesNormal<< "\ntopo=" << topo << "\nnUserB=" << nUserB << "\nuserBHz=" << userBHz
       << "\nfaceB=" << faceBId
       << "\nkWin=" << kWin << "\ntMin=" << tMin << "\ndetFirst=" << (det ? det->Summary() : std::string("none"))
       << "\naction=" << action << "\nactFrac=" << actFrac << "\nactDrops=" << QuarantineStrategy::s_actDrops << "\nnoHint=" << noHint
       << "\nqFrac=" << qFrac << "\nqDrops=" << QuarantineStrategy::s_qDrops << "\nfcPeak=" << fcPeak << "\nmarkAt=" << markAt << "\nbw=" << bw << "\nqbw=" << qbw << "\nuserHz=" << userHz
       << "\nduration=" << duration << "\natkStart=" << atkStart << "\natkStop=" << atkStop
       << "\ndeadline=" << g_deadline << "\ncommit=" << commit << "\n";
  return 0;
}

}

int main(int argc, char* argv[]) {
  return ns3::run(argc, argv);
}
