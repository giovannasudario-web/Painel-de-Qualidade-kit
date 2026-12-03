# Painel de Qualidade agnóstico: o que já existe e o que falta

**Objetivo:** qualquer QA monta o painel do próprio time a partir do Jira, sem mexer no código. O Qase, a automação e o Git entram como fontes opcionais. Além disso, o painel do NAIA e do Caramelândia passa a ser só mais uma configuração deste kit, e não uma cópia separada.

## Como chegamos aqui

O painel nasceu para dois projetos do time (NAIA e Caramelândia). Projetos, endereços, pessoas e regras do fluxo estavam escritos direto no código. O kit tirou tudo isso do código e levou para três arquivos de configuração, que o QA preenche:

| Arquivo | O que guarda |
|---|---|
| `painel.config.json` | site do Jira, projetos, módulos de cada projeto, login, áreas, automação |
| `regras.json` | decisões de QA por projeto: itens fora do Qase, versões, prazo do dev, status que contam como pronto |
| `repos.json` | esteira de deploy: repositórios e branches de ambiente |

**Validação:** montamos o painel do NAIA e do Caramelândia pelo kit, com os dados reais, e comparamos com o painel atual, área por área, nas 32 telas (as 3 versões do NAIA e o Caramelândia).

- Nenhum número mudou e não houve erro de JavaScript.
- As diferenças que sobraram são de texto, todas intencionais:
  - o texto deixou de citar o Edge e os nomes do time;
  - a frase da versão nova trocou o "no NAIA-2" por "em NAIA-2";
  - uma área desligada no projeto leva para a Visão geral, em vez de mostrar um cartão vazio.

## O que já está agnóstico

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
  - Os feriados vêm da configuração. Sem ela, valem os nacionais de 2026 e 2027.
- **Fluxo pelas subtarefas:** a história está na sprint, em andamento ou pronta conforme as subtarefas.
- **Automação:** um conversor lê o relatório JSON padrão do Playwright e liga cada teste ao Jira e ao Qase por tag, anotação ou título. Cada *project* do Playwright vira um perfil.
- **Privacidade:** o build troca e-mails fora dos domínios permitidos por um rótulo antes de montar o painel.
- **Publicação:** o login pelo Google aceita o domínio da configuração. Sem domínio, ninguém entra.
- **Comandos:**
  - `iniciar.py` faz as perguntas e grava a configuração.
  - `atualizar.py` coleta e monta.
  - `publicar.py` publica na Vercel.
  - `build.py --exemplo` mostra o painel com dados fictícios.

## O que falta

### Prioridade 1: o nosso painel usar o kit (fonte única)

Hoje existem duas cópias do template: a do nosso painel e a do kit. Em dois dias, duas mudanças no nosso painel tiveram de ser portadas à mão para o kit:

- o cartão da sprint no NAIA com o fluxo pelas subtarefas;
- a máscara de e-mail pessoal.

Enquanto as duas cópias existirem, toda melhoria precisa ser feita duas vezes.

| # | Item | Situação | Esforço |
|---|---|---|---|
| 1 | **Migrar o painel do NAIA/Caramelândia para o kit:** o repositório do time passa a usar o kit, com a nossa configuração | A configuração já foi escrita e validada na comparação. Falta trocar o `publicar.ps1` e apontar a coleta para `dados/` | 1 dia |
| 2 | **Executor local como módulo opcional:** rodar os testes pelo painel, confirmar a causa de cada problema e marcar o pair testing localmente (`painel-server.mjs`) | Existe só no `automacao-caramelandia`. No kit, a automação é só leitura | 2 a 3 dias |
| 3 | **Texto dos critérios na cobertura por tarefa** | O kit mostra "AC03 da ABC-12". O nosso fluxo lê o texto da RN e do AC na descrição do Jira. Falta trazer esse leitor (descrição em ADF → lista de RN e AC) | 1 dia |
| 4 | **Autoria dos testes** (quem escreveu e quando, por `git blame`) | Existe no nosso fluxo. O conversor do Playwright ainda não preenche | meio dia |
| 5 | **Manual de Qualidade e testes de layout × Figma** como módulos documentados | Os dois funcionam no kit se os arquivos existirem, mas não há passo a passo nem gerador (`manual.py`, suíte `testes-layout/`) | 1 dia |
| 6 | **Grupos de blocos de teste configuráveis** | O kit ainda separa "Power BI" pelo prefixo `pbi` do arquivo, uma regra do Caramelândia. Isso deve virar `automacao.grupos` na configuração | meio dia |

### Prioridade 2: outros times usarem sem ajuda

| # | Item | Por quê |
|---|---|---|
| 7 | **Testes automáticos do kit** (portar `testar-proxy.mjs`, `testar-jira.mjs` e `testar_git.py`) e uma GitHub Action que monta o exemplo e roda os testes a cada PR | Hoje a verificação é manual, com o navegador e a comparação |
| 8 | **Atualização agendada** (GitHub Action com os tokens nos secrets do repositório do time) | Sem ela, alguém precisa rodar `atualizar.py` |
| 9 | **Jira Server / Data Center** | O kit usa a API do Jira Cloud (v3). Instâncias locais usam a v2 e outro login |
| 10 | **Login Microsoft (Entra ID)**, além do Google | Útil para times cujo e-mail de trabalho é Microsoft |
| 11 | **Interface em inglês** | A interface e os textos do painel estão só em português |
| 12 | **Versões em mais de um projeto** | Hoje só um projeto por painel pode ter o seletor v1 × v2 |
| 13 | **Geração de casos no Qase** (`qcasos.py`) | Ficou fora do kit e ainda não foi avaliada para outros projetos |

## Decisões em aberto

1. **Migrar o nosso painel para o kit (item 1).** Recomendação: sim, antes de qualquer outro item. É o que acaba com as duas cópias.
2. **Quem mantém o kit:** quem aprova PR e publica versões novas.
3. **Onde o kit mora para quem é de fora do time:** por enquanto, num repositório privado. Abrir o código exige revisar os textos e as skills para tirar qualquer referência interna que sobrou.
