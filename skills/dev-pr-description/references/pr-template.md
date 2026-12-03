# Modelo da descrição do PR

Regras:
- **Tudo em inglês:** título, títulos das seções e todo o conteúdo. Mesmo idioma do `.github/pull_request_template.md`. A conversa com quem pediu segue no idioma dessa pessoa.
- **Título** com a chave da tarefa na frente e o tipo da mudança: `[ABC-95] feat: add store filter to Smart Insights page`. Verbo no imperativo, em minúscula, sem ponto final.
- Só as seções Summary, What changed, Why it changed, Tests / Test Plan, Evidence, nesta ordem.
- Nomes de código ficam como no código: arquivos, rotas, funções, `data-testid`, comandos. Nome de tela ou de regra que só existe em português (ex.: "Insights Inteligentes") pode ficar como está, entre aspas.
- Sem veredito e sem apontamento de review: o retorno da `dev-code-review` é um comentário à parte e não entra na descrição.
- Só o que este PR muda: nada de código, arquivo, commit, branch ou número de outro PR. RN/AC de fora aponta a tarefa do Jira, não o PR.
- Frases curtas, voz ativa, sem adjetivo vago ("improved", "cleaned up" sem dizer o quê).
- Referências como `path/file.ts:42`. Links completos para Jira e Figma (com `node-id`).
- Nenhuma imagem embutida e nenhum caminho de pasta local. Prints e vídeos ficam anexados no Jira.
- Resultado de teste só se ele rodou de verdade; senão, "not run" e o comando.

---

**Title:** `[<KEY-123>] <type>: <what the PR delivers>`

```markdown
## Summary

<One or two sentences: what this PR delivers for the user.>

**Jira:** [KEY-123](https://<seu-site>.atlassian.net/browse/KEY-123) · <task title>

## What changed

- **<Area/component>:** <change in one line> (`path/file.ts`, `path/other.ts`)
- **<Area/component>:** <change in one line> (`path/file.ts`)
- **Not in this PR:** <what someone might expect here and is not in the diff, with the Jira task; never another PR>

## Why it changed

<The problem or business need, in one paragraph, taken from the task.>

| Rule / AC | Requirement (short) | Where in code | Test |
|---|---|---|---|
| RN01 | <rule> | `path/file.ts:40` | `spec/x.spec.ts` |
| AC02 | <criterion> | `path/file.ts:88` | manual |
| AC03 | <criterion> | not in this PR | — (<reason, e.g. KEY-124>) |

## Tests / Test Plan

**Unit tests:**
- `path/to.test.ts` — <what it covers> — <passed / failed>
- Run: `<command>` → <result | not run: reason>

**Not covered:** <logic or AC with no unit test, and why: Power BI, pending>.

## Evidence

- **Figma:** [<frame name>](https://www.figma.com/design/<fileKey>/?node-id=<id>) (link from the task) | no link in the task
- **Screen:** <environment URL> | screenshots attached to the task
- **Screenshots and videos:** attached to [KEY-123](https://<seu-site>.atlassian.net/browse/KEY-123) (not stored in the repository).
```
