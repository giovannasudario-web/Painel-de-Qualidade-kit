"""Le o Git dos repositorios do produto e responde, por tarefa do Jira: em que ambiente o codigo esta?

Roda na sua maquina, como o qfetch.py do Qase. Usa as credenciais de Git que voce
ja tem, entao nao precisa de token nem de nada pago. Na Vercel nao daria: la nao ha
clone nenhum. No GitHub Actions tambem nao: os secrets exigem admin do repositorio.

Uso:
    py coleta_git.py              # atualiza os espelhos e regrava git.json
    py coleta_git.py --offline    # usa os espelhos como estao, sem ir na rede

Le repos.json, na raiz do kit (quais repositorios, e quais branches sao ambiente, na
ordem da esteira) e grava dados/git.json, mais a data da coleta em dados/fontes.json.

Por chave do Jira:
  ambientes  em quais branches de ambiente a chave aparece, e desde quando
  branch     branch com commit que ainda nao chegou a ambiente nenhum
  ausente    nem branch, nem commit (a chave nem aparece no git.json)

O Git nao enxerga a maquina de ninguem: chave ausente quer dizer que nao ha nada
no GitHub, nao que o codigo esteja garantidamente parado no computador de quem
desenvolve. O painel diz isso com essas palavras.
"""
import json, os, re, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config as C  # noqa: E402

ESPELHOS = os.path.join(C.DADOS, 'git-espelho')
REPOS = os.path.join(C.RAIZ, 'repos.json')
DESTINO = os.path.join(C.DADOS, 'git.json')

# So chaves dos projetos do Jira. Um padrao generico (LETRAS-NUMERO) pegava CVE-2026 e
# GHSA-1116281 de commits de seguranca e listava como "tarefa citada" no painel.
PROJETOS_JIRA = tuple(C.projetos(C.carregar()))
CHAVE = re.compile(r'\b((?:' + '|'.join(PROJETOS_JIRA) + r')-\d+)\b')
# Separadores que nao aparecem em mensagem de commit: o corpo tem quebras de linha,
# entao nao da para separar os campos por \n.
CAMPO, REGISTRO = '\x1f', '\x1e'


def git(*args, cwd=None):
    # GIT_TERMINAL_PROMPT=0: sem acesso ao repositorio, falha com recado em vez de
    # ficar pendurado esperando uma senha que ninguem vai digitar.
    ambiente = {**os.environ, 'GIT_TERMINAL_PROMPT': '0'}
    r = subprocess.run(['git', *args], cwd=cwd, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', env=ambiente)
    if r.returncode:
        raise RuntimeError(f'git {" ".join(args)}\n{r.stderr.strip()}')
    return r.stdout


def espelho(repo, offline):
    """Espelho so com os commits: --filter=tree:0 nao baixa o conteudo dos arquivos.

    Nao mexemos nos clones de trabalho de ninguem; este espelho e nosso e fica no
    .gitignore. Na primeira vez clona, nas seguintes so busca o que mudou.
    """
    destino = os.path.join(ESPELHOS, repo['nome'])
    if not os.path.isdir(destino):
        if offline:
            raise RuntimeError(f'{repo["nome"]}: nao ha espelho ainda; rode sem --offline')
        print(f'  {repo["nome"]}: clonando (so os commits)...')
        os.makedirs(ESPELHOS, exist_ok=True)
        git('clone', '--mirror', '--filter=tree:0', repo['url'], destino)
    elif not offline:
        print(f'  {repo["nome"]}: buscando novidades...')
        git('fetch', '--prune', cwd=destino)
    return destino


def chaves_do_log(caminho, *revisoes):
    """Chaves citadas no assunto ou no corpo, com a data do commit mais recente.

    A mais recente, e nao a mais antiga, porque o commit que leva a tarefa para o
    ambiente e o merge, que e o ultimo: a data do primeiro commit seria a data em
    que alguem comecou a escrever o codigo, nao a data em que ele subiu.
    """
    saida = git('log', *revisoes, f'--format=%cI{CAMPO}%s{CAMPO}%b{REGISTRO}', cwd=caminho)
    achadas = {}
    for registro in saida.split(REGISTRO):
        partes = registro.strip('\n').split(CAMPO)
        if len(partes) < 2:
            continue
        dia = partes[0][:10]
        for k in CHAVE.findall(' '.join(partes[1:])):
            if dia > achadas.get(k, ''):
                achadas[k] = dia
    return achadas


def eventos_do_ambiente(caminho, branch, limite=40):
    """As promocoes dessa branch: cada passo do primeiro-pai e uma subida.

    Nao usamos a data do commit, e sim a do passo, porque sao coisas diferentes: a
    main carrega os commits do dev com a data original deles, entao "entrou em
    producao" pela data do commit daria a data em que o codigo foi escrito. O que
    responde "o que subiu quando" e o merge que trouxe o codigo para ca.

    Devolve [{data, quando, sha, autor, msg, chaves}], do mais recente para o mais
    antigo. `data` e o dia, que e por onde a lista se agrupa; `quando` tem a hora, que
    e o que distingue duas subidas do mesmo dia. Passo que nao cita tarefa nenhuma
    fica na lista com chaves vazias: "subiu alguma coisa e nao da para saber o que" e
    justamente o caso que a QA precisa enxergar.
    """
    saida = git('log', '--first-parent', branch, f'-{limite + 1}',
                f'--format=%H{CAMPO}%cI{CAMPO}%an{CAMPO}%s{REGISTRO}', cwd=caminho)
    passos = []
    for registro in saida.split(REGISTRO):
        partes = registro.strip('\n').split(CAMPO)
        if len(partes) == 4:
            passos.append(partes)
    eventos = []
    # Em pares: o que entrou num passo e o que existe nele e nao existia no anterior.
    # O passo mais antigo da janela fica de fora, por nao ter com o que comparar.
    for (sha, quando, autor, msg), (anterior, *_) in zip(passos, passos[1:]):
        eventos.append({'data': quando[:10], 'quando': quando, 'sha': sha[:7], 'autor': autor,
                        'msg': msg,
                        'chaves': sorted(chaves_do_log(caminho, f'{anterior}..{sha}'))})
    return eventos


def contar(caminho, de, para):
    """Quantos commits existem em 'para' que ainda nao estao em 'de'."""
    return int(git('rev-list', '--count', f'{de}..{para}', cwd=caminho).strip() or 0)


def ler_repo(caminho, nome, ambientes, obrigatorio):
    """Devolve (por_ambiente, pendentes, faltando, saude) deste repositorio.

    por_ambiente: {tag: {chave: data do commit mais recente com a chave nessa branch}}
    pendentes:    {chave: (branch, data do ultimo commit)}
    faltando:     tags cuja branch nao existe aqui (o -ia nao tem stage, por exemplo)
    saude:        {tag: {ultimo, atras, aFrente}} comparado com a primeira da esteira
    """
    branches = git('for-each-ref', '--format=%(refname:short)', 'refs/heads', cwd=caminho).split()
    if obrigatorio not in branches:
        raise RuntimeError(f'{nome}: nao existe a branch "{obrigatorio}". '
                           f'Branches: {", ".join(sorted(branches)[:8])}. Confira o repos.json.')

    presentes = [a for a in ambientes if a['branch'] in branches]
    faltando = [a['tag'] for a in ambientes if a['branch'] not in branches]
    por_ambiente = {a['tag']: chaves_do_log(caminho, a['branch']) for a in presentes}

    # Como cada ambiente esta em relacao ao primeiro da esteira. E assim que se ve
    # uma branch congelada: "atras" cresce e "ultimo" nao muda ha meses.
    saude = {a['tag']: {
        'ultimo': git('log', '-1', '--format=%cI', a['branch'], cwd=caminho).strip()[:10],
        'atras': contar(caminho, a['branch'], obrigatorio),
        'aFrente': contar(caminho, obrigatorio, a['branch']),
        'eventos': eventos_do_ambiente(caminho, a['branch']),
    } for a in presentes}

    # Branch pendente e a que tem commit que nao chegou a ambiente nenhum. Sem o
    # --not, toda branch antiga que ninguem apagou apareceria como parada.
    fora = ['--not', *[a['branch'] for a in presentes]]
    pendentes = {}
    for b in branches:
        if any(b == a['branch'] for a in presentes):
            continue
        if int(git('rev-list', '--count', b, *fora, cwd=caminho).strip() or 0) == 0:
            continue
        data = git('log', '-1', '--format=%cI', b, cwd=caminho).strip()[:10]
        # A chave vem do nome da branch e dos commits que ainda nao chegaram a ambiente algum.
        for k in set(CHAVE.findall(b.replace('/', ' ').replace('_', ' '))) | \
                 set(chaves_do_log(caminho, b, *fora)):
            anterior = pendentes.get(k)
            if not anterior or data > anterior[1]:
                pendentes[k] = (b, data)
    return por_ambiente, pendentes, faltando, saude


def coletar(projeto, cfg, offline):
    """Devolve (chaves, por_ambiente_do_projeto). O segundo descreve a esteira em si."""
    ambientes = cfg['ambientes']
    obrigatorio = ambientes[0]['branch']
    chaves = {}
    esteira = {a['tag']: {'repos': {}, 'semBranch': [], 'eventos': []} for a in ambientes}
    for repo in cfg['repos']:
        caminho = espelho(repo, offline)
        por_ambiente, pendentes, faltando, saude = ler_repo(caminho, repo['nome'],
                                                            ambientes, obrigatorio)
        for tag, achadas in por_ambiente.items():
            for k, dia in achadas.items():
                registro = chaves.setdefault(k, {'amb': {}, 'br': [], 'repos': []})
                # Mais de um repositorio pode ter a mesma chave: vale a data em que
                # o ultimo deles chegou, que e quando a tarefa inteira esta la.
                if dia > registro['amb'].get(tag, ''):
                    registro['amb'][tag] = dia
                if repo['nome'] not in registro['repos']:
                    registro['repos'].append(repo['nome'])
        for k, (b, dia) in pendentes.items():
            registro = chaves.setdefault(k, {'amb': {}, 'br': [], 'repos': []})
            registro['br'].append([repo['nome'], b, dia])
            if repo['nome'] not in registro['repos']:
                registro['repos'].append(repo['nome'])
        for tag, dados in saude.items():
            # Os eventos saem do bloco do repositorio e viram uma linha do tempo so
            # do ambiente, porque a pergunta e "o que subiu", nao "o que subiu no
            # backend". Cada evento continua dizendo de qual repositorio veio.
            for e in dados.pop('eventos'):
                esteira[tag]['eventos'].append({**e, 'repo': repo['nome']})
            esteira[tag]['repos'][repo['nome']] = dados
        for tag in faltando:
            esteira[tag]['semBranch'].append(repo['nome'])
        resumo = ', '.join(f'{len(v)} em {t}' for t, v in por_ambiente.items())
        print(f'    {resumo}, {len(pendentes)} paradas em branch'
              + (f' - sem a branch de {", ".join(faltando)}' if faltando else ''))
    for v in chaves.values():
        v['br'].sort(key=lambda x: x[2], reverse=True)  # mais recente primeiro
    for e in esteira.values():
        e['eventos'].sort(key=lambda x: x['data'], reverse=True)
    # So as chaves do proprio projeto: uma branch pode citar a tarefa de outro.
    return {k: v for k, v in chaves.items() if k.startswith(projeto + '-')}, esteira


def main():
    offline = '--offline' in sys.argv[1:]
    if not os.path.exists(REPOS):
        print('sem repos.json: a area de deploy fica desligada')
        return 0
    cfgs = json.load(open(REPOS, encoding='utf-8'))
    saida = {'_leia': 'Gerado por coleta_git.py. Chave do Jira -> onde o codigo esta. '
                      'amb = {tag do ambiente: data do commit mais recente com a chave que ja esta na branch '
                      'dele; quando a subida e um merge que cita a chave, e a data da subida}. '
                      'br = [repositorio, branch, data do ultimo commit] do que ainda nao '
                      'chegou a ambiente nenhum. repos = em quais repositorios a chave aparece. '
                      'Chave ausente = nada no GitHub. Em '
                      '"ambientes", repos traz por repositorio o ultimo commit da branch e '
                      'quantos commits ela esta atras e a frente do primeiro ambiente.'}

    for projeto, cfg in cfgs.items():
        if projeto.startswith('_'):
            continue
        ambientes = [dict(a) for a in cfg.get('ambientes') or []]
        bloco = {'ambientes': ambientes, 'repos': [r['nome'] for r in cfg.get('repos', [])],
                 'chaves': {}}
        if not bloco['repos'] or not ambientes:
            print(f'{projeto}: sem repositorio configurado; o painel vai explicar isso.')
        else:
            print(f'{projeto}: {len(bloco["repos"])} repositorios - '
                  + ' -> '.join(f'{a["tag"]} ({a["branch"]})' for a in ambientes))
            bloco['chaves'], esteira = coletar(projeto, cfg, offline)
            for a in ambientes:
                a.update(esteira[a['tag']])
            paradas = sum(1 for v in bloco['chaves'].values() if not v['amb'])
            print(f'  {len(bloco["chaves"])} chaves com codigo no GitHub, '
                  f'{paradas} ainda sem chegar a ambiente nenhum')
        saida[projeto] = bloco

    os.makedirs(C.DADOS, exist_ok=True)
    json.dump(saida, open(DESTINO, 'w', encoding='utf-8'), ensure_ascii=False)
    hoje = time.strftime('%Y-%m-%d')
    C.gravar_fonte('git', hoje)
    print(f'git.json gravado - fontes.json: git = {hoje}')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except RuntimeError as e:
        sys.exit(str(e))
