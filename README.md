# Painel de Qualidade · kit

Painel de QA montado a partir do **Jira**, com **Qase**, **testes automatizados (Playwright)** e **esteira de deploy (Git)** como fontes opcionais. O resultado é um único arquivo HTML. Você pode abrir esse arquivo no navegador ou publicá-lo com login pelo Google, restrito ao domínio da sua empresa.

Tudo o que é do seu time fica em três arquivos JSON na raiz do kit. O código não precisa ser mexido.

## Vídeo: como funciona, em 2 minutos

<!-- PLAYER: o vídeo enviado pelo editor do GitHub (arrastar o .mp4 aqui) aparece com player nesta linha. -->

[![Prévia do vídeo: abertura, diagrama de como funciona e a Visão geral do painel. Clique para assistir ao vídeo completo.](docs/video-previa.gif)](docs/kit-painel-qualidade.mp4)

**[▶ Assistir ao vídeo completo, com narração (1min56)](docs/kit-painel-qualidade.mp4)**

**Antes de começar:**
- **Skills do Claude Code** para escrever tarefas do Jira, fazer code review e escrever a descrição do PR: [skills/](skills/README.md). Elas funcionam sem o painel.
- **O que já está pronto e o que falta:** [docs/ANALISE.md](docs/ANALISE.md)

## Começar em 5 minutos

Você precisa de Python 3.10 ou mais novo. Node.js só é necessário para publicar.

```bash
py painel-fonte/build.py --exemplo   # 1. painel com dados fictícios, para conhecer
py iniciar.py                        # 2. responde 8 perguntas e grava a sua configuração
py atualizar.py                      # 3. coleta o Jira (e o Qase, o Git...) e monta o painel
```

Abra `painel-qualidade.html` no navegador. No macOS ou Linux, use `python3` no lugar de `py`.

### Credenciais

Elas ficam só no ambiente, nunca em arquivo:

| Variável | Para quê | Onde pegar |
|---|---|---|
| `JIRA_EMAIL` | conta Atlassian | o seu e-mail do Jira |
| `JIRA_TOKEN` | token da API | id.atlassian.com → Gerenciar conta → Segurança → Tokens de API |
| `QT` | token do Qase (opcional) | Qase → Workspace settings → API tokens |

No PowerShell:

```powershell
$env:JIRA_EMAIL = "voce@empresa.com"
$env:JIRA_TOKEN = "..."
```

No bash:

```bash
export JIRA_EMAIL=voce@empresa.com JIRA_TOKEN=...
```

## O que o painel mostra

| Área | Fonte | Liga como |
|---|---|---|
| Visão geral, Itens, Fluxo de entrega | Jira | sempre |
| Cartão da sprint (prazo do dev, pair testing) | Jira | módulo `sprint` no projeto |
| Testes no Qase (cobertura, lacunas, execuções) | Qase | `qase.ativo` e `qase` no projeto |
| Testes automatizados (blocos, problemas, cobertura por AC) | relatório do Playwright | módulo `automacao` no projeto |
| Seletor de versão v1 × v2 | Jira + `regras.json` | módulo `versoes` no projeto |
| Análise de deploy (em que ambiente está cada tarefa) | Git | `repos.json` |
| Escrita de tarefas (skill para o Claude e modelos de US, bug...) | texto no template | `areas.tarefas` |

Uma área sem dado no projeto escolhido sai do menu. Por exemplo, um projeto sem Qase não mostra a área do Qase.

## O `painel.config.json`

O `iniciar.py` cria este arquivo. Há um exemplo completo em `exemplo/painel.config.json`.

```jsonc
{
  "titulo": "Painel de Qualidade",
  "organizacao": "Sua empresa",                 // aparece no topo e na tela de login
  "jira": {
    "site": "suaempresa.atlassian.net",
    "tipos": {                                  // nomes que o seu Jira usa (qualquer idioma)
      "historia": ["Story", "História"],
      "bug": ["Bug"]
    }
  },
  "qase":   { "ativo": true },
  "github": { "org": "https://github.com/suaempresa" },   // links da área de deploy
  "login":  {
    "dominio": "suaempresa.com.br",            // quem pode entrar no painel publicado
    "qa": ["qa@suaempresa.com.br"]             // quem marca pair testing e falso positivo
  },
  "projetos": [
    {
      "chave": "ABC",                          // chave do projeto no Jira
      "nome": "Portal",
      "descricao": "Site do cliente",
      "slug": "portal",                        // endereço: painel.html#portal/qase
      "qase": "ABC",                           // código no Qase; false = projeto sem Qase
      "modulos": ["sprint", "automacao"]       // sprint | automacao | versoes | layout
    }
  ],
  "areas": { "tarefas": true, "manual": false, "codereview": false },
  "feriados": ["2026-12-25", "2027-01-01"],    // opcional; sem a lista, valem os nacionais do Brasil
  "privacidade": { "dominiosPermitidos": ["clientedeteste.com"] },  // e-mails que podem aparecer no painel
  "automacao": {
    "grupo": "Portal",                         // nome do sistema testado
    "perfis": ["Cliente", "Admin"],            // ordem dos perfis (= projects do Playwright)
    "secoes": [                                // opcional: nome e descrição de cada arquivo de teste
      { "arquivo": "01-login.spec.ts", "id": "login", "nome": "Login", "desc": "Entrada e saída" }
    ]
  }
}
```

**Épico e subtarefa** são reconhecidos pelo nível na hierarquia do Jira, em qualquer idioma. Os nomes só precisam ser informados para história e bug. O **campo de sprint** é descoberto sozinho, pela API. As **prioridades** traduzidas ou de outros esquemas (Alta, Critical, Major…) viram o equivalente do Jira Cloud.

**Privacidade:** e-mails que não são do domínio do login, nem da QA, nem de `privacidade.dominiosPermitidos` viram "e-mail pessoal de teste" no painel. Isso evita que o e-mail pessoal de quem testou apareça nos resultados.

### `regras.json`: decisões de QA

Fica por projeto e tem exemplo em `exemplo/regras.json`:

- **`prontoParaTeste`:** status que contam como "pronto para teste" além da categoria Concluído do Jira (ex.: `["Em Teste", "Code Review"]`). O cartão da sprint e o pair testing usam esse "pronto".
- **`fechado`:** status em que a história já não pede pair testing. Sem a lista, valem `Fechada`, `Fechado` e `Closed`.

- **`epicos` / `historias` / `porque`:** itens que, por decisão da QA, não recebem casos no Qase. Eles saem do indicador de lacunas e a tela mostra o motivo.
- **`limiteDev.dias`:** quantos dias úteis do fim da sprint ficam com a QA. O cartão da sprint usa esse número para calcular o prazo do dev.
- **`versoes`:** só no projeto com o módulo `versoes`. Um item é da v2 quando o épico dele foi criado a partir de `desde`. `nome` é como a versão nova aparece nos textos (ex.: "App 2.0").

### `repos.json`: esteira de deploy

Lista os repositórios e as branches que são ambiente, na ordem do dev até o cliente. O `coleta_git.py` faz um espelho leve de cada repositório (só os commits) e procura as chaves do Jira nos commits e nos nomes de branch. Ele usa o Git que já está configurado na sua máquina.

## Testes automatizados

```bash
npx playwright test --reporter=json > resultados.json
py atualizar.py --automacao resultados.json
```

Cada teste se liga a um critério do Jira de uma destas formas:

```ts
test('exporta em CSV', { tag: ['@ABC-12:AC03', '@qase-118'] }, async ({ page }) => { ... });
// ou, no título:
test('ABC-12:AC03 exporta em CSV', ...)
// ou por anotação:
test('exporta', { annotation: [{ type: 'jira', description: 'ABC-12:AC03' }, { type: 'qase', description: '118' }] }, ...)
```

- Sem o `:AC03`, o teste conta para a tarefa inteira.
- Cada *project* do Playwright vira um **perfil** (ex.: um project por tipo de usuário).
- A tag `@ia` marca testes de resposta de IA. Esses testes vão para "a classificar" antes de virar bug.

## Publicar com login

Esta parte é opcional. Ela é feita uma vez e depois é só rodar `py publicar.py`.

1. **Google Cloud → APIs e serviços → Credenciais → Criar ID do cliente OAuth** (aplicativo da Web). Em *URIs de redirecionamento autorizados*, coloque `https://SEU-PAINEL.vercel.app/auth/retorno`.
2. **Vercel:**
   - `npx vercel login`
   - `npx vercel link` (na pasta do kit; cria o projeto)
3. **Variáveis do projeto na Vercel** (Settings → Environment Variables):
   - `GOOGLE_CLIENT_ID` e `GOOGLE_CLIENT_SECRET` (passo 1)
   - `SESSION_SECRET`: um texto aleatório longo
   - `PAINEL_URL`: o endereço oficial, sem barra no fim
   - Opcional: `JIRA_EMAIL` e `JIRA_TOKEN` ligam o botão "Atualizar o Jira" no painel publicado.
   - Opcional: em Storage → Blob, crie uma store. Ela guarda o pair testing marcado pelo painel.
4. Rode `py publicar.py`.

Só entra quem tiver e-mail `@login.dominio`. Sem domínio configurado, ninguém entra. Sobem apenas o HTML, o `proxy.js` (que faz o login), o `vercel.json` e o `package.json`. Os dados brutos e os scripts ficam na sua máquina.

> O painel carrega nomes de pessoas, histórias e bugs em aberto. **Não publique sem o login.** Para usar só localmente, abra o HTML direto.

## Estrutura

```text
iniciar.py            configuração inicial (perguntas)
atualizar.py          coleta tudo o que estiver configurado e monta
publicar.py           monta e publica na Vercel
painel-fonte/
  template.html       o painel (HTML, CSS e JS num arquivo só)
  build.py            injeta configuração e dados no template
  config.py           lê o painel.config.json; regras de tipo do Jira
  coleta_jira.py      Jira → dados/jira/   ·  consol.py + prep.py → dados/data.json
  qfetch.py, qprep.py Qase → dados/qase.json
  coleta_git.py       Git → dados/git.json
  playwright_para_auto.py   relatório do Playwright → dados/auto.json
  proxy.base.js       login (Google) e rotas da publicação; o build gera o proxy.js
exemplo/              configuração e dados fictícios; gerar_exemplo.py refaz tudo
skills/               skills do Claude Code (escrita de tarefas, code review, descrição de PR)
docs/                 vídeo explicativo e a análise do que falta
video/                fonte do vídeo (Remotion): captura.cjs → narracao.mjs → npm run render
dados/                o que os coletores gravam (fora do Git)
```

Os arquivos `painel.config.json`, `regras.json`, `repos.json` e a pasta `dados/` ficam no `.gitignore`. Se você versionar a sua instância num repositório **privado** do time, tire essas linhas.

## Limites conhecidos

A lista completa, com prioridade e esforço, está em [docs/ANALISE.md](docs/ANALISE.md).

- Só um projeto por painel pode ter o módulo `versoes`.
- A área de testes de layout × Figma (`layout`) espera o `dados/layout.json` gerado por uma suíte própria. Ela fica desligada até existir.
- A área de automação mostra a última execução convertida. Rodar os testes pelo painel exige um executor local, que não faz parte do kit.
- O texto da skill de escrita de tarefas está no `template.html` (procure por `tfSkillFonte`). Adapte ao seu time.
