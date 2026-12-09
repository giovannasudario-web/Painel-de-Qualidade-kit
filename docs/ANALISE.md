# Painel de Qualidade · kit: o que já existe e o que falta

**Objetivo:** qualquer QA monta o painel do próprio time a partir do Jira, sem mexer no código. O Qase, a automação e o Git entram como fontes opcionais.

## Como funciona

Tudo o que é de um time fica em três arquivos de configuração, que o QA preenche. O código é o mesmo para todos.

| Arquivo | O que guarda |
|---|---|
| `painel.config.json` | site do Jira, projetos, módulos de cada projeto, login, áreas, automação |
| `regras.json` | decisões de QA por projeto: itens fora do Qase, versões, prazo do dev, status que contam como pronto |
| `repos.json` | esteira de deploy: repositórios e branches de ambiente |

**Validação:**

- O kit foi montado com dados reais de dois projetos em produção e comparado, área por área, com o painel de onde ele nasceu. Os números ficaram iguais nas 32 telas, sem erro de JavaScript.
- Dados fictícios gerados por `py exemplo/gerar_exemplo.py` passam por todo o fluxo de coleta, com um Jira em inglês. Eles nunca vão para o repositório: quem clona recebe o painel vazio.

## O que já está pronto

- **Projetos e módulos:**
  - Projetos, nomes, endereço (`#slug/área`) e o código no Qase vêm da configuração.
  - Os módulos (`sprint`, `automacao`, `versoes`, `layout`) são ligados por projeto.
  - Uma área sem dado no projeto sai do menu.
- **Jira em qualquer idioma:**
  - O tipo do item é reconhecido pelo nível na hierarquia. Épico é 1 e subtarefa é -1, então não depende do nome.
  - O campo de sprint é descoberto pela API.
  - As prioridades traduzidas ou de outros esquemas (Alta, Critical, Major…) viram o equivalente.
- **Regras do fluxo sem nome de status:**
  - "Pronto para teste" é a categoria Concluído do Jira. Status intermediários de QA (ex.: "Em Teste") entram por `prontoParaTeste`.
  - "Fechado" vem de `fechado`.
  - Os feriados vêm da configuração. Sem ela, valem os nacionais do Brasil de 2026 e 2027.
- **Fluxo pelas subtarefas:** a história está na sprint, em andamento ou pronta conforme as subtarefas.
- **Automação:** um conversor lê o relatório JSON padrão do Playwright e liga cada teste ao Jira e ao Qase por tag, anotação ou título. Cada *project* do Playwright vira um perfil.
- **Privacidade:** o build troca e-mails fora dos domínios permitidos por um rótulo antes de montar o painel.
- **Publicação:** o login pelo Google aceita o domínio da configuração. Sem domínio, ninguém entra.
- **Comandos:**
  - `iniciar.py` faz as perguntas e grava a configuração.
  - `atualizar.py` coleta e monta.
  - `publicar.py` publica na Vercel.
  - Antes da configuração e da primeira coleta, o painel abre vazio, com o passo a passo e o próximo comando.
- **Tudo opcional, o Jira inclusive:** o `iniciar.py` começa pela escolha das ferramentas e segue só os passos do que a pessoa ligar. O painel mostra só as áreas das ferramentas ligadas e funciona até sem o Jira.
- **Tela inicial:** antes dos dados, o painel mostra uma arte com o painel e as quatro ferramentas, o estado de cada uma, o que acrescenta, do que precisa e o próximo comando.
- **Skills do Claude Code** (`skills/`): escrita de tarefas do Jira, code review e descrição de PR, com instaladores.

## O que falta

### Prioridade 1: completar as áreas que já existem

| # | Item | Situação | Esforço |
|---|---|---|---|
| 1 | **Texto dos critérios na cobertura por tarefa** | A tela mostra "AC03 da ABC-12". Falta ler o texto de cada RN e AC na descrição do Jira (formato ADF) e mostrar junto | 1 dia |
| 2 | **Rodar os testes pelo painel** (executor local): escolher o bloco e o perfil, ver o progresso ao vivo, confirmar a causa de cada problema | Hoje a área de automação é só leitura: mostra a última execução convertida | 2 a 3 dias |
| 3 | **Autoria dos testes** (quem escreveu e quando, por `git blame`) | A tela já tem o filtro por autor, mas o conversor do Playwright ainda não preenche | meio dia |
| 4 | **Grupos de blocos de teste configuráveis** (ex.: "Site" e "Relatórios") | Hoje há um grupo só, mais uma regra fixa que separa arquivos com prefixo `pbi`. Deve virar `automacao.grupos` na configuração | meio dia |
| 5 | **Manual de Qualidade e testes de layout × Figma** com passo a passo | As duas áreas funcionam quando os arquivos existem, mas não há guia nem gerador no kit | 1 dia |

### Prioridade 2: mais times usarem sem ajuda

| # | Item | Por quê |
|---|---|---|
| 6 | **Testes automáticos do kit** e uma GitHub Action que gera os dados fictícios, monta o painel e roda os testes a cada PR | Hoje a verificação é manual, com o navegador |
| 7 | **Atualização agendada** (GitHub Action com os tokens nos secrets do repositório do time) | Sem ela, alguém precisa rodar `atualizar.py` |
| 8 | **Jira Server / Data Center** | O kit usa a API do Jira Cloud (v3). Instâncias locais usam a v2 e outro login |
| 9 | **Login Microsoft (Entra ID)**, além do Google | Útil para times cujo e-mail de trabalho é Microsoft |
| 10 | **Interface em inglês** | A interface e os textos do painel estão só em português |
| 11 | **Versões em mais de um projeto** | Hoje só um projeto por painel pode ter o seletor v1 × v2 |
| 12 | **Geração de casos no Qase** a partir dos critérios do Jira | Ainda não existe no kit |

## Decisões em aberto

1. **Quem mantém o kit:** quem aprova PR e publica versões novas.
2. **Para quem abrir:** por enquanto o repositório é privado. Antes de convidar gente de fora, vale uma revisão final dos textos e das skills.
