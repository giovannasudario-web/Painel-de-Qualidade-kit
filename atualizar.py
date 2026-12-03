"""Coleta tudo o que estiver configurado e remonta o painel, em um comando.

    py atualizar.py                          # Jira (o que mudou), Qase, Git e montagem
    py atualizar.py --tudo                   # recoleta o Jira inteiro
    py atualizar.py --automacao saida.json   # tambem converte um relatorio do Playwright
    py atualizar.py --so-montar              # sem coletar nada, so remonta o HTML

Cada fonte e opcional: sem QT, o Qase fica como esta; sem repos no repos.json, o Git
e pulado. Os tokens vem do .env gravado pelo iniciar.py (ou do ambiente).
"""
import json, os, subprocess, sys

RAIZ = os.path.dirname(os.path.abspath(__file__))
FONTE = os.path.join(RAIZ, 'painel-fonte')
sys.path.insert(0, FONTE)
import config  # noqa: E402,F401  (carrega o .env no ambiente, que os coletores herdam)
sys.stdout.reconfigure(encoding='utf-8')
args = sys.argv[1:]


def rodar(script, *extra, ok=(0,)):
    print(f'\n== {script} {" ".join(extra)}'.rstrip())
    r = subprocess.run([sys.executable, os.path.join(FONTE, script), *extra], env={**os.environ, 'PYTHONUTF8': '1'})
    if r.returncode not in ok:
        sys.exit(f'{script} falhou (codigo {r.returncode}). A mensagem esta acima.')
    return r.returncode


def main():
    if not os.path.exists(os.path.join(RAIZ, 'painel.config.json')):
        sys.exit('Falta o painel.config.json. Rode primeiro: py iniciar.py')
    cfg = json.load(open(os.path.join(RAIZ, 'painel.config.json'), encoding='utf-8'))

    if '--so-montar' not in args:
        # Jira: 2 = nada mudou desde a ultima coleta; segue para montar mesmo assim.
        if os.environ.get('JIRA_EMAIL') and os.environ.get('JIRA_TOKEN'):
            rodar('coleta_jira.py', *(['--tudo'] if '--tudo' in args or not os.path.isdir(os.path.join(RAIZ, 'dados', 'jira')) else []), ok=(0, 2))
            rodar('consol.py')
            rodar('prep.py')
        elif not os.path.exists(os.path.join(RAIZ, 'dados', 'data.json')):
            sys.exit('\nAinda nao ha nenhuma coleta do Jira e faltam as credenciais. Rode py iniciar.py (ou py iniciar.py --so jira).\n'
                     'Token: id.atlassian.com > Gerenciar conta > Seguranca > Tokens de API.\n'
                     'Para ver o painel antes disso, com dados ficticios: py painel-fonte/build.py --exemplo')
        else:
            print('\n== Jira: sem credenciais (py iniciar.py --so jira); ficam os dados da ultima coleta.')

        usa_qase = (cfg.get('qase') or {}).get('ativo') is not False and any(p.get('qase') is not False for p in cfg['projetos'])
        if usa_qase and os.environ.get('QT'):
            rodar('qfetch.py')
            rodar('qprep.py')
        elif usa_qase:
            print('\n== Qase: sem o token (py iniciar.py --so qase); ficam os dados da ultima coleta.')

        repos = os.path.join(RAIZ, 'repos.json')
        if os.path.exists(repos) and any((v or {}).get('repos') for k, v in json.load(open(repos, encoding='utf-8')).items() if not k.startswith('_')):
            rodar('coleta_git.py')

    if '--automacao' in args:
        rodar('playwright_para_auto.py', os.path.abspath(args[args.index('--automacao') + 1]))

    if not os.path.exists(os.path.join(RAIZ, 'dados', 'data.json')):
        sys.exit('\nAinda nao ha dados do Jira para montar o painel. Rode py atualizar.py (sem --so-montar) com as credenciais\n'
                 'configuradas (py iniciar.py --so jira). Para ver o painel com dados ficticios: py painel-fonte/build.py --exemplo')
    rodar('build.py')
    print(f'\nPronto. Abra {os.path.join(RAIZ, "painel-qualidade.html")} no navegador, ou publique com: py publicar.py')
    return 0


if __name__ == '__main__':
    sys.exit(main())
