"""Painel vazio: o que quem acabou de clonar vê antes de inserir os dados do próprio time.

O repositório não traz dado nenhum. Enquanto faltar a configuração ou a primeira coleta, o
build.py grava esta página no lugar do painel: ela mostra em que passo a pessoa está e o
comando seguinte.
"""
import html, json, os


def _passo(n, titulo, texto, comando, feito, atual):
    estado = 'feito' if feito else ('atual' if atual else 'depois')
    rotulo = {'feito': 'feito', 'atual': 'agora', 'depois': ''}[estado]
    return (f'<li class="passo {estado}"><span class="num">{"✓" if feito else n}</span><div>'
            f'<b>{titulo}</b>{f" <span class=tag>{rotulo}</span>" if rotulo else ""}<p>{texto}</p>'
            f'<code>{html.escape(comando)}</code></div></li>')


def pagina(C):
    cfg = json.load(open(C.CONFIG, encoding='utf-8')) if os.path.exists(C.CONFIG) else {}
    projetos = cfg.get('projetos') or []
    credenciais = bool(os.environ.get('JIRA_EMAIL') and os.environ.get('JIRA_TOKEN'))
    configurado = bool(projetos and (cfg.get('jira') or {}).get('site'))
    coletado = os.path.exists(os.path.join(C.DADOS, 'data.json'))
    titulo = html.escape(cfg.get('titulo') or 'Painel de Qualidade')
    org = html.escape(cfg.get('organizacao') or '')
    lista = ''.join(f'<span class="proj">{html.escape(p.get("nome") or p["chave"])} <small>{html.escape(p["chave"])}</small></span>'
                    for p in projetos)
    passos = ''.join([
        _passo(1, 'Ligue o painel às ferramentas do time',
               'Seis passos guiados: Jira, Qase, fluxo do time (sprints e pair testing), Git, automação e publicação. '
               'Cada acesso é testado na hora.', 'py iniciar.py', configurado and credenciais, not (configurado and credenciais)),
        _passo(2, 'Confira o que está ligado', 'Mostra o que falta em cada fonte e o comando que resolve.',
               'py verificar.py', False, False),
        _passo(3, 'Traga os dados e monte o painel', 'Coleta o Jira, o Qase e o Git e monta este painel com os dados do time.',
               'py atualizar.py', coletado, configurado and credenciais and not coletado),
    ])
    return f'''<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="painel-origem" content="vazio">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{titulo} · sem dados ainda</title>
<style>
:root{{--bg:#f5f5f7;--card:#fff;--ink:#1d1d1f;--muted:#6e6e73;--line:#e3e3e8;--azul:#0071e3;--verde:#1e8e3e;--azul-bg:#e8f1fd}}
@media (prefers-color-scheme:dark){{:root{{--bg:#111113;--card:#1c1c1f;--ink:#f5f5f7;--muted:#a1a1a6;--line:#2c2c30;--azul:#4b9dff;--verde:#4cc26d;--azul-bg:#14243a}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 -apple-system,"Segoe UI",Inter,Arial,sans-serif}}
main{{max-width:760px;margin:0 auto;padding:56px 16px}}
.marca{{display:flex;align-items:center;gap:12px;color:var(--muted);font-size:14px}}
.marca span{{width:34px;height:34px;border-radius:9px;background:linear-gradient(160deg,#5ac8fa,#007aff);color:#fff;display:grid;place-items:center;font-weight:700;font-size:13px}}
h1{{font-size:40px;line-height:1.1;margin:28px 0 10px;letter-spacing:-.02em}}
.sub{{color:var(--muted);font-size:18px;margin:0 0 28px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:24px;margin-bottom:18px}}
.card h2{{font-size:18px;margin:0 0 14px}}
ol{{list-style:none;margin:0;padding:0}}
.passo{{display:flex;gap:16px;padding:16px 0;border-top:1px solid var(--line)}}.passo:first-child{{border-top:0;padding-top:4px}}
.num{{flex:none;width:34px;height:34px;border-radius:17px;display:grid;place-items:center;font-weight:700;background:var(--line);color:var(--muted)}}
.atual .num{{background:var(--azul);color:#fff}}.feito .num{{background:var(--verde);color:#fff}}
.passo p{{margin:4px 0 8px;color:var(--muted)}}
.tag{{font-size:12px;font-weight:600;padding:2px 8px;border-radius:999px;background:var(--azul-bg);color:var(--azul);margin-left:6px}}
.feito .tag{{background:transparent;color:var(--verde)}}
code{{display:inline-block;font:14px/1.4 Consolas,Menlo,monospace;background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:6px 10px}}
.atual code{{border-color:var(--azul)}}
.proj{{display:inline-block;margin:0 8px 8px 0;padding:6px 12px;border:1px solid var(--line);border-radius:999px}}.proj small{{color:var(--muted)}}
.nota{{color:var(--muted);font-size:14px}}
</style></head><body><main>
<div class="marca"><span>QA</span>{org + " · " if org else ""}Gestão da Qualidade</div>
<h1>Este painel ainda não tem dados</h1>
<p class="sub">Ele mostra o Jira, o Qase, os testes e o deploy do <b>seu</b> time. Para isso, você liga o painel às suas ferramentas e traz os dados, em três comandos, na pasta do repositório.</p>
<section class="card"><h2>Próximos passos</h2><ol>{passos}</ol></section>
{f'<section class="card"><h2>Projetos configurados</h2>{lista}</section>' if lista else ''}
<p class="nota">Este painel é um arquivo local: abra o <code>painel-qualidade.html</code> no navegador depois de cada <code>py atualizar.py</code>. O passo a passo completo, com onde pegar cada token, está no README.</p>
</main></body></html>
'''
