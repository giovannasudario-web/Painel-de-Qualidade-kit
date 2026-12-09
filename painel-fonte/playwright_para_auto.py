"""Converte o relatorio JSON do Playwright no dados/auto.json que a area de automacao le.

    npx playwright test --reporter=json > resultados.json
    py playwright_para_auto.py resultados.json

Como cada teste se liga ao Jira e ao Qase (qualquer uma das formas serve):
    tag no teste       test('...', { tag: ['@ABC-12:AC03', '@qase-118'] }, ...)
    anotacao           { annotation: [{ type: 'jira', description: 'ABC-12:AC03' },
                                      { type: 'qase', description: '118' }] }
    titulo             test('ABC-12:AC03 exporta em CSV', ...)
"AC03" depois dos dois-pontos e o criterio de aceite; sem ele, o teste conta para a tarefa
inteira. So entram chaves dos projetos do painel.config.json.

O perfil de cada teste e o nome do "project" do Playwright quando ha mais de um (ex.:
um project por perfil de usuario). Teste com a tag @ia entra como resposta de IA, que a
area manda classificar antes de virar bug.
"""
import json, os, re, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config as C  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
if len(sys.argv) < 2:
    sys.exit(__doc__)
cfg = C.carregar()
auto_cfg = cfg.get('automacao') or {}
ONDE = auto_cfg.get('grupo') or 'Sistema'
REL = json.load(open(sys.argv[1], encoding='utf-8-sig'))
data = C.ler_json(os.path.join(C.DADOS, 'data.json'), {'rows': []})
JIRA = {r[0]: r for r in data.get('rows', [])}
CHAVE = re.compile(r'\b((?:' + '|'.join(map(re.escape, C.projetos(cfg))) + r')-\d+)(?::((?:AC|RN)\d+))?\b')
ANSI = re.compile(r'\x1b\[[0-9;]*m')
STATUS = {'expected': 'ok', 'unexpected': 'falhou', 'flaky': 'instavel', 'skipped': 'pulado'}
NOMES = {s['arquivo']: s for s in auto_cfg.get('secoes') or [] if s.get('arquivo')}


def slug(s):
    s = re.sub(r'\.(spec|test|setup)\.[jt]sx?$', '', os.path.basename(s))
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-') or 'testes'


def bonito(arquivo):
    s = re.sub(r'\.(spec|test|setup)\.[jt]sx?$', '', os.path.basename(arquivo))
    s = re.sub(r'^\d+[-_.\s]*', '', s).replace('-', ' ').replace('_', ' ').strip()
    return (s[:1].upper() + s[1:]) or arquivo


def refs_de(*textos):
    out = []
    for t in textos:
        for k, cod in CHAVE.findall(t or ''):
            r = f'{k}:{cod}' if cod else k
            if r not in out:
                out.append(r)
    return out


def qase_de(tags, anotacoes):
    ids = []
    for a in anotacoes:
        if (a.get('type') or '').lower() == 'qase':
            ids += [int(x) for x in re.findall(r'\d+', str(a.get('description') or ''))]
    for t in tags:
        m = re.match(r'@?qase[-_:]?(\d+)$', t, re.I)
        if m:
            ids.append(int(m.group(1)))
    return sorted(set(ids))


def erro_de(res):
    msgs = [e.get('message') or '' for e in (res.get('errors') or [])] or [(res.get('error') or {}).get('message') or '']
    linhas = [ln.strip() for ln in ANSI.sub('', '\n'.join(msgs)).splitlines() if ln.strip()]
    return ' · '.join(linhas[:3])[:400]


projetos_pw = set()
testes = []
# A execução se identifica pelo início do relatório: converter o mesmo relatório duas vezes dá o mesmo arquivo.
EXEC = 'pw-' + (re.sub(r'[^0-9]', '', (REL.get('stats') or {}).get('startTime') or '')[:12] or time.strftime('%Y%m%d%H%M'))


def andar(suite, arquivo, caminho, nome_secao):
    arquivo = suite.get('file') or arquivo
    titulo_suite = suite.get('title') or ''
    novo = caminho + ([titulo_suite] if titulo_suite and titulo_suite != os.path.basename(arquivo or '') and titulo_suite != arquivo else [])
    for spec in suite.get('specs') or []:
        for tst in spec.get('tests') or []:
            projetos_pw.add(tst.get('projectName') or '')
            res = (tst.get('results') or [{}])[-1]
            # o reporter JSON grava a tag sem o '@' nas versoes novas; as duas formas valem
            tags = list(spec.get('tags') or [])
            anot = tst.get('annotations') or []
            jira_txt = [str(a.get('description') or '') for a in anot if (a.get('type') or '').lower() in ('jira', 'issue', 'story', 'ac')]
            sec = NOMES.get(os.path.basename(arquivo or ''), {})
            testes.append({
                'secao': sec.get('id') or slug(arquivo or ''),
                'secaoNome': sec.get('nome') or nome_secao,
                'arquivo': os.path.basename(arquivo or ''),
                'grupo': ' › '.join(novo) or bonito(arquivo or ''),
                'perfil': tst.get('projectName') or '',
                'titulo': spec.get('title') or '',
                'tituloOriginal': spec.get('title') or '',
                'ia': any(t.lower().lstrip('@') == 'ia' for t in tags),
                'jira': refs_de(*tags, *jira_txt, spec.get('title')),
                'qase': qase_de(tags, anot),
                'status': STATUS.get(tst.get('status'), 'pulado'),
                'seg': round((res.get('duration') or 0) / 1000),
                'erro': erro_de(res) if tst.get('status') in ('unexpected', 'flaky') else '',
                'notas': [],
                'quando': res.get('startTime') or '',
                'execucao': EXEC,
            })
    for s in suite.get('suites') or []:
        andar(s, arquivo, novo, nome_secao)


for s in REL.get('suites') or []:
    arq = s.get('file') or s.get('title') or ''
    # Nome do bloco: o describe unico do arquivo, quando houver; senao, o nome do arquivo.
    filhos = s.get('suites') or []
    nome = filhos[0].get('title') if len(filhos) == 1 and not s.get('specs') and filhos[0].get('title') else bonito(arq)
    andar(s, arq, [], nome)
if len(projetos_pw) <= 1:
    for t in testes:
        t['perfil'] = ''

# Rastreabilidade: por tarefa do Jira, o que os testes dizem de cada criterio.
PIOR = ['falhou', 'instavel', 'pulado', 'ok']
def situacao(sts):
    sts = [('falhou' if s == 'instavel' else s) for s in sts]
    for s in PIOR:
        if s in sts:
            return s
    return 'sem-teste'

por_tarefa = {}
for t in testes:
    for r in t['jira']:
        k, _, cod = r.partition(':')
        por_tarefa.setdefault(k, {}).setdefault(cod, []).append(t)
rastreabilidade = []
for k, crits in sorted(por_tarefa.items()):
    row = JIRA.get(k)
    criterios, da_tarefa, cont, cont_rn = [], [], {}, {}
    for cod, ts in sorted(crits.items()):
        if not cod:
            da_tarefa += [{'titulo': x['titulo'], 'perfil': x['perfil'], 'status': x['status']} for x in ts]
            continue
        sit = situacao([x['status'] for x in ts])
        tipo = 'RN' if cod.startswith('RN') else 'AC'
        falhou = next((x for x in ts if x['status'] == 'falhou'), None)
        criterios.append({'ref': f'{k}:{cod}', 'codigo': cod, 'tipo': tipo, 'texto': f'{cod} da {k}',
                          'qase': sorted({q for x in ts for q in x['qase']}), 'situacao': sit,
                          'detalhe': falhou['erro'] if falhou else '',
                          'testes': sorted({x['titulo'] for x in ts}), 'perfis': sorted({x['perfil'] for x in ts if x['perfil']})})
        alvo = cont_rn if tipo == 'RN' else cont
        alvo[sit] = alvo.get(sit, 0) + 1
    rastreabilidade.append({'chave': k, 'resumo': row[1] if row else k, 'tipo': row[2] if row else '',
                            # sem Jira não há status: a tarefa conta como entregue para os critérios entrarem na conta
                            'status': row[3] if row else ('' if not C.usa_jira(cfg) else 'fora do Jira'),
                            'entregue': bool(row and row[4] == 'done') or (not row and not C.usa_jira(cfg)),
                            'onde': ONDE, 'contagem': cont, 'contagemRN': cont_rn,
                            'criterios': criterios, 'testesDaTarefa': da_tarefa})

cont = {'total': len(testes), 'ok': 0, 'falhou': 0, 'pulado': 0, 'instavel': 0, 'aguardando': 0}
for t in testes:
    cont[t['status']] = cont.get(t['status'], 0) + 1
stats = REL.get('stats') or {}
inicio = stats.get('startTime') or time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
saida = {
    'quando': inicio,
    'origem': 'playwright-json',
    'execucoes': [{'id': EXEC, 'inicio': inicio, 'segundos': round((stats.get('duration') or 0) / 1000),
                   'filtro': {'descricao': 'Relatório do Playwright'},
                   'estado': 'com-falhas' if cont['falhou'] else 'ok',
                   'contagem': {k: cont[k] for k in ('total', 'ok', 'falhou', 'pulado', 'instavel')}}],
    'contagem': cont,
    'casosQase': len({q for t in testes for q in t['qase']}),
    'rastreabilidade': rastreabilidade,
    'testes': testes,
}
os.makedirs(C.DADOS, exist_ok=True)
json.dump(saida, open(os.path.join(C.DADOS, 'auto.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print(f'auto.json: {cont["total"]} testes ({cont["ok"]} ok, {cont["falhou"]} falharam, {cont["pulado"]} pulados) · '
      f'{len(rastreabilidade)} tarefas citadas · perfis: {", ".join(sorted(p for p in projetos_pw if p)) or "nenhum"}')
