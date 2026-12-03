# Checklist de code review (padrão de mercado)

Base: Google Engineering Practices ("What to look for in a code review"), OWASP Top 10 e Conventional Comments. Passe por todos os blocos; registre só o que tiver cenário concreto.

## 1. Design
- A mudança está no lugar certo (camada, módulo)? Duplica algo que já existe no projeto?
- Acopla front e back de forma que dificulta mudar um sem o outro?
- Resolve o problema da tarefa ou um problema maior que ninguém pediu (over-engineering)?

## 2. Funcionalidade / correção
- Casos de borda: lista vazia, `null`/`undefined`, zero, data no limite do período, fuso horário, paginação no último item.
- Fluxos de erro: requisição falha, timeout, resposta inesperada. O usuário vê mensagem ou tela quebrada?
- Concorrência: cliques duplos, requisições em paralelo, condição de corrida em estado.
- Persona e permissão: o filtro por loja/perfil é aplicado **no backend**, não só escondido na tela.
- Cálculos e agregações batem com a RN (somatório, média, comparação com período anterior).

## 3. Segurança (OWASP)
- Segredos, tokens ou URLs internas no código ou no diff de `.env`.
- Entrada do usuário sem validação; SQL/NoSQL montado por concatenação; HTML sem escape (XSS).
- Autorização ausente em rota nova; IDOR (trocar o id na URL e ver dado de outra loja).
- Dados pessoais em log.

## 4. Desempenho
- Consulta dentro de loop (N+1); falta de índice em filtro novo; payload grande sem paginação.
- Re-render desnecessário, efeito sem dependências corretas, requisição repetida a cada render.

## 5. Complexidade e legibilidade
- Funções longas ou com muitos níveis de `if`; nomes que não dizem o que a coisa é.
- Código morto, `console.log`, TODO sem tarefa.
- Comentário explica o "porquê", não repete o "o quê".
- Estilo: segue o padrão do repositório (lint/formatter). Estilo puro é `nitpick`.

## 6. Testes
- Testes unitários: etapa própria, ver o Passo 4 do SKILL.md (o que exige teste, rodar a suíte, rótulo). Na auto-revisão, a skill escreve os que faltam e mantém no commit os que passam (Passo 4b).
- Há teste para cada AC alterado? O teste falharia se o código estivesse errado (não é só "renderiza")?
- Teste compara com o dado real/da API, não só "algo visível".
- Testes alterados para passar (assert afrouxado, `skip` novo) → `issue (teste)`, pedindo a explicação.
- `data-testid` nos elementos dos ACs (DoD).

## 7. Acessibilidade e UI
- Rótulo em botão só com ícone, `alt` em imagem, contraste, foco por teclado em modal/menu.
- Estados: carregando, vazio, erro, sem permissão. O Figma costuma ter os quatro.

## 8. Documentação
- README, docs técnicos ou changelog atualizados quando o comportamento muda (DoD).
- Migração de banco ou variável de ambiente nova está descrita no PR.

## 9. Conflito com a base
- A branch entra na base sem conflito de texto? (`git merge-tree --write-tree`, só leitura: Passo 6 do SKILL.md)
- A base mudou, desde a saída da branch, um arquivo que o PR também muda? Função renomeada, contrato da API ou rota podem quebrar sem conflito de texto.
- Quantos commits a base andou: branch muito atrás pede atualizar e rodar os testes de novo antes do merge.

---

## Rótulos (Conventional Comments)

Formato: `**<label> (<decoration>)**` · `arquivo:linha`, com Motivo, Problema (com cenário), Solução, Código em evidência e Evidência, se houver (Passo 8 do SKILL.md). Em português.

| Label | Uso | Parte do retorno |
|---|---|---|
| `praise` | Algo bem feito de verdade | Pontos da review |
| `issue` | Problema concreto no código, tela, regra ou conflito | Problemas |
| `suggestion` | Melhoria proposta, com o "como" | Sugestões e melhorias |
| `question` | Dúvida que pode virar issue (ex.: comportamento sem RN) | Ajustes |
| `nitpick` | Detalhe de gosto/estilo | Ajustes |
| `todo` | Pequena correção (ex.: remover log) | Ajustes |
| `note` | Informação/ressalva (ex.: limitação do Power BI) | Pontos da review |

Decorations de origem: `jira`, `código`, `figma`, `segurança`, `teste`, `conflito`. Esta skill não usa `blocking` nem `non-blocking`: tudo é orientação de boa prática.
Ex.: `**issue (jira)** · src/StoreFilter.tsx:34`, Motivo: AC03 pede o filtro na API; Problema: filtra só no cliente.
