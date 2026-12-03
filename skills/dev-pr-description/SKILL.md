---
name: dev-pr-description
description: Escreve a descrição do PR (pull request) a partir do diff final da branch e da tarefa do Jira - tudo em inglês (título com a chave da tarefa na frente e o tipo da mudança, e o conteúdo), nas seções Summary, What changed, Why it changed, Tests / Test Plan e Evidence. Não revisa o código. Use quando pedirem "descrição do PR", "escrever o PR", "abrir o PR", "PR description", "write the PR", "texto do pull request" ou depois da auto-revisão com a dev-code-review.
---

# Dev PR Description

Escreve **a descrição do PR**, e só isso. Não é review: não dá veredito nem aponta problema. Para revisar, use `/dev-code-review` antes.

A descrição nasce do **código final**: por isso ela é escrita depois das correções da auto-revisão, não junto com ela.

- **Tudo em inglês** (título, seções e conteúdo), no modelo de [references/pr-template.md](references/pr-template.md). Nomes de código ficam como no código.
- Conversa com quem pediu: no idioma dessa pessoa.

## Entrada

`/dev-pr-description [branch] [--tela <url | print>] [--post]`

- `branch`: a branch do PR. Sem ela, a branch atual.
- `--tela`: onde a tela pode ser vista (link do ambiente de dev, ou "screenshots attached to the task"). Vai para Evidence. Sem ele, a Evidence diz que os prints estão na tarefa do Jira.
- `--post`: abre o PR (ou atualiza a descrição de um PR já aberto) depois de mostrar o texto e pedir confirmação. Sem a flag, só gera o texto.

## Passo 1 · Conferir antes de escrever

1. **Mudança fora de commit.** `git status --porcelain`. Se houver arquivo alterado ou novo que não foi commitado (inclusive testes da `dev-code-review` que ficaram fora do commit porque ainda falham), **pare** e diga quais são: a descrição descreveria um código diferente do que vai para o PR. Peça para commitar ou descartar e rodar de novo.
2. **Base.** a branch de integração do time, se houver (ex.: `development`); senão, a branch padrão (`git remote show origin`). Atualize a referência com `git fetch origin <base>`.
3. **Diff final.** `git diff --stat origin/<base>...HEAD`, `git diff origin/<base>...HEAD` e `git log --format='%h %s' origin/<base>..HEAD`. Sem nenhum commit à frente da base: diga que não há o que descrever.
4. **Branch atrasada.** Se `git rev-list --count HEAD..origin/<base>` for maior que zero, avise que a base andou e que vale atualizar a branch antes de abrir o PR. Não faça merge nem rebase por conta própria.
5. **Código de outro PR na branch.** Confira no `git log` se há commit com a chave de outra tarefa, ou merge de outra branch que não a base. Esse código é de outro PR: **não entra na descrição**. Avise na conversa quais commits são e que o diff deste PR vai mostrar código que não é dele; sugira separar antes de abrir o PR.

## Passo 2 · Tarefa do Jira

1. Ache a chave do projeto (ex.: `ABC-\d+`) no nome da branch e nos commits.
   - Sem chave: pergunte qual é a tarefa. PR sem tarefa não segue o processo do time; se a pessoa confirmar que não há tarefa, escreva "No Jira task" no Summary.
2. Leia a tarefa pelo MCP do Atlassian (`getJiraIssue`; carregue o schema com ToolSearch): título, descrição, RNs, ACs, link do Figma (campo "Design Resources / Link do Protótipo" ou link na descrição), subtasks e comentários de alinhamento.
   - Sem conector: peça para colar a descrição da tarefa.
   - Não conseguiu ler: diga o motivo e escreva a descrição só com o diff, marcando em Why it changed que as RNs e os ACs não foram conferidos.

## Passo 3 · Montar o texto

Siga [references/pr-template.md](references/pr-template.md). Só as cinco seções, nesta ordem. Cada afirmação sai do diff ou da tarefa: **não invente**.

**Só este PR.** A descrição fala apenas do que este PR muda. Não cite código, arquivo, commit, branch nem número de outro PR, nem o que outro PR fez ou vai fazer. Quando uma RN/AC fica de fora, o motivo aponta a **tarefa** do Jira (ex.: `ABC-96`), nunca o PR ou o código onde ela é feita.

- **Título (em inglês):** `[<KEY>] <tipo>: <o que o PR entrega>`, com a chave na frente. Ex.: `[ABC-95] feat: add store filter to Smart Insights page`.
  - Tipo pelo que o diff faz: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`.
  - Depois dos dois-pontos: verbo no imperativo e em minúscula (`add`, `fix`, `show`), sem ponto final, até ~70 caracteres.
  - O que o usuário ganha, não o arquivo que mudou: `show only the manager's store in the API`, e não `update StoreFilter.tsx`.
- **Daqui para baixo, também em inglês.** Traduza o que vier da tarefa do Jira; nome de tela ou de regra que só existe em português pode ficar entre aspas.
- **Summary:** o que o PR entrega para o usuário, em uma ou duas frases, e o link da tarefa.
- **What changed:** um item por área ou componente, com os arquivos principais. Agrupe arquivos da mesma mudança. Diga também o que ficou de fora e alguém poderia esperar ver aqui.
- **Why it changed:** a necessidade, tirada da tarefa, e a tabela RN/AC → onde no código → teste. RN/AC que não está no diff entra como "not in this PR" com o motivo (outra tarefa, fora de escopo, pendente), sem falar do PR nem do código dessa outra tarefa. Se não souber o motivo, escreva "reason not recorded" e avise na conversa.
- **Tests / Test Plan:**
  - testes unitários adicionados ou alterados no diff, e a lógica nova que ficou sem teste (avise na conversa: a dev-code-review vai apontar a falta);
  - rode os testes desses arquivos quando o comando do projeto for claro (`package.json`, `pytest`, `go test`) e rápido; escreva o resultado real. Sem rodar, escreva "not run" e o comando.
  - Sem plano de teste manual: a seção traz só os testes unitários.
- **Evidence:** link do Figma da tarefa (com `node-id`), onde ver a tela (`--tela` ou ambiente), e "screenshots and videos attached to <KEY>". Sem link do Figma na tarefa, escreva "Figma: no link in the task".

**Nunca** entra no texto: código, arquivo, commit, branch ou número de outro PR; veredito, apontamento de review, imagem embutida, caminho de pasta local, segredo ou URL interna com token.

## Passo 4 · Entregar

1. Salve em um arquivo temporário (`pr-<KEY ou branch>.md`, fora do repositório) e mostre o título e o texto, com um resumo no idioma de quem pediu: o que entrou, o que ficou "fora deste PR" e o que não foi possível conferir.
2. Com `--post` e confirmação:
   - com `gh`: se já existe PR da branch (`gh pr view --json number`), `gh pr edit <N> --title "<título>" --body-file <arquivo>`; se não, `git push -u origin <branch>` (só se a branch ainda não estiver no remoto e a pessoa confirmar) e `gh pr create --base <base> --title "<título>" --body-file <arquivo>`;
   - sem `gh`: entregue o texto e o link para abrir o PR no navegador, `https://github.com/<org>/<repo>/compare/<base>...<branch>?expand=1`, e diga que não publicou.
3. Não crie, comente nem mova tarefa no Jira sem o usuário pedir.
