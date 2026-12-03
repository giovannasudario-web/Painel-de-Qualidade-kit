"""Baixa do Qase os casos, suites, execucoes, resultados e defeitos de cada projeto.

    QT=<token do Qase> py qfetch.py        # grava dados/qase/<CHAVE>.json

O token fica so no ambiente (QT), nunca em arquivo. Os projetos e o codigo de cada um
no Qase vem do painel.config.json ("qase" no projeto; sem ele, o codigo e a chave do Jira).
"""
import json, os, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config as C  # noqa: E402

T = os.environ.get('QT')
if not T:
    sys.exit('Falta o token do Qase na variavel QT (Qase -> Workspace settings -> API tokens).')
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(C.DADOS, 'qase')
os.makedirs(out, exist_ok=True)


def get(path):
    req = urllib.request.Request('https://api.qase.io/v1/' + path, headers={'Token': T, 'accept': 'application/json'})
    return json.load(urllib.request.urlopen(req, timeout=60))


def allp(ep, code):
    res, off = [], 0
    while True:
        d = get(f'{ep}/{code}?limit=100&offset={off}')['result']
        res += d['entities']; off += 100
        if off >= d.get('filtered', d.get('total', 0)):
            break
    return res


for chave, code in C.qase_de(C.carregar()).items():
    D = {}
    for ep in ('case', 'suite', 'run', 'result', 'defect'):
        try:
            D[ep] = allp(ep, code)
        except Exception as e:
            D[ep] = []
            print(code, ep, 'ERRO', e)
        print(f'{code} {ep}: {len(D[ep])}')
    json.dump(D, open(os.path.join(out, f'{chave}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
