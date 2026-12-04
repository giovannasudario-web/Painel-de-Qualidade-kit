"""Remonta o painel e publica na Vercel, com login pelo Google restrito ao seu dominio.

    py publicar.py

Primeira vez (uma vez so, detalhado no README, "Publicar com login"):
  1. npx vercel login                 entra na sua conta da Vercel
  2. npx vercel link                  cria ou escolhe o projeto (grava .vercel/project.json)
  3. Nas variaveis do projeto na Vercel: GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET,
     SESSION_SECRET e PAINEL_URL (e JIRA_EMAIL/JIRA_TOKEN para o botao "Atualizar o Jira")

Publica de uma pasta temporaria, so com os arquivos liberados: o painel, o proxy.js
(o login), vercel.json e package*.json. Dados brutos e scripts nao sobem.
"""
import os, re, shutil, subprocess, sys, tempfile

RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(RAIZ, 'painel-fonte'))
import config  # noqa: E402
sys.stdout.reconfigure(encoding='utf-8')
ARQUIVOS = ['painel-qualidade.html', 'proxy.js', 'vercel.json', 'package.json', 'package-lock.json', '.vercelignore']
NPX = 'npx.cmd' if os.name == 'nt' else 'npx'


def main():
    r = subprocess.run([sys.executable, os.path.join(RAIZ, 'painel-fonte', 'build.py')], env={**os.environ, 'PYTHONUTF8': '1'})
    if r.returncode:
        sys.exit('A montagem falhou; nada foi publicado.')
    # O painel vazio (sem dados do time) não vai para a internet.
    if not config.tem_dados(config.carregar()):
        sys.exit('Ainda nao ha dados do time: rode py atualizar.py antes de publicar. Nada foi publicado.')
    projeto = os.path.join(RAIZ, '.vercel', 'project.json')
    if not os.path.exists(projeto):
        sys.exit('Falta ligar a pasta a um projeto da Vercel. Rode uma vez: npx vercel link (detalhes no README).')
    if not __import__('json').load(open(os.path.join(RAIZ, 'painel.config.json'), encoding='utf-8')).get('login', {}).get('dominio'):
        print('Aviso: login.dominio esta vazio no painel.config.json; sem DOMINIO_PERMITIDO na Vercel, ninguem entra.')

    pasta = os.path.join(tempfile.gettempdir(), 'painel-qualidade-deploy')
    shutil.rmtree(pasta, ignore_errors=True)
    os.makedirs(os.path.join(pasta, '.vercel'))
    for a in ARQUIVOS:
        if os.path.exists(os.path.join(RAIZ, a)):
            shutil.copy2(os.path.join(RAIZ, a), pasta)
    shutil.copy2(projeto, os.path.join(pasta, '.vercel'))

    print('\n== Publicando em producao')
    r = subprocess.run([NPX, '--yes', 'vercel@latest', 'deploy', '--prod', '--yes'], cwd=pasta, capture_output=True, text=True, encoding='utf-8', errors='replace')
    print(r.stdout[-2000:], r.stderr[-2000:])
    if r.returncode:
        sys.exit('O deploy falhou. A mensagem da Vercel esta acima.')
    m = re.search(r'https://\S+\.vercel\.app', r.stdout + r.stderr)
    print(f'No ar: {m.group(0)}' if m else 'Publicado. Procure o endereco "Production" acima.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
