"""Painel vazio: o que quem acabou de clonar vê antes de inserir os dados do próprio time.

O repositório não traz dado nenhum. Enquanto nenhuma ferramenta ligada tiver dados, o build.py
grava esta página no lugar do painel. Ela mostra tudo o que dá para ligar (Jira, Qase, testes
automatizados e Git), deixa claro que cada um é opcional, diz o estado de cada um e o comando
seguinte.

    pagina(C)            estado real, lido do painel.config.json, do .env e de dados/
    pagina(C, estado)    estado fixo (usado para a arte no canvas e nos testes)
"""
import html, json, os

FERRAMENTAS = [
    {'id': 'jira', 'nome': 'Jira', 'cor': '#2f6fed',
     'mostra': ['Visão geral e itens do projeto', 'Fluxo de entrega e tempo de entrega', 'Cartão da sprint e pair testing'],
     'precisa': 'site do Jira, seu e-mail e um token de API',
     'icone': '<path d="M5 4h10a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3z"/><path d="M5 17a3 3 0 0 1 3-3h10"/>'},
    {'id': 'qase', 'nome': 'Qase', 'cor': '#16a34a',
     'mostra': ['Casos de teste e execuções', 'Casos que falharam ou nunca rodaram', 'Cobertura das histórias (com o Jira)'],
     'precisa': 'um token de API do Qase',
     'icone': '<ellipse cx="12" cy="6" rx="7" ry="3"/><path d="M5 6v12c0 1.7 3.1 3 7 3s7-1.3 7-3V6M5 12c0 1.7 3.1 3 7 3s7-1.3 7-3"/>'},
    {'id': 'automacao', 'nome': 'Testes automatizados', 'cor': '#ea7a0c',
     'mostra': ['Blocos de teste por arquivo e perfil', 'Falhas agrupadas em problemas', 'Cobertura por critério de aceite'],
     'precisa': 'o relatório JSON do Playwright',
     'icone': '<path d="M8 7l-5 5 5 5M16 7l5 5-5 5M14 4l-4 16"/>'},
    {'id': 'git', 'nome': 'Git · deploy', 'cor': '#8b5cf6',
     'mostra': ['Em que ambiente está cada tarefa', 'O que entrou em cada subida', 'Commits parados fora da esteira'],
     'precisa': 'acesso aos repositórios pelo Git da sua máquina',
     'icone': '<circle cx="6" cy="6" r="2.5"/><circle cx="6" cy="18" r="2.5"/><circle cx="18" cy="9" r="2.5"/><path d="M6 8.5v7M18 11.5c0 3-4 3.5-10 5"/>'},
]
COMANDO = {'jira': 'py iniciar.py --so jira', 'qase': 'py iniciar.py --so qase',
           'automacao': 'py iniciar.py --so automacao', 'git': 'py iniciar.py --so git'}


def estado_real(C):
    """{fonte: 'dados' | 'ligado' | 'livre'} e o resto do que a página precisa saber."""
    cfg = C.ler_json(C.CONFIG, {}) or {}
    projetos = cfg.get('projetos') or []
    est = {}
    if projetos:
        ligadas = {'jira': C.usa_jira(cfg), 'qase': bool(C.qase_de(cfg)),
                   'automacao': any('automacao' in (p.get('modulos') or []) for p in projetos), 'git': C.usa_git(cfg)}
        arquivo = {'jira': 'data.json', 'qase': 'qase.json', 'automacao': 'auto.json', 'git': 'git.json'}
        for f, lig in ligadas.items():
            est[f] = ('dados' if os.path.exists(os.path.join(C.DADOS, arquivo[f])) else 'ligado') if lig else 'livre'
    else:
        est = {f['id']: 'livre' for f in FERRAMENTAS}
    return {'fontes': est, 'configurado': bool(projetos), 'titulo': cfg.get('titulo') or 'Painel de Qualidade',
            'organizacao': cfg.get('organizacao') or '', 'projetos': [(p.get('nome') or p['chave'], p['chave']) for p in projetos]}


def _arte(est):
    """O painel no centro e as quatro ferramentas em volta, ligadas por fios com pontos que correm."""
    pos = {'jira': (110, 70), 'qase': (530, 70), 'automacao': (110, 290), 'git': (530, 290)}
    fios, nos = [], []
    for f in FERRAMENTAS:
        x, y = pos[f['id']]
        s = est[f['id']]
        lig = s != 'livre'
        cx, cy = 320, 180
        meio_x = (x + cx) / 2
        d = f'M{x + (58 if x < cx else -58)},{y} C{meio_x},{y} {meio_x},{cy} {cx + (-96 if x < cx else 96)},{cy}'
        fios.append(f'<path class="fio{" vivo" if lig else ""}" d="{d}" style="--c:{f["cor"]}"/>')
        if lig:
            fios.append(f'<circle class="ponto" r="4" fill="{f["cor"]}"><animateMotion dur="{2.4 + len(f["id"]) * .15:.2f}s" repeatCount="indefinite" path="{d}"/></circle>')
        rotulo = {'dados': 'com dados', 'ligado': 'ligado', 'livre': 'opcional'}[s]
        nos.append(
            f'<g class="no {s}" style="--c:{f["cor"]}" transform="translate({x - 58},{y - 34})">'
            f'<rect width="116" height="68" rx="16"/>'
            f'<g transform="translate(14,15) scale(1.05)" class="ic">{f["icone"]}</g>'
            f'<text x="44" y="30" class="nome">{html.escape(f["nome"].split(" ·")[0].replace("Testes automatizados", "Testes"))}</text>'
            f'<text x="44" y="48" class="rot">{rotulo}</text>'
            + ('<circle cx="104" cy="12" r="7" class="ok"/><path d="M100.5 12l2.4 2.4 4.2-4.6" class="okv"/>' if s == 'dados' else '')
            + '</g>')
    painel = ('<g class="painel" transform="translate(224,112)">'
              '<rect width="192" height="136" rx="18" class="tela"/>'
              '<rect x="14" y="14" width="164" height="10" rx="5" class="faixa"/>'
              '<rect x="14" y="34" width="50" height="34" rx="8" class="kpi"/><rect x="71" y="34" width="50" height="34" rx="8" class="kpi"/><rect x="128" y="34" width="50" height="34" rx="8" class="kpi"/>'
              '<g class="barras"><rect x="18" y="104" width="12" height="18" rx="3"/><rect x="36" y="94" width="12" height="28" rx="3"/>'
              '<rect x="54" y="84" width="12" height="38" rx="3"/><rect x="72" y="98" width="12" height="24" rx="3"/><rect x="90" y="88" width="12" height="34" rx="3"/></g>'
              '<circle cx="148" cy="102" r="20" class="rosca"/><circle cx="148" cy="102" r="20" class="rosca-v"/>'
              '</g>')
    return (f'<svg class="arte" viewBox="0 0 640 360" role="img" aria-label="O painel no centro, ligado às ferramentas do time: '
            + ', '.join(f'{f["nome"]} {"ligado" if est[f["id"]] != "livre" else "opcional, não ligado"}' for f in FERRAMENTAS)
            + '">' + ''.join(fios) + painel + ''.join(nos) + '</svg>')


def _cartao(f, s):
    pill = {'dados': ('com dados', 'p-ok'), 'ligado': ('ligado · falta a coleta', 'p-azul'), 'livre': ('opcional · não ligado', 'p-neu')}[s]
    acao = ('<span class="acao feito">Pronto: aparece no painel</span>' if s == 'dados'
            else '<span class="acao">Traga os dados com <code>py atualizar.py</code></span>' if s == 'ligado'
            else f'<span class="acao">Para ligar: <code>{COMANDO[f["id"]]}</code></span>')
    return (f'<article class="ferr {s}" style="--c:{f["cor"]}">'
            f'<div class="ferr-topo"><span class="ferr-ic"><svg viewBox="0 0 24 24" aria-hidden="true">{f["icone"]}</svg></span>'
            f'<b>{html.escape(f["nome"])}</b><span class="pill {pill[1]}">{pill[0]}</span></div>'
            f'<ul>{"".join(f"<li>{html.escape(m)}</li>" for m in f["mostra"])}</ul>'
            f'<p class="precisa">Precisa de: {html.escape(f["precisa"])}</p>{acao}</article>')


def pagina(C, estado=None):
    e = estado or estado_real(C)
    est = e['fontes']
    configurado = e['configurado']
    alguma = any(s != 'livre' for s in est.values())
    passo_atual = 1 if not configurado else (3 if alguma else 1)
    passos = [('py iniciar.py', 'Escolha o que ligar', 'Mostra as quatro ferramentas e liga só as que você quiser, testando cada acesso.'),
              ('py verificar.py', 'Confira', 'Diz o que já está ligado, o que falta e o comando que resolve.'),
              ('py atualizar.py', 'Traga os dados', 'Coleta o que estiver ligado e monta este painel com os dados do time.')]
    feito = lambda i: i == 0 and configurado  # só a configuração dá para afirmar que foi feita
    faixa = ''.join(
        f'<li class="{"feito" if feito(i) else "atual" if i + 1 == passo_atual else ""}">'
        f'<span class="n">{"✓" if feito(i) else i + 1}</span><div><b>{t}</b><p>{d}</p><code>{c}</code></div></li>'
        for i, (c, t, d) in enumerate(passos))
    projetos = ''.join(f'<span class="proj">{html.escape(n)} <small>{html.escape(k)}</small></span>' for n, k in e['projetos'])
    org = html.escape(e['organizacao'])
    titulo = html.escape(e['titulo'])
    sub = ('Escolha as ferramentas do seu time e traga os dados. <b>Todas são opcionais</b>: dá para usar só o Jira, só o Qase, '
           'só os testes, ou juntar o que fizer sentido. Cada uma acrescenta uma parte do painel.'
           if not configurado else
           'Falta trazer os dados das ferramentas que você ligou. As que ficaram de fora continuam disponíveis: ligue quando quiser.')
    # fora do f-string: f-string dentro de f-string só é seguro a partir do Python 3.12
    bloco_projetos = ('<h2>Projetos configurados</h2><p class="h2sub">O painel vai mostrar estes projetos.</p><div>'
                      + projetos + '</div><br>') if projetos else ''
    return f'''<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="painel-origem" content="vazio">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{titulo} · comece por aqui</title>
<style>
:root{{--bg:#f4f5f8;--card:#fff;--ink:#16181d;--muted:#646b78;--line:#e2e5ec;--soft:#eef1f6;--azul:#2f6fed;--verde:#16a34a;--tela:#ffffff;--sombra:0 1px 2px rgba(16,24,40,.04),0 8px 24px rgba(16,24,40,.06)}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0e1015;--card:#171a21;--ink:#eef0f4;--muted:#9aa2b1;--line:#262b35;--soft:#1d212a;--azul:#5b8cff;--verde:#3fbf6a;--tela:#262b36;--sombra:none}}}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 -apple-system,"Segoe UI",Inter,Roboto,Arial,sans-serif}}
main{{max-width:1080px;margin:0 auto;padding:40px 16px 56px}}
.marca{{display:flex;align-items:center;gap:10px;color:var(--muted);font-size:14px}}
.marca i{{width:32px;height:32px;border-radius:9px;background:linear-gradient(150deg,#5ac8fa,#2f6fed);color:#fff;display:grid;place-items:center;font-weight:700;font-size:12px;font-style:normal}}
.hero{{display:grid;grid-template-columns:1fr 1.15fr;gap:32px;align-items:center;margin:20px 0 28px}}
h1{{font-size:clamp(30px,4vw,44px);line-height:1.08;letter-spacing:-.025em;margin:0 0 14px}}
.sub{{color:var(--muted);font-size:18px;margin:0}}.sub b{{color:var(--ink)}}
.legenda{{display:flex;gap:16px;flex-wrap:wrap;margin-top:18px;font-size:13px;color:var(--muted)}}
.legenda span{{display:inline-flex;align-items:center;gap:6px}}.legenda i{{width:10px;height:10px;border-radius:5px;display:inline-block}}
.arte{{width:100%;height:auto;display:block}}
.fio{{fill:none;stroke:var(--line);stroke-width:2;stroke-dasharray:4 6}}
.fio.vivo{{stroke:var(--c);stroke-opacity:.55;stroke-dasharray:none;stroke-width:2.4}}
.no rect{{fill:var(--card);stroke:var(--line);stroke-width:1.5;stroke-dasharray:5 4}}
.no.ligado rect,.no.dados rect{{stroke:var(--c);stroke-dasharray:none;stroke-width:2;filter:drop-shadow(0 6px 14px color-mix(in srgb,var(--c) 22%,transparent))}}
.no .ic{{fill:none;stroke:var(--muted);stroke-width:2;stroke-linecap:round;stroke-linejoin:round}}
.no.ligado .ic,.no.dados .ic{{stroke:var(--c)}}
.no .nome{{font-weight:700;font-size:14px;fill:var(--ink)}}.no .rot{{font-weight:500;font-size:11.5px;fill:var(--muted)}}
.no.dados .rot,.no.ligado .rot{{fill:var(--c)}}
.no .ok{{fill:var(--verde)}}.no .okv{{fill:none;stroke:#fff;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}}
.painel .tela{{fill:var(--tela);stroke:var(--line);stroke-width:1.5;filter:drop-shadow(0 10px 24px rgba(16,24,40,.10))}}
.painel .faixa{{fill:var(--soft)}}.painel .kpi{{fill:var(--soft)}}
.painel .barras rect{{fill:var(--azul);opacity:.85;transform-box:fill-box;transform-origin:bottom;animation:sobe 2.8s ease-in-out infinite alternate}}
.painel .barras rect:nth-child(2){{animation-delay:.3s}}.painel .barras rect:nth-child(3){{animation-delay:.6s}}.painel .barras rect:nth-child(4){{animation-delay:.9s}}.painel .barras rect:nth-child(5){{animation-delay:1.2s}}
.painel .rosca{{fill:none;stroke:var(--soft);stroke-width:9}}.painel .rosca-v{{fill:none;stroke:var(--verde);stroke-width:9;stroke-dasharray:88 126;transform:rotate(-90deg);transform-origin:148px 102px}}
@keyframes sobe{{from{{transform:scaleY(.55)}}to{{transform:scaleY(1)}}}}
@media (prefers-reduced-motion:reduce){{.painel .barras rect{{animation:none}}.ponto{{display:none}}}}
h2{{font-size:20px;letter-spacing:-.01em;margin:0 0 4px}}.h2sub{{color:var(--muted);margin:0 0 16px}}
.grade{{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:28px}}
.ferr{{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px;box-shadow:var(--sombra);display:flex;flex-direction:column;gap:10px;position:relative;overflow:hidden}}
.ferr::before{{content:"";position:absolute;inset:0 0 auto 0;height:4px;background:var(--c);opacity:.25}}
.ferr.ligado::before,.ferr.dados::before{{opacity:1}}
.ferr-topo{{display:flex;align-items:center;gap:10px;flex-wrap:wrap}}
.ferr-ic{{width:36px;height:36px;border-radius:10px;display:grid;place-items:center;background:color-mix(in srgb,var(--c) 14%,transparent)}}
.ferr-ic svg{{width:20px;height:20px;fill:none;stroke:var(--c);stroke-width:2;stroke-linecap:round;stroke-linejoin:round}}
.ferr-topo b{{font-size:16px}}
.pill{{font-size:12px;font-weight:600;padding:3px 9px;border-radius:999px;margin-left:auto}}
.p-ok{{background:color-mix(in srgb,var(--verde) 15%,transparent);color:var(--verde)}}.p-azul{{background:color-mix(in srgb,var(--azul) 14%,transparent);color:var(--azul)}}.p-neu{{background:var(--soft);color:var(--muted)}}
.ferr ul{{margin:0;padding-left:18px;color:var(--ink);font-size:14px}}.ferr li{{margin:3px 0}}
.precisa{{margin:0;color:var(--muted);font-size:13px}}
.acao{{margin-top:auto;font-size:13px;color:var(--muted)}}.acao.feito{{color:var(--verde);font-weight:600}}
code{{font:12.5px/1.4 Consolas,Menlo,monospace;background:var(--soft);border:1px solid var(--line);border-radius:7px;padding:3px 7px;white-space:nowrap}}
.faixa-passos{{list-style:none;margin:0 0 28px;padding:0;display:grid;grid-template-columns:repeat(3,1fr);gap:14px}}
.faixa-passos li{{display:flex;gap:12px;background:var(--card);border:1px solid var(--line);border-radius:16px;padding:16px}}
.faixa-passos .n{{flex:none;width:30px;height:30px;border-radius:15px;display:grid;place-items:center;font-weight:700;background:var(--soft);color:var(--muted)}}
.faixa-passos li.atual{{border-color:var(--azul);box-shadow:0 0 0 3px color-mix(in srgb,var(--azul) 14%,transparent)}}
.faixa-passos li.atual .n{{background:var(--azul);color:#fff}}.faixa-passos li.feito .n{{background:var(--verde);color:#fff}}
.faixa-passos p{{margin:2px 0 8px;color:var(--muted);font-size:14px}}
.proj{{display:inline-block;margin:0 8px 8px 0;padding:6px 12px;border:1px solid var(--line);border-radius:999px;background:var(--card)}}.proj small{{color:var(--muted)}}
.nota{{color:var(--muted);font-size:14px;border-top:1px solid var(--line);padding-top:18px}}
@media (max-width:900px){{.hero{{grid-template-columns:1fr}}.grade{{grid-template-columns:repeat(2,1fr)}}.faixa-passos{{grid-template-columns:1fr}}}}
@media (max-width:560px){{.grade{{grid-template-columns:1fr}}main{{padding-top:28px}}}}
</style></head><body><main>
<div class="marca"><i>QA</i>{org + " · " if org else ""}Gestão da Qualidade</div>
<section class="hero">
  <div>
    <h1>Seu painel de qualidade começa aqui</h1>
    <p class="sub">{sub}</p>
    <div class="legenda"><span><i style="background:var(--verde)"></i>com dados</span><span><i style="background:var(--azul)"></i>ligado, falta a coleta</span><span><i style="border:1.5px dashed var(--muted)"></i>opcional, não ligado</span></div>
  </div>
  {_arte(est)}
</section>
<h2>O que cada ferramenta acrescenta</h2>
<p class="h2sub">Ligue uma, algumas ou todas. O painel mostra só as áreas das ferramentas ligadas.</p>
<div class="grade">{"".join(_cartao(f, est[f["id"]]) for f in FERRAMENTAS)}</div>
<h2>Três comandos, na pasta do repositório</h2>
<p class="h2sub">{"Comece pelo primeiro." if not configurado else "Você já configurou: falta trazer os dados."}</p>
<ol class="faixa-passos">{faixa}</ol>
{bloco_projetos}
<p class="nota">Este painel é um arquivo local: abra o <code>painel-qualidade.html</code> no navegador depois de cada <code>py atualizar.py</code>. O passo a passo completo, com onde pegar cada token, está no README.</p>
</main></body></html>
'''
