# ADR-001 — Control plane corporativo híbrido

Status: PROPOSTO (revisão e decisão humana pendentes).

## Contexto
A visão é um escritório virtual que permita observar departamentos e agentes trabalhando de maneira autônoma dentro de limites explícitos, segura, auditável, rastreável, reversível quando tecnicamente possível, observável e governada. A visualização não é uma autorização para executar.

## Decisão proposta
Centralizar identidade, catálogo de produtos, missões, indicadores e visualização; manter código e deploys separados por domínio de produto e cliente. Experience Studio pertence à Software House; Customer Intelligence pertence ao Customer Success corporativo; comercial e marketing fornecem integrações, sem se tornarem donos dos dados de engenharia. A governança de engenharia vigente permanece autoridade sobre execução; este ADR não a substitui.

## Alternativas
Monorepo único: facilita refactors, porém amplia fronteira de acesso e acoplamento de pipelines. Polyrepo sem coordenação: autonomia, mas dificulta visão corporativa. Híbrido: requer contratos versionados, catálogo e tratamento de inconsistência, porém reduz acoplamento.

## Limites
Separar control plane (leitura, coordenação e gates), execution plane (runtimes e repos com escopo mínimo) e presentation plane (projeções sanitizadas). A versão pública não acessa APIs privadas nem recebe tokens. Dados reais e integrações ficam em ambiente privado com identidade própria. Não compartilhar segredos ou dados pessoais em logs, eventos, commits ou demonstrações. Sem migração de repositórios, merge, produção, acesso a contas de clientes ou alteração DNS nesta PR. Mudança de visibilidade e eventual renomeação são decisões humanas separadas.

## Consequências
Eventos com evidência e timestamp; freshness explícita; estados desconhecidos não viram produtividade fictícia. Operações materiais exigem missão, escopo, política de autorização, evidências e gate correspondente. Rollback documentado e testado onde possível; operações irreversíveis exigem autorização específica e mitigação. Separar executor e auditor. Interromper novas ações com kill switch revogável e preservar trilha. Clientes veem apenas projeções autorizadas por tenant ou demonstrações rotuladas.
