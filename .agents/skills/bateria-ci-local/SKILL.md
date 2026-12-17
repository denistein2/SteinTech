---
name: bateria-ci-local
description: Executar Local Quality Gate antes do CI oficial, com evidência e isolamento.
---

# Local Quality Gate — SteinTech

Candidato v0.2, diretriz transversal de Denis em 14/12/2026; correções autorizadas em 17/12/2026. A Factory mantém a metodologia compartilhada. Lifecycle: CANDIDATE — procedimentos para piloto expressamente autorizado, não política vigente; nem a presença do overlay nem seu merge ativam obrigação. Promoção só após piloto aplicável, revisão independente e Gate Humano. Não altera permissões nem regras locais.

- Leia instruções, scripts, workflows e contratos no SHA observado; confirme testes existentes, versões, dependências e critérios de aceite.
- Use worktree descartável, SHA verificado, usuário sem privilégio, ambiente limpo sem credenciais, dados fictícios, portas livres. Inspecione código e lifecycle antes de executar; sem sudo, .env real, banco compartilhado ou instalação não autorizada.
- Rode testes aplicáveis antes do push, em sequência; preserve RED/GREEN e negativos. Falha em pré-requisito bloqueia dependentes. Chrome ou Postgres nativo só quando compatíveis. Não invente testes nem imponha Docker.
- Registre SHA, comando, versões, duração, exit code, contagens, skips e flake, logs saneados fora do repo. PASS_LOCAL, FAIL_LOCAL, BLOCKED, NOT_RUN. Uma rodada verde não prova correção de flake. Pare somente processos próprios.
- Local não substitui CI oficial nem auditoria independente. Agrupe correções, reserve CI para SHA candidato e integração; draft de evidência de falha permitido. Não alterar workflow, required checks, billing, permissões, deploy ou merge.

## Adaptação ao projeto
Repositório corporativo identificado pelo README como principal, sem workflow ou package.json observados. Aplicar revisão documental, links, referências e diff quando pertinentes. Não declarar suite inexistente; se houver código futuro, mapear CI real no SHA e adaptar sem criar workflow automaticamente. Esta diretriz é transversal, inclusive para novos projetos.
