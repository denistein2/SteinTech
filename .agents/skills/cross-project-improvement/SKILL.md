---
name: cross-project-improvement
description: Avalia alcance transversal de melhorias, correções e aprendizados antes de encerrar uma missão; evita regressões repetidas e propagação cega.
---

# CROSS-PROJECT-IMPACT-001 — melhoria local, aprendizado transversal

## Diretriz
Sempre que uma melhoria for solicitada ou descoberta em um projeto, avaliar se a mesma necessidade existe nos demais projetos autorizados da organização. Fazer avaliação proporcional ao risco, inclusive para mudanças documentais, UX, segurança, observabilidade, testes, governança, acessibilidade e integração. Não transformar cada correção em uma migração indiscriminada.

## Fluxo
1. Identificar problema, causa, mudança, evidência e capacidade reutilizável; distinguir requisito local de padrão transversal.
2. Consultar inventário corporativo privado autorizado e fontes vivas (repos/ref/SHA, contratos e dependências). Se indisponível, usar os projetos autorizados identificáveis e declarar alcance parcial; nunca inferir inventário completo. Não expor inventário privado em repo público.
3. Para cada projeto candidato, registrar: identidade, ref observada, componente/padrão relacionado, evidência, classificação (APLICÁVEL, JÁ_COBERTO, NÃO_APLICÁVEL, BLOQUEADO ou NÃO_VERIFICADO), risco, proposta e ação. Priorizar segurança, contratos compartilhados e causas recorrentes.
4. Quando autorizada e compatível, propagar por branch e PR isolada, com testes aplicáveis e revisão segundo governança local. Reutilizar fonte versionada e registrar versão/SHA; não duplicar divergências. Não copiar dados reais, segredos, configurações de ambiente, regras de negócio ou permissões entre projetos. Não abrir novo escopo material, realizar merge/deploy ou acesso não autorizado com base nesta skill.
5. No encerramento, registrar a matriz de impacto e links de PR/issue em ambiente autorizado. Declarar o que foi inspecionado, não inspecionado, aplicado, pendente e por quê. Não afirmar propagação completa sem evidência em cada destino.

## Aceite
- Toda melhoria material recebe avaliação transversal, ainda que o resultado seja NÃO_APLICÁVEL ou alcance parcial explícito.
- Mudanças locais não bloqueiam entregas reversíveis enquanto propagação autorizada é registrada como follow-up; respeitar gates de risco existentes.
- Padrões comuns devem ter fonte/versionamento identificável; atualizações futuras verificam drift de cópias.
- Falha recorrente vira teste/regra reutilizável quando apropriado; o gate não é um novo poder nem uma obrigação de alterar todos os projetos.

## Modelo de registro (privado quando houver referências internas)
| Projeto / ref | Evidência | Aplicabilidade | Risco | Ação | PR/issue/pendência |
|---|---|---|---|---|---|

Teste sintético: uma correção de completude documental em um produto deve ser avaliada também nos demais que geram documentação; uma regra fiscal específica não deve ser copiada para sites institucionais. Sem acesso, marcar NÃO_VERIFICADO, não JÁ_COBERTO.
