"""Diagnóstico: confere cada fonte do painel e diz o que falta e como resolver.

    py verificar.py             # testa os acessos (Jira, Qase, Git)
    py verificar.py --sem-rede  # só confere arquivos e configuração

Não grava nada. As credenciais vão apenas para o Jira, o Qase e o Git configurados.
"""
import base64, json, os, shutil, subprocess, sys, urllib.error, urllib.request

RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(RAIZ, 'painel-fonte'))
import config as C  # noqa: E402  (carrega o .env)

sys.stdout.reconfigure(encoding='utf-8')
SEM_REDE = '--sem-rede' in sys.argv
pendencias = []
PROXIMO = ['py atualizar.py']  # o comando do dia a dia, conforme as ferramentas ligadas


def linha(estado, texto, resolver=''):
    marca = {'ok': '[ok]', 'x': '[x] ', 'off': '[--]', 'aviso': '[!] '}[estado]
    print(f'  {marca} {texto}')
    if resolver and estado in ('x', 'aviso'):
        print(f'        → {resolver}')
        pendencias.append(resolver)


def secao(t): print(f'\n{t}')


def get_json(url, headers):
    req = urllib.request.Request(url, headers={'Accept': 'application/json', **headers})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def main():
    print('Painel de Qualidade · verificação')
    secao('Base')
    linha('ok' if sys.version_info >= (3, 10) else 'x', f'Python {sys.version.split()[0]}', 'instale o Python 3.10 ou mais novo')
    if not os.path.exists(C.CONFIG):
        linha('x', 'painel.config.json não existe', 'rode py iniciar.py')
        return fim()
    cfg = json.load(open(C.CONFIG, encoding='utf-8'))
    projetos = cfg.get('projetos') or []
    linha('ok' if projetos else 'x', f'painel.config.json · {len(projetos)} projeto(s): {", ".join(p["chave"] for p in projetos)}',
          'rode py iniciar.py --so jira')
    if C.usa_jira(cfg) or C.qase_de(cfg):  # só o Jira e o Qase pedem token
        linha('ok' if os.path.exists(C.ENV) else 'aviso', '.env com os tokens' if os.path.exists(C.ENV) else '.env não existe (os tokens precisam estar no terminal)',
              'rode py iniciar.py e aceite gravar o .env')

    secao('Jira')
    if not C.usa_jira(cfg):
        linha('off', 'desligado (o painel mostra só as outras ferramentas ligadas)')
    site = C.site_jira(cfg) if C.usa_jira(cfg) else ''
    email, token = os.environ.get('JIRA_EMAIL'), os.environ.get('JIRA_TOKEN')
    if C.usa_jira(cfg):
        linha('ok' if site else 'x', f'site: {site or "não configurado"}', 'rode py iniciar.py --so jira')
    if C.usa_jira(cfg):
        linha('ok' if email and token else 'x', 'JIRA_EMAIL e JIRA_TOKEN definidos' if email and token else 'faltam JIRA_EMAIL e/ou JIRA_TOKEN',
          'rode py iniciar.py --so jira (o token sai de id.atlassian.com > Segurança > Tokens de API)')
    if site and email and token and not SEM_REDE:
        auth = {'Authorization': 'Basic ' + base64.b64encode(f'{email}:{token}'.encode()).decode()}
        try:
            eu = get_json(f'https://{site}/rest/api/3/myself', auth)
            linha('ok', f'conectado como {eu.get("displayName")}')
            for p in projetos:
                try:
                    get_json(f'https://{site}/rest/api/3/project/{p["chave"]}', auth)
                    linha('ok', f'projeto {p["chave"]} acessível')
                except urllib.error.HTTPError as e:
                    linha('x', f'projeto {p["chave"]}: o Jira respondeu {e.code}', 'confira a chave ou peça acesso "Browse Projects" ao projeto')
        except urllib.error.HTTPError as e:
            linha('x', f'o Jira respondeu {e.code}', 'e-mail ou token errado: rode py iniciar.py --so jira')
        except Exception as e:
            linha('x', f'sem conexão com {site} ({e})', 'confira o endereço e a internet')

    secao('Qase')
    qase = C.qase_de(cfg)
    if not qase:
        linha('off', 'desligado (o painel funciona sem ele)')
    else:
        qt = os.environ.get('QT')
        linha('ok' if qt else 'x', 'token QT definido' if qt else 'falta o token QT', 'rode py iniciar.py --so qase')
        if qt and not SEM_REDE:
            for chave, code in qase.items():
                try:
                    get_json(f'https://api.qase.io/v1/project/{code}', {'Token': qt})
                    linha('ok', f'{chave} → projeto {code} no Qase')
                except urllib.error.HTTPError as e:
                    linha('x', f'{chave} → {code}: o Qase respondeu {e.code}', 'confira o código do projeto: py iniciar.py --so qase')
                except Exception as e:
                    linha('x', f'sem conexão com o Qase ({e})', 'confira a internet')

    secao('Fluxo do time')
    regras = C.ler_json(os.path.join(C.RAIZ, 'regras.json'), {})
    for p in projetos:
        mods, r = p.get('modulos', []), regras.get(p['chave']) or {}
        if 'sprint' not in mods:
            linha('off', f'{p["chave"]}: sem cartão da sprint e sem pair testing')
            continue
        extra = []
        if (r.get('limiteDev') or {}).get('dias'):
            extra.append(f'{r["limiteDev"]["dias"]} dia(s) úteis da QA no fim da sprint')
        if r.get('prontoParaTeste'):
            extra.append('pronto também em: ' + ', '.join(r['prontoParaTeste']))
        linha('ok', f'{p["chave"]}: cartão da sprint · pair testing {"ligado" if "pair" in mods else "desligado"}'
              + (' · ' + ' · '.join(extra) if extra else ''))

    secao('Git (análise de deploy)')
    repos = C.ler_json(os.path.join(C.RAIZ, 'repos.json'), {})
    com_repo = {k: v for k, v in repos.items() if not k.startswith('_') and (v or {}).get('repos')}
    if not com_repo:
        linha('off', 'desligado (a área de deploy some do menu)')
    elif not shutil.which('git'):
        linha('x', 'o Git não está instalado', 'instale o Git (git-scm.com)')
    else:
        for k, v in com_repo.items():
            esperadas = [a['branch'] for a in v.get('ambientes', [])]
            for r in v['repos']:
                if SEM_REDE:
                    linha('ok', f'{k}: {r["nome"]} configurado')
                    continue
                res = subprocess.run(['git', 'ls-remote', '--heads', r['url']], capture_output=True, text=True,
                                     env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'}, timeout=60)
                if res.returncode:
                    linha('x', f'{k}: sem acesso a {r["url"]}', 'confira a URL ou faça login no Git com uma conta que veja o repositório')
                    continue
                tem = {l.split('refs/heads/', 1)[1] for l in res.stdout.splitlines() if 'refs/heads/' in l}
                falta = [b for b in esperadas if b not in tem]
                linha('aviso' if falta else 'ok', f'{k}: {r["nome"]}' + (f' sem as branches {", ".join(falta)}' if falta else f' · {len(esperadas)} ambiente(s)'),
                      'rode py iniciar.py --so git' if falta else '')

    secao('Dados e painel')
    fontes = C.ler_json(os.path.join(C.DADOS, 'fontes.json'), {})
    so_testes = not (C.usa_jira(cfg) or C.qase_de(cfg) or C.usa_git(cfg))
    PROXIMO[0] = 'rode os testes e depois py atualizar.py --automacao resultados.json' if so_testes else 'py atualizar.py'
    coletar = ('rode os testes com --reporter=json e depois py atualizar.py --automacao resultados.json' if so_testes
               else 'rode py atualizar.py')
    if C.usa_jira(cfg):
        tem_jira = os.path.exists(os.path.join(C.DADOS, 'data.json'))
        linha('ok' if tem_jira else 'aviso', f'última coleta do Jira: {fontes.get("jira")}' if tem_jira else 'nenhuma coleta do Jira ainda', 'rode py atualizar.py')
    html = os.path.join(RAIZ, 'painel-qualidade.html')
    cabeca = open(html, encoding='utf-8', errors='ignore').read(3000) if os.path.exists(html) else ''
    if 'name="painel-origem" content="vazio"' in cabeca:
        linha('aviso', 'o painel-qualidade.html ainda é o painel vazio (sem dados do time)', coletar)
    elif 'name="painel-origem" content="exemplo"' in cabeca:
        linha('aviso', 'o painel-qualidade.html montado é o de exemplo (dados fictícios)', 'rode py atualizar.py para montar o painel do seu time')
    else:
        linha('ok' if os.path.exists(html) else 'aviso', 'painel-qualidade.html montado' if os.path.exists(html) else 'painel ainda não montado', coletar)

    secao('Testes automatizados')
    auto = [p['chave'] for p in projetos if 'automacao' in p.get('modulos', [])]
    if not auto:
        linha('off', 'desligado')
    else:
        tem = os.path.exists(os.path.join(C.DADOS, 'auto.json'))
        linha('ok' if tem else 'aviso', f'ligado em {", ".join(auto)}' + ('' if tem else ' · ainda sem resultados'),
              'rode os testes com --reporter=json e depois py atualizar.py --automacao resultados.json')

    secao('Publicação (opcional)')
    dom = (cfg.get('login') or {}).get('dominio')
    if not dom:
        linha('off', 'só local (sem login.dominio)')
    else:
        linha('ok' if shutil.which('npx') else 'x', 'Node.js instalado' if shutil.which('npx') else 'Node.js não instalado', 'instale o Node.js (nodejs.org) para publicar')
        vinc = os.path.exists(os.path.join(RAIZ, '.vercel', 'project.json'))
        linha('ok' if vinc else 'aviso', 'pasta ligada a um projeto da Vercel' if vinc else 'pasta ainda não ligada à Vercel', 'npx vercel login e npx vercel link (README, "Publicar com login")')
    return fim()


def fim():
    print()
    if pendencias:
        print(f'{len(pendencias)} pendência(s). Comece pela primeira:\n  {pendencias[0]}')
        return 1
    print(f'Tudo certo. Para atualizar o painel: {PROXIMO[0]}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
