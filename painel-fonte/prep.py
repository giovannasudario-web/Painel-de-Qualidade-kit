"""Transforma a lista consolidada no formato compacto que o painel embute.

    py prep.py          # dados/lista.json -> dados/data.json
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config as C  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
entrada = sys.argv[1] if len(sys.argv) > 1 else os.path.join(C.DADOS, 'lista.json')
saida = sys.argv[2] if len(sys.argv) > 2 else os.path.join(C.DADOS, 'data.json')
L = json.load(open(entrada, encoding='utf-8'))
by = {i['k']: i for i in L}


def epic(i, d=0):
    """O epico de uma subtarefa esta acima da tarefa-mae: sobe pela cadeia de pais."""
    if i['t'] == 'Épico':
        return i['k']
    if not i['ep'] or d > 4:
        return None
    par = by.get(i['ep'])
    return epic(par, d + 1) if par else None


epics = {i['k']: i['s'] for i in L if i['t'] == 'Épico'}
rows = [[i['k'], i['s'], i['t'], i['st'], i['sc'], i['pr'] or '', i['a'] or '', i['c'], i['r'] or '',
         epic(i) or '', i['ep'] or '', [s['id'] for s in i.get('sp', [])], i.get('scd', '')] for i in L]
# Uma entrada por sprint, com o projeto de quem a usa.
sprints = {}
for i in L:
    for s in i.get('sp', []):
        sprints[s['id']] = dict(n=s['n'], st=s['st'], i=s['i'], f=s['f'], c=s['c'], p=i['k'].split('-')[0])
json.dump({'rows': rows, 'epics': epics, 'sprints': sprints}, open(saida, 'w', encoding='utf-8'),
          ensure_ascii=False, separators=(',', ':'))
print(f'data.json: {len(rows)} itens, {len(epics)} epicos, {len(sprints)} sprints'
      f'{" · " + str(sum(1 for r in rows if not r[9])) + " sem epico" if rows else ""}')
