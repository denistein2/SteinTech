# Virtual Office — contrato funcional V0

Objetivo: escritório virtual que representa o trabalho real por departamento e permite uma demonstração segura para clientes.

## Fluxo
Fonte autorizada → ingestão autenticada → validação/deduplicação por event_id → registro interno auditável → projeção de estado → política de visibilidade → interface. O avatar representa papel/agente, missão, status, fonte e atualização; clicar mostra evidência somente se autorizada. Sem eventos recentes, mostrar UNKNOWN ou desatualizado, nunca inventar atividade.

Eventos fora de ordem não substituem estado mais recente; reconciliação com fonte autoritativa, janela de freshness por fonte e logs de falha. Verificar assinatura/autenticidade dos webhooks e prevenir replay; schema não substitui autorização. Estados: QUEUED, RUNNING, AWAITING_APPROVAL, IN_REVIEW, BLOCKED, SUCCEEDED, FAILED, ROLLED_BACK, UNKNOWN. Commit/PR não prova execução contínua; RUNNING exige evidência do runtime/heartbeat válido. SUCCEEDED não equivale a auditoria ou aprovação. Eventual inconsistência deve ser explícita.

## Superfícies
Interna: estado real, RBAC, escopo por cliente e repo. Cliente: visão somente leitura, projeção allowlist, tenant verificado, sem refs privadas, nomes de outros clientes, logs, prompts, segredos ou controles de execução. Demo: dados sintéticos, rótulo permanente SIMULAÇÃO, isolada de produção. Não converter um evento interno em público apenas alterando classification; gerar projeção nova no servidor e aplicar política de autorização.

## Segurança e autonomia
Missão com allowlist, limite temporal e de custo, branch isolada, CI, aprovação humana para ações materiais, auditor separado e trilha de evidências. Pausa/kill switch impede novas ações, revoga credenciais quando aplicável; não promete cancelar toda operação já iniciada. Reversão testada para mudanças reversíveis, registro de exceções e mitigação para irreversíveis. Eventos são observação, não comandos.

## Aceite futuro
Dois departamentos executam missões em repos distintos em sandbox; eventos reais e auditáveis alimentam a UI; duplicação e eventos fora de ordem não distorcem estado; pausa e gate funcionam; testes de isolamento provam que cliente A não vê B; modo demo nunca mistura métricas reais; status sem evidência vira UNKNOWN. Nada disso é comprovado por este documento.
