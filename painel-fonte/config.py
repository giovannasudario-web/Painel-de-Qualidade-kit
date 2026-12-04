"""Le o painel.config.json e diz onde fica cada coisa. Todo script do kit passa por aqui.

Pastas (a partir da raiz do kit):
    painel.config.json   o que e do seu time: Jira, projetos, modulos, login
    regras.json          decisoes de QA (itens fora do Qase, versoes, limite do dev)
    repos.json           esteira de deploy: repositorios e branches de ambiente
    dados/               o que os coletores gravam (Jira, Qase, Git, automacao)
    .env                 tokens (JIRA_EMAIL, JIRA_TOKEN, QT): so na sua maquina, fora do Git

PAINEL_RAIZ no ambiente troca a raiz (o build.py --exemplo usa a pasta exemplo/).
"""
import json, os, sys

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = os.path.join(KIT, '.env')


def ler_env(caminho=ENV):
    """Le um arquivo .env simples (CHAVE=valor por linha; # comenta)."""
    valores = {}
    if os.path.exists(caminho):
        for linha in open(caminho, encoding='utf-8-sig'):
            linha = linha.strip()
            if linha and not linha.startswith('#') and '=' in linha:
                k, v = linha.split('=', 1)
                valores[k.strip()] = v.strip().strip('"').strip("'")
    return valores


# Os tokens do .env entram no ambiente de todo script que importa este modulo. O que ja
# estiver definido no ambiente vale mais que o arquivo.
for _k, _v in ler_env().items():
    if _v and not os.environ.get(_k):
        os.environ[_k] = _v

RAIZ = os.path.abspath(os.environ.get('PAINEL_RAIZ') or KIT)
DADOS = os.path.join(RAIZ, 'dados')
CONFIG = os.path.join(RAIZ, 'painel.config.json')

TIPOS_PADRAO = {
    'historia': ['História de Usuário', 'História', 'Story', 'User Story'],
    'bug': ['Bug', 'Defeito', 'Defect'],
}


def carregar():
    if not os.path.exists(CONFIG):
        sys.exit(f'Nao achei {CONFIG}. Rode primeiro: py iniciar.py')
    cfg = json.load(open(CONFIG, encoding='utf-8'))
    if not cfg.get('projetos'):
        sys.exit('painel.config.json sem projetos. Acrescente pelo menos um em "projetos".')
    return cfg


def usa_jira(cfg):
    """O Jira é opcional: um time pode ligar só o Qase, só os testes ou só o Git."""
    return (cfg.get('jira') or {}).get('ativo', True) is not False


def usa_git(cfg, raiz=None):
    repos = ler_json(os.path.join(raiz or RAIZ, 'repos.json'), {})
    return any((v or {}).get('repos') for k, v in repos.items() if not k.startswith('_'))


def tem_dados(cfg):
    """Há dado de alguma fonte ligada? Sem nenhum, o painel é a página vazia com o passo a passo."""
    fontes = []
    if usa_jira(cfg):
        fontes.append('data.json')
    if qase_de(cfg):
        fontes.append('qase.json')
    if any('automacao' in (p.get('modulos') or []) for p in cfg.get('projetos', [])):
        fontes.append('auto.json')
    if usa_git(cfg):
        fontes.append('git.json')
    return any(os.path.exists(os.path.join(DADOS, f)) for f in fontes)


def projetos(cfg):
    return [p['chave'] for p in cfg['projetos']]


def qase_de(cfg):
    """{chave do Jira: codigo do projeto no Qase}, so dos projetos que usam Qase."""
    if (cfg.get('qase') or {}).get('ativo') is False:
        return {}
    return {p['chave']: (p.get('qase') or p['chave']) for p in cfg['projetos'] if p.get('qase') is not False}


def site_jira(cfg):
    s = (os.environ.get('JIRA_SITE') or (cfg.get('jira') or {}).get('site') or '').strip()
    return s.replace('https://', '').replace('http://', '').strip('/')


def tipo_canonico(issuetype, cfg):
    """O painel trabalha com quatro nomes fixos. O Jira traduz o nome do tipo conforme o
    idioma da conta, entao epico e subtarefa saem do nivel na hierarquia (1 e -1), que nao
    muda com o idioma; historia e bug saem das listas do painel.config.json."""
    nome = issuetype.get('name') or ''
    nivel = issuetype.get('hierarchyLevel')
    tipos = {**TIPOS_PADRAO, **((cfg.get('jira') or {}).get('tipos') or {})}
    if nivel == 1 or nome in ('Épico', 'Epic'):
        return 'Épico'
    if nivel == -1 or issuetype.get('subtask') or nome in ('Subtarefa', 'Sub-task', 'Subtask'):
        return 'Subtarefa'
    if nome in tipos['historia']:
        return 'História de Usuário'
    if nome in tipos['bug']:
        return 'Bug'
    return nome


# O painel conta prioridade pelos nomes padrao do Jira Cloud. Nomes traduzidos ou de outros
# esquemas (Critical/Major...) viram o equivalente; o que nao estiver aqui fica como veio.
PRIORIDADE = {'Altíssima': 'Highest', 'Mais alta': 'Highest', 'Crítica': 'Highest', 'Critical': 'Highest', 'Blocker': 'Highest',
              'Bloqueante': 'Highest', 'Alta': 'High', 'Major': 'High', 'Média': 'Medium', 'Normal': 'Medium',
              'Baixa': 'Low', 'Minor': 'Low', 'Baixíssima': 'Lowest', 'Mais baixa': 'Lowest', 'Trivial': 'Lowest'}


def prioridade_canonica(nome):
    return PRIORIDADE.get(nome, nome) if nome else nome


def ler_json(caminho, padrao):
    return json.load(open(caminho, encoding='utf-8')) if os.path.exists(caminho) else padrao


def gravar_fonte(fonte, dia):
    """Carimba em dados/fontes.json a data da coleta de uma fonte."""
    os.makedirs(DADOS, exist_ok=True)
    caminho = os.path.join(DADOS, 'fontes.json')
    f = ler_json(caminho, {})
    f[fonte] = dia
    json.dump(f, open(caminho, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
