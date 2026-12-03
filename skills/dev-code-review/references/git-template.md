# Modelo do retorno no PR (em português)

Regras:
- **O comentário no PR é só o tratamento do retorno da review.** O review completo (resumo, pontos da review, tabelas, fontes que faltaram, o que está bom) fica na conversa de quem revisou.
- **Sem achado, nada vai para o PR.** Só comenta quando há `issue`, `suggestion`, `todo`, `nitpick`, `question` ou conflito com a base.
- **Não é o template do PR.** Summary, What changed, Why it changed, Tests / Test Plan e Evidence são só da descrição do PR (`/dev-pr-description`, em inglês).
- **Duas partes:**
  - **um comentário na linha de cada erro**, preso à linha do diff: Motivo, Problema, Solução e Evidência. O GitHub mostra o arquivo e as linhas acima do comentário, e isso é o código em evidência;
  - **um comentário geral curto**: a linha de contagem, o conflito com a base (se houver) e, inteiros, os achados sem linha no diff. Parte sem item não aparece.
- **Motivo:** a regra (RN/AC) ou a boa prática que pede outra coisa, e por que importa.
- **Problema:** o que o código faz de errado, com cenário (entrada → resultado errado).
- **Solução:** como corrigir. Quando a correção cabe nas linhas comentadas, um bloco ` ```suggestion ` com o código corrigido, que o autor aplica com um clique.
- **Código em evidência:** no comentário de linha, as próprias linhas comentadas (use `start_line` e `line` para pegar o trecho todo). Em achado sem linha no diff, diga onde deveria estar (arquivo e função).
- **Evidência:** saída do teste, linha do de/para com o Figma, link do print no Jira. Só se houver: sem evidência, a linha sai.
- Cada achado diz de que etapa veio (`jira`, `código`, `teste`, `figma`, `segurança`, `conflito`). Sem veredito: publicado como `COMMENT`, nunca como aprovação ou pedido de mudança.
- Linha contada na versão nova do arquivo (`side: RIGHT`) e dentro do diff do PR. Linha fora do diff não aceita comentário: o achado vai para o comentário geral.
- Frases curtas, voz ativa. Nomes de código como estão no código. Links completos para Jira e Figma (com `node-id`).
- Nenhuma imagem embutida e nenhum caminho de pasta local. Prints e vídeos ficam anexados no Jira.
- No conflito, fale só do que a base mudou. Não cite outro PR, autor nem número.

---

## Comentário geral (curto)

```markdown
**Review:** <N> problemas · <N> sugestões e melhorias · <N> ajustes. Detalhes nos comentários das linhas.

**Conflito com a base** <só se houver>
- **issue (conflito)** · `caminho/arquivo.ts` — mudou dos dois lados e não entra sem conflito. Solução: atualizar a branch com a `<base>`, resolver o arquivo e rodar os testes de novo.

**Sem linha no diff** <só se houver>
- **issue (jira)** · AC02
  - **Motivo:** <o que o AC pede>.
  - **Problema:** <o que falta>.
  - **Solução:** <onde e como implementar: arquivo e função>.
  - **Evidência:** <print anexado na KEY-123> <só se houver>
```

## Comentário na linha do erro

Um por achado com linha no diff. Na conversa, cada um vem com o cabeçalho e o trecho; no GitHub, o cabeçalho e o trecho são a própria linha comentada.

````markdown
**Comentário na linha** `src/StoreFilter.tsx:33-34`
```ts
33 | const lojas = await api.get('/insights');
34 | return lojas.filter(l => l.id === lojaSelecionada);
```

**issue (segurança)**

**Motivo:** RN04 — o Gestor só vê a própria loja. Filtro de permissão que fica só na tela é contornado por quem chama a API.

**Problema:** a API devolve as 3 lojas e o filtro roda só no navegador. Cenário: um Gestor chama `GET /insights` → a resposta traz as 3 lojas.

**Solução:** filtrar por perfil na API, a partir do usuário da sessão, e deixar a tela só exibir o que veio:
```suggestion
const lojas = await api.get('/insights'); // a API já devolve só as lojas do perfil
return lojas;
```

**Evidência:** `npm test -- StoreFilter` → o teste "RN04 · Gestor recebe só a própria loja" falha (recebe 3 lojas, esperado 1).
````

## Publicar (só com `--post`, confirmação e pelo menos um achado)

Nada é gravado em arquivo: o JSON vai direto pela entrada padrão do `gh`.

```json
{
  "commit_id": "<sha do head do PR>",
  "event": "COMMENT",
  "body": "<comentário geral curto>",
  "comments": [
    { "path": "src/StoreFilter.tsx", "start_line": 33, "line": 34, "side": "RIGHT", "body": "<comentário da linha, sem o cabeçalho e sem o trecho>" }
  ]
}
```

Comando: `gh api --method POST repos/{owner}/{repo}/pulls/<N>/reviews --input -`, recebendo o JSON acima pela entrada padrão. Comentário de uma linha só: sem `start_line`.
