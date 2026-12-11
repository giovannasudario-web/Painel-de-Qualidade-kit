"""Junta o que o qfetch.py baixou com o Jira e grava o formato que o painel embute.

    py qprep.py        # dados/qase/*.json + dados/data.json -> dados/qase.json

O caso se liga a historia pela chave do Jira no comeco do titulo: "[ABC-12] Login ..."
ou "ABC-12 Login ...". Caso sem chave aparece no Qase, mas nao conta na cobertura.
"""
import collections, json, os, re, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config as C  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
cfg = C.carregar()
J = C.ler_json(os.path.join(C.DADOS, 'data.json'), {'rows': []})  # sem Jira: os casos aparecem sem ligar às histórias
jk = {r[0]: r for r in J['rows']}
OUT = {}
for chave in C.qase_de(cfg):
    f = os.path.join(C.DADOS, 'qase', f'{chave}.json')
    if not os.path.exists(f):
        print(f'{chave}: sem {f}; rode o qfetch.py'); continue
    D = json.load(open(f, encoding='utf-8'))
    suites = {s['id']: s for s in D['suite']}

    def topo(sid, d=0):
        """Suite logo abaixo da raiz: e por ela que o painel agrupa."""
        s = suites.get(sid)
        if not s or not s.get('parent_id') or d > 6:
            return sid
        return topo(s['parent_id'], d + 1)

    last, cnt = {}, collections.Counter()
    for r in sorted(D['result'], key=lambda r: r.get('end_time') or ''):
        last[r['case_id']] = (r['status'], (r.get('end_time') or '')[:10], r['run_id']); cnt[r['case_id']] += 1
    cases, sem_chave, fora = [], 0, 0
    for c in D['case']:
        m = re.match(r'\s*\[?([A-Z][A-Z0-9]+-\d+)', c['title'])
        k = m.group(1) if m else ''
        if not k: sem_chave += 1
        elif k not in jk: fora += 1
        l = last.get(c['id'], ('', '', 0))
        cases.append([c['id'], k, c['title'], c['suite_id'], topo(c['suite_id']), c['priority'], c['severity'],
                      l[0], l[1], l[2], cnt[c['id']], (c.get('created') or '')[:10]])
    print(f'{chave}: {len(cases)} casos' + (f' · {sem_chave} sem chave do Jira no titulo · {fora} com chave que nao esta no Jira'
                                             if C.usa_jira(cfg) else ''))
    s = lambda r, k: (r.get('stats') or {}).get(k, 0)
    runs = [[r['id'], r['title'], r['status_text'], (r.get('start_time') or '')[:10], (r.get('end_time') or '')[:10],
             s(r, 'total'), s(r, 'passed'), s(r, 'failed'), s(r, 'blocked'), s(r, 'skipped'), s(r, 'retest'), s(r, 'untested')] for r in D['run']]
    defs = [[d['id'], d['title'], d['status'], d['severity'], (d.get('created') or '')[:10]] for d in D['defect']]
    st = {s_['id']: [s_['title'], s_.get('parent_id')] for s_ in D['suite']}
    OUT[chave] = dict(cases=cases, runs=runs, defects=defs, suites=st, results=len(D['result']))
json.dump(OUT, open(os.path.join(C.DADOS, 'qase.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
C.gravar_fonte('qase', time.strftime('%Y-%m-%d'))
print('qase.json gravado')
