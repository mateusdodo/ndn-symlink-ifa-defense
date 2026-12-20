import pathlib

SCN = 'sim/scenarios/ifa-arms.cpp'

def sub(old, new):
    p = pathlib.Path(SCN)
    s = p.read_text(encoding='utf-8')
    n = s.count(old)
    assert n == 1, f"{SCN}: trecho encontrado {n}x (esperado 1): {old.strip()[:60]!r}"
    p.write_text(s.replace(old, new), encoding='utf-8')

if 'nUserB' in pathlib.Path(SCN).read_text(encoding='utf-8'):
    raise SystemExit("patch de topologia e usuario B ja aplicado; nada foi alterado")

# 1) parametros: --topo (1 = atual; 2 = roteador intermediario), --nUserB, --userBHz
sub('double tMin = 5.0;',
    'double tMin = 5.0; uint32_t topo = 1, nUserB = 0; double userBHz = 10.0;')
sub('  cmd.AddValue("tMin", "A5: tempo minimo (s) marcada antes de reavaliar", tMin);\n',
r'''  cmd.AddValue("tMin", "A5: tempo minimo (s) marcada antes de reavaliar", tMin);
  cmd.AddValue("topo", "1 = R1 liga produtor e Q (padrao); 2 = R1-R2, com R2 ligado ao produtor e a Q", topo);
  cmd.AddValue("nUserB", "0 ou 1: segundo usuario legitimo (B), face propria em R1, nunca marcado de proposito", nUserB);
  cmd.AddValue("userBHz", "taxa do usuario B (Poisson)", userBHz);
''')
sub(r'  if (action > 2) { std::cerr << "action invalida (0, 1 ou 2)\n"; return 2; }' + '\n',
    r'  if (action > 2) { std::cerr << "action invalida (0, 1 ou 2)\n"; return 2; }' + '\n'
    r'  if (topo != 1 && topo != 2) { std::cerr << "topo invalida (1 ou 2)\n"; return 2; }' + '\n'
    r'  if (nUserB > 1) { std::cerr << "nUserB invalido (0 ou 1)\n"; return 2; }' + '\n')

# 2) rastreio do usuario B (mesmo calculo da ISR com prazo do usuario A, com mapas proprios)
sub('static void SampleFaces(double period) {\n',
r'''// Usuario B (colateral): mesmo calculo da ISR com prazo do usuario A, com mapas proprios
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
''')

# 3) topologia: R2 e o enlace R1-R2 so existem com topo=2 (o caminho topo=1 nao muda)
sub('  g_r1 = r1;\n',
r'''  g_r1 = r1;
  Ptr<Node> r2;              // topo=2: roteador intermediario entre R1 e (produtor, Q)
  NetDeviceContainer dR12;   // topo=2: enlace R1-R2 (Get(0) esta em R1)
''')
sub('  bottleneck.Install(r1, prod);\n',
r'''  if (topo == 2) {
    r2 = CreateObject<Node>();
    dR12 = fast.Install(r1, r2);        // Get(0) esta em R1
    bottleneck.Install(r2, prod);       // o gargalo passa a ficar entre R2 e o produtor
  } else {
    bottleneck.Install(r1, prod);
  }
''')
sub('NetDeviceContainer dQ = qlink.Install(r1, q);',
    'NetDeviceContainer dQ = (topo == 2) ? qlink.Install(r2, q) : qlink.Install(r1, q);')

# 4) usuario B: no e enlace, depois dos atacantes extras
sub('  for (uint32_t i = 0; i < ext.GetN(); ++i) dExt.push_back(fast.Install(ext.Get(i), r1));\n',
r'''  for (uint32_t i = 0; i < ext.GetN(); ++i) dExt.push_back(fast.Install(ext.Get(i), r1));

  NodeContainer bn;          // usuario B: face propria em R1
  NetDeviceContainer dB;
  if (nUserB > 0) {
    bn.Create(1);
    dB = fast.Install(bn.Get(0), r1);   // Get(1) esta em R1
  }
''')

# 5) rotas
sub('  ndn::FibHelper::AddRoute(user, "/data", r1, 1);\n',
r'''  ndn::FibHelper::AddRoute(user, "/data", r1, 1);
  if (nUserB > 0) ndn::FibHelper::AddRoute(bn.Get(0), "/data", r1, 1);
''')
sub('  ndn::FibHelper::AddRoute(r1, "/data", prod, 1);\n',
    '  ndn::FibHelper::AddRoute(r1, "/data", (topo == 2 ? r2 : prod), 1);\n')
sub('  ndn::FibHelper::AddRoute(r1, "/fake", prod, 1);\n',
r'''  ndn::FibHelper::AddRoute(r1, "/fake", (topo == 2 ? r2 : prod), 1);
  if (topo == 2) {   // R2 manda /data e /fake ao produtor; so o hint /quarentena leva a Q (R1 nao tem rota para ele)
    ndn::FibHelper::AddRoute(r2, "/data", prod, 1);
    ndn::FibHelper::AddRoute(r2, "/fake", prod, 1);
    ndn::FibHelper::AddRoute(r2, "/quarentena", q, 1);
  }
''')
sub('ndn::Name("/dummy/" + std::to_string(i)), prod, 1);',
    'ndn::Name("/dummy/" + std::to_string(i)), (topo == 2 ? r2 : prod), 1);')

# 6) face de R1 que leva a Q (topo=2: a face que leva a R2) e o detector tambem avalia a face do usuario B
sub('auto faceQ = l3->getFaceByNetDevice(dQ.Get(0));',
    'auto faceQ = l3->getFaceByNetDevice(topo == 2 ? dR12.Get(0) : dQ.Get(0));   // topo=2: a face que leva a Q e a que leva a R2')
sub('    for (auto& f : faceExt) det->AddFace(f->getId());\n',
r'''    for (auto& f : faceExt) det->AddFace(f->getId());
    if (nUserB > 0) det->AddFace(l3->getFaceByNetDevice(dB.Get(1))->getId());
''')

# 7) aplicacao do usuario B, por ultimo (nao desloca os fluxos aleatorios dos demais)
sub('  std::string fibBefore = FibSnapshot(r1);\n',
r'''  if (nUserB > 0) {   // usuario B: trafego legitimo estavel, prefixo proprio, face propria em R1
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
''')

# 8) saidas: isrB.csv e metadados
sub('  std::ofstream meta(outDir + "/meta.txt");\n',
r'''  if (nUserB > 0) {
    std::ofstream isrB(outDir + "/isrB.csv");
    isrB << "sec,sent,recvDl,recvAny,delaySum\n";
    for (int s = 0; s <= (int)duration; ++s) {
      isrB << s << "," << g_sentB[s] << "," << g_recvDlB[s] << "," << g_recvAnyB[s] << "," << g_delaySumB[s] << "\n";
    }
  }

  std::ofstream meta(outDir + "/meta.txt");
''')
sub('<< "\\nkWin=" << kWin',
r'''<< "\ntopo=" << topo << "\nnUserB=" << nUserB << "\nuserBHz=" << userBHz
       << "\nfaceB=" << (nUserB > 0 ? l3->getFaceByNetDevice(dB.Get(1))->getId() : 0)
       << "\nkWin=" << kWin''')
print("patch de topologia e usuario B aplicado")
