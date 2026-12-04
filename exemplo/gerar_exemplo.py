"""Gera os dados ficticios de exemplo/ e passa tudo pelos coletores do kit.

    py exemplo/gerar_exemplo.py

Gera o Jira bruto em ingles (Epic, Story, Sub-task, com hierarchyLevel), o Qase bruto e
um relatorio JSON do Playwright, e roda consol.py, prep.py, qprep.py e
playwright_para_auto.py com PAINEL_RAIZ=exemplo. Serve de demonstracao e de teste: se
um coletor quebrar, quebra aqui primeiro. Nenhum dado aqui e de projeto real.
"""
import json, os, random, subprocess, sys
from datetime import date, timedelta

AQUI = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(AQUI)
DADOS = os.path.join(AQUI, 'dados')
random.seed(7)
HOJE = date(2026, 12, 1)
PESSOAS = ['Ana Lima', 'Bruno Costa', 'Carla Souza', 'Diego Alves']
d = lambda s: date.fromisoformat(s)
iso = lambda x: x.isoformat()

TIPO = {'Epic': (1, False), 'Story': (0, False), 'Bug': (0, False), 'Task': (0, False), 'Sub-task': (-1, True)}
STATUS = {'To Do': 'new', 'In Progress': 'indeterminate', 'Code Review': 'indeterminate', 'Done': 'done'}


def sprints_de(base, proj):
    out, ini = [], d('2026-10-27')
    for n in range(3):
        fim = ini + timedelta(days=13)
        st = 'active' if ini <= HOJE <= fim else ('closed' if fim < HOJE else 'future')
        out.append({'id': base + n, 'name': f'{proj} Sprint {n + 1}', 'state': st, 'boardId': base,
                    'startDate': iso(ini) + 'T12:00:00.000Z', 'endDate': iso(fim) + 'T21:00:00.000Z',
                    'completeDate': (iso(fim) + 'T21:00:00.000Z') if st == 'closed' else None})
        ini = fim + timedelta(days=1)
    return out


nodes = []
def item(proj, n, tipo, resumo, status, criado, pai=None, sprint=None, prio='Medium', quem=None):
    nivel, sub = TIPO[tipo]
    done = STATUS[status] == 'done'
    mud = min(HOJE, criado + timedelta(days=random.randint(2, 20)))
    nodes.append({'key': f'{proj}-{n}', 'fields': {
        'project': {'key': proj}, 'summary': resumo,
        'issuetype': {'name': tipo, 'hierarchyLevel': nivel, 'subtask': sub},
        'status': {'name': status, 'statusCategory': {'key': STATUS[status]}},
        'priority': {'name': prio}, 'assignee': {'displayName': quem} if quem else None,
        'created': iso(criado) + 'T10:00:00.000-0300',
        'resolutiondate': (iso(mud) + 'T17:00:00.000-0300') if done else None,
        'parent': {'key': pai, 'fields': {'summary': ''}} if pai else None,
        'labels': [], 'sprint': sprint or [], 'statuscategorychangedate': iso(mud) + 'T17:00:00.000-0300'}})
    return f'{proj}-{n}'


# ---------- Loja Online (LOJA): sprint, automacao e Qase ----------
spL = sprints_de(500, 'LOJA')
EPICOS_L = {'Catálogo de produtos': ['Listar produtos por categoria', 'Buscar produto pelo nome', 'Filtrar por preço', 'Ver detalhes do produto', 'Avaliações de clientes'],
            'Carrinho de compras': ['Adicionar produto ao carrinho', 'Alterar quantidade no carrinho', 'Aplicar cupom de desconto', 'Calcular frete pelo CEP'],
            'Pagamento': ['Pagar com cartão de crédito', 'Pagar com Pix', 'Emitir comprovante por e-mail', 'Estornar pagamento'],
            'Conta do cliente': ['Cadastro com e-mail', 'Login com Google', 'Recuperar senha', 'Histórico de pedidos', 'Exportar pedidos em CSV']}
n, historias_L = 1, []
for i, (ep, hs) in enumerate(EPICOS_L.items()):
    cri = d('2026-09-15') + timedelta(days=i * 6)
    ek = item('LOJA', n, 'Epic', ep, 'In Progress', cri); n += 1
    for j, h in enumerate(hs):
        c = cri + timedelta(days=3 + j * 4)
        s = (j + i) % 5
        status, sp = [('Done', [spL[0]]), ('Done', [spL[1]]), ('Code Review', [spL[1], spL[2]]), ('In Progress', [spL[2]]), ('To Do', [])][s]
        if s == 4 and j % 2:
            status, sp = 'Done', [spL[2]]
        hk = item('LOJA', n, 'Story', h, status, c, ek, sp, random.choice(['High', 'Medium', 'Medium', 'Low']), random.choice(PESSOAS) if status != 'To Do' or j % 2 else None); n += 1
        historias_L.append((hk, h, status, ek))
        for camada in ('FRONTEND', 'BACKEND'):
            if j % 2 == 0:
                item('LOJA', n, 'Sub-task', f'[{camada}] {h}', 'Done' if status == 'Done' else 'In Progress', c + timedelta(days=1), hk, sp, quem=random.choice(PESSOAS)); n += 1
for b in ['Preço some ao trocar de categoria', 'Cupom aceita valor negativo', 'Frete zerado para CEP inválido', 'Pix expira antes do prazo',
          'Comprovante sai sem o número do pedido', 'Login com Google volta para a tela inicial', 'CSV exporta acentos quebrados', 'Busca ignora maiúsculas']:
    ep = random.choice([h[3] for h in historias_L])
    st = random.choice(['To Do', 'In Progress', 'Done', 'Done'])
    item('LOJA', n, 'Bug', b, st, d('2026-10-20') + timedelta(days=random.randint(0, 38)), ep,
         [spL[2]] if st != 'Done' else [random.choice(spL[:2])], random.choice(['Highest', 'High', 'Medium']), random.choice(PESSOAS)); n += 1

# ---------- App de Entregas (APP): sem Qase, com versoes v1 x v2 ----------
spA = sprints_de(700, 'APP')
n = 1
for ep, cri, hs in [('Rastreio do pedido', '2026-08-04', ['Mapa com a posição do entregador', 'Aviso de pedido saiu para entrega']),
                    ('Avaliação da entrega', '2026-08-20', ['Dar nota ao entregador', 'Comentar a entrega']),
                    ('Entregas agendadas', '2026-11-16', ['Escolher dia e horário', 'Reagendar entrega', 'Lembrete na véspera'])]:
    ek = item('APP', n, 'Epic', ep, 'In Progress', d(cri)); n += 1
    for j, h in enumerate(hs):
        nova = cri >= '2026-11-13'
        st = ['To Do', 'In Progress', 'To Do'][j] if nova else 'Done'
        sp = [spA[2]] if nova and st != 'To Do' else ([] if nova else [spA[0]])
        item('APP', n, 'Story', h, st, d(cri) + timedelta(days=2 + j), ek, sp, quem=random.choice(PESSOAS)); n += 1

os.makedirs(os.path.join(DADOS, 'jira'), exist_ok=True)
json.dump({'issues': {'nodes': nodes}}, open(os.path.join(DADOS, 'jira', 'searchJira-1.txt'), 'w', encoding='utf-8'), ensure_ascii=False)

# ---------- Qase bruto (LOJA) ----------
suites = [{'id': 1, 'title': 'Loja Online', 'parent_id': None}]
for i, ep in enumerate(EPICOS_L):
    suites.append({'id': 10 + i, 'title': ep, 'parent_id': 1})
casos, resultados, cid = [], [], 100
for hk, h, status, ek in historias_L:
    if status == 'To Do' and random.random() < .6:
        continue  # historia sem caso: aparece como lacuna
    suite = 10 + list(EPICOS_L).index(next(e for e, hs in EPICOS_L.items() if h in hs))
    for k in range(random.randint(1, 3)):
        cid += 1
        casos.append({'id': cid, 'title': f'[{hk}] {h} · cenário {k + 1}', 'suite_id': suite, 'priority': 2, 'severity': 3, 'created': '2026-10-15T10:00:00Z'})
        if status != 'To Do' and random.random() < .85:
            st = random.choices(['passed', 'failed', 'blocked', 'skipped'], [8, 2, 1, 1])[0]
            resultados.append({'case_id': cid, 'status': st, 'end_time': f'2026-11-{random.randint(10, 28):02d}T15:00:00Z', 'run_id': random.choice([1, 2, 3])})
runs = [{'id': 1, 'title': 'Regressão Sprint 1', 'status_text': 'complete', 'start_time': '2026-11-07T10:00:00Z', 'end_time': '2026-11-08T18:00:00Z',
         'stats': {'total': 30, 'passed': 25, 'failed': 3, 'blocked': 1, 'skipped': 1, 'retest': 0, 'untested': 0}},
        {'id': 2, 'title': 'Regressão Sprint 2', 'status_text': 'complete', 'start_time': '2026-11-21T10:00:00Z', 'end_time': '2026-11-22T18:00:00Z',
         'stats': {'total': 34, 'passed': 30, 'failed': 2, 'blocked': 0, 'skipped': 2, 'retest': 0, 'untested': 0}},
        {'id': 3, 'title': 'Smoke Sprint 3', 'status_text': 'active', 'start_time': '2026-11-20T10:00:00Z', 'end_time': None,
         'stats': {'total': 12, 'passed': 5, 'failed': 1, 'blocked': 0, 'skipped': 0, 'retest': 0, 'untested': 6}}]
defeitos = [{'id': 1, 'title': 'Cupom aceita valor negativo', 'status': 'open', 'severity': 'major', 'created': '2026-11-21T10:00:00Z'},
            {'id': 2, 'title': 'Frete zerado para CEP inválido', 'status': 'resolved', 'severity': 'normal', 'created': '2026-11-08T10:00:00Z'}]
os.makedirs(os.path.join(DADOS, 'qase'), exist_ok=True)
json.dump({'case': casos, 'suite': suites, 'run': runs, 'result': resultados, 'defect': defeitos},
          open(os.path.join(DADOS, 'qase', 'LOJA.json'), 'w', encoding='utf-8'), ensure_ascii=False)

# ---------- relatorio JSON do Playwright (LOJA), um project por perfil ----------
ARQS = {'01-catalogo.spec.ts': 'Catálogo de produtos', '02-carrinho.spec.ts': 'Carrinho de compras',
        '03-pagamento.spec.ts': 'Pagamento', '04-conta.spec.ts': 'Conta do cliente'}
pw_suites, qid = [], 100
for arq, ep in ARQS.items():
    specs = []
    for hk, h, status, ek in historias_L:
        if h not in EPICOS_L[ep] or status == 'To Do':
            continue
        for ac in range(1, random.randint(2, 4)):
            qid += 1
            tests = []
            for perfil in ('Cliente', 'Administrador'):
                st = random.choices(['expected', 'unexpected', 'flaky', 'skipped'], [14, 2, 1, 1])[0]
                erro = [{'message': f'\x1b[31mError: {h.lower()} deve mostrar o total atualizado\x1b[39m\nExpected: "R$ 120,00"\nReceived: "R$ 0,00"'}] if st == 'unexpected' else []
                tests.append({'projectName': perfil, 'status': st, 'annotations': [{'type': 'qase', 'description': str(qid)}],
                              'results': [{'status': 'failed' if st == 'unexpected' else 'passed', 'duration': random.randint(900, 9000),
                                           'startTime': '2026-11-30T14:00:00.000Z', 'errors': erro}]})
            specs.append({'title': f'{h}: critério AC{ac:02d}', 'tags': [f'{hk}:AC{ac:02d}'], 'tests': tests})
    pw_suites.append({'title': arq, 'file': arq, 'specs': [], 'suites': [{'title': ep, 'file': arq, 'specs': specs, 'suites': []}]})
os.makedirs(os.path.join(AQUI, 'entrada'), exist_ok=True)
json.dump({'suites': pw_suites, 'stats': {'startTime': '2026-11-30T14:00:00.000Z', 'duration': 412000}},
          open(os.path.join(AQUI, 'entrada', 'playwright-resultados.json'), 'w', encoding='utf-8'), ensure_ascii=False)

# ---------- Git, pair testing e datas das fotos ----------
chaves = {}
for hk, h, status, ek in historias_L:
    if status == 'Done':
        chaves[hk] = {'amb': {'Homologação': '2026-11-25', 'Produção': '2026-11-27'}, 'br': [], 'repos': ['loja-web']}
    elif status == 'Code Review':
        chaves[hk] = {'amb': {'Homologação': '2026-11-29'}, 'br': [], 'repos': ['loja-web', 'loja-api']}
    elif status == 'In Progress':
        chaves[hk] = {'amb': {}, 'br': [['loja-web', f'feature/{hk}', '2026-11-30']], 'repos': ['loja-web']}
# Subidas de exemplo: merges que levaram tarefas para cada ambiente (o cartão "O que está no ar").
feitas = [h[0] for h in historias_L if h[2] == 'Done']
revisao = [h[0] for h in historias_L if h[2] == 'Code Review']
def ev(dia, hora, sha, autor, msg, chaves, repo='loja-web'):
    return {'data': dia, 'quando': f'{dia}T{hora}:00-03:00', 'sha': sha, 'autor': autor, 'msg': msg, 'chaves': chaves, 'repo': repo}
ev_homolog = [ev('2026-11-29', '16:40', 'a1c9e02', 'Bruno Costa', f'Merge pull request #48 from feature/{revisao[0]}', revisao[:2]),
              ev('2026-11-27', '11:05', '7d03b4f', 'Ana Lima', f'Merge pull request #46 from feature/{feitas[0]}', feitas[:3], 'loja-api'),
              ev('2026-11-25', '15:20', '3e8a1c7', 'Diego Alves', f'Merge pull request #44 from feature/{feitas[3]}', feitas[3:6])]
ev_prod = [ev('2026-11-27', '18:30', '9b4f2d1', 'Carla Souza', 'Merge pull request #47 from develop (release 1.4)', feitas[:6])]
rep = lambda u: {'loja-web': {'ultimo': u, 'atras': 0, 'aFrente': 0}, 'loja-api': {'ultimo': u, 'atras': 0, 'aFrente': 0}}
git = {'LOJA': {'ambientes': [
    {'tag': 'Homologação', 'nome': 'Homologação', 'branch': 'develop', 'deploy': 'automatico', 'porque': 'Entrar na develop publica em homologação.', 'repos': rep('2026-11-29'), 'semBranch': [], 'eventos': ev_homolog},
    {'tag': 'Produção', 'nome': 'Produção', 'branch': 'main', 'deploy': 'manual', 'porque': 'A main sobe quando alguém aprova o release.', 'repos': rep('2026-11-27'), 'semBranch': [], 'eventos': ev_prod}],
    'repos': ['loja-web', 'loja-api'], 'chaves': chaves}, 'APP': {'ambientes': [], 'repos': [], 'chaves': {}}}
json.dump(git, open(os.path.join(DADOS, 'git.json'), 'w', encoding='utf-8'), ensure_ascii=False)
prontas = [h[0] for h in historias_L if h[2] == 'Done'][:4]
json.dump({k: '2026-11-2' + str(i + 1) for i, k in enumerate(prontas)}, open(os.path.join(DADOS, 'pair-testing.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'jira': iso(HOJE), 'qase': iso(HOJE), 'git': iso(HOJE)}, open(os.path.join(DADOS, 'fontes.json'), 'w', encoding='utf-8'), indent=1)

# ---------- passa pelos coletores do kit ----------
amb = {**os.environ, 'PAINEL_RAIZ': AQUI, 'PYTHONUTF8': '1'}
fonte = os.path.join(KIT, 'painel-fonte')
for passo in (['consol.py'], ['prep.py'], ['qprep.py'], ['playwright_para_auto.py', os.path.join(AQUI, 'entrada', 'playwright-resultados.json')]):
    r = subprocess.run([sys.executable, os.path.join(fonte, passo[0]), *passo[1:]], env=amb)
    if r.returncode:
        sys.exit(f'{passo[0]} falhou')
# a foto do Qase fica com a data do exemplo, nao a de hoje
json.dump({'jira': iso(HOJE), 'qase': iso(HOJE), 'git': iso(HOJE)}, open(os.path.join(DADOS, 'fontes.json'), 'w', encoding='utf-8'), indent=1)
print('exemplo gerado em exemplo/dados')
