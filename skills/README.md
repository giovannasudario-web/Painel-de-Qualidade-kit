# Skills para o Claude Code

Três skills do fluxo de qualidade. Use quantas quiser, independentes do painel.

| Skill | Para quem | O que faz | Como chamar |
|---|---|---|---|
| `escrita-tarefas-jira` | QA, PO | Escreve ou revisa tarefas do Jira no padrão do time: História de Usuário, Melhoria, Mudança, Bug e Subtask, com RN, AC, cenários Atual × Esperado e pendências | "escreva a US de …", "revise a tarefa ABC-12" |
| `dev-code-review` | Dev | Code review do PR em quatro etapas (regras do Jira, código, testes unitários, tela × Figma), só como orientação de boa prática, nada bloqueante | `/dev-code-review` na branch do PR |
| `dev-pr-description` | Dev | Escreve a descrição do PR a partir do diff final e da tarefa do Jira (título em inglês com a chave, conteúdo nas 5 seções do template) | `/dev-pr-description` com tudo commitado |

## Instalar

```powershell
powershell -ExecutionPolicy Bypass -File .\skills\instalar.ps1        # Windows
```

```bash
sh skills/instalar.sh                                                  # macOS / Linux
```

As skills são copiadas para `~/.claude/skills`. Para instalar só uma, passe o nome: `instalar.ps1 dev-code-review`.

## O que elas usam

- **Jira:** o conector Atlassian do Claude, para ler a tarefa (RN, AC e link do Figma).
- **Figma:** o MCP do Figma, para comparar a tela com o frame (só na `dev-code-review`).
- **GitHub:** o `gh` é opcional. Sem ele, a skill mostra o texto para você colar no PR.

## Adapte ao seu time

- **Exemplos:** os exemplos usam a chave fictícia `ABC-123`. As regras de visualização por perfil e a branch de integração devem ser escritas no `SKILL.md` com as do seu projeto.
- **Escrita de tarefas:** o padrão (quantidade de RN/AC, DoR/DoD só na US, cenários só em Melhoria, Mudança e Bug) é o do nosso time de QA. Ajuste a seção "Regras de escrita" se o seu for diferente.
