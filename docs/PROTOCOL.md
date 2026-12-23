# Protocolo experimental v1 (congelado em protocol-v1)

Status: rascunho até a tag protocol-v1. Depois da tag, qualquer mudança vira
"Desvio do protocolo" no fim deste arquivo, com data e motivo.

## 1. Perguntas de pesquisa
RQ1. Um detector leve por face identifica IFA com TPR e FPR aceitáveis em
     tráfego legítimo difícil (flash crowd, falha de enlace)?
RQ2. O desvio para um nó de quarentena preserva o ISR dos usuários legítimos
     durante o ataque, frente a nenhuma defesa e a rate-limit por face?
RQ3. Qual o custo de um falso positivo (ISR do tráfego legítimo desviado)?
RQ4. O detector generaliza para taxas de ataque e topologias não vistas no treino?

## 2. Hipóteses falsificáveis (limiares a preencher na decisão 1)
H1. ISR(A5) - ISR(A1) >= [X] pontos percentuais, IC95% exclui zero.
H2. ISR(A5) >= ISR(A2), Wilcoxon pareado por semente, alfa = 0,05 com Holm.
H3. FPR do detector <= [Y]% em tráfego legítimo (validação leave-scenario-out).
H4. ISR(A6) - ISR(A0) >= -[Z] p.p. (degradação graduada limitada).
Refutação: se qualquer IC95% incluir o limiar contrário, a hipótese é refutada
e reportada como tal.

## 3. Métricas
ISR (Interest Satisfaction Ratio) do usuário legítimo; ocupação da PIT;
TPR, FPR, F1 e tempo até detecção; custo de falso positivo.

## 4. Desenho
Topologia: usuário e atacante -> R1 -> produtor (gargalo); Q ligado a R1.
Carga do ataque em rho = carga/capacidade, rho em {0 (A0), 1, 2, 5}.
Duração: 30 s simulados; ataque de 10 s a 25 s.
Produtor ignora /fake para a PIT permanecer pendente.
Tráfego legítimo: chegadas exponenciais a 20 Hz; cenários: estável,
flash crowd, falha de enlace.

## 5. Sementes
Desenvolvimento: 1-10 (depuração e escolha de limiares do detector).
Confirmação: 101-130, executadas uma única vez, após a tag protocol-v1.

## 6. Estatística
IC95% por bootstrap; Wilcoxon pareado por semente; Holm para comparações
múltiplas; Cliff's delta como tamanho de efeito.

## 7. Detector
Random Forest; baselines: limiar simples em InInterests e regressão logística.
Rótulo pelo instante real do ataque. Validação leave-scenario-out e
GroupKFold por simulação. Ablação com e sem InNacks.

## 8. Ameaças à validade
Simulação (ndnSIM 2.8) vs rede real; topologia única; produtor sintético;
imagem de terceiros (mitigação: digest fixado).

## 9. Desvios do protocolo
(nenhum)

## Verificação do mecanismo (dev, 2026-11-23)
Teste de 3 nós (ifa-hint-test, userHz=10, 10 s): com a face de A suspeita, 91/91 Interests
de A foram a Q com ForwardingHint, 0 chegaram com hint residual, 91/91 Data retornaram;
B (83/83) foi ao produtor. Controle (suspect=0): 0 desvios. Estratégia: best-route
simplificado derivado de Strategy; Q ligado direto ao R1. Evidência de consumo do hint é
indireta (sem NS_LOG na imagem otimizada).

## Calibração de A2 (dev, sementes 1-3, ataque rho=2, userHz=20, deadline 1 s)
rlFrac 0.25 / 0.5: ISR(1s)=1.00; rlFrac 1.0: 0.92-0.95; rlFrac 2.0: ~0.49 (igual a A1).
Goodput no prazo: A0/A2(0.5)/A4 ~18-19.5 Data/s; A1 ~3.5-4.6 Data/s.
Contra atacante puro, A2 (rlFrac<=0.5) e A4 empatam no ISR; A4 tem menor atraso (0.022 s vs 0.12 s).

## Calibração do flash crowd (dev, A0 sem atacante, sementes 1-3, 2026-11-24)
Pico do usuário (Hz): 40 -> ISR 1.00 | 60 -> 1.00 | 80 -> 0.99 | 100 -> 0.60 | 150 -> 0.13-0.24.
O gargalo (50 Kbps) comporta ~85-95 Data/s: o A0 satura entre 80 e 100 Hz (Data maior que Interest).
GRADE CONGELADA (definida só com o A0, antes de qualquer resultado de A2/A6 sob flash crowd):
  picos {40, 60, 80} Hz; A2 com rlFrac {0.25, 0.5, 1.0}; A6 com markAt=10 s.
Picos de 100 e 150 Hz saturam o A0 e ficam fora da grade (sobrecarga, nao flash crowd).
Limitacao: uma face legitima nao passa de ~85 Interests/s, entao A2 com rlFrac>=0.5 (limite>=98/s)
nao deve cortar trafego legitimo nesta topologia; o custo de A2 so aparece com limite < pico.

## Correção (2026-11-24)
Os resultados de A2 e A6 em results/dev/fc/ foram obtidos com atacante (rho=2 e o padrao), nao
"sem atacante". Sao o cenario combinado (ataque + flash crowd). Achado: A6 com Q compartilhado
com o atacante tem ISR(1s)~0.28 e atraso ~5 s (falso positivo muito custoso); A2 so funciona em
rlFrac~0.5 (0.25 corta o legitimo, 1.0 deixa o ataque passar).

## EXPERIMENTO 2 (declarado em 2026-11-24, ANTES de qualquer execucao; exploratorio)
Motivacao: no Experimento 1, A6 com atacante dividindo Q (50 Kbps) teve ISR(1s)~0.28 e atraso ~5 s.
Justificativa independente do resultado: uma quarentena compartilhada sem isolamento nao e um
desenho realista de tratamento de falso positivo.
Mudanca: limite por face de entrada sobre Interests desviados para Q (--qFrac x capacidade, Interests/s).
Vale so para faces suspeitas. Nada muda para faces normais. qFrac=0 reproduz o Experimento 1.
Grade: qFrac {0.1, 0.2, 0.5}; picos {40, 60, 80} Hz; rho=2; sementes de desenvolvimento 1-3.
Hipoteses (inalteradas): custo do falso positivo limitado (ISR(A6)-ISR(A0) >= -Z p.p.), e A4/A5
mais robustos a calibracao que A2.
Previsoes: A6 com qFrac=0.2 recupera o ISR do usuario (>=0.9 nos tres picos); qFrac=0.5 ainda
satura Q (Interest com hint ~50 B -> Q comporta ~120/s); qFrac=0.1 protege Q mas pode cortar o
usuario no pico de 80 Hz se ele ficar acima do limite. Se isso nao ocorrer, reporta-se como achado.
O Experimento 1 e seus resultados permanecem no artigo.

## Resultado do Experimento 2 (dev, sementes 1-3, rho=2) e conclusoes
Custo do falso positivo (ISR A6 - A4, A4=0.997-0.999). qFrac 0.1: -27/-60/-68 p.p. (picos 40/60/80);
qFrac 0.2: 0/-8.5/-38; qFrac 0.5: -8/-13/-17. Exp. 1 (sem limite): ~ -72 p.p.
Previsoes: qFrac=0.2 >=0.9 nos 3 picos REFUTADA (0.62 em 80 Hz); qFrac=0.5 satura Q: confirmada em parte
(0.83-0.92, sem colapso); qFrac=0.1 so corta em 80 Hz: ERRADA (limite ~19.5/s corta em todos os picos).
Conclusao: "nao punitivo" nao se sustenta; defensavel e "degradacao limitada dependente de qFrac".
qFrac tem o mesmo problema de calibracao do rlFrac. A2 (rl=0.5) fica perto do oraculo contra atacante unico.

## EXPERIMENTO 3 (declarado em 2026-11-24, ANTES de implementar e rodar; exploratorio)
Motivacao: A2 e dificil de superar contra atacante unico. Justificativa a verificar na literatura:
IFA e tipicamente distribuido; limite por face nao atua se cada face fica abaixo do limite.
Mudanca: --nAtk atacantes em faces distintas, taxa total rho dividida igualmente.
Grade: nAtk {1, 4, 8}; rho=2; flash crowd {0, 60} Hz; A1, A2 (rlFrac 0.25/0.5), A4 (todas as faces atacantes
suspeitas); depois A5. Sementes de desenvolvimento 1-3.
Previsoes: A2(rl=0.5) com nAtk=4 e 8 perde o efeito (ISR(1s) < 0.7), pois cada face fica <= ~98/s;
A2(rl=0.25) falha com nAtk=8 (49/s por face). A4 nao depende de nAtk. Se A2(rl=0.5) com nAtk=4
mantiver ISR >= 0.9, o argumento do ataque distribuido e refutado e sera reportado.

## Detector: regras declaradas antes de gerar dados
Treino: sementes 1-5, A1 (sem defesa), rho {0,1,2,3} x pico do usuario {0,40,60,80}; 80 execucoes.
Rotulo por face e janela: atacante e positivo apenas em [atkStart, atkStop]; user e normal sempre.
Features (de faces.csv, por face): dInI, dOutD, dInI-dOutD, razao dOutD/dInI. Sem InNacks (sempre 0).
Validacao: leave-one-scenario-out e agrupada por execucao. Baselines: limiar em dInI-dOutD e regressao
logistica. Teste de generalizacao: ataque distribuido (Exp. 3) nunca visto no treino.

## Revisao de literatura (2026-11-24; Benmoussa et al., ACM CSUR 55(7), 2022 + busca web)
- IFA distribuido/baixa taxa: Secoes 4.1 e 7.2.8-7.2.12 do survey; justifica o Exp. 3.
- EMENDA ao Exp. 3 (antes de rodar): incluir nAtk {16, 32} (baixa taxa por face); grade passa a {1,4,8,16,32}.
- Rate limiting = 66% das solucoes (baseline A2 adequado); penaliza legitimos na mesma face (Sec. 7.1, Fig. 6).
- Nenhuma das 43 solucoes do survey redireciona trafego para quarentena; busca nao achou uso de
  ForwardingHint para IFA. Redacao: "ate onde conseguimos verificar".
- Random Forest: uso comum e competitivo, sem evidencia de ser o melhor; mantem-se baselines.
- Link Object/ForwardingHint: origem SNAMP (Afanasyev et al., 2015; NDN-0004); atribuicao a Antunes nao verificada.
- Premissa: o roteador insere o hint (uso padrao: consumidor).

## EXPERIMENTO 4: overhead do desvio (declarado em 2026-11-24, ANTES de implementar e rodar; secundario)
Motivacao: "O(1)" nao e mensuravel no ndnSIM (sem custo de CPU simulado). Substituido por tres medidas.
M1 (FIB): snapshot da FIB de R1 (prefixo, faces, custos) antes e depois da simulacao.
  Hipotese: identicos em todas as execucoes. Refutada se qualquer snapshot diferir.
  Limite: mostra ausencia de mudanca liquida, nao de eventos.
M2 (bytes): tamanho medio do Interest (wireEncode) no ramo com hint e no ramo normal, dentro da estrategia.
  Previsao: normal 30-34 B; com hint +16 a +30 B. Excluidos os cabecalhos de enlace.
M3 (CPU): ns por chamada no trecho decisao+preparo do pacote (da entrada ate antes de sendInterest), por ramo,
  com std::chrono::steady_clock dentro da simulacao. Varre-se, um fator por vez, fibN {0,1e3,1e4,1e5}
  entradas falsas na FIB e suspN {0,1e2,1e4,1e6} faces suspeitas falsas (arm=4, rho=2, sementes 1-5,
  execucao sequencial). Tambem arm 0 e arm 1 (PIT ~1 contra ~800) para o ramo normal.
  "Constante": razao entre a mediana da maior e da menor configuracao dentro de [0.8, 1.25].
PREVISOES: ramo hint constante em fibN (nao consulta a FIB); ramo normal pode crescer com fibN;
  ambos crescem com suspN (std::set, O(log n)). Logo "constante" so se sustenta em relacao a FIB,
  nao ao numero de faces suspeitas.
Limites: tempo de parede em VM; mede so o callback da estrategia, nao o pipeline nem linha de velocidade.
Redacao permitida: "sem reindexacao da FIB" se M1 passar; "custo constante em relacao ao tamanho da FIB"
  so se M3 passar. Nunca "O(1)" sem qualificar.

## Desvio do protocolo (2026-11-30): E4
O E4 passa a usar as sementes 201-205, reservadas a ele. As 15 execucoes feitas com as sementes 1-5 (fibN 0, 1000 e 10000) sao exploratorias e nao entram nos resultados. Motivo: separar as medidas de tempo das sementes de desenvolvimento; a mudanca nao depende de resultado.

## Desvio do protocolo (2026-12-01): E4, grade da FIB
A grade de fibN termina em 1e4 (era 1e5). Motivo: em testes preliminares a preparacao com 1e5 entradas passou de 40 min por execucao; inviavel para 5 repeticoes. A mudanca nao depende de resultado.

## Hipoteses e limiares (substitui a Secao 2 do esqueleto; registrado em 2026-12-01, antes de qualquer semente de confirmacao)
Os limiares sao margens operacionais escolhidas depois de observar os dados de desenvolvimento (sementes 1-3).
H1: ISR_d(A5) - ISR_d(A1) >= 25 p.p. (rho=2, pico 20 Hz).
H2: ISR_d(A5) - ISR_d(A2) >= -5 p.p. (nao inferioridade), por rlFrac, em E1 e E3.
H3: FPR por janela do Random Forest <= 5% nas tres particoes de validacao.
H4: C_FP do A6 com atacante, qFrac=0.5, Q de 50 Kbps >= -20 p.p.
H5: C^G_FP(A6) - C^G_FP(A2) > 0, por rlFrac e pico, sem ataque. Previsao: so rlFrac=0.25 confirma.
Refutacao: se o IC95% incluir o limiar contrario, a hipotese e reportada como refutada.
Grade: E1 rho{1,2,3} x pico{20,40,60,80}, rho=5 com 20 Hz, rho=0 com pico{40,60,80}; E2 rho{0,2}, pico{40,60,80},
qFrac{0,0.1,0.2,0.5}, Q{50,100} Kbps; E3 nAtk{1,4,8,16,32}, rho=2, pico{20,60}; E4 fibN{0,1e3,1e4}, suspN{0,1e2,1e4,1e6}.
Sementes: dev 1-10; confirmacao 101-130 (uma vez); E4 201-205.

## Resultado preliminar do Exp. 3 (dev, sementes 1-3, rho=2, pico 20 Hz; codigo do nAtk commitado depois da execucao)
nAtk=4: A1 ISR(1s)=0.379, A2(rl=0.5)=0.438, A4=1.000. nAtk=8: A1=0.433, A2(rl=0.5)=0.433 (igual ao A1), A4=1.000.
Previsao declarada (A2 rl=0.5 perde o efeito com nAtk>=4, ISR<0.7): CONFIRMADA. A4 nao depende de nAtk.
Nao testados ainda: A2 rl=0.25, nAtk 16 e 32, A5. O detector precisa achar faces de ~49 Interests/s sem tela-las no treino.

## Resultado do Exp. 4 (sementes 201-205, 40 execucoes, 2026-12-01)
M1: FIB identica antes/depois em todas as configuracoes. Hash de isr.csv identico entre configuracoes por semente (5/5).
M2: hint 46.0 B; normal 24.6 B (+21.4 B). Previsao do ramo normal (30-34 B) ERRADA; faixa do acrescimo (+16 a +30 B) confirmada.
    Limite: os ramos veem nomes diferentes (/fake x /data); a diferenca mistura hint e nome.
M3 (mediana vs (4,0,0); hint ~3195 ns, normal ~467 ns): hint fibN=1e3 x1.04, fibN=1e4 x1.43; hint suspN=1e2/1e4/1e6 x1.23/1.33/1.48;
    normal fibN=1e3/1e4 x1.00/1.27; normal suspN=1e2/1e4/1e6 x1.43/2.18/3.81.
Previsao "ramo hint constante em fibN" REFUTADA em fibN=1e4 (x1.43, fora de [0.8, 1.25]). Previsao de crescimento com suspN confirmada.
Redacao permitida: "sem reindexacao da FIB". Proibida: "custo constante" e "O(1)". Limites: VM nao ociosa durante a execucao; so o callback.

## Resultado do detector (dev, treino rho{0..3} x pico{0,40,60,80} x sementes 1-5; 3232 janelas, 900 positivas) - 2026-12-01
GroupKFold por execucao e leave-pico-out: limiar, regressao logistica e RF com F1=1.000, FPR=0.
Leave-rho-out: F1 limiar 0.800 / LR 0.864 / RF 0.822; precisao 1.0, FPR 0; recall 0.667 / 0.760 / 0.698 (pior fold: F1 0.000 / 0.438 / 0.171).
Previsao (a) do protocolo ("F1>=0.98 e sem diferenca relevante"): confirmada em GroupKFold e leave-pico-out; REFUTADA em leave-rho-out.
RF nao superou a regressao logistica. Importancias (descritivas): dInI 0.461, unsat 0.362, dOutD 0.098, ratio 0.079.
H3 (FPR<=5%): 0% em dev; teste fraco (negativos = so a face do usuario).

## ANALISE EXPLORATORIA declarada ANTES de rodar (2026-12-01): diagnostico por fold e ablacao de atributos
Motivacao: queda de recall em leave-rho-out. Feita so com dados de treino (sementes 1-5); os runs do E3 NAO podem ser usados para escolher atributos.
Previsoes: P1 o fold que falha e rho=1. P2 o conjunto {ratio} mantem F1>=0.95 nos 3 folds (atacante tem outD=0 em qualquer taxa);
{dInI} e {unsat} falham em rho=1. P3 se P2 vale, a escolha de atributos independentes da taxa entra no protocolo antes das sementes de confirmacao.
Se P2 falhar, reporta-se. O E3 continua sendo o teste de generalizacao nunca visto no treino.

## Resultado da ablacao (dev, treino, 2026-12-01)
P1 confirmada (so rho=1 falha com todos os atributos). P2: {ratio} F1 RF 0.993/0.993/0.990, LR 0.993/0.987/0.938 -> confirmada p/ RF, refutada p/ LR em rho=3 (40 FP).
{dInI} e {unsat} falham em rho=1 (F1 0.00-0.24). ratio do atacante = 0.0 em toda janela (verdadeiro por construcao: produtor nao responde /fake).
ratio do usuario em runs com ataque: min 0.00, mediana 0.76, max 1.85 (FP ocorrem quando a resposta do usuario atrasa).
Decisao (motivada por dados de treino, declarada): atributo candidato do detector = {ratio} (com dInI>0). Congelado ao marcar protocol-v1.
Limite: o detector aprende "Interests sem resposta"; atacante com nomes validos nao esta modelado.

## ANALISE declarada ANTES de rodar (2026-12-01): detector treinado em dev (rho 0-3) avaliado nos runs do E3 (A1, sementes 1-3, nAtk 4/8/16/32)
Modelos: limiar em ratio (escolhido por F1 no treino), LR, RF; atributos {todas} e {ratio}. Rotulo: faces de attFaces dentro de [10,25]; usuario = 0.
Previsoes: P4 com {todas}, recall cai com nAtk (taxa por face ~49/24/12 Interests/s, abaixo do minimo de treino ~160). P5 com {ratio}, recall >= 0.9 em todos os nAtk.
P6 FPR do usuario com {ratio} fica entre 1% e 10% (pode violar H3 <=5%). P7 RF, LR e limiar em ratio sem diferenca relevante (RF nao se justifica pelo desempenho).
Se P5 falhar com nAtk grande, reporta-se; os runs do E3 em dev (1-3) nao escolhem atributos, so verificam.

## Resultado do detector no E3 (dev, treino rho 0-3; teste: A1 com nAtk 4/8/16/32, sementes 1-3) - 2026-12-01
Todas as features: recall RF 0.017 (nAtk=4) e 0.000 (8, 16, 32); LR 0.572 (4) e 0.000 (8+). {ratio}: recall 1.000 em todos os nAtk.
FPR do usuario com {ratio}: limiar 1.1/3.4/1.1/3.4%; RF 1.1/3.4/1.1/3.4%; LR 5.7/6.7/2.3/4.5% (~90 janelas de usuario por nAtk).
P4, P5, P6, P7 confirmadas. RF == limiar em ratio (nao se justifica por desempenho). Limite: atacante nunca recebe resposta (ratio=0 por construcao).

## EXTENSAO declarada ANTES de implementar e rodar (2026-12-01; exploratoria, motivada pelos dados): granularidade da reacao
Motivacao: a reacao por face penaliza legitimos que dividem a face com o atacante (survey, Sec. 7.1, Fig. 6; nao testado por nos).
Justificativa independente do resultado: nomes NDN sao hierarquicos; o hint ja opera por nome.
Testes: T1 face compartilhada (A1, A2, A4, A5 por face); T2 A4p (oraculo por prefixo); T3 A5p (detector por face e prefixo);
T4 mesmo detector com acao limitar x desviar; T5 atacante com nomes sob o prefixo legitimo (teste de estresse).
Previsoes: T1 A4/A5 por face custam >= 30 p.p. de ISR ao usuario; T2 A4p fica a <= 5 p.p. do A0; T5 A4p/A5p com prefixo de profundidade 1 FALHAM.
Hipoteses H1-H5 inalteradas; esta extensao so acrescenta. Se T2 ou T3 nao superarem a reacao por face em T1, reporta-se.

## Verificacao de novidade (2026-12-01) e reformulacao da extensao (supera a motivacao anterior)
Busca na literatura: reacao/deteccao por prefixo ja existe (Prefix Pushback, TDM; ISR por prefixo por face em patente PARC US 9185120).
Fontes a confirmar nos originais antes de citar. Logo, a granularidade por prefixo NAO e a contribuicao; o candidato e a ACAO (desviar com replica x limitar).
Desenho fatorial: granularidade {face, (face,prefixo)} x acao {limitar, desviar}. Bracos: A5 (face, desviar), A5L (face, limitar),
A5p (face+prefixo, desviar), A5pL (face+prefixo, limitar). Oraculos: A4 (face), A4p (prefixo). Mesmo detector em todos.
Cenarios: S0 prefixos separaveis (/fake x /data), face propria; S1 face compartilhada, prefixos separaveis (T1/T2/T3);
S2 face compartilhada E atacante sob o prefixo legitimo (/data/<aleatorio>) (T5).
Previsoes (margens operacionais, declaradas antes de rodar):
P8 em S0 e S1: ISR(A5pL) e ISR(A5p) diferem <= 5 p.p. (a acao nao importa quando o prefixo separa; se P8 valer, o desvio nao se justifica ali).
P9 em S2: ISR_usuario(A5p) - ISR_usuario(A5pL) >= +10 p.p. (desviar atende o usuario pela replica; limitar pune os dois).
P10 em S2: A4p/A5p com prefixo de profundidade 1 nao separam atacante de usuario; o ganho vem so da acao, e depende da capacidade de Q.
P11 em S1: A5 e A5L (por face) perdem >= 30 p.p. de ISR do usuario (face compartilhada).
Se P8 ou P9 forem refutadas, reporta-se; a contribuicao seria entao "desviar equivale a limitar" ou "o desvio so ajuda com prefixo compartilhado".
Baseline mais forte que o A2: A5pL (limite por face+prefixo com o mesmo detector) aproxima o que a literatura ja tem.

## S1 declarado ANTES de implementar e rodar (2026-12-01; dev, sementes 1-3, rho=2, pico 20 Hz)
S1: atacante instalado no mesmo no do usuario (--shared=1): uma unica face em R1 carrega os dois. A4p: oraculo por prefixo (--byPrefix=1, desvia so /fake).
Configs: A0 (rho=0), A1, A2 rl{0.5,0.25}, A4 por face com qFrac{0,0.5}, A4p com qFrac 0. P11 (qFrac=0.5): A4 por face perde >=30 p.p. de ISR do usuario frente ao A0.
P12: A4p fica a <=5 p.p. do A0 em S1. P13: A2 em S1 pune o usuario (a face compartilhada passa do limite). qFrac=0 e reportado como configuracao adicional.
Verificacao de medida: sent_rate do usuario no A1 deve ser ~20/s; se for ~400/s o atacante contaminou a contagem e o resultado de S1 e descartado.
Nota E4: o E4 foi medido antes desta alteracao da estrategia; se S1 entrar no texto, repetir o E4 com o binario final (~9 min).

## Resultado de S1 (dev, sementes 1-3, face compartilhada, rho=2, pico 20 Hz) - 2026-12-01; commit 8de851b
ISR(1s)/vazao(Data/s): A0 1.000/18.8; A1 0.481/4.0; A2 rl0.5 0.324/2.0; A2 rl0.25 0.176/1.1; A4 por face q0 0.312/2.5; A4 por face q0.5 0.277/2.0; A4p 1.000/18.8.
P11, P12, P13 confirmadas. Regressao (arm1, arm4) identica ao binario anterior.
Verificacao de medida declarada ("sent_rate ~20/s") foi mal desenhada: o consumidor e de laco fechado e o numero de nomes novos cai sob timeouts
(hipotese: retransmissoes ocupam os ticks do ConsumerCbr; queda comeca em t=12, dois segundos apos o ataque; ja presente no E3: A1 nAtk=4, 3.0/0.379 = 7.9 novos/s).
Verificacoes que valem: isr.csv conta so o usuario (<=24/s); A4p normalSent=599 (~20 Hz x 30 s) e hintSent=5948; a face 257 recebe ~400 Interests/s a mais em A1.
Decisao: sob ataque, a metrica principal e a vazao util G; a ISR e secundaria (denominador variavel). Ameaca a validade: consumidor de laco fechado.
Achado (dev, 3 sementes): com face compartilhada, desviar ou limitar por face (A4, A2) fica abaixo do A1. Hipotese nao verificada: enlace de Q (qbw) saturado.
Nota: o E4 foi medido antes da alteracao da estrategia; repetir o E4 com o binario final se S1/S2 entrarem no texto.

## Verificacao da atividade 4 e controle da regiao, declarados ANTES de rodar (2026-12-01; dev, sementes 1-3)
Controle de regiao (ifa-hint-test, userHz=10, 10 s, --suspect=1 --region=0): previsao replica_recebeu=0, replica_com_hint_residual=0 e nenhum Data de A entregue.
Com --region=1 deve reproduzir o registro de 2026-11-23 (91/91 desviados, 0 hint residual; B 83/83). Se a replica receber Interests sem a regiao, o hint nao e o que os entrega e a frase da Secao 4.4.2 deve ser reescrita.
Validacao do simulador (Secao 4.3.5), tolerancias fixadas agora: V1 A0: ISR>=0.98 e atraso<=0.1 s. V2 A1 rho=2: Interests /fake no produtor = (C - userHz) x 15 s, +-15%, com C nominal 195.3/s.
V3 PIT medio em t in [13,24] nas faces 257 e 258: A1 = attackHz x 2 s (vida do Interest), +-20%; A0 <= 5. V4 contadores de NACK = 0 em A0 e A1. V5 mesma semente = saida identica entre binarios; sementes 1-3 = 3 saidas distintas.
Nota: blackhole_prod=2757 (V2, semente 1) e PIT ~800 (V3, linha do E4) ja haviam sido vistos antes de fixar as tolerancias; V2 e V3 sao checagens de sanidade, nao hipoteses.
Tamanho real do Interest (Secao 4.3.3): ramo normal 24.6-24.9 B e ramo com hint 46.0 B (E4, sementes 201-205); o nominal de 32 B nao e o medido.

## Resultado da verificacao da atividade 4 e do controle da regiao (dev, sementes 1-3; 2026-12-01)
Controle de regiao, previsao confirmada: region=1 91/91 desviados, replica 91, hint residual 0, B 83/83 (reproduz 2026-11-23); region=0 replica recebeu 0, A rx=0, B 83/83; suspect=0 0 desvios.
Leitura: o hint e consumido em Q (sem a regiao, os Interests desviados nao chegam a replica); nao mostra que o hint seja necessario nesta topologia (papel medido pelo A4s).
Validacao (analysis/validate_sim.py; docs/validacao_dev.txt): V1 A0 ISR 1.000, atraso 0.022 s; V2 /fake no produtor 2757/2767/2771 (esperado 2630; +4.8/+5.2/+5.4%); V3 PIT sob ataque 823/806/811 (esperado 781; +5.4/+3.2/+3.8%), A0 max 1.4;
V4 NACK 0 em todas as 370 execucoes de desenvolvimento; V5 mesma semente identica entre binarios (3 comparacoes), sementes 1-3 distintas. Todas as tolerancias declaradas foram cumpridas.
Ressalvas: V2 e V3 vistos antes de fixar as tolerancias (checagens de sanidade). A coluna pit do faces.csv parece ser do roteador inteiro (a confirmar); nao ha contador de PIT por face, como diz a Secao 4.5.1.

Confirmado (2026-12-01): a coluna pit do faces.csv e do roteador inteiro (faces 257 e 258 com pit=848 em t=15, A1 semente 1).

## Extensão pré-tag: ação sobre a face suspeita (declarada em 2026-12-19, antes de implementar)

Motivo: A5 contra A2 difere em dois fatores (quem dispara e qual é a reação). Para isolar a ação, a mesma decisão de suspeita passa a acionar ações diferentes.

- `--action`: 0 desvia (padrão, comportamento atual); 1 limita a actFrac·C por face suspeita; 2 descarta.
- Braços: A4L, A5L e A6L são A4, A5 e A6 com `--action=1`. O descarte (`--action=2`) entra só no A6 e no cenário central do E1.
- Grade de actFrac: {0,25; 0,5; 1,0}, a mesma do A2.
- A4s: `--noHint=1` (desvio sem Forwarding Hint), já previsto.
- H6 (nova): CFP(A6) − CFP(A6L) > θ6, por actFrac e por pico. θ6 será fixado depois de observar as sementes 1 a 3 e antes de qualquer semente de confirmação.
- Comparação secundária, pré-especificada: A5 contra A5L em E1 e E3 (ISR e vazão útil), Wilcoxon pareado com Holm na família.
- Escopo no E1: A5L nos cenários ρ = 2 (4 picos) e ρ = 0 (3 picos); A4L só no cenário central.

Nota (2026-12-19): a extensão acima implementa o T4/A5L da extensão de 2026-12-01 (ação limitar × desviar sob o mesmo detector). A4L, A6L e H6 são acréscimos; havendo conflito de escopo, vale o mais restritivo.

## Calibração de kWin e tMin (declarada em 2026-12-19, antes de rodar; sementes 6 a 10)
Detector: Random Forest sobre `ratio`, treinado em todas as execuções de treino (sementes 1 a 5), exportado por ml/export_rf.py; modelo identificado pelo md5 do conjunto de treino no cabeçalho de rf-model.hpp.
- kWin ∈ {1, 2, 3}, com tMin = 5 s: escolhe-se o menor kWin sem nenhuma face de usuário marcada em ρ = 0 (picos 0, 40, 60 e 80 Hz, sementes 6 a 10). Se nenhum satisfizer, o de menos execuções com face de usuário marcada; empate, o menor tempo até detecção em ρ = 2 (pico 20 Hz).
- tMin ∈ {2, 5, 10}, com o kWin escolhido: o menor valor sem oscilação (face marcada e desmarcada mais de uma vez) em nenhuma execução. Se nenhuma face de usuário for marcada em nenhuma execução, tMin não é exercitado, fica em 5 s e isso é relatado.
Limite conhecido: o tempo até detecção é pelo menos kWin segundos, e nesse intervalo o usuário sofre o ataque sem defesa (o A2 age desde o primeiro segundo).

## Resultado da calibração de kWin e tMin (dev, sementes 6 a 10; 2026-12-19)
Pela regra declarada: kWin = 1 (0 de 20 execuções com ρ = 0 tiveram face de usuário marcada, em todos os tMin); tMin = 5 s, não exercitado (nenhuma face de usuário foi marcada, logo não houve desmarcação). Tempo até detecção igual nas 5 sementes: 1,0 s (kWin = 1), 2,0 s (kWin = 2), 3,0 s (kWin = 3). Limiar efetivo do modelo: ratio ≤ ~0,022 (cortes das 50 árvores entre 0,0217 e 0,0294; cada árvore tem um único corte).
Limite: só ρ = 0 e ρ = 2 com atacante único e pico de 20 Hz foram exercitados.

## Emenda à calibração (declarada ANTES de rodar; sementes 6 a 10)
Motivo: a calibração acima não exercita ataque sob pico legítimo nem ataque distribuído, onde o usuário tem mais chance de ser marcado por engano (na avaliação offline, FPR de janela do usuário de 1 a 3,4% com nAtk de 4 a 32).
Verificação: A5 com kWin ∈ {1, 2}, tMin = 5 s, qFrac = 0,5, ρ = 2, picos {40, 60, 80} Hz, nAtk ∈ {1, 8, 32}, sementes 6 a 10.
Regra: kWin = 1 se nenhuma face de usuário for marcada em nenhuma dessas execuções; caso contrário, kWin = 2. Congelado junto com protocol-v1.

## H6: resultado em dev (sementes 1 a 3) e predições, declaradas antes de qualquer semente de confirmação
θ6 = 1 p.p. de ISR (H6: CFP(A6) − CFP(A6L) > θ6, por actFrac e pico), lida junto com a vazão útil, no mesmo sentido (Seção 4.7.2).
Dados de dev (CFP em p.p. de ISR):
- ρ = 0: A6 custa 0,0 em todos os picos. A6L custa 0,0 com actFrac 0,5 e 1,0, e com 0,25 em 40 Hz; com 0,25: −0,0 em 60 Hz (−20,6% de vazão) e −4,8 em 80 Hz (−41,5%).
- ρ = 2 (referência A4), picos 40/60/80: A6 (qFrac 0,5): −7,8/−12,5/−16,4. A6L 0,25: 0,0/0,0/−6,7. A6L 0,5: 0,0/−0,9/−2,1. A6L 1,0: −11,3/−14,6/−20,2.
Predições: P14 (ρ = 0) A6 ≥ A6L, com diferença só onde o limite fica abaixo do pico (actFrac 0,25, picos de 60 e 80 Hz; na ISR só aos 80 Hz). P15 (ρ = 2) H6 refutada com actFrac 0,25 e 0,5: um limitador bem calibrado custa menos ao usuário que o desvio com qFrac = 0,5. P16 (ρ = 2) H6 confirmada com actFrac 1,0, por 2 a 4 p.p. de ISR.
Leitura prevista: o custo do falso positivo depende mais da calibração do limite (rlFrac, actFrac, qFrac) do que da escolha entre limitar e desviar.

## A6s declarado ANTES de rodar (2026-12-19; dev, sementes 1 a 3)
Hipótese: o desvio com atacante dividindo Q custa mais que o A6L(0,5) também porque o hint acrescenta cerca de 21 B por Interest (46,0 contra 24,6 B no E4, sem cabeçalhos de enlace): no sentido R1→Q, 50 Kbps comportam ~136 Interests/s com hint e ~250 sem, e o usuário (60 a 80 Hz) mais o atacante limitado a 0,5·C (~98/s) passam de 136/s.
A6s: A6 com `--noHint=1`, ρ = 2, qFrac = 0,5, picos {40, 60, 80} Hz.
Predição P17: ISR(A6s) − ISR(A6) ≥ 5 p.p. aos 60 e 80 Hz. Se ficar a menos de 5 p.p. do A6L(0,5), a diferença de bytes basta para explicar; se não recuperar ≥ 5 p.p., a hipótese é refutada e reportada.
Se P17 valer, o hint tem custo comprovado nesta topologia e isso entra na discussão; o benefício dele está em topologias com Q a mais de um salto, que não foram testadas.

## Resultado da emenda e do A6s (dev; 2026-12-20)
Estresse (kWin ∈ {1, 2}, ρ = 2, picos 40/60/80, nAtk 1/8/32, sementes 6 a 10; 45 execuções por kWin): nenhuma face de usuário marcada; todos os atacantes detectados; tempo até detecção máximo de 1,0 s (kWin = 1) e 2,0 s (kWin = 2). Pela regra: kWin = 1, congelado. tMin = 5 s segue não exercitado.
A6s (sementes 1 a 3, ρ = 2, qFrac 0,5): CFP −0,0/−0,9/−2,1 p.p. nos picos 40/60/80 (vazão −0,2/−1,2/−2,7%), contra −7,8/−12,5/−16,4 do A6 com hint. P17 CONFIRMADA (ganho de +7,8/+11,6/+14,3 p.p.; limiar +5 aos 60 e 80 Hz). Os valores do A6s coincidem com os do A6L (actFrac 0,5) até a casa decimal reportada.
Leitura: com a quarentena na mesma capacidade do enlace principal e o usuário dividindo Q com o atacante, o desvio sem hint equivale a limitar, e o hint acrescenta custo de bytes nesta topologia. A vantagem do desvio, se existir, não vem do custo do falso positivo com atacante junto.
Predição P18 (declarada antes de qualquer semente de confirmação): no E3 com nAtk ≥ 8, ISR(A5) − ISR(A5L com actFrac 0,5 ou 1,0) ≥ +20 p.p., porque cada face envia ~49 Interests/s, abaixo do limite por face (97,6/s), e o limitador não atua, enquanto o desvio age sobre toda face marcada. Se não ocorrer, a vantagem do desvio sobre limitar fica sem sustentação e será reportada assim.
Decisão: o A6s entra no E2 (ρ = 2, qFrac 0,5, Q de 50 Kbps, picos 40/60/80).

## Extensão pós-banca (declarada em 2026-12-20, ANTES de implementar); motivada pelas considerações da banca do TCC1
Escopo da confirmação (decidido em 2026-12-20): entram E1, E2 e E3 como em "Hipóteses e limiares", mais E2B e E5 abaixo. Ficam fora da confirmação a face compartilhada (S1, S2) e os braços por prefixo (A4p, A5p, A5pL); seus resultados de dev permanecem exploratórios.

1. Confundimento entre ação e população afetada (ponto da banca). A atribuição de efeito à ação (desviar ou limitar) só será feita por A5 contra A5L e por A6 contra A6L: mesmo detector, mesmas faces marcadas, mesma semente e mesma carga (pareamento por semente). O A2 (limita todas as faces) é a referência clássica, e comparações com ele não atribuem efeito ao desvio nem ao hint.
2. E2B (colateral). Segundo usuário legítimo B (`--nUserB=1`), em face própria de R1, tráfego estável (`--userBHz`), prefixo /data/ub, que o roteador não marca de propósito; mede ISR_B e vazão_B. Grade: (a) userBHz = 10 com o pico do usuário A em {20, 40, 60} Hz; (b) userBHz = 60 com A em 20 Hz; ρ ∈ {0, 2}; braços A0, A1 (só ρ = 2), A2 (rlFrac {0,25; 0,5; 1,0}), A5, A5L (actFrac {0,25; 0,5; 1,0}), A6, A6L (actFrac {0,25; 0,5; 1,0}). O pico de A fica em até 60 Hz porque A + B de 80 Hz ou mais satura o próprio A0.
   P19: com userBHz = 10, a ISR_B de qualquer braço com defesa fica a até 2 p.p. da do A0 (B está abaixo de qualquer limite; só o A1 degrada B).
   P20: com userBHz = 60 e ρ = 0, G_B(A2, rlFrac 0,25) ≤ 0,85 · G_B(A0) (B excede o limite de ~48,8/s e é limitado), enquanto G_B(A6) e G_B(A6L) ficam a até 2% da G_B(A0) (só A é marcado).
3. E5 (roteador intermediário; `--topo=2`): R1 – R2, com R2 ligado ao produtor e a Q. R1–R2 a 10 Mbps; R2–produtor e R2–Q a 50 Kbps; R2 tem rotas /data e /fake para o produtor e /quarentena para Q; R1 não tem rota para /quarentena; só Interests com hint chegam a Q. Braços A0, A1, A4 (qFrac 0,5), A4s, A5, A5L (actFrac 0,5), ρ = 2, pico de 20 Hz, 30 sementes. Validação do simulador para topo = 2: V1 a V4 da Seção 4.3.5 com as mesmas tolerâncias, nas sementes 1 a 3.
   P21: em topo = 2, o A4s não leva nenhum Interest a Q (blackhole_q = 0) e fica a até 5 p.p. de ISR do A1; o A4 restaura a ISR a pelo menos 95% da do A0. Se P21 falhar (por exemplo, o hint não for consumido em R2), reporta-se, e isso não sustenta a necessidade do hint.
Motivação em dev: com Q a um salto (topo = 1), A4 e A4s têm ISR idêntica e o hint só acrescenta ~21 B por Interest.
Em todas as execuções da matriz, kWin = 1 e tMin = 5 s são passados explicitamente (o padrão compilado ainda é kWin = 2).

## Resultado de dev de topo = 2 e emenda da P21 (2026-12-20; semente 1)
Dev (ρ = 2, pico 20 Hz): A0 ISR 1,000 (atraso 0,024 s); A1 0,432 (3,33 s); A4 com hint, qFrac 0,5: ISR 1,000, atraso 0,024 s, 1455 Interests em Q e 0 no produtor (o hint atravessa R2 e é consumido em Q); A4s sem hint, qFrac 0,5: ISR 1,000, atraso 0,119 s, 0 em Q e 1455 no produtor; A5 (kWin = 1): ISR 0,982, atacante marcado em 11 s.
P21 refutada na parte de ISR: o A4s não ficou a até 5 p.p. do A1 (1,000 contra 0,432). Causa: o limite qFrac atua sobre o tráfego desviado com ou sem hint, então o A4s com qFrac 0,5 age como limitador. A parte "o A4s não leva nenhum Interest a Q" foi confirmada (blackhole_q = 0). A afirmação sobre a ISR foi erro de especificação meu, e não de implementação.
Emenda (antes de qualquer execução com qFrac = 0 em topo = 2): o controle de necessidade do hint é o par A4 e A4s com qFrac = 0.
P21b: ISR(A4s, qFrac = 0) ≤ ISR(A1) + 5 p.p.; ISR(A4, qFrac = 0) ≥ 0,95 · ISR(A0).
P21c (qFrac = 0,5): ISR(A4s) ≥ 0,95 · ISR(A0), mas o atraso do A4s é pelo menos 3 vezes o do A4 (dev: 0,119 s contra 0,024 s).
E5 passa a ter A4 e A4s com qFrac ∈ {0; 0,5}, além dos demais braços.
Correção de código (2026-12-20): a primeira versão do patch de usuário B lia o id da face depois de Simulator::Destroy() e derrubava as execuções com nUserB = 1; corrigido por scripts/patch_faceb_fix.py. Nenhuma execução afetada entra em resultado.

## Resultado de dev de usuário B e do controle de hint em topo = 2 (2026-12-20; semente 1)
P21b CONFIRMADA em dev: A4s (qFrac = 0, topo = 2) teve ISR 0,432, vazão 3,6/s, atraso 3,329 s e 2756 Interests no produtor, os mesmos valores do A1; A4 (qFrac = 0, topo = 2) teve ISR 1,000, atraso 0,024 s, 0 no produtor e 1808 em Q.
P19 confirmada em dev: com userBHz = 10, B tem ISR 1,000 e vazão 10,3/s no A4 (9,8/s no A0), e 0,417 no A1.
P20, parte do A2, confirmada em dev: com userBHz = 60 e ρ = 0, a vazão de B é 46,2/s no A2 (rlFrac 0,25) contra 62,6/s no A0 (razão 0,74; previsto ≤ 0,85). A parte A6/A6L ainda não foi medida no desenho previsto (A em 20 Hz).
Exploratório fora do desenho (A em 40 Hz + B em 60 Hz, total acima da capacidade; semente 1): A0 ISR 0,658 (A) e 0,616 (B); A6 ISR 1,000 (A) e 1,000 (B); A6L (actFrac 0,25) 0,623 e 0,591; A2 (rlFrac 0,25) 1,000 e 1,000 com vazão de B de 47,7/s contra 59,1/s no A6. Leitura: com a rede saturada, desviar o usuário marcado a Q soma a capacidade do enlace de Q, e o CFP pode ser negativo; o A2 protege A cortando B.

## Resultado de dev da P20 completa (2026-12-20; semente 1; A em 20 Hz, B em 60 Hz, ρ = 0)
G_B: A0 62,6/s; A2 (rlFrac 0,25) 46,2/s; A6 62,6/s; A6L (actFrac 0,25) 62,6/s. P20 CONFIRMADA em dev. O A6 reduz o atraso de A (0,087 para 0,025 s) e de B (0,081 para 0,034 s) em relação ao A0, porque Q tem enlace próprio; o A6L é idêntico ao A0 porque o limite de 48,8/s não atua sobre A a 20 Hz.

## ESPECIFICAÇÃO CONGELADA (protocol-v1; escrita em 2026-12-20, antes de qualquer semente de confirmação)
Em caso de conflito, esta seção prevalece sobre as anteriores, que ficam como registro histórico.

### Artefatos congelados
- Código, modelo e matriz: o conteúdo de sim/, ml/, docs/matrix_v1.csv e scripts/matrix.py no commit da tag protocol-v1. O executor (scripts/run_matrix.py confirm) recusa rodar com árvore suja ou com mudança nesses caminhos desde a tag.
- Matriz: docs/matrix_v1.csv, 389 configurações (E1 119, E2 90, E2B 100, E3 72, E5 8, sem as 6 duplicadas) × sementes 101 a 130 = 11.670 execuções. Cada execução roda uma única vez. Só se repete, sem olhar o resultado, a que falhar por infraestrutura (stderr.txt e _log.tsv); a que seguir faltando é excluída e contada.
- Detector: Random Forest sobre `ratio`, 50 árvores, profundidade máxima 5, mínimo de 5 amostras por folha, random_state 42, treinado em ml/dataset_dev.csv (sementes 1 a 5), exportado por ml/export_rf.py (md5 do conjunto de treino no cabeçalho de rf-model.hpp). kWin = 1, tMin = 5 s, janela de 1 s, faces de consumo avaliadas.
- Parâmetros: gargalo e Q de 50 Kbps (100 Kbps onde a matriz indicar), qFrac = 0,5 em A4, A5 e A6 salvo indicação, A2 e as variantes L com limites {0,25; 0,5; 1,0}·C (C nominal = 195,3 Interests/s), prazo δ = 1 s.
- Ambiente: imagem por digest (docs/env-v2.txt); cada lote grava em sim/results/confirm/_env.txt o commit, o SHA-256 do binário e da matriz e o digest da imagem.

### Medidas (por execução, sobre os Interests do usuário A enviados nos segundos 10 a 24)
ISR com prazo, vazão útil G (Data no prazo por segundo, dividida por 15 s), atraso médio, como na Seção 4.7.2, calculadas de isr.csv. Para o usuário B, as mesmas medidas de isrB.csv. CFP e C^G_FP como nas Equações 4.2 e 4.3.

### Hipóteses, limiares e célula primária
H1: ISR(A5) − ISR(A1) ≥ 25 p.p. Primária: ρ = 2, pico 20 Hz.
H2: ISR(A5) − ISR(A2) ≥ −5 p.p. (não inferioridade), por rlFrac. Primárias: E1 com ρ = 2, pico 20 Hz, e E3 com nAtk = 8, pico 20 Hz, para os três rlFrac (6 comparações, correção de Holm). As demais células são reportadas em tabelas completas como secundárias.
H3: FPR por janela do Random Forest ≤ 5%. Offline: validação agrupada por execução, deixando um ρ fora e deixando um pico fora, com ml/train_eval.py e FEATS = ["ratio"], sobre ml/dataset_dev.csv, sem ajuste de hiperparâmetros. Online (secundária pré-especificada): fração de janelas de faces de usuário com pos = 1 em detector.csv das execuções A5 da confirmação.
H4: CFP(A6) = ISR(A6) − ISR(A4 de mesma qFrac e mesma Q) ≥ −20 p.p. com ρ = 2, qFrac 0,5, Q de 50 Kbps. Confirmada só se o limite inferior do IC estiver acima de −20 nos três picos (40, 60 e 80 Hz).
H5: C^G_FP(A6) − C^G_FP(A2) > 0 em ρ = 0, pareado com o A0, por rlFrac e pico (9 células, Holm), com A6 em qFrac 0,5 e Q de 50 Kbps. Previsão (Seção 4.7.1): só rlFrac = 0,25 confirma.
H6: ISR(A6) − ISR(A6L) > θ6 = 1 p.p. (a referência do CFP se cancela), por ρ ∈ {0, 2}, actFrac e pico (18 células, Holm), lida junto com a vazão no mesmo sentido. Predições P14 a P16 da declaração de 2026-12-19.
Regra de decisão (Seção 4.7.4): confirmada se o IC de 95% da diferença está inteiro do lado previsto de θ, refutada se está inteiro do lado contrário, inconclusiva se contém θ.

### Predições secundárias pré-especificadas (cada uma com sua família de Holm)
P18 (E3, nAtk ∈ {8, 16, 32}, pico 20 Hz): ISR(A5) − ISR(A5L) ≥ +20 p.p. com actFrac 0,5 e com 1,0.
P17 (E2, ρ = 2, qFrac 0,5, Q de 50 Kbps, picos 60 e 80 Hz): ISR(A6s) − ISR(A6) ≥ +5 p.p.
P19 e P20 (E2B), P21b e P21c (E5): como declaradas em 2026-12-20.
As previsões do Exp. 3 de 2026-11-24 (A2 com rlFrac 0,5 perde o efeito com nAtk ≥ 4; o A4 não depende de nAtk) valem para o E3.
A comparação A5 contra A5L (E1 e E3) é a única que atribui efeito à ação; comparações com o A2 não atribuem efeito ao desvio nem ao hint.

### Estatística
Pareamento por semente entre braços que instalam as mesmas aplicações; o A0 fica fora do pareamento em cenários com ataque. IC de 95% por bootstrap percentil das 30 diferenças pareadas (10.000 reamostragens, semente 12345). Wilcoxon de postos sinalizados bilateral, α = 0,05, com correção de Holm dentro de cada família; empate total entre braços reporta p = 1. Tamanho de efeito: Cliff's delta. Células com execuções faltando reportam o n efetivo.

### Fora do escopo da confirmação
Face compartilhada (S1 e S2) e braços por prefixo (A4p, A5p, A5pL); suas previsões (P8 a P13) e resultados de dev permanecem exploratórios.

### E4 (sobrecusto)
Sementes 201 a 205, binário final, máquina sem outra carga, depois da matriz; M1 a M3 como na Seção 4.6, com uma configuração adicional --noHint=1 para medir os bytes do hint sem a mistura de nomes.

### Desvios
Qualquer mudança depois da tag entra em "Desvio do protocolo" com data e motivo.

## RESULTADOS DA CONFIRMAÇÃO (2026-12-21; protocol-v1; 11.670 execuções, 0 falhas, 0 repetidas)
Tabelas completas: docs/resultados/ (hypotheses.md, hypotheses.csv, summary_by_config.csv); manifesto SHA-256: docs/manifest_confirm.sha256.
H1 confirmada: +48,49 p.p. [46,67; 50,30]. H2 confirmada nas 6 células primárias: −2,18 [−2,52; −1,85] e −2,18 [−2,53; −1,86] (rlFrac 0,25 e 0,5), +4,09 (1,0) no E1; +49,53, +53,43 e +53,43 no E3 (nAtk = 8).
H3 confirmada: offline (analysis/h3_offline.py, que reproduz as partições de ml/train_eval.py com FEATS = ["ratio"] porque ml/ está congelado) FPR de 0,60%, 0,80% e 0,60% (pior parte 0,86%, 1,03% e 0,86%), recall de 100%; online 0,06% [0,05; 0,08].
H4 confirmada nos três picos: −7,83 [−8,28; −7,40], −12,89 [−13,29; −12,49] e −16,55 [−17,14; −15,97] p.p.
H5: confirmada só com rlFrac 0,25 (+1,05, +20,23 e +41,20 em C^G_FP); com 0,5 e 1,0 a diferença é ≈ 0 (de −0,01 a −0,19), classificada como refutada (5) ou inconclusiva (1) pela regra. Previsão do protocolo confirmada.
H6: 4 de 18 confirmadas (ρ = 0, actFrac 0,25, 80 Hz: +6,00 [5,14; 6,90]; ρ = 2, actFrac 1,0: +3,67, +2,21 e +2,26) e 14 refutadas; com ρ = 2 e actFrac 0,25 ou 0,5 o limitador custa menos ao usuário marcado por engano (−6,95 a −14,53 p.p. a favor do limitador). P14, P15 e P16 confirmadas.
P17 confirmada (+12,05 e +14,53; o A6s coincide com o A6L de actFrac 0,5). P18 confirmada (+53,43 a +54,31). P20 confirmada (A2 0,25: 0,78 [0,77; 0,79]; A6 e A6L: 1,00). P21 confirmadas: A4s sem hint com qFrac 0 idêntico ao A1; A4 1,00; atraso A4s/A4 = 5,11 [5,00; 5,23]. Exp. 3 de 2026-11-24 confirmado (ISR do A2 de 39,5% a 46,9%).
P19 parcialmente refutada (51 de 69 confirmadas, 3 inconclusivas, 15 refutadas): refutada para limites de 1,0·C (A2, A5L e A6L), para o A5L com 0,25 e 0,5 e inconclusiva para o A5 (atraso de detecção de 1 s); a previsão "qualquer braço com defesa" foi ampla demais.
Limite: os ICs refletem a variação entre sementes de um simulador determinístico, e não a incerteza do modelo.

## RESULTADO DO E4 (2026-12-21; sementes 201 a 205; binário final, sha256 5346c072...92ac; 45 execuções sequenciais, ordem rotacionada por semente)
M1: FIB idêntica antes e depois em todas as execuções; isr.csv idêntico entre as configurações do A4 em cada semente.
M2: Interest desviado de 46,0 B com hint e 25,0 B sem hint (mesmos nomes): o hint acrescenta 21,0 B; ramo normal de 24,6 a 24,9 B.
M3 (mediana, mínimo a máximo, ns por chamada): base do desvio 3478 (3220–4316) e normal 491 (448–603); desvio sem hint 3370 (3002–3756). Razões contra a base: FIB 10³: desvio ×0,99 e normal ×1,04; FIB 10⁴: desvio ×1,25 (1,2475; no limite do critério) e normal ×1,28; faces suspeitas 10², 10⁴ e 10⁶: desvio ×0,96, ×1,17 e ×1,30; normal ×1,50, ×1,89 e ×3,58.
Previsões do E4: "ramo do desvio constante em relação à FIB" confirmada só no limite (1,2475 contra o teto de 1,25; no E4 de dev de 2026-12-01 foi ×1,43); "ramo normal pode crescer com a FIB" confirmada (×1,28 em 10⁴); "ambos crescem com o número de faces suspeitas" confirmada (desvio só a partir de 10⁶). Redação permitida: "sem reindexação da FIB"; não crescimento relevante do desvio com a FIB até 10⁴ entradas, no limite do critério; nunca "O(1)" nem "constante" sem qualificação.
Observação: o custo do desvio vem da cópia do Interest, e não do hint (desvio sem hint dentro da mesma faixa); o hint custa bytes.
Limites: VM, só o callback da estratégia; um comando de análise rodou durante a semente 201 (às 17:28:51), sem sinal de perturbação nos valores dessa semente; cinco repetições por configuração.

## ANÁLISE PÓS-HOC (2026-12-22; não pré-registrada): desvio sem hint com quarentena adjacente
CFP contra o A4 de mesma qFrac (ρ = 2, qFrac 0,5, Q de 50 Kbps; picos 40/60/80): A6 com hint −7,83 / −12,89 / −16,55 p.p.; A6s sem hint −0,04 / −0,84 / −2,03; A6L (actFrac 0,5) −0,04 / −0,84 / −2,03; A6s − A6L = 0,00 [0,00; 0,00] nos três picos (saídas idênticas por semente). Vazão relativa ao A4: A6 −16,3 / −26,6 / −33,6%; A6s e A6L −0,2 / −1,0 / −2,7%.
Leitura: com a quarentena adjacente, o hint é dispensável, e seus 21 B por Interest são consistentes com toda a diferença entre o desvio e o limitador no falso positivo com atacante junto. Regra de projeto: usar o hint só quando a quarentena não é adjacente (necessário a partir de dois saltos, E5). A leitura deriva de braços pré-declarados (A6s, P17), mas o contraste CFP(A6s) contra o A4 não foi uma hipótese pré-registrada.
