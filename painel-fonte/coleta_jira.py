"""Coleta as historias do Jira pela API REST, sem depender do conector do Claude.

O conector vive na sessao do Claude e nao existe dentro do GitHub Actions; este
script e o que permite a atualizacao automatica.

Uso:
    py coleta_jira.py                 # so o que mudou desde a data em fontes.json
    py coleta_jira.py --desde 2026-10-01
    py coleta_jira.py --tudo          # recoleta completa, quando a base sai de sincronia

Codigos de saida: 0 = coletou algo, 2 = nada mudou, 1 = erro.

Autenticacao, por variaveis de ambiente:
    JIRA_EMAIL   e-mail da conta Atlassian
    JIRA_TOKEN   token de API (Atlassian -> Gerenciar conta -> Seguranca -> Tokens de API)
    JIRA_SITE    opcional; o padrao e jira.site do painel.config.json

Os projetos vem do painel.config.json. O campo de sprint muda de uma instancia do Jira
para outra (customfield_100xx): ele e descoberto pela API e copiado para fields.sprint.

Grava dados/jira/searchJira-<timestamp>.txt no formato que o consol.py le.
Como o consol.py indexa por chave e ordena os arquivos pelo nome, um arquivo novo
atualiza as historias que mudaram e preserva as demais.
"""
import base64, json, os, sys, time, urllib.error, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config as C  # noqa: E402

CFG = C.carregar()
SITE = C.site_jira(CFG)
PROJETOS = tuple(C.projetos(CFG))
# Exatamente os campos que o consol.py consome. Nao peca 'description' aqui: ela e
# enorme e multiplicaria o tamanho da coleta sem ninguem usar.
CAMPOS = ['project', 'summary', 'issuetype', 'status', 'priority', 'assignee',
          'created', 'resolutiondate', 'parent', 'labels',
          'statuscategorychangedate']

DESTINO = os.path.join(C.DADOS, 'jira')
FONTES = os.path.join(C.DADOS, 'fontes.json')


def credenciais():
    email = (os.environ.get('JIRA_EMAIL') or '').strip()
    token = (os.environ.get('JIRA_TOKEN') or '').strip()
    if not email or not token:
        sys.exit('Faltam JIRA_EMAIL e JIRA_TOKEN no ambiente. Veja o cabecalho deste arquivo.')
    return base64.b64encode(f'{email}:{token}'.encode()).decode()


def diagnosticar_conta(auth):
    """Consulta quem e o usuario autenticado e quais projetos ele tem acesso."""
    headers = {'Authorization': f'Basic {auth}', 'Accept': 'application/json'}
    me_info = 'Desconhecido'
    try:
        req = urllib.request.Request(f'https://{SITE}/rest/api/3/myself', headers=headers)
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.load(r)
            me_info = f"{d.get('displayName', '')} <{d.get('emailAddress', '')}> (ativo: {d.get('active')})"
    except Exception as e:
        me_info = f"Falha ao consultar myself: {e}"

    projetos_visiveis = []
    try:
        req = urllib.request.Request(f'https://{SITE}/rest/api/3/project', headers=headers)
        with urllib.request.urlopen(req, timeout=15) as r:
            projs = json.load(r)
            if isinstance(projs, list):
                projetos_visiveis = [f"{p.get('key')} ({p.get('name')})" for p in projs]
    except Exception as e:
        projetos_visiveis = [f"Falha ao consultar projetos: {e}"]

    return me_info, projetos_visiveis


def campo_sprint(auth):
    """Id do campo de sprint (Jira Software). Sem ele, o painel funciona sem sprints."""
    req = urllib.request.Request(f'https://{SITE}/rest/api/3/field',
                                 headers={'Authorization': f'Basic {auth}', 'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            for f in json.load(r):
                if (f.get('schema') or {}).get('custom') == 'com.pyxis.greenhopper.jira:gl-sprint':
                    return f['id']
    except Exception as e:
        print(f'aviso: nao deu para descobrir o campo de sprint ({e}); segue sem sprints')
    return None


def buscar(jql, auth):
    """Pagina o /search/jql. O /search antigo foi removido e responde 410."""
    url = f'https://{SITE}/rest/api/3/search/jql'
    nodes, token, pagina = [], None, 0
    while True:
        corpo = {'jql': jql, 'fields': CAMPOS, 'maxResults': 100}
        if token:
            corpo['nextPageToken'] = token
        req = urllib.request.Request(url, data=json.dumps(corpo).encode(),
                                     headers={'Authorization': f'Basic {auth}',
                                              'Content-Type': 'application/json',
                                              'Accept': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.load(r)
        except urllib.error.HTTPError as e:
            detalhe = e.read().decode('utf-8', 'replace')[:400]
            sys.exit(f'Jira respondeu {e.code}: {detalhe}')
        nodes += d.get('issues', [])
        pagina += 1
        print(f'  pagina {pagina}: {len(d.get("issues", []))} historias')
        token = d.get('nextPageToken')
        if not token or d.get('isLast'):
            break
        time.sleep(.2)  # educado com a API; a coleta inteira sao poucas paginas
    return nodes


def main():
    args = sys.argv[1:]
    if not SITE:
        sys.exit('Falta jira.site no painel.config.json (ex.: suaempresa.atlassian.net).')
    fontes = C.ler_json(FONTES, {})

    if '--tudo' in args:
        desde = None
    elif '--desde' in args:
        desde = args[args.index('--desde') + 1]
    else:
        desde = fontes.get('jira')

    jql = f'project in ({", ".join(PROJETOS)})'
    if desde:
        jql += f' AND updated >= "{desde}"'
    jql += ' ORDER BY key ASC'
    print(f'JQL: {jql}')

    auth = credenciais()
    me_info, _ = diagnosticar_conta(auth)
    print(f'Autenticado no Jira: {me_info} em {SITE}')

    sprint = campo_sprint(auth)
    if sprint:
        CAMPOS.append(sprint)
        print(f'campo de sprint: {sprint}')
    nodes = buscar(jql, auth)
    if sprint:
        for n in nodes:
            n['fields']['sprint'] = n['fields'].pop(sprint, None)
    hoje = time.strftime('%Y-%m-%d')

    if not nodes:
        if desde is None:
            _, projs = diagnosticar_conta(auth)
            print('\n[ERRO CRITICO] A coleta completa (--tudo) retornou 0 historias.')
            print(f'JQL executado: {jql}')
            print(f'Usuario: {me_info}')
            print(f'Projetos visiveis por esta conta ({len(projs)}): {", ".join(projs) if projs else "Nenhum"}')
            print('Os projetos buscados sao:', ', '.join(PROJETOS))
            print('Verifique se a conta em JIRA_EMAIL e JIRA_TOKEN possui a permissao')
            print(f'"Browse Projects" nos projetos {", ".join(PROJETOS)} no Jira.')
            return 1
        else:
            print(f'nada mudou desde {desde}; nenhum arquivo gravado')
            # 2 = nada a fazer, distinto de 1 = erro. O workflow para aqui sem remontar
            # o painel, para nao gastar minuto nem gerar commit vazio.
            return 2

    os.makedirs(DESTINO, exist_ok=True)
    # O nome precisa ordenar depois dos existentes: o consol.py deixa o ultimo vencer.
    caminho = os.path.join(DESTINO, f'searchJira-{int(time.time() * 1000)}.txt')
    json.dump({'issues': {'nodes': nodes}}, open(caminho, 'w', encoding='utf-8'), ensure_ascii=False)
    print(f'{len(nodes)} historias em {os.path.basename(caminho)}')

    C.gravar_fonte('jira', hoje)
    print(f'fontes.json: jira = {hoje}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
