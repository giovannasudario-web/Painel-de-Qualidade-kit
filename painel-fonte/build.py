"""Monta o painel: template.html + painel.config.json + dados/ -> painel-qualidade.html.

    py painel-fonte/build.py              # com a sua configuracao e os seus dados
    py painel-fonte/build.py --exemplo    # so para quem mantem o kit: dados ficticios (py exemplo/gerar_exemplo.py)
    py painel-fonte/build.py --saida X.html   # grava em outro lugar (o proxy.js vai junto)

Tambem grava o proxy.js (login da publicacao) com a configuracao embutida: o middleware
da Vercel sobe sozinho, sem arquivos vizinhos, entao ele nao pode ler o JSON na hora.
"""
import json, os, re, sys
from datetime import date, timedelta

sys.stdout.reconfigure(encoding='utf-8')
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
if '--exemplo' in sys.argv:
    os.environ['PAINEL_RAIZ'] = os.path.join(os.path.dirname(AQUI), 'exemplo')
import config as C  # noqa: E402  (depois de escolher a raiz)

SAIDA = os.path.abspath(sys.argv[sys.argv.index('--saida') + 1]) if '--saida' in sys.argv else os.path.join(C.KIT, 'painel-qualidade.html')

# O repositório não traz dado nenhum: até a pessoa configurar e fazer a primeira coleta, o painel
# é uma página vazia com o passo a passo (painel-fonte/vazio.py), em vez de um erro.
_cfg_previa = C.ler_json(C.CONFIG, None)
if _cfg_previa is None or not _cfg_previa.get('projetos') or not C.tem_dados(_cfg_previa):
    if '--exemplo' in sys.argv:
        sys.exit('Os dados de exemplo nao vem no repositorio. Para testar o kit, gere com: py exemplo/gerar_exemplo.py')
    import vazio
    open(SAIDA, 'w', encoding='utf-8').write(vazio.pagina(C))
    proximo = 'py iniciar.py' if not os.path.exists(C.CONFIG) else 'py atualizar.py'
    print(f'painel vazio montado em {SAIDA}: ainda sem dados do time. Proximo passo: {proximo}')
    sys.exit(0)

cfg = C.carregar()


def ler(n): return open(os.path.join(AQUI, n), encoding='utf-8').read()
# JSON dentro de <script>: '</' e '<!--' escapados para o HTML nao fechar nem abrir comentario no meio.
def js(v): return json.dumps(v, ensure_ascii=False).replace('</', r'<\/').replace('<!--', r'<\!--')
def dado(nome, padrao): return deslocar(js(C.ler_json(os.path.join(C.DADOS, nome), padrao)))


# Exemplo sempre atual: os dados ficticios tem datas fixas, e o painel de quem acabou de clonar
# mostraria "dados velhos" depois de uma semana. Com --exemplo, toda data AAAA-MM-DD dos dados e
# empurrada para que a coleta do Jira caia hoje. Os arquivos de exemplo/ nao mudam.
DESLOCA = 0
DATA = re.compile(r'\b(20\d\d-[01]\d-[0-3]\d)')


def deslocar(s):
    if not DESLOCA:
        return s
    def troca(m):
        try:
            return (date.fromisoformat(m.group(1)) + timedelta(days=DESLOCA)).isoformat()
        except ValueError:
            return m.group(1)
    return DATA.sub(troca, s)


# Dado pessoal: e-mail fora dos dominios de trabalho e de teste nao entra no painel. Resultados
# de teste podem trazer o e-mail pessoal de quem testou; o build troca por um rotulo ao montar.
# Dominios aceitos: o do login, os dos e-mails da QA e os de privacidade.dominiosPermitidos.
_login = cfg.get('login') or {}
DOMINIOS_OK = {d.lower() for d in ([_login.get('dominio') or ''] + [e.split('@')[-1] for e in _login.get('qa') or []]
               + ((cfg.get('privacidade') or {}).get('dominiosPermitidos') or [])
               + ['exemplo.com', 'exemplo.com.br', 'exemplo.invalid', 'example.com']) if d}
EMAIL = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}')


def dado_mascarado(nome, padrao):
    trocas = [0]
    def troca(m):
        if m.group(0).split('@')[1].lower() in DOMINIOS_OK:
            return m.group(0)
        trocas[0] += 1
        return 'e-mail pessoal de teste'
    s = EMAIL.sub(troca, dado(nome, padrao))
    if trocas[0]:
        print(f'{nome}: {trocas[0]} e-mail(s) fora dos dominios permitidos mascarado(s)')
    return s


def raiz(nome, padrao): return deslocar(js(C.ler_json(os.path.join(C.RAIZ, nome), padrao)))
def esc(s): return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


fontes = C.ler_json(os.path.join(C.DADOS, 'fontes.json'), {})
if '--exemplo' in sys.argv and fontes.get('jira'):
    DESLOCA = (date.today() - date.fromisoformat(fontes['jira'])).days
    fontes = {k: deslocar(v) if isinstance(v, str) else v for k, v in fontes.items()}
areas = cfg.get('areas') or {}
qase_ativo = (cfg.get('qase') or {}).get('ativo') is not False

# Area "Code review (dev)": arquivos das skills em plugins/, se a area estiver ligada.
cr, tpl = [], ''
if areas.get('codereview'):
    SKILLS = {'dev-code-review': ('SKILL.md', 'references/checklist.md', 'references/git-template.md'),
              'dev-pr-description': ('SKILL.md', 'references/pr-template.md')}
    for sk, arqs in SKILLS.items():
        base = os.path.join(C.KIT, 'plugins', sk, 'skills', sk)
        for p in arqs:
            f = os.path.join(base, p)
            if os.path.exists(f):
                cr.append({'caminho': f'{sk}/{p}', 'conteudo': open(f, encoding='utf-8').read().replace('\r\n', '\n')})
            else:
                print(f'aviso: {sk}/{p} nao encontrado em plugins/')
    f = os.path.join(C.KIT, '.github', 'pull_request_template.md')
    tpl = open(f, encoding='utf-8').read().replace('\r\n', '\n') if os.path.exists(f) else ''

titulo = cfg.get('titulo') or 'Painel de Qualidade'
marca = ' · '.join(x for x in [cfg.get('organizacao'), 'Jira' if C.usa_jira(cfg) else '', 'Qase' if qase_ativo else ''] if x)
botoes = '\n      '.join(
    f'<button type="button" id="p-{esc(p["chave"])}" data-proj="{esc(p["chave"])}">{esc(p.get("nome") or p["chave"])}'
    f'<span class="k">{esc(p["chave"])}</span></button>' for p in cfg['projetos'])

t = ler('template.html')
trocas = [
    ('/*TITULO*/', esc(titulo)),
    ('/*MARCA*/', esc(marca)),
    ('<!--PROJETOS-->', botoes),
    ('/*CONFIG*/', js(cfg)),
    ('/*CODEREVIEW*/', js(cr)),
    ('/*PRTPL*/', js(tpl)),
    ('/*CSS*/', ler('estilo-apple.css')),
    ('/*DATA*/', dado('data.json', {'rows': [], 'epics': {}, 'sprints': {}})),  # Jira desligado: lista vazia
    ('/*QASE*/', dado('qase.json', {}) if qase_ativo else '{}'),
    ('/*AUTO*/', dado_mascarado('auto.json', {})),
    ('/*LAYOUT*/', dado_mascarado('layout.json', {})),
    ('/*PAIR*/', dado_mascarado('pair-testing.json', {})),
    ('/*REGRAS*/', raiz('regras.json', {})),
    ('/*GIT*/', dado('git.json', {})),
    ('/*CAUSAS*/', dado_mascarado('causas.json', {})),
    ('/*SNAPSHOT*/', json.dumps(fontes.get('jira'))),
    ('/*QSNAP*/', json.dumps(fontes.get('qase'))),
    ('/*GSNAP*/', json.dumps(fontes.get('git'))),
]
for marca_, valor in trocas:
    if marca_ not in t:
        sys.exit(f'{marca_} nao esta no template: ele mudou?')
    t = t.replace(marca_, valor, 1)
    assert marca_ not in t, f'{marca_} aparece mais de uma vez no template'
# Marca de origem: o verificar.py avisa quando o painel montado ainda é o de exemplo.
ORIGEM = 'exemplo' if '--exemplo' in sys.argv else 'time'
t = t.replace('<meta charset="utf-8">', f'<meta charset="utf-8">\n<meta name="painel-origem" content="{ORIGEM}">', 1)
open(SAIDA, 'w', encoding='utf-8').write(t)

# proxy.js: a parte da configuracao que o login e o botao "Atualizar o Jira" precisam.
login = cfg.get('login') or {}
pcfg = {'organizacao': cfg.get('organizacao') or '', 'titulo': titulo,
        'dominio': login.get('dominio') or '', 'qa': login.get('qa') or [],
        'site': C.site_jira(cfg), 'projetos': C.projetos(cfg),
        'tipos': (cfg.get('jira') or {}).get('tipos') or {}}
proxy = ler('proxy.base.js')
assert '/*PROXYCFG*/' in proxy, 'proxy.base.js sem a marca /*PROXYCFG*/'
open(os.path.join(os.path.dirname(SAIDA), 'proxy.js'), 'w', encoding='utf-8').write(proxy.replace('/*PROXYCFG*/', json.dumps(pcfg, ensure_ascii=False), 1))

# Script principal separado, para conferir a sintaxe com: node --check painel-fonte/chk.js
script = re.findall(r'<script>(.*?)</script>', t, re.S)[-1]
open(os.path.join(AQUI, 'chk.js'), 'w', encoding='utf-8').write(script)
print(f'painel montado em {SAIDA} · {len(cfg["projetos"])} projeto(s) · '
      f'jira {fontes.get("jira", "sem foto") if C.usa_jira(cfg) else "desligado"} · qase {fontes.get("qase", "sem foto") if qase_ativo else "desligado"} · git {fontes.get("git", "sem foto")}')
