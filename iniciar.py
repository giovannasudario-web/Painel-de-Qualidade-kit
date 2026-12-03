"""Primeiro passo: pergunta o basico e grava o painel.config.json do seu time.

    py iniciar.py

Cria tambem regras.json e repos.json vazios e a pasta dados/. Nada aqui sai da sua
maquina. Se JIRA_EMAIL e JIRA_TOKEN estiverem no ambiente, confere o acesso ao Jira e
lista os projetos que a sua conta enxerga.
"""
import base64, json, os, re, sys, urllib.request

RAIZ = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(RAIZ, 'painel.config.json')
sys.stdout.reconfigure(encoding='utf-8')


def pergunta(texto, padrao=''):
    r = input(f'{texto}{f" [{padrao}]" if padrao else ""}: ').strip()
    return r or padrao


def sim(texto, padrao=True):
    r = input(f'{texto} [{"S/n" if padrao else "s/N"}]: ').strip().lower()
    return padrao if not r else r.startswith('s') or r.startswith('y')


def projetos_visiveis(site):
    email, token = os.environ.get('JIRA_EMAIL'), os.environ.get('JIRA_TOKEN')
    if not (email and token):
        return None
    auth = base64.b64encode(f'{email}:{token}'.encode()).decode()
    req = urllib.request.Request(f'https://{site}/rest/api/3/project',
                                 headers={'Authorization': f'Basic {auth}', 'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return [(p['key'], p['name']) for p in json.load(r)]
    except Exception as e:
        print(f'  nao deu para consultar o Jira: {e}')
        return None


def main():
    print('\n== Painel de Qualidade · configuracao inicial ==\n')
    if os.path.exists(CONFIG) and not sim('Ja existe um painel.config.json. Substituir?', False):
        print('Nada mudou.'); return 0

    titulo = pergunta('Titulo do painel', 'Painel de Qualidade')
    org = pergunta('Nome da empresa ou do time (aparece no topo e no login)', '')
    site = pergunta('Site do Jira (ex.: suaempresa.atlassian.net)').replace('https://', '').strip('/')
    while not re.match(r'^[\w.-]+\.[a-z]{2,}$', site or ''):
        site = pergunta('Site do Jira, so o endereco (ex.: suaempresa.atlassian.net)').replace('https://', '').strip('/')

    vis = projetos_visiveis(site)
    if vis:
        print(f'\nSua conta enxerga {len(vis)} projeto(s) no Jira:')
        for k, n in vis[:30]:
            print(f'  {k:10} {n}')
        print()
    elif vis is None:
        print('  (defina JIRA_EMAIL e JIRA_TOKEN para eu listar os projetos do Jira aqui)\n')

    chaves = [c.strip().upper() for c in pergunta('Chaves dos projetos no Jira, separadas por virgula (ex.: ABC, XYZ)').split(',') if c.strip()]
    while not chaves:
        chaves = [c.strip().upper() for c in pergunta('Pelo menos uma chave de projeto').split(',') if c.strip()]
    nomes = dict(vis or [])

    usa_qase = sim('O time usa o Qase para os casos de teste?')
    projetos = []
    for k in chaves:
        print(f'\n-- Projeto {k}')
        p = {'chave': k, 'nome': pergunta('  Nome curto', nomes.get(k, k)), 'descricao': pergunta('  Descricao (opcional)', '')}
        p['slug'] = re.sub(r'[^a-z0-9]+', '-', p['nome'].lower()).strip('-') or k.lower()
        p['qase'] = pergunta('  Codigo do projeto no Qase', k) if usa_qase else False
        mods = []
        if sim('  Mostrar o cartao da sprint ativa (prazo do dev e pair testing)?'):
            mods.append('sprint')
        if sim('  Tem testes automatizados com Playwright?', False):
            mods.append('automacao')
        p['modulos'] = mods
        projetos.append(p)

    print('\n-- Publicacao com login (opcional; o painel tambem abre direto no navegador)')
    dominio = pergunta('  Dominio dos e-mails que podem entrar (ex.: suaempresa.com.br; vazio = so local)', '')
    qa = [e.strip() for e in pergunta('  E-mails da QA (marcam pair testing e falso positivo), separados por virgula', '').split(',') if e.strip()]

    cfg = {
        '_leia': 'Configuracao do painel. Explicada no README, secao "O painel.config.json". Depois de mudar, rode py atualizar.py (ou so py painel-fonte/build.py).',
        'titulo': titulo, 'organizacao': org,
        'jira': {'site': site, 'tipos': {'historia': ['Story', 'História', 'História de Usuário'], 'bug': ['Bug']}},
        'qase': {'ativo': usa_qase},
        'github': {'org': ''},
        'login': {'dominio': dominio, 'qa': qa},
        'projetos': projetos,
        'areas': {'tarefas': True, 'manual': False, 'codereview': False},
        'automacao': {'grupo': 'Sistema', 'perfis': []},
    }
    json.dump(cfg, open(CONFIG, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for nome, conteudo in (('regras.json', {'_leia': 'Decisoes de QA por projeto (ver exemplo/regras.json).', **{k: {'epicos': [], 'historias': [], 'porque': {}} for k in chaves}}),
                           ('repos.json', {'_leia': 'Esteira de deploy por projeto (ver exemplo/repos.json).', **{k: {'ambientes': [], 'repos': []} for k in chaves}})):
        caminho = os.path.join(RAIZ, nome)
        if not os.path.exists(caminho):
            json.dump(conteudo, open(caminho, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.makedirs(os.path.join(RAIZ, 'dados'), exist_ok=True)

    print(f'\npainel.config.json gravado. Proximos passos:')
    print('  1. Defina JIRA_EMAIL e JIRA_TOKEN (token: id.atlassian.com > Seguranca > Tokens de API)')
    if usa_qase:
        print('     e QT com o token do Qase (Qase > Workspace settings > API tokens)')
    print('  2. py atualizar.py          coleta e monta o painel-qualidade.html')
    print('  3. Abra painel-qualidade.html no navegador. Para publicar com login: py publicar.py')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        print('\ncancelado'); sys.exit(1)
