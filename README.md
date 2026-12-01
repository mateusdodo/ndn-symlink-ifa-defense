# ndn-symlink-ifa-defense

Avaliação, por simulação (ndnSIM 2.8), de uma reação a *Interest Flooding Attacks* (IFA) em NDN que desvia o tráfego de faces suspeitas para um nó de quarentena por *Forwarding Hint*, decidida por um detector *Random Forest*. Trabalho de TCC (UFC Quixadá). **Em andamento: ainda não há resultados finais.**

## Status
- `legacy/pilot-v0/` e a tag `pilot-v0`: experimento piloto. **Não é reprodutível e não deve ser citado como evidência** (rótulo vindo do nome do arquivo, poucas simulações normais distintas, sem repetição estatística, "desvio" fixo no código do usuário). Mantido por transparência.
- Branch `v2-rebuild`: reavaliação com protocolo pré-definido (`docs/PROTOCOL.md`), sementes separadas (desenvolvimento 1-10, confirmação 101-130, E4 201-205), ISR com prazo e validação do detector agrupada por execução e por cenário.
- Os números em `docs/PROTOCOL.md` vêm de sementes de desenvolvimento e são provisórios.

## Escopo
Braços: A0 (sem ataque), A1 (sem defesa), A2 (limite por face), A4 (detector ideal), A5 (Random Forest), A6 (falso positivo). Não há alegação de complexidade O(1) nem de "imunidade a falsos positivos": o custo do falso positivo é medido e depende da capacidade e do limite por face da quarentena.

## Ambiente
Imagem `emrevoid/ndnsim:2.8` (terceiros) fixada por digest em `docs/env-v2.txt`. Gere o registro com `bash scripts/env_snapshot.sh`.

## Créditos
O sistema de build (`sim/waf`, `sim/wscript`, `sim/.waf-tools`) vem do minicurso SBRC 2021 (`insert-lab/mc-ndn-sbrc2021`); veja a licença original.
