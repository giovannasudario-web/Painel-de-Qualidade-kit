---
name: dev-code-review
description: Revisão de código (code review) de PR ou branch no fluxo do time - quatro fontes (tarefa do Jira, diff do PR, tela desenvolvida e frame do Figma), quatro etapas em ordem (regras de negócio, código, testes unitários e tela × Figma) e confere se a branch tem conflito com a base. O retorno traz os pontos da review, os problemas, as sugestões e melhorias e os ajustes, como orientação de boa prática, sem nada bloqueante. Na auto-revisão, entrega o review na conversa, no idioma de quem usa, e escreve os testes unitários que faltam, mantendo no commit os que passam; no PR de um colega, só comenta quando o review tem retorno - o comentário é o tratamento de cada achado, em português, na linha do erro, com motivo, problema, solução, o código em evidência e a evidência, se houver. É direcionamento e boa prática - o review fica na conversa e a análise não é gravada em arquivo. Não escreve a descrição do PR (isso é da dev-pr-description). Use quando pedirem "code review", "revisar PR", "revisar a branch", "review da tarefa ABC-123", "olhar o PR", "auto-revisão antes de abrir o PR" ou "comparar a PR com o Figma/Jira".
---

# Dev Code Review

Segue o mesmo fluxo do Manual de Boas Práticas de Code Review do time:

```
FONTES                ETAPAS, NESTA ORDEM            RETORNO DO REVIEW
Tarefa do Jira  ───▶  1 · Regras de negócio  ─┐
Diff do PR      ───▶  2 · Código             ─┤      Resumo
                └──▶  3 · Testes unitários   ─┼─▶    Conflito com a base
Tela + Figma    ───▶  4 · Tela × Figma       ─┤      Pontos da review
Branch × base   ───▶  Conflito               ─┘      Problemas · Sugestões e melhorias · Ajustes
```

- Cada fonte alimenta uma etapa. As etapas rodam nesta ordem: código bonito que não faz o que a tarefa pede está errado.
- **O retorno do review é só isto:** os pontos da review (o que foi conferido e o resultado), os problemas, as sugestões e melhorias, os ajustes e o conflito com a base. Ele **não usa o template do PR** (Summary, What changed, Why it changed, Tests / Test Plan, Evidence): o template é só da escrita do PR, pela `/dev-pr-description`.
- **Nada é bloqueante.** A skill orienta para a boa prática: cada achado diz o que melhorar, por que e como aplicar. Quem decide o que ajustar é o dev. A aprovação do PR segue o processo do time (dois revisores e QA Gate), não esta skill: ela não dá veredito, não aprova e não pede mudança.
- Faltou uma fonte: a skill **não trava e não improvisa**. Segue com o que tem e diz qual faltou e por quê ([Fontes que faltaram](#fontes-que-faltaram)).

## Entrada

`/dev-code-review [alvo] [--tela <url | print>] [--sem-testes] [--post]`

- `alvo`: URL de PR do GitHub, número do PR, nome de branch ou nada (branch atual contra a base).
- `--tela`: link da tela rodando (ex.: `http://localhost:3000/...`, ambiente de dev) ou caminho de um print. Sem ele, a skill pede no Passo 1.
- O Figma não é argumento: o link vem sempre da tarefa do Jira.
- `--sem-testes`: só na auto-revisão. Aponta os testes que faltam sem escrevê-los (Passo 4b).
- `--post`: só no review do PR de um colega. Publica o retorno no PR depois de mostrar o texto e pedir confirmação (é ação externa).

**Dois usos, duas saídas:**

| Uso | Quando | Saída | Idioma |
|---|---|---|---|
| **Auto-revisão** | Sem alvo, ou branch sem PR | O review, na conversa ([Passo 8](#passo-8--registrar)), e os testes unitários que faltavam, escritos, rodados e commitados quando passam ([Passo 4b](#passo-4b--criar-os-testes-que-faltam-só-na-auto-revisão)). **Não gera descrição de PR**: com ajustes pendentes, ela ficaria desatualizada | O de quem usa |
| **PR de um colega** | Link ou número de PR | O retorno no modelo de [references/git-template.md](references/git-template.md): um comentário geral e um comentário na linha de cada erro, para publicar no PR | Português |

## Passo 0 · Sem arquivo de análise

A skill é direcionamento e boa prática: o dev revisa e deixa o código sem erro. **Os pontos da análise não vão para arquivo.**

- O review fica na conversa. Não grave `review.md`, `review.json`, relatório, print nem PNG do Figma em disco, nem no repositório nem fora dele.
- Print da tela: leia na memória (`page.screenshot()` sem `path`). Se uma ferramenta só funcionar gravando arquivo, grave na pasta temporária do sistema e apague logo depois de ler.
- Antes de rodar qualquer teste, guarde na conversa a saída de `git status --porcelain --ignored`. É ela que diz, no [Passo 9](#passo-9--não-deixar-rastro), o que os testes criaram no projeto.
- Os únicos arquivos que a skill escreve são os testes unitários do Passo 4b (código, não análise), e só na auto-revisão.

## Passo 1 · Reunir as quatro fontes

1. **Tarefa do Jira** (alimenta a etapa 1).
   - Ache a chave do projeto (ex.: `ABC-\d+`) no nome da branch, no título do PR e nas mensagens de commit (`git log --format=%s origin/<base>..HEAD`).
   - Leia pelo MCP do Atlassian (`getJiraIssue`; carregue o schema com ToolSearch). Sem conector, peça para colar a descrição e diga que a fonte foi colada.
   - Separe: RNxx e ACxx (descrição, subtasks e comentários: alinhamentos posteriores mudam a regra); o **link do Figma** ("Design Resources / Link do Protótipo" ou link na descrição, de preferência com `node-id`); o **direcionamento da tela** (qual tela, caminho no menu ou rota, persona, filtros).
   - Sem chave: `note (jira)` "PR sem tarefa do Jira vinculada; vincule para as regras poderem ser conferidas". Tarefa sem descrição com evidência (Figma, print, vídeo ou passos): `note (jira)` "a tarefa não tem descrição com evidência; o processo do time pede isso antes do desenvolvimento".
2. **Diff do PR** (alimenta as etapas 2 e 3).
   - Base: a branch de integração do time, se houver (ex.: `development`); senão, a branch padrão (`git remote show origin`).
   - PR por número: com `gh`, `gh pr diff <N>`; sem `gh`, `git fetch origin pull/<N>/head`, guarde o commit (`git rev-parse FETCH_HEAD`) e use `git diff origin/<base>...<commit>`. **Não crie branch local** para revisar.
   - Auto-revisão: inclua o que não foi commitado (`git diff origin/<base>` e `git status`) e avise que há mudança fora de commit.
   - Tamanho: `git diff --stat`. Acima de ~400 linhas alteradas (sem lockfiles e gerados), `suggestion` para dividir o PR: PR menor é revisado com mais cuidado.
   - Revisão é leitura: **nunca** faça push ou rebase, e nunca commite código do dev. A única escrita permitida é a do Passo 4b, na auto-revisão: os arquivos de teste que faltavam e o commit só deles.
3. **Tela desenvolvida** (alimenta a etapa 4). Só se o diff mexe em tela; backend puro, script ou configuração pulam os itens 3 e 4 e a etapa 4 fica "não se aplica".
   - Sem `--tela`, peça **uma vez**, numa só mensagem, já dizendo o que o Jira indica: "Para comparar com o Figma, mande o link da tela rodando (localhost ou dev) ou um print de **<tela/persona/filtro do Jira>**."
   - Sem link nem print, siga com a comparação pelo código e diga isso. Nunca peça senha nem código de MFA: se o link exigir login, peça o print.
4. **Frame do Figma** (alimenta a etapa 4). Só pelo link da tarefa; não peça print nem link do Figma.
   - MCP do Figma (carregue os schemas com ToolSearch, `+figma`). URL → `fileKey` e `nodeId` (`node-id=2387-327` → `2387:327`); branch de Figma (`/branch/<branchKey>/`) → use o `branchKey`.
   - `create_session` com o fileKey e a tarefa "Code review <KEY>" antes de qualquer outra chamada; reutilize o `sessionId`. Depois `get_screenshot` e `get_metadata` do frame; `get_variable_defs` se a cota permitir; `get_design_context` só para detalhe de um componente, e antes carregue a skill `figma-design-to-code` (ou `skill://figma/figma-design-to-code/SKILL.md`).
   - Cota: assentos View/Collab e plano Starter têm limite mensal baixo. Faça o mínimo (`get_screenshot` + `get_metadata`). Limite ou falta de permissão: rode `whoami` para saber o motivo e registre em Fontes que faltaram.

## Passo 2 · Etapa 1 · Regras de negócio

1. Monte a **matriz RN/AC × código**: para cada RN e AC, onde está implementado (`arquivo:linha`), qual teste cobre e a situação:
   - `met` · implementado e coberto;
   - `partial` · implementado sem teste, ou só parte do comportamento;
   - `missing` · não encontrado no diff;
   - `divergent` · implementado diferente do pedido (cite o AC e a linha);
   - `n/a in code` · verificável só na tela ou nos dados (vai para a etapa 4).
2. Regras do time:
   - Código que faz algo que nenhuma RN pede → `question`, não `issue`: pode ser alinhamento não registrado. Peça para registrar no Jira.
   - AC divergente por regra que mudou depois → é **alinhamento**, não bug de quem desenvolveu.
   - Visualização por perfil, se o produto tiver perfis: confira a regra de cada um na tarefa (ex.: quem vê todas as lojas e quem vê só a própria). O filtro vale **na API**, não só na tela.
   - DoD: IDs para automação (`data-testid`) nos elementos dos ACs. Falta → `suggestion`, dizendo em quais elementos.
3. Rótulo: AC `missing` ou `divergent` → `issue (jira)`, no topo dos problemas, porque é o que a tarefa pede.

## Passo 3 · Etapa 2 · Código

Leia o diff inteiro e, quando preciso, o arquivo completo ao redor. Aplique [references/checklist.md](references/checklist.md) (Google Engineering Practices, OWASP e Conventional Comments): correção, casos de borda, falha de requisição, permissão por perfil na API, segurança, desempenho, legibilidade, reuso.

- Todo apontamento tem `arquivo:linha`, o problema em uma frase e um cenário concreto (entrada → resultado errado). Sem cenário, não é apontamento: vira `question` ou sai.
- Releia o código para confirmar cada apontamento antes de escrever. Não reporte suposição.
- Rótulo: bug com cenário, falha de segurança ou de permissão → `issue`; reuso, simplificação, desempenho → `suggestion`; estilo → `nitpick`.
- Todo `issue` e `suggestion` traz a boa prática e como aplicar no código do PR, não só o problema.
- Um `praise` quando houver algo bem feito de verdade. Não invente.

## Passo 4 · Etapa 3 · Testes unitários

1. **O que exige teste:** toda lógica nova ou alterada no diff — função, hook, serviço, cálculo, filtro, regra de permissão, transformação de dados. Componente só de apresentação (layout, estilo, texto fixo) não exige.
2. **Rode a suíte unitária** pelo comando do projeto (`package.json` → `test`, `pytest`, `go test`…) e os testes do diff. Escreva o resultado real (passaram, falharam e quais). Sem conseguir rodar, diga por quê e marque "não rodado".
3. **Leia cada teste novo ou alterado:**
   - o assert confere o valor esperado pela RN/AC, não só que "renderiza" ou "não lança erro";
   - cobre o caminho feliz, uma borda (vazio, `null`, zero, limite de período) e o erro, quando a lógica tem esses casos;
   - não depende de ordem, data/hora atual ou rede sem mock.
4. **Rótulo:**
   - lógica de RN nova ou alterada sem teste unitário → `issue (teste)`, dizendo o que o teste deveria afirmar;
   - teste falhando, removido, com `skip` novo ou assert afrouxado para passar → `issue (teste)`, pedindo a explicação;
   - caso de borda ou de erro faltando, teste frágil (data, ordem, rede) → `suggestion (teste)`;
   - teste bom de verdade → `praise`.
5. Na matriz da etapa 1, a coluna de teste aponta o teste unitário que cobre cada regra.

## Passo 4b · Criar os testes que faltam (só na auto-revisão)

Na auto-revisão, a skill escreve os testes unitários que a etapa 3 apontou como faltando. No PR de um colega **nunca**: lá ela só aponta, porque criar arquivo seria mexer no código de outra pessoa. Com `--sem-testes`, também só aponta.

1. **O que escrever:** um teste para cada lógica de RN nova ou alterada sem teste (`issue (teste)`) e para cada borda ou erro faltando (`suggestion (teste)`).
   - Use o framework, a pasta e o padrão de nome que o projeto já usa: copie o estilo de um teste vizinho.
   - O assert confere o valor que a RN/AC pede, não só que "renderiza" ou "não lança erro". Cite a regra no nome do teste (ex.: `RN04 · Gestor recebe só a própria loja`).
   - Caminho feliz, uma borda (vazio, `null`, zero, limite de período) e o erro, quando a lógica tem esses casos. Sem depender de ordem, de data/hora atual ou de rede sem mock.
2. **Limites:**
   - só arquivos de teste: arquivo novo, ou casos novos num arquivo de teste que já existe;
   - **nunca** altera código de produção, nunca altera nem afrouxa um teste que já existia, nunca instala dependência;
   - projeto sem framework de teste, ou regra ambígua a ponto de não dar para saber o valor esperado: não escreve. Aponta o motivo (`question (jira)` quando é a regra que não está clara).
3. **Rodar:** rode os testes criados pelo comando do projeto.
   - Passou: o teste fica.
   - Falhou: confira primeiro o próprio teste. Se o teste está certo pela RN/AC, quem está errado é o código: vira `issue` com o cenário, e o teste fica como evidência. **Nunca** ajuste o teste para passar nem mexa no código de produção para fazê-lo passar: corrigir é do dev.
4. **Manter no commit:** teste que faltava e passou **fica no commit**.
   - Um commit só com os arquivos de teste criados ou alterados neste passo, por caminho explícito: `git commit -m "test(<KEY>): add unit tests for <RN/AC>" -- <arquivo1> <arquivo2>` (arquivo novo: `git add <arquivo>` antes). Nunca `git add -A` nem `git add .`: mudança do dev fora de commit fica como estava.
   - Sem push: quem sobe é o dev.
   - Teste que falhou (o código está errado) **fica no projeto, fora do commit**, e vira `issue`. Não apague: quando o dev corrigir o código e rodar a skill de novo, ele passa e entra no commit.
   - Na branch base (`development`, `main` ou a padrão) a skill não commita: avisa e deixa os testes fora do commit.
   - Liste cada arquivo, a regra que cobre, o resultado e o commit (ou "fora do commit: falhou").

## Passo 5 · Etapa 4 · Tela × Figma

Só quando o diff mexe em tela. Sem o frame do Figma, a comparação **não é feita**: não compare contra suposição de como a tela "deveria" ser.

1. **Tela desenvolvida**, a melhor disponível:
   - **a) link da tela rodando:** abra com o Playwright do projeto, se houver, no caminho, persona e filtros do direcionamento do Jira. Tire o print na memória (Passo 0) e leia os estilos computados (`getComputedStyle`) dos elementos do frame. Tolerância: fonte 1px, cor 24 (distância RGB), posição horizontal 4px;
   - **b) print da tela** enviado pelo dev;
   - **c) só o código:** compare classes/CSS/tokens do diff com o Figma (cor hex, `font-size`, `font-weight`, espaçamentos). Diga que é comparação estática.
2. **Classifique** cada divergência:

   | Type | Quando usar |
   |---|---|
   | Missing element | Está no Figma e não está na tela |
   | Extra element | Está na tela e não está no Figma |
   | Text | Texto fixo da interface diferente (rótulo, título, mensagem) |
   | Typography | Tamanho, peso ou família da fonte |
   | Color | Cor do texto, do fundo ou da borda |
   | Spacing | Margem, distância entre elementos |
   | Alignment | Elemento deslocado ou desalinhado |

   - **Não é divergência:** dados (valores, nomes, datas, textos gerados por IA).
   - Mesmo problema em vários lugares → uma divergência com "repeats in …".
   - **Ferramenta de terceiros embutida (ex.: Power BI):** fonte, peso e detalhe visual que a plataforma não reproduz = `note` (ressalva). Só falha funcional vira `issue`.
   - Diferença de layout entre personas pode ser esperada (ex.: um perfil sem um card que outro perfil vê).
3. Rótulo: elemento ausente ou sobrando e texto errado → `issue (figma)`; tipografia, cor, espaçamento e alinhamento fora da tolerância → `suggestion (figma)`, com o token ou a classe que aproxima do Figma; dentro da tolerância não entra.

## Fontes que faltaram

Toda saída diz, numa linha por fonte, o que não foi obtido e por quê. Exemplos:

| Fonte | Situação | Motivo |
|---|---|---|
| Tarefa do Jira | não lida | sem chave na branch nem nos commits / conector Atlassian não autorizado |
| Link do Figma | ausente | a tarefa ABC-95 não tem link no Design Resources nem na descrição |
| Frame do Figma | não lido | MCP do Figma sem cota este mês (`whoami`: assento View) / sem permissão no arquivo / conector não autorizado |
| Tela desenvolvida | só código | o dev não enviou link nem print / o link exige login |
| Testes unitários | não rodados | dependências não instaladas / suíte pede banco ou serviço externo |

- O que faltou muda o resultado: a etapa sem fonte diz "não feita" em vez de ficar vazia (vazio pareceria "sem problemas").
- Tarefa sem link do Figma, quando o diff mexe em tela, vira `note (jira)`: "a tarefa não tem link do Figma; o layout não pôde ser conferido". Falha do MCP (cota, permissão) não é culpa do PR: vai só para esta tabela.
- No retorno do PR, isso entra em Pontos da review ("Frame do Figma não lido: cota mensal do MCP atingida").

## Passo 6 · Conflito com a base

Confere se a branch entra na base sem conflito. **Só leitura:** nunca rode `merge`, `rebase`, `pull` nem `checkout` na branch revisada.

1. Atualize a referência da base: `git fetch origin <base>` (não muda a branch de ninguém).
2. **Conflito de texto:** `git merge-tree --write-tree --name-only --no-messages origin/<base> <head>` (Git 2.38 ou mais novo).
   - Sai com código 0: sem conflito.
   - Sai com código 1: há conflito. As linhas depois da primeira (o id da árvore) são os arquivos em conflito.
   - Git antigo: `git merge-tree $(git merge-base origin/<base> <head>) origin/<base> <head>` e procure `<<<<<<<` na saída.
   - Com `gh`, confira também `gh pr view <N> --json mergeable,mergeStateStatus` (`CONFLICTING` = conflito).
3. **Atraso:** `git rev-list --count <head>..origin/<base>` diz quantos commits a base andou desde que a branch saiu.
4. **Possível conflito:** sem conflito de texto, veja os arquivos que mudaram dos dois lados desde a saída da branch:
   - `git diff --name-only $(git merge-base origin/<base> <head>) origin/<base>`, cruzado com os arquivos do diff do PR;
   - arquivo em comum pode quebrar sem conflito de texto (função renomeada, contrato da API, rota). Leia as duas mudanças nesse arquivo.
5. **Registro**, na parte Conflito com a base:
   - conflito de texto → `issue (conflito)` com os arquivos e como resolver: atualizar a branch com a base e resolver antes do merge, rodando os testes de novo;
   - possível conflito → `suggestion (conflito)` com o arquivo e o que mudou de cada lado;
   - base adiantada sem arquivo em comum → `note`: "a branch está N commits atrás da <base>; nenhum arquivo mudou dos dois lados";
   - em dia e sem arquivo em comum → "Sem conflito com a <base>."
   - Fale só do que a base mudou nesses arquivos. Não cite outro PR, autor nem número.

## Passo 7 · Resumo

Não há veredito. O resumo conta os problemas, as sugestões e melhorias e os ajustes, diz se há conflito com a base e põe primeiro o que mais pesa para quem usa o sistema:

1. regra de negócio ou AC diferente do pedido, falha de segurança ou de permissão, conflito com a base;
2. bug com cenário, regra nova sem teste unitário, teste quebrando ou afrouxado;
3. elemento do Figma faltando ou sobrando, texto fixo errado;
4. o resto: reuso, legibilidade, estilo.

A ordem é uma recomendação de por onde começar, não uma trava.

## Passo 8 · Registrar

O retorno tem estas partes, nesta ordem, e só elas. **Na conversa vão todas; no PR vão só os achados** (ver [PR de um colega](#pr-de-um-colega-no-git-em-português)):

| Parte | O que entra | Rótulos | Vai para o PR? |
|---|---|---|---|
| **Resumo** | Contagem, conflito sim/não e por onde começar | — | só a linha de contagem |
| **Conflito com a base** | Resultado do Passo 6 | `issue (conflito)`, `suggestion (conflito)`, `note` | só quando há conflito ou possível conflito |
| **Pontos da review** | O que cada etapa conferiu e o resultado: matriz RN/AC, testes rodados e criados, tela × Figma, fontes que faltaram, o que está bom | `note`, `praise` | não |
| **Problemas** | O que está errado, com cenário | `issue` | sim |
| **Sugestões e melhorias** | O que pode ficar melhor, com o como | `suggestion` | sim |
| **Ajustes** | Pequenas correções e o que registrar no Jira | `todo`, `nitpick`, `question` | sim |

- Na conversa, parte sem item fica com "Nenhum." (vazio pareceria esquecimento). No PR, parte sem item não aparece.

**Formato de cada achado** (problema, sugestão ou ajuste), nos dois usos:

````markdown
**issue (segurança)** · `src/StoreFilter.tsx:33-34`
- **Motivo:** a regra ou a boa prática que pede outra coisa, e por que importa (ex.: RN04, o Gestor só vê a própria loja).
- **Problema:** o que o código faz de errado. Cenário: <entrada> → <resultado errado>.
- **Solução:** como corrigir, em passos curtos.
- **Código em evidência:**
  ```ts
  33 | const lojas = await api.get('/insights');
  34 | return lojas.filter(l => l.id === lojaSelecionada);
  ```
- **Evidência:** saída do teste, linha do de/para com o Figma ou link do print anexado no Jira. Só se houver: sem evidência, a linha sai.
````

- **A linha do erro é obrigatória** sempre que o achado está no código: `arquivo:linha` (ou `linha-início-linha-fim`) da versão nova do arquivo, conferida no código da branch (`git show <head>:<arquivo> | sed -n '<início>,<fim>p'`), e o trecho com o número de cada linha.
- Achado sem linha no diff (AC não implementado, teste que não existe, conflito): diga onde deveria estar (arquivo e função), sem inventar número de linha.
- Rótulo e decoração em Conventional Comments (`issue`, `suggestion`, `todo`, `nitpick`, `question`); decorações: `jira`, `código`, `teste`, `figma`, `segurança`, `conflito`.

### Auto-revisão (na conversa, no idioma de quem usa)

Nada vai para o Git e **não há descrição de PR**.

```markdown
## Auto-revisão · <KEY> · <branch>

**Resumo:** <N> problemas · <N> sugestões e melhorias · <N> ajustes · conflito com a base: <não | sim, N arquivos | possível, N arquivos> (orientações, nada bloqueia)
**Fontes:** Jira <KEY> · diff <N arquivos, N linhas> · tela: <link local | print | só código> · Figma: <frame lido pelo MCP | não lido>
**Por onde começar:** <o item que mais pesa, em uma linha>

### Conflito com a base
`<base>` andou <N> commits desde a saída da branch.
<"Sem conflito com <base>." | arquivos em conflito ou mudados dos dois lados, o que mudou e como resolver>

### Pontos da review
| Etapa | O que foi conferido | Resultado |
|---|---|---|
| 1 · Regras de negócio | <N> RN/AC da <KEY> | <N atendidas, N parciais, N ausentes, N divergentes> |
| 2 · Código | <N arquivos, N linhas> | <N problemas, N sugestões> |
| 3 · Testes unitários | `<comando>` → <resultado real, ou não rodado: motivo> | <N regras sem teste, N testes criados> |
| 4 · Tela × Figma | <frame> · <tela> | <N divergências, ou não se aplica, ou não feita: motivo> |

**Regras × código:**
| RN/AC | Onde no código | Teste | Situação |
|---|---|---|---|

**Testes criados:**
| Arquivo | Cobre | Resultado | Commit |
|---|---|---|---|
| `path/file.test.ts` | RN04 · Gestor recebe só a própria loja | passou | `<sha>` |
| `path/other.test.ts` | AC05 · estado vazio antes do filtro | falhou: <o que o código faz de errado> | fora do commit |
<ou "nenhum: --sem-testes" / "nenhum: motivo">

**Tela × Figma:**
| # | Tipo | Tela | Figma | Rótulo |
|---|---|---|---|---|

**Fontes que faltaram:** <tabela, ou "Nenhuma: as quatro fontes foram lidas.">
**O que está bom:** <praise, ou omita a linha>

### Problemas
<cada um no formato acima: Motivo, Problema, Solução, Código em evidência, Evidência>

### Sugestões e melhorias
<mesmo formato>

### Ajustes
<mesmo formato; um todo simples pode ficar só com Problema e Código em evidência>

### Próximo passo
<ver abaixo>
```

**Próximo passo:**
- Com conflito: "Atualize a branch com a `<base>` e resolva o conflito antes de abrir o PR; depois rode os testes de novo."
- "Os testes que faltavam e passaram já estão no commit `<sha>`. Os que falharam ficam no projeto, fora do commit: corrija o código e rode `/dev-code-review` de novo para eles entrarem. Um teste que falhou aponta o código a corrigir, não o teste."
- "Ajuste o que fizer sentido, começando pelo topo do resumo. Se mudar código, rode `/dev-code-review` de novo para conferir."
- "Com o código final commitado, rode `/dev-pr-description` para escrever a descrição." Ajuste antes de rodar, para a descrição falar do código que vai para o PR.

### PR de um colega (no Git, em português)

**O comentário no PR é só o tratamento do retorno da review.** O review completo (resumo, pontos da review, tabelas, fontes que faltaram, o que está bom) fica na conversa de quem revisou. No PR entra só o que o autor precisa tratar.

- **Sem achado** (nenhum `issue`, `suggestion`, `todo`, `nitpick` ou `question`, e sem conflito): **nada vai para o PR**. Diga na conversa "Nada a comentar no PR: o review não encontrou o que tratar." e ignore o `--post`. A aprovação é do time, no GitHub.
- **Com achado**, um review do GitHub, igual ao que um revisor faz à mão:
  - **um comentário na linha de cada erro**, preso à linha do diff, com Motivo, Problema, Solução e Evidência (o GitHub mostra o arquivo e as linhas acima do comentário: é o código em evidência). Quando a correção cabe naquelas linhas, a Solução usa um bloco ` ```suggestion ` com o código corrigido: o autor aplica com um clique;
  - **um comentário geral curto**: a linha de contagem, o conflito com a base (se houver) e, inteiros, os achados que não têm linha no diff. Nada de pontos da review, tabelas nem elogio.

1. Gere pelo modelo de [references/git-template.md](references/git-template.md). **Não use** as seções do template de PR.
2. Confira cada linha: ela tem que estar dentro do diff do PR (linha nova ou de contexto do trecho alterado), contada na versão nova do arquivo (`side: RIGHT`); código removido usa a versão antiga (`side: LEFT`). Linha fora do diff não aceita comentário: o achado vai para o comentário geral.
3. Mostre na conversa, sem gravar arquivo (Passo 0): primeiro o review completo; depois, separado, **o que vai para o PR** (o comentário geral e cada comentário de linha com o arquivo e as linhas). Quem publica é o dev que rodou a skill: o review é dele, e ele lê e ajusta antes.
4. Com `--post` e confirmação:
   - com `gh`: `gh api --method POST repos/{owner}/{repo}/pulls/<N>/reviews --input -`, mandando pela entrada padrão o JSON `{"commit_id": "<sha do head>", "event": "COMMENT", "body": "<comentário geral>", "comments": [{"path": "<arquivo>", "start_line": <início>, "line": <fim>, "side": "RIGHT", "body": "<achado>"}]}`. Sempre `COMMENT`: a skill não aprova nem pede mudança;
   - sem `gh`: o texto já está na conversa; diga que não publicou. O dev cola o comentário geral na conversa do PR e cada comentário de linha em Files changed, clicando no `+` da linha indicada.
5. Em seguida, o [Passo 9](#passo-9--não-deixar-rastro).

## Passo 9 · Não deixar rastro

Como a análise não é gravada (Passo 0), só sobra o que os testes rodados criaram no projeto. Ao terminar o review:

1. Compare `git status --porcelain --ignored` com a saída guardada no Passo 0 e apague **só** o que apareceu durante a análise (ex.: `coverage/`, `test-results/`, `playwright-report/`, `.pytest_cache/`).
2. Se alguma ferramenta gravou arquivo temporário (Passo 0), confira que já foi apagado.

**Nunca apague:** o que já existia antes da análise; os testes escritos no Passo 4b (são código para o dev decidir; diga onde estão); o que foi publicado no PR.

Os objetos internos do teste de conflito (`git merge-tree`) ficam sem referência no `.git` e o próprio Git os remove. Não rode `git gc` no repositório do dev.

## Regras gerais

- **Sem imagem no Git:** prints, vídeos e o PNG do Figma não são commitados nem anexados por esta skill. Ficam na tarefa do Jira. No retorno vão links (Jira, Figma com node-id, ambiente), a tabela do de/para e a saída dos testes em texto.
- A skill não escreve nem altera a descrição do PR.
- Não crie bug, comentário ou transição no Jira sem o usuário pedir.
