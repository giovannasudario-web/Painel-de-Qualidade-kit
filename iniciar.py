"""Configuração guiada: liga o painel ao SEU Jira, Qase, Git e testes, testando cada acesso.

    py iniciar.py              # mostra tudo o que dá para ligar e segue só o que você escolher
    py iniciar.py --so qase    # refaz só uma parte: fontes | jira | projetos | qase | fluxo | git | automacao | publicacao
    py iniciar.py --sem-rede   # não testa os acessos (útil sem internet)

Grava:
    painel.config.json   projetos, módulos, Qase, login
    repos.json           esteira de deploy (repositórios e branches de ambiente)
    regras.json          decisões de QA por projeto (status de pronto, dias da QA na sprint)
    .env                 tokens do Jira e do Qase, só se você autorizar; fica fora do Git

As credenciais vão apenas para o Jira, o Qase e o Git que você informar.
"""
import base64, getpass, json, os, re, subprocess, sys, urllib.error, urllib.request

RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(RAIZ, 'painel-fonte'))
import config as C  # noqa: E402  (carrega o .env, se existir)

CONFIG = os.path.join(RAIZ, 'painel.config.json')
REPOS = os.path.join(RAIZ, 'repos.json')
REGRAS = os.path.join(RAIZ, 'regras.json')
SECOES = ['fontes', 'jira', 'projetos', 'qase', 'fluxo', 'git', 'automacao', 'publicacao']
PLANO = list(SECOES)   # os passos desta execução, montados depois da escolha das ferramentas
ETAPA = ['']          # passo atual, para o título dizer "Passo X de Y"
QUER = {}             # ferramentas escolhidas no primeiro passo
GRAVADO = [False]     # a configuração já foi para o disco (cancelar depois disso não desfaz nada)
sys.stdout.reconfigure(encoding='utf-8')
ARGS = sys.argv[1:]
SEM_REDE = '--sem-rede' in ARGS


# ---------- conversa ----------

def titulo(n, texto, sub=''):
    n = PLANO.index(ETAPA[0]) + 1 if ETAPA[0] in PLANO else n
    if ETAPA[0] == 'fontes' and len(PLANO) == 1 and '--so' not in ARGS:
        print(f'\n{"=" * 64}\n Primeiro passo · {texto}\n{"=" * 64}')
        if sub:
            print(sub)
        return
    print(f'\n{"=" * 64}\n Passo {n} de {len(PLANO)} · {texto}\n{"=" * 64}')
    if sub:
        print(sub)


def pergunta(texto, padrao=''):
    r = input(f'{texto}{f" [{padrao}]" if padrao else ""}: ').strip()
    return r or padrao


def sim(texto, padrao=True):
    r = input(f'{texto} [{"S/n" if padrao else "s/N"}]: ').strip().lower()
    return padrao if not r else r[0] in 'sy'


def segredo(texto, atual=''):
    """Token: não aparece na tela quando há terminal. Enter mantém o que já existe."""
    dica = ' (Enter mantém o atual)' if atual else ''
    if sys.stdin.isatty():
        r = getpass.getpass(f'{texto}{dica}: ').strip()
    else:
        r = input(f'{texto}{dica}: ').strip()
    return r or atual


def ok(t): print(f'  [ok] {t}')
def falha(t): print(f'  [x]  {t}')
def info(t): print(f'  ..   {t}')


# ---------- acessos ----------

def http_json(url, headers):
    req = urllib.request.Request(url, headers={'Accept': 'application/json', **headers})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def jira_auth(email, token):
    return {'Authorization': 'Basic ' + base64.b64encode(f'{email}:{token}'.encode()).decode()}


def git_branches(url):
    """Branches do repositório, com o Git e as credenciais que já estão na máquina."""
    r = subprocess.run(['git', 'ls-remote', '--heads', url], capture_output=True, text=True,
                       env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'}, timeout=60)
    if r.returncode:
        raise RuntimeError(r.stderr.strip().splitlines()[-1] if r.stderr.strip() else 'sem acesso')
    return [l.split('refs/heads/', 1)[1] for l in r.stdout.splitlines() if 'refs/heads/' in l]


# ---------- passos ----------

FERRAMENTAS = [
    ('jira', 'Jira', 'visão geral, itens, fluxo de entrega, cartão da sprint e pair testing',
     'o site do Jira, seu e-mail e um token de API'),
    ('qase', 'Qase', 'cobertura das histórias por casos, execuções e casos que falharam ou nunca rodaram',
     'um token de API do Qase'),
    ('automacao', 'Testes automatizados', 'blocos de teste, problemas agrupados e cobertura por critério de aceite',
     'o relatório JSON do Playwright'),
    ('git', 'Git (deploy)', 'em que ambiente está o código de cada tarefa',
     'acesso aos repositórios pelo Git da sua máquina'),
]


def passo_fontes(cfg, env, repos):
    titulo(1, 'O que você quer ligar', 'O painel junta até quatro ferramentas. Todas são opcionais: ligue só o que o seu time\n'
           'usa (só o Jira, só o Qase, só os testes...). Dá para ligar o resto depois com py iniciar.py --so <parte>.')
    atual = {'jira': C.usa_jira(cfg) if cfg.get('projetos') else True,
             'qase': (cfg.get('qase') or {}).get('ativo', True) if cfg.get('projetos') else True,
             'automacao': any('automacao' in p.get('modulos', []) for p in cfg.get('projetos', [])),
             'git': C.usa_git(cfg, RAIZ) if cfg.get('projetos') else False}
    while True:
        for chave, nome, mostra, precisa in FERRAMENTAS:
            print(f'\n  {nome}\n     mostra: {mostra}\n     precisa de: {precisa}')
            QUER[chave] = sim(f'     Ligar {nome}?', atual[chave])
        if any(QUER.values()):
            break
        falha('escolha pelo menos uma ferramenta: sem nenhuma, o painel não tem o que mostrar')
    cfg.setdefault('jira', {})['ativo'] = QUER['jira']
    cfg['qase'] = {'ativo': QUER['qase']}
    ligadas = [nome for chave, nome, _, _ in FERRAMENTAS if QUER[chave]]
    ok('vai ligar: ' + ', '.join(ligadas))


def definir_projetos(cfg, visiveis, pergunta_chaves):
    atuais = [p['chave'] for p in cfg.get('projetos', [])]
    chaves = []
    while not chaves:
        chaves = [c.strip().upper() for c in pergunta(pergunta_chaves, ', '.join(atuais)).split(',') if c.strip()]
        fora = [c for c in chaves if visiveis and c not in visiveis]
        if fora:
            falha(f'sua conta não enxerga: {", ".join(fora)}')
            chaves = [] if not sim('Manter mesmo assim?', False) else chaves
    antigos = {p['chave']: p for p in cfg.get('projetos', [])}
    projetos = []
    for k in chaves:
        p = antigos.get(k, {'chave': k})
        print(f'\n  -- {k}')
        p['nome'] = pergunta('     Nome curto no painel', p.get('nome') or visiveis.get(k, k))
        p['descricao'] = pergunta('     Descrição (opcional)', p.get('descricao', ''))
        p['slug'] = p.get('slug') or re.sub(r'[^a-z0-9]+', '-', p['nome'].lower()).strip('-') or k.lower()
        p.setdefault('modulos', ['sprint'] if C.usa_jira(cfg) else [])  # o passo do fluxo confirma
        projetos.append(p)
    cfg['projetos'] = projetos


def passo_projetos(cfg, env):
    titulo(2, 'Projetos', 'Sem o Jira, você diz quais projetos o painel mostra. Use o código que aparece nas suas\n'
           'ferramentas: o do projeto no Qase, ou o prefixo das tarefas citadas nos testes e nos commits (ex.: ABC).')
    definir_projetos(cfg, {}, '\nCódigos dos projetos, separados por vírgula (ex.: ABC, XYZ)')
    for p in cfg['projetos']:
        p['modulos'] = [m for m in p.get('modulos', []) if m not in ('sprint', 'pair')]  # sprint e pair vêm do Jira


def passo_jira(cfg, env):
    titulo(1, 'Jira', 'O painel lê as histórias, bugs, épicos e sprints do Jira Cloud.\n'
           'Você vai precisar de um token de API: id.atlassian.com > Gerenciar conta > Segurança > Tokens de API.')
    site = pergunta('Site do Jira (ex.: suaempresa.atlassian.net)', (cfg.get('jira') or {}).get('site', ''))
    site = re.sub(r'^https?://', '', site).strip('/')
    while not re.match(r'^[\w.-]+\.[a-z]{2,}(:\d+)?$', site):
        site = re.sub(r'^https?://', '', pergunta('Só o endereço, sem caminho (ex.: suaempresa.atlassian.net)')).strip('/')
    cfg.setdefault('jira', {})['site'] = site
    env['JIRA_EMAIL'] = pergunta('E-mail da sua conta Atlassian', env.get('JIRA_EMAIL', ''))
    env['JIRA_TOKEN'] = segredo('Token de API do Jira', env.get('JIRA_TOKEN', ''))

    visiveis = {}
    if SEM_REDE:
        info('sem testar o acesso (--sem-rede)')
    else:
        try:
            eu = http_json(f'https://{site}/rest/api/3/myself', jira_auth(env['JIRA_EMAIL'], env['JIRA_TOKEN']))
            ok(f'conectado como {eu.get("displayName")}')
            r = http_json(f'https://{site}/rest/api/3/project/search?maxResults=100', jira_auth(env['JIRA_EMAIL'], env['JIRA_TOKEN']))
            visiveis = {p['key']: p['name'] for p in r.get('values', [])}
            print(f'\n  Sua conta enxerga {len(visiveis)} projeto(s):')
            for k, n in list(visiveis.items())[:40]:
                print(f'    {k:12} {n}')
        except urllib.error.HTTPError as e:
            falha(f'o Jira respondeu {e.code}: ' + ('e-mail ou token errado' if e.code in (401, 403) else 'confira o site'))
            if not sim('Continuar mesmo assim (dá para refazer depois com py iniciar.py --so jira)?', False):
                sys.exit('Nada foi gravado.')
        except Exception as e:
            falha(f'não consegui falar com {site}: {e}')
            if not sim('Continuar mesmo assim?', False):
                sys.exit('Nada foi gravado.')

    cfg.setdefault('jira', {})['ativo'] = True
    definir_projetos(cfg, visiveis, '\nChaves dos projetos que o painel vai mostrar, separadas por vírgula')


def passo_qase(cfg, env):
    titulo(2, 'Qase', 'Cobertura das histórias por casos de teste, execuções e defeitos.\n'
           'Token: Qase > Workspace settings > API tokens.')
    usa = QUER['qase'] if 'qase' in QUER else sim('O time usa o Qase?', (cfg.get('qase') or {}).get('ativo', True))
    if not usa:
        cfg['qase'] = {'ativo': False}
        for p in cfg['projetos']:
            p['qase'] = False
        info('Qase desligado: a área some do menu')
        return
    cfg['qase'] = {'ativo': True}
    codigos = {}
    while True:  # como no Jira: token recusado, a pessoa tenta de novo ou segue sabendo
        env['QT'] = segredo('Token de API do Qase', env.get('QT', ''))
        if SEM_REDE:
            info('sem testar o acesso (--sem-rede)')
            break
        try:
            r = http_json('https://api.qase.io/v1/project?limit=100', {'Token': env['QT']})
            codigos = {p['code']: p['title'] for p in r['result']['entities']}
            ok(f'conectado: {len(codigos)} projeto(s) no Qase')
            for c, t in codigos.items():
                print(f'    {c:12} {t}')
            break
        except urllib.error.HTTPError as e:
            falha(f'o Qase respondeu {e.code}: ' + ('token errado ou sem acesso' if e.code in (401, 403) else 'tente de novo mais tarde'))
        except Exception as e:
            falha(f'não consegui falar com o Qase: {e}')
        if not sim('Digitar o token de novo?', True):
            info('segue com este token; dá para trocar depois com py iniciar.py --so qase')
            break
        env['QT'] = ''
    print('\n  Para cada projeto, o código do projeto no Qase (vazio = esse projeto não usa Qase).')
    if C.usa_jira(cfg):
        print('  Os casos se ligam às histórias pela chave do Jira no começo do título: "[ABC-12] Login ...".')
    for p in cfg['projetos']:
        padrao = p.get('qase') if isinstance(p.get('qase'), str) else (p['chave'] if p['chave'] in codigos else '')
        c = pergunta(f'     {p["chave"]} → código no Qase', padrao).upper()
        if c and codigos and c not in codigos:
            falha(f'{c} não está entre os projetos do token')
        p['qase'] = c or False


def passo_fluxo(cfg, env, regras):
    titulo(3, 'Fluxo do time', 'Como o time trabalha na sprint. Isso liga o cartão da sprint ativa e o pair testing.')
    for p in cfg['projetos']:
        k, mods = p['chave'], [m for m in p.get('modulos', []) if m not in ('sprint', 'pair')]
        r = regras.setdefault(k, {'epicos': [], 'historias': [], 'porque': {}})
        print(f'\n  -- {k} ({p["nome"]})')
        if sim('     O time trabalha com sprints no Jira? (mostra o cartão da sprint: prazo do dev, prontos para teste, previsão)',
               'sprint' in p.get('modulos', ['sprint'])):
            mods.append('sprint')
            if sim('     O time faz pair testing? (QA e dev testam juntos cada história no dia útil seguinte a ela ficar pronta)',
                   'pair' in p.get('modulos', [])):
                mods.append('pair')
            dias = pergunta('     Quantos dias úteis do fim da sprint são só da QA? (0 = o dev vai até o último dia)',
                            str((r.get('limiteDev') or {}).get('dias', 0)))
            if dias.isdigit() and int(dias) > 0:
                r['limiteDev'] = {**(r.get('limiteDev') or {}), 'dias': int(dias)}
            else:
                r.pop('limiteDev', None)
            prontos = pergunta('     Status do Jira que já contam como pronto para teste, além de Concluído (ex.: Em Teste; vazio = nenhum)',
                               ', '.join(r.get('prontoParaTeste', [])))
            r['prontoParaTeste'] = [s.strip() for s in prontos.split(',') if s.strip()]
            if not r['prontoParaTeste']:
                r.pop('prontoParaTeste')
        else:
            info('sem sprint: o cartão da sprint e o pair testing ficam desligados neste projeto')
        p['modulos'] = mods


NOME_AMB = {'develop': 'Desenvolvimento', 'development': 'Desenvolvimento', 'dev': 'Desenvolvimento',
            'stage': 'Homologação', 'staging': 'Homologação', 'homolog': 'Homologação', 'homologacao': 'Homologação',
            'qa': 'QA', 'main': 'Produção', 'master': 'Produção', 'production': 'Produção', 'prod': 'Produção'}


def passo_git(cfg, env, repos):
    titulo(4, 'Git: esteira de deploy', 'Mostra em qual ambiente está o código de cada tarefa, pela chave do Jira\n'
           'nos commits e nos nomes de branch. Usa o Git e as credenciais que já estão na sua máquina.')
    usa = QUER['git'] if 'git' in QUER else sim('Ligar a análise de deploy?', any((repos.get(p['chave']) or {}).get('repos') for p in cfg['projetos']))
    if not usa:
        for p in cfg['projetos']:
            repos[p['chave']] = {'ambientes': [], 'repos': []}
        info('deploy desligado: a área some do menu')
        return
    for p in cfg['projetos']:
        atual = repos.get(p['chave']) or {}
        print(f'\n  -- {p["chave"]} ({p["nome"]})')
        urls = [u.strip() for u in pergunta('     URLs dos repositórios, separadas por vírgula (vazio = sem esteira)',
                                            ', '.join(r['url'] for r in atual.get('repos', []))).split(',') if u.strip()]
        if not urls:
            repos[p['chave']] = {'ambientes': [], 'repos': []}
            continue
        achadas = set()
        for u in urls:
            if SEM_REDE:
                continue
            try:
                br = git_branches(u)
                achadas.update(br)
                ok(f'{u}: {len(br)} branches')
            except Exception as e:
                falha(f'{u}: {e}')
        sugestao = [b for b in ('develop', 'development', 'dev', 'qa', 'stage', 'staging', 'homolog', 'main', 'master') if b in achadas]
        padrao = ', '.join(a['branch'] for a in atual.get('ambientes', [])) or ', '.join(sugestao)
        branches = [b.strip() for b in pergunta('     Branches que são ambiente, do dev até produção (ex.: develop, main)', padrao).split(',') if b.strip()]
        for b in branches:
            if achadas and b not in achadas:
                falha(f'a branch {b} não existe nos repositórios informados')
        ambientes = []
        for b in branches:
            nome = pergunta(f'     Nome do ambiente da branch {b}', NOME_AMB.get(b.lower(), b))
            d = pergunta(f'     Entrar na {b} publica sozinho? a = automático, m = manual, n = não publica', 'a').lower()[:1]
            ambientes.append({'tag': nome, 'nome': nome, 'branch': b,
                              'deploy': {'a': 'automatico', 'm': 'manual'}.get(d, 'nenhum'), 'porque': ''})
        repos[p['chave']] = {'ambientes': ambientes,
                             'repos': [{'nome': re.sub(r'\.git$', '', u.rstrip('/').split('/')[-1]), 'url': u} for u in urls]}
        m = re.match(r'(https://github\.com/[^/]+)/', urls[0])
        if m and not (cfg.get('github') or {}).get('org'):
            cfg['github'] = {'org': m.group(1)}


def passo_automacao(cfg, env):
    titulo(5, 'Testes automatizados', 'Lê o relatório JSON do Playwright: blocos de teste, problemas agrupados\n'
           'e cobertura por critério de aceite do Jira.')
    usa = False
    for p in cfg['projetos']:
        ligado = sim(f'     {p["chave"]} tem testes com Playwright?', 'automacao' in p.get('modulos', []))
        p['modulos'] = [m for m in p.get('modulos', []) if m != 'automacao'] + (['automacao'] if ligado else [])
        usa = usa or ligado
    if not usa:
        return
    a = cfg.setdefault('automacao', {})
    a['grupo'] = pergunta('     Nome do sistema testado (aparece nos blocos)', a.get('grupo', 'Sistema'))
    perfis = pergunta('     Perfis = projects do Playwright, na ordem (vazio = na ordem dos resultados)', ', '.join(a.get('perfis', [])))
    a['perfis'] = [x.strip() for x in perfis.split(',') if x.strip()]
    print('\n  Como ligar cada teste ao Jira: tag @ABC-12:AC03 no teste (ou no título).')
    print('  Depois de rodar:  npx playwright test --reporter=json > resultados.json')
    print('  E no painel:      py atualizar.py --automacao resultados.json')


def passo_publicacao(cfg, env):
    titulo(6, 'Publicação com login (opcional)', 'O painel abre direto no navegador. Para publicar na internet, ele exige\n'
           'login pelo Google, restrito ao domínio do e-mail do time.')
    login = cfg.setdefault('login', {})
    login['dominio'] = pergunta('     Domínio dos e-mails que podem entrar (ex.: suaempresa.com.br; vazio = só local)', login.get('dominio', ''))
    qa = pergunta('     E-mails da QA, que marcam pair testing e falso positivo (vírgula)', ', '.join(login.get('qa', [])))
    login['qa'] = [e.strip() for e in qa.split(',') if e.strip()]
    org = pergunta('     Nome da empresa ou do time (topo do painel e tela de login)', cfg.get('organizacao', ''))
    cfg['organizacao'] = org
    if login['dominio']:
        print('  Para publicar depois: py publicar.py (o README tem o passo a passo do Google e da Vercel).')


# ---------- gravação ----------

def gravar_env(env):
    linhas = [f'{k}={v}' for k, v in env.items() if v and k in ('JIRA_EMAIL', 'JIRA_TOKEN', 'QT')]
    if not linhas:
        return
    if sim('\nGravar os tokens no arquivo .env deste kit (fica só na sua máquina e fora do Git)?', True):
        existentes = {k: v for k, v in C.ler_env().items() if k not in ('JIRA_EMAIL', 'JIRA_TOKEN', 'QT')}
        corpo = ['# Tokens do painel. Este arquivo está no .gitignore: nunca vai para o repositório.']
        corpo += [f'{k}={v}' for k, v in existentes.items()] + linhas
        open(C.ENV, 'w', encoding='utf-8').write('\n'.join(corpo) + '\n')
        ok('.env gravado')
    else:
        nomes = ' e '.join(k for k in ('JIRA_EMAIL', 'JIRA_TOKEN', 'QT') if env.get(k))
        print(f'  Sem .env: defina {nomes} no terminal antes de rodar o atualizar.py.')


def main():
    so = ARGS[ARGS.index('--so') + 1] if '--so' in ARGS else None
    if so and so not in SECOES:
        sys.exit(f'--so aceita: {", ".join(SECOES)}')
    print('\n Painel de Qualidade · configuração guiada')
    print(' Você vai escolher o que ligar ao painel: o seu Jira, o seu Qase, os seus testes e o seu Git. Tudo é opcional.')
    cfg = C.ler_json(CONFIG, {}) if os.path.exists(CONFIG) else {}
    if cfg and not so and not sim('\nJá existe uma configuração. Revisar passo a passo (os valores atuais viram sugestão)?', True):
        print('Nada mudou. Para refazer só uma parte: py iniciar.py --so <jira|qase|fluxo|git|automacao|publicacao>')
        return 0
    if so and so not in ('jira', 'projetos', 'fontes') and not cfg.get('projetos'):
        sys.exit('Configure o Jira primeiro: py iniciar.py')
    cfg.setdefault('titulo', 'Painel de Qualidade')
    cfg.setdefault('areas', {'tarefas': True, 'manual': False, 'codereview': False})
    env = C.ler_env()
    for k in ('JIRA_EMAIL', 'JIRA_TOKEN', 'QT'):
        env[k] = env.get(k) or os.environ.get(k, '')
    repos = C.ler_json(REPOS, {})
    regras = C.ler_json(REGRAS, {'_leia': 'Decisões de QA por projeto (ver exemplo/regras.json e o README).'})

    PLANO[:] = [so] if so else ['fontes']
    i = 0
    while i < len(PLANO):
        s = ETAPA[0] = PLANO[i]
        i += 1
        if s == 'fontes':
            passo_fontes(cfg, env, repos)
            if not so:  # só os passos do que foi escolhido; publicação sempre (é opcional e só pergunta)
                PLANO[1:] = (['jira'] if QUER['jira'] else ['projetos']) + (['qase'] if QUER['qase'] else []) \
                    + (['fluxo'] if QUER['jira'] else []) + (['git'] if QUER['git'] else []) \
                    + (['automacao'] if QUER['automacao'] else []) + ['publicacao']
        elif s == 'projetos': passo_projetos(cfg, env)
        elif s == 'jira': passo_jira(cfg, env)
        elif s == 'qase': passo_qase(cfg, env)
        elif s == 'fluxo': passo_fluxo(cfg, env, regras)
        elif s == 'git': passo_git(cfg, env, repos)
        elif s == 'automacao': passo_automacao(cfg, env)
        elif s == 'publicacao': passo_publicacao(cfg, env)

    if QUER:
        if not QUER['qase']:
            cfg['qase'] = {'ativo': False}
            for p in cfg['projetos']:
                p['qase'] = False
        if not QUER['git']:
            for p in cfg['projetos']:
                repos[p['chave']] = {'ambientes': [], 'repos': []}
        if not QUER['automacao']:
            for p in cfg['projetos']:
                p['modulos'] = [m for m in p.get('modulos', []) if m != 'automacao']
    gravar_env(env)  # antes de gravar o resto: cancelar aqui não deixa configuração pela metade
    cfg['_leia'] = 'Configuração do painel (README, "O painel.config.json"). Refaça uma parte com py iniciar.py --so <parte>.'
    json.dump(cfg, open(CONFIG, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    chaves = [p['chave'] for p in cfg['projetos']]
    repos = {'_leia': 'Esteira de deploy por projeto (gerado pelo iniciar.py; exemplo em exemplo/repos.json).',
             **{k: repos.get(k) or {'ambientes': [], 'repos': []} for k in chaves}}
    json.dump(repos, open(REPOS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for k in chaves:
        regras.setdefault(k, {'epicos': [], 'historias': [], 'porque': {}})
    json.dump(regras, open(REGRAS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.makedirs(os.path.join(RAIZ, 'dados'), exist_ok=True)

    GRAVADO[0] = True
    print(f'\n{"=" * 64}\n Pronto: painel.config.json, repos.json e regras.json gravados.\n{"=" * 64}')
    print(' Próximos passos:')
    print('   py verificar.py     confere cada fonte e diz o que falta')
    print('   py atualizar.py     coleta tudo e monta o painel-qualidade.html')
    if not SEM_REDE and sim('\nRodar a primeira coleta agora (py atualizar.py --tudo)?', True):
        return subprocess.run([sys.executable, os.path.join(RAIZ, 'atualizar.py'), '--tudo']).returncode
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        if GRAVADO[0]:
            print('\nA configuração já está gravada; só a primeira coleta não rodou. Quando quiser: py atualizar.py')
            sys.exit(0)
        print('\nCancelado. Nada foi gravado nesta etapa.')
        sys.exit(1)
