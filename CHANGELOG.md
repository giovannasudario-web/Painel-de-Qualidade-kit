# Versões

## v1.1.2 · 11/12/2026

- A abertura do `iniciar.py` deixa claro que tudo é opcional (antes sugeria que o Jira era obrigatório).
- A coleta do Qase só fala de chaves do Jira quando o Jira está ligado.

## v1.1.1 · 11/12/2026

Correções achadas num teste do zero, como usuário novo.

- A tela inicial funciona no Python 3.10 e 3.11, como o README promete (antes usava um recurso do 3.12).
- Token do Qase recusado: o `iniciar.py` avisa e oferece digitar de novo, como já fazia no Jira.
- Sem `.env`, o aviso cita só as variáveis das ferramentas ligadas; cancelar depois de gravar a configuração não diz mais que nada foi gravado.
- O painel abre na primeira área com dados: um Qase ligado e ainda sem coleta não esconde os testes que já chegaram.

## v1.1.0 · 09/12/2026

Quem clona recebe o painel vazio e liga só as ferramentas que o time usa.

- O repositório não traz mais dados de exemplo: quem clona recebe o painel vazio, com o passo a passo e o próximo comando, e insere os dados do próprio time. Os dados fictícios viraram ferramenta de quem mantém o kit (`py exemplo/gerar_exemplo.py`, fora do Git).
- **Todas as ferramentas são opcionais**, o Jira inclusive: o `iniciar.py` começa mostrando o que cada uma acrescenta e segue só os passos do que a pessoa escolher. Sem o Jira, os projetos são cadastrados à mão e o painel abre na primeira área com dados (o Qase mostra todos os casos e os defeitos do próprio Qase).
- Tela inicial nova: arte com o painel e as quatro ferramentas, o estado de cada uma (com dados, ligada, opcional), o que acrescenta, do que precisa e o comando para ligar.
- `publicar.py` não publica o painel enquanto não houver dados do time.
- `verificar.py` avisa quando o painel montado ainda é o vazio ou o de exemplo.
- Um time que só usa testes automatizados chega ao painel sem nenhum token: o `verificar.py` aponta o `atualizar.py --automacao` e a cobertura vira "Cobertura por tarefa", sem rótulos do Jira.
- Vídeo atualizado com a tela inicial e a configuração guiada que começa pela escolha das ferramentas.
- Textos genéricos na análise de deploy e na escrita de tarefas; `build.py` escreve em UTF-8 no terminal do Windows; a saída do `atualizar.py` sai na ordem das etapas.

## v1.0.0 · 03/12/2026

Primeira versão do kit do Painel de Qualidade: qualquer time de QA monta o próprio painel a partir do Jira, sem mexer no código.

**Painel**
- Visão geral, itens, fluxo de entrega e cartão da sprint (prazo do dev, prontos para teste, previsão no ritmo das últimas sprints).
- Pair testing opcional por projeto, com o pacote da sprint e a data sugerida para cada história.
- Qase (opcional): cobertura por épico, histórias sem casos, execuções e casos que falharam ou nunca rodaram.
- Testes automatizados (opcional): o relatório JSON do Playwright vira blocos de teste, problemas agrupados e cobertura por critério de aceite do Jira.
- Análise de deploy (opcional): em que ambiente está o código de cada tarefa, pela chave do Jira nos commits e nas branches.
- Seletor de versões (v1 × v2) para um projeto que recomeçou.
- Publicação na Vercel com login pelo Google, restrito ao domínio do time.

**Funciona com o Jira de qualquer time**
- Jira em português ou inglês: tipos pela hierarquia, campo de sprint descoberto pela API, prioridades e status de "pronto" sem nome fixo.
- E-mails fora dos domínios permitidos são mascarados antes de montar o painel.

**Começar**
- `py iniciar.py`: configuração guiada em seis passos (Jira, Qase, fluxo do time, Git, automação, publicação), testando cada acesso.
- `py verificar.py`: diagnóstico de cada fonte, com o comando que resolve cada pendência.
- `py atualizar.py`: coleta e monta o painel. `py publicar.py`: publica com login.
- `py painel-fonte/build.py --exemplo`: painel com dados fictícios, para conhecer antes de configurar.

**Junto com o kit**
- Skills do Claude Code: escrita de tarefas do Jira, code review e descrição de PR (`skills/`).
- Vídeo explicativo de 2 minutos, anexado à Release (fora do repositório, para o clone ficar leve).
- O que já está pronto e o que falta (`docs/ANALISE.md`).
