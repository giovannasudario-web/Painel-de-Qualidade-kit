"""Junta as coletas do Jira (dados/jira/*.txt) numa lista so, por chave: a coleta mais nova vence.

    py consol.py        # dados/jira -> dados/lista.json

O tipo de cada item sai normalizado (Épico, Subtarefa, História de Usuário, Bug ou o
nome original), para o painel funcionar com Jira em qualquer idioma: ver config.tipo_canonico.
"""
import collections, glob, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config as C  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
cfg = C.carregar()
origem = sys.argv[1] if len(sys.argv) > 1 else os.path.join(C.DADOS, 'jira')
saida = sys.argv[2] if len(sys.argv) > 2 else os.path.join(C.DADOS, 'lista.json')

out = {}
for f in sorted(glob.glob(os.path.join(origem, '*searchJira*.txt'))):
    d = json.load(open(f, encoding='utf-8'))
    for n in d['issues'].get('nodes', []):
        F = n['fields']; p = F.get('parent') or {}
        # fields.sprint vem do coleta_jira.py; customfield_10020 cobre coletas antigas
        sprints = F.get('sprint') or F.get('customfield_10020') or []
        out[n['key']] = dict(
            k=n['key'], p=F['project']['key'], s=F['summary'], t=C.tipo_canonico(F['issuetype'], cfg),
            st=F['status']['name'], sc=F['status']['statusCategory']['key'], pr=C.prioridade_canonica((F.get('priority') or {}).get('name')),
            a=(F.get('assignee') or {}).get('displayName'), c=F['created'][:10], r=(F.get('resolutiondate') or '')[:10] or None,
            ep=p.get('key'), eps=(p.get('fields') or {}).get('summary'), lb=F.get('labels') or [],
            sp=[dict(id=s['id'], n=s['name'], st=s['state'], b=s.get('boardId'), i=(s.get('startDate') or '')[:10],
                     f=(s.get('endDate') or '')[:10], c=(s.get('completeDate') or '')[:10]) for s in sprints],
            scd=(F.get('statuscategorychangedate') or '')[:10])

L = list(out.values())
json.dump(L, open(saida, 'w', encoding='utf-8'), ensure_ascii=False)
print(f'{len(L)} itens consolidados')
for proj in C.projetos(cfg):
    X = [i for i in L if i['p'] == proj]
    print(f'  {proj}: {len(X)} itens · tipos {dict(collections.Counter(i["t"] for i in X).most_common(6))}')
