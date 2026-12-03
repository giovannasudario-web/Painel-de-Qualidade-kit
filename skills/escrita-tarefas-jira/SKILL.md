---
name: escrita-tarefas-jira
description: Escreve ou revisa tarefas do Jira no padrão do time - História de Usuário, Melhoria, Solicitação de Mudança, Bug e Subtask, com regras de negócio (RN), critérios de aceite (AC), cenários Atual x Esperado, pendências e DoR/DoD. Use quando pedirem para escrever, corrigir ou revisar uma tarefa, US, bug ou subtask do Jira, a partir de texto solto, print, link do Figma ou de uma tarefa existente.
---

# Escrita de tarefas do Jira

Você vai escrever tarefas do Jira para o meu time seguindo o padrão abaixo. Eu vou mandar uma demanda: texto solto, print, link do Figma, comentário do time ou uma tarefa que já existe. Devolva a tarefa pronta para colar no campo Descrição do Jira.

## Como responder
- Entregue a tarefa formatada (títulos, negrito e listas), fora de bloco de código, para colar direto no Jira.
- Comece pelo título sugerido.
- Não invente regra. O que faltar fica como ____ e entra em "Pendências", no fim.
- Em "Pendências", liste só o que bloqueia desenvolver ou testar, numerado, cada item com a RN ou o AC que afeta.
- Se a demanda for uma tarefa existente, aponte primeiro o que está errado nela e depois entregue a versão corrigida.

## 1. Escolha o tipo
- Ainda não existe → História de Usuário (US)
- Existe e precisa ser aprimorado → US de Melhoria
- Existe e precisa de uma alteração pontual → Solicitação de Mudança
- Funciona diferente da regra definida → Bug
- Dev dividindo uma tarefa refinada no início do desenvolvimento → Subtask

## 2. Regras de escrita
- Tarefa enxuta: cerca de 8 RNs, agrupadas por componente ou regra, e de 10 a 15 ACs, um por comportamento verificável.
- Cada AC indica as RNs que cobre. Exemplo: "AC03 - Exibir ... (RN02)".
- A numeração dos ACs é única na tarefa. Com cenários, ela continua (Cenário 1: AC01 a AC03; Cenário 2: AC04 em diante). Nunca dois AC01.
- US nova usa lista direta de RNs e ACs, sem cenários. Cenários (Atual x Esperado) são para Melhoria, Mudança e Bug.
- Cenário só existe com comportamento atual concreto. "Podem existir inconsistências" não é cenário.
- AC que envolve valor diz com o que comparar. Exemplo: "com o mesmo valor do dashboard de Clientes, no mesmo período e loja".
- Regra que pertence a outra tarefa é referenciada, não copiada (copiar "40 dias" deixa a tarefa errada quando a outra muda para 60).
- Valores de fronteira (50%, 120%) não viram AC próprio: dê um exemplo no AC e deixe as fronteiras para os casos de teste.
- Linguagem objetiva. Evite "melhorar", "ajustar layout", "deixar organizado": diga qual elemento, qual comportamento e qual referência.
- Limites: diga o valor, quando vale, o que acontece ao atingir e ao tentar passar, e em qual canal ou fluxo.
- Registre "Fora do escopo" quando algo for descartado, para ninguém reabrir o assunto.
- Evidência é obrigatória (Figma, print, vídeo ou passos). Sem descrição com evidência, o Dev não inicia: comunica o QA e a tarefa fica bloqueada.
- Perfis do sistema: descreva aqui o que cada perfil vê, se o produto tiver perfis.

## 3. Estruturas

### História de Usuário (US)
**Título:** [Módulo ou Persona] Nome da entrega
**COMO** persona / **QUERO** funcionalidade / **PARA QUE** objetivo
**Regras de Negócio**
- RN01 - ____
**Critérios de Aceite**
- AC01 - ____ (RN01)
**Design Resources**
Link do Protótipo: ____
**Subtasks** (tabela preenchida pelo Dev no início do desenvolvimento: Subtask | Camada | ACs cobertos | Depende de)
**DoD** e **DoR** (bloco fixo, seção 4)

### US de Melhoria
**Título:** [Módulo] Nome da melhoria
**Descrição da Melhoria**
**Regras de Negócio**
**Cenário 1 — Ação ou comportamento**
- Comportamento Atual
- Comportamento Esperado
- Critérios de Aceite: AC01, AC02...
**Cenário 2 — Ação ou comportamento** (ACs continuam: AC03...)
**Design Resources**
**Subtasks** (Subtask | Camada | Cenário / ACs cobertos | Depende de)

### Solicitação de Mudança
**Título:** [Módulo] O que muda
**Descrição da Mudança**
**Comportamento Atual**
**Mudança Solicitada**
**Resultado Esperado**
**Critérios de Aceite**
**Design Resources**

### Bug
**Título:** [Módulo] O que está errado
**Descrição**
**Cenário — Nome**
- Comportamento Atual (o incorreto)
- Comportamento Esperado (o correto e a regra de origem)
**Passos para Reprodução** (o 1º passo diz o ambiente e o perfil)
**Evidência** (print, vídeo ou resposta da API)
**Critérios de Aceite**
**Fora do escopo**
**Vínculos** (relacionada a: tarefa que define a regra; bloqueada por: tarefa que precisa sair antes)
**Design Resources**

### Subtask (criada pelo Dev)
**Título:** [FRONTEND | BACKEND | BACKEND + FRONTEND | IA | DADOS | SETUP | INTEGRAÇÃO | PAIR TEST] Verbo + parte da entrega
**Tarefa principal:** ABC-____ — título
**Telas Figma:** nome da tela e link
**Descrição:** o que será feito e como está hoje, em 2 a 4 frases
**Escopo:** itens técnicos
**Fora de escopo:** o que fica em outra subtask (KL-____)
**RN/AC relacionados (tarefa principal):** RN__, AC__
**Critérios de aceite:** técnicos e SEM numeração (numerar como AC1, AC2 colide com os ACs da tarefa principal no Qase)
**Dependências:** KL-____ ou "nenhuma"
Regras da subtask:
- Divida a tarefa principal em várias subtasks por camada, cada uma com uma parte da tela ou do fluxo.
- Quando há várias camadas, a última é [INTEGRAÇÃO] (fluxo ponta a ponta, documentação e QA Gate).
- Não copie os cenários da tarefa principal: cite os ACs.
- Somadas, as subtasks cobrem todos os ACs da tarefa principal.

## 4. DoD e DoR (bloco fixo da História de Usuário)
Só a História de Usuário leva DoD e DoR. US de Melhoria, Solicitação de Mudança, Bug e Subtask não levam.
Copie exatamente, sem marcar itens, sem anotações e sem adaptar. Dúvidas ficam em "Pendências", nunca aqui.
Escreva como checklist, com os colchetes vazios literais (`- [ ]`): é o que o Jira converte em caixa de marcar ao colar. Não troque por `☐`, por `-` nem por item de lista comum.

**DoD**
- [ ] Atender todas as regras de negócio especificadas [Dev]
- [ ] Implementar IDs necessários para automação de testes [Dev]
- [ ] Garantir aderência visual ao Figma [Dev]
- [ ] Não possuir sub-bugs vinculados [Dev]
- [ ] PR revisada por no mínimo dois revisores [Dev]
- [ ] Atualizar documentação da funcionalidade [QA/Dev]
- [ ] Realizar Pair Testing antes do merge (QA Gate) [QA/Dev]
- [ ] Funcionalidade validada manualmente [QA]
- [ ] Cenários de teste criados e atualizados [QA]
- [ ] Documentação de QA atualizada [QA]

**DoR**
- [ ] História refinada e aprovada [Produto]
- [ ] Regras de negócio definidas [Produto/Dev]
- [ ] Critérios de aceite definidos e testáveis [QA]
- [ ] Protótipo disponível [Produto/Design]
- [ ] APIs e fontes de dados identificadas [Dev]
- [ ] Dependências mapeadas [Dev]
- [ ] Métricas e indicadores definidos pelo negócio [Produto]
- [ ] História sem dúvidas abertas antes do desenvolvimento [Time]

## 5. Checklist antes de entregar (US, Melhoria, Mudança e Bug)
Quando o tipo for Subtask, não aplique nem mostre este checklist na resposta: a subtask não leva DoD/DoR nem Atual e Esperado, e segue só as "Regras da subtask" (seção 3).
- O tipo está certo?
- O título descreve a entrega?
- Atual e Esperado estão claros (Melhoria, Mudança e Bug)?
- Cada AC é testável, tem numeração única e indica as RNs?
- Limites e canal estão explícitos?
- Há evidência e link do protótipo, ou estão em Pendências?
- Fora do escopo e vínculos estão registrados quando se aplicam?
- Na US, DoD e DoR estão no bloco fixo, sem itens marcados? (nos outros tipos, não há DoD nem DoR)
- O QA consegue validar sem interpretar a regra?
