// Porta de entrada do painel publicado: só passa quem entrar com uma conta Google do domínio
// configurado (login.dominio no painel.config.json, ou DOMINIO_PERMITIDO na Vercel).
// Este arquivo é gerado pelo build.py a partir de painel-fonte/proxy.base.js: edite a base.
// Roda antes de qualquer arquivo ser servido, então vale também para o HTML estático —
// não existe URL do deploy que escape desta checagem.
//
// Variáveis de ambiente do projeto na Vercel:
//   GOOGLE_CLIENT_ID      credencial OAuth do Google Cloud
//   GOOGLE_CLIENT_SECRET  idem
//   SESSION_SECRET        texto aleatório longo; assina o cookie de sessão
//   DOMINIO_PERMITIDO     opcional; o padrão é login.dominio do painel.config.json
//   PAINEL_URL            opcional; endereço oficial do painel, sem barra no fim
//   BLOB_READ_WRITE_TOKEN  guarda o pair testing; a Vercel injeta ao ligar a Blob store
//   QA_LAYOUT_EMAILS      opcional; e-mails (vírgula) que marcam falso positivo nos testes de layout
//   JIRA_EMAIL            e-mail da conta Atlassian; liga o botão "Atualizar o Jira"
//   JIRA_TOKEN            token de API da Atlassian (Gerenciar conta → Segurança)
//   JIRA_SITE             opcional; o padrão é jira.site do painel.config.json
import { createHmac, randomBytes, timingSafeEqual } from 'node:crypto';
import { next } from '@vercel/functions';

export const config = { matcher: ['/((?!_vercel).*)'] };

// Valor colado à mão, ou vindo de um pipe do PowerShell, costuma trazer espaço em volta
// ou um BOM invisível na frente. Um byte desses no client_id faz o Google recusar o login
// com uma mensagem que não ajuda em nada, então a limpeza vem antes de tudo.
const limpar = v => (v || '').replace(/^﻿/, '').trim();

// Configuração do time, embutida pelo build.py (o middleware sobe sem arquivos vizinhos).
const CFGP = /*PROXYCFG*/;
// Sem domínio, ninguém entra: endsWith('@') nunca bate com um e-mail de verdade.
const DOMINIO = limpar(process.env.DOMINIO_PERMITIDO) || CFGP.dominio || '';
const CLIENT_ID = limpar(process.env.GOOGLE_CLIENT_ID);
const CLIENT_SECRET = limpar(process.env.GOOGLE_CLIENT_SECRET);
const SEGREDO = limpar(process.env.SESSION_SECRET);

// Cada publicação ganha um endereço próprio na Vercel, além do oficial. Sem fixar um,
// o redirect_uri mudaria conforme a porta de entrada e o Google recusaria com
// redirect_uri_mismatch. Com PAINEL_URL, só um endereço precisa estar cadastrado lá.
const OFICIAL = limpar(process.env.PAINEL_URL).replace(/\/+$/, '');

// Pair testing: o registro vive numa Blob store privada da Vercel, criada pela CLI e
// ligada ao projeto. Fica de graca dentro do plano Hobby e, ao contrario da API do
// GitHub, nao exige nenhum token que alguem precise criar e colar a mao.
// O formato e o mesmo de painel-fonte/pair-testing.json (chave -> data), para o
// build.py e o painel continuarem lendo igual. Chaves com _ na frente sao metadados.
const PAIR_ARQUIVO = 'pair-testing.json';

async function lerPair() {
  const { get } = await import('@vercel/blob');
  // useCache:false porque a leitura costuma vir logo depois de uma gravacao, e o
  // cache levaria ate 60s para propagar — o clique pareceria nao ter funcionado.
  const r = await get(PAIR_ARQUIVO, { access: 'private', useCache: false });
  if (!r || r.statusCode !== 200) return {};
  return await new Response(r.stream).json();
}

// Motivos aceitos para tirar um item do pacote do pair testing (os mesmos do painel).
const MOTIVOS_FORA = ['Sem tela para mostrar', 'Infraestrutura ou dados', 'Bug já fechado', 'Testado de outro jeito'];

async function gravarPair(registro, quem, chave, feito) {
  const { put } = await import('@vercel/blob');
  // Ordena por numero da historia para o arquivo nao embaralhar a cada gravacao.
  const chaves = Object.keys(registro).filter(k => !k.startsWith('_'))
    .sort((a, b) => (+a.split('-')[1]) - (+b.split('-')[1]));
  const quemFez = { ...(registro._quem || {}) };
  if (feito) quemFez[chave] = quem; else delete quemFez[chave];
  const saida = {
    _leia: registro._leia || 'Pair testing concluido, por historia do Jira. Chave = historia, valor = data. _fora lista as tarefas que nao entram no pair testing.',
    _quem: quemFez,
    _fora: registro._fora || {},
    ...Object.fromEntries(chaves.map(k => [k, registro[k]])),
  };
  await put(PAIR_ARQUIVO, JSON.stringify(saida, null, 1) + '\n', {
    access: 'private',
    addRandomSuffix: false,
    allowOverwrite: true,
    contentType: 'application/json',
  });
  return saida;
}

// ---------- falsos positivos dos testes de layout (área Design Resources) ----------
// A QA marca, direto no painel, o ponto que a ferramenta não alcança no Figma: ele sai da
// contagem. Só a QA marca (login.qa no painel.config.json); os demais logados
// veem a tag, sem poder clicar. A lista vem de QA_LAYOUT_EMAILS na Vercel (separada por
// vírgula), com estes e-mails como padrão. Mesmo esquema da Blob do pair testing.
const LAYOUT_FP_ARQUIVO = 'layout-falsos-positivos.json';
const QA_LAYOUT = (limpar(process.env.QA_LAYOUT_EMAILS) || (CFGP.qa || []).join(','))
  .split(',').map(s => s.trim().toLowerCase()).filter(Boolean);
// chave do ponto: div:<tarefa>:<nº> | item:<tela>|<elemento> | texto:<tela>|<texto do Figma>
const CHAVE_LAYOUT_FP = /^(div|item|texto):[^|\n]{1,120}(\|[^\n]{1,160})?$/;
const nomeDoEmail = e => { const p = String(e || '').split('@')[0].split(/[._]/)[0]; return p.charAt(0).toUpperCase() + p.slice(1); };

async function lerLayoutFp() {
  const { get } = await import('@vercel/blob');
  try {
    const r = await get(LAYOUT_FP_ARQUIVO, { access: 'private', useCache: false });
    if (!r || r.statusCode !== 200) return {};
    return await new Response(r.stream).json();
  } catch (e) {
    // arquivo ainda não criado: ninguém marcou nada
    if (/not.?found/i.test(e?.name || '') || /not.?found|does not exist/i.test(e?.message || '')) return {};
    throw e;
  }
}

async function gravarLayoutFp(registro) {
  const { put } = await import('@vercel/blob');
  const ordem = Object.keys(registro).sort();
  await put(LAYOUT_FP_ARQUIVO, JSON.stringify(Object.fromEntries(ordem.map(k => [k, registro[k]])), null, 1) + '\n', {
    access: 'private',
    addRandomSuffix: false,
    allowOverwrite: true,
    contentType: 'application/json',
  });
}

// ---------- coleta do Jira ----------
// Porte fiel de painel-fonte/coleta_jira.py + consol.py + prep.py.
//
// Mora dentro deste arquivo de proposito: o middleware da Vercel sobe so o proxy.js, sem
// os arquivos vizinhos. Um `import './jira.js'` compila aqui e quebra na publicacao com
// ERR_MODULE_NOT_FOUND — e, como o middleware roda antes de tudo, derruba o painel
// inteiro, nao so o botao. O teste exercita estas funcoes por _jira, no fim do arquivo.

const SITE_PADRAO = CFGP.site;
const PROJETOS = CFGP.projetos;
// Exatamente os campos que o consolidar() consome. Nao peca 'description' aqui: ela e
// enorme e multiplicaria o tamanho da coleta sem ninguem usar.
const CAMPOS = ['project', 'summary', 'issuetype', 'status', 'priority', 'assignee',
  'created', 'resolutiondate', 'parent', 'labels',
  'statuscategorychangedate'];

const dia = s => (s || '').slice(0, 10);

/** Pagina o /search/jql. O /search antigo foi removido e responde 410. */
/** Tipo normalizado, igual ao config.tipo_canonico do Python: épico e subtarefa pelo nível
 *  na hierarquia (não muda com o idioma do Jira), história e bug pelas listas da config. */
const TIPOS = { historia: ['História de Usuário', 'História', 'Story', 'User Story'], bug: ['Bug', 'Defeito', 'Defect'], ...(CFGP.tipos || {}) };
function tipoCanonico(it = {}) {
  const n = it.name || '';
  if (it.hierarchyLevel === 1 || n === 'Épico' || n === 'Epic') return 'Épico';
  if (it.hierarchyLevel === -1 || it.subtask || ['Subtarefa', 'Sub-task', 'Subtask'].includes(n)) return 'Subtarefa';
  if (TIPOS.historia.includes(n)) return 'História de Usuário';
  if (TIPOS.bug.includes(n)) return 'Bug';
  return n;
}

/** Prioridade com o nome padrão do Jira Cloud, igual ao config.prioridade_canonica do Python. */
const PRIORIDADE = { 'Altíssima': 'Highest', 'Mais alta': 'Highest', 'Crítica': 'Highest', Critical: 'Highest', Blocker: 'Highest',
  Bloqueante: 'Highest', Alta: 'High', Major: 'High', 'Média': 'Medium', Normal: 'Medium',
  Baixa: 'Low', Minor: 'Low', 'Baixíssima': 'Lowest', 'Mais baixa': 'Lowest', Trivial: 'Lowest' };
const prioridadeCanonica = n => (n && PRIORIDADE[n]) || n;

/** Id do campo de sprint nesta instância do Jira (customfield_100xx muda de site para site). */
async function campoSprint(site, auth) {
  try {
    const r = await fetch(`https://${site}/rest/api/3/field`, {
      headers: { authorization: `Basic ${auth}`, accept: 'application/json' }, signal: AbortSignal.timeout(15000) });
    if (!r.ok) return null;
    return (await r.json()).find(f => f.schema?.custom === 'com.pyxis.greenhopper.jira:gl-sprint')?.id || null;
  } catch { return null; }
}

async function buscar(site, auth, jql, campos = CAMPOS) {
  const nodes = [];
  let token = null;
  for (let pagina = 1; pagina <= 40; pagina++) {
    const corpo = { jql, fields: campos, maxResults: 100 };
    if (token) corpo.nextPageToken = token;
    const r = await fetch(`https://${site}/rest/api/3/search/jql`, {
      method: 'POST',
      headers: {
        authorization: `Basic ${auth}`,
        'content-type': 'application/json',
        accept: 'application/json',
      },
      body: JSON.stringify(corpo),
      signal: AbortSignal.timeout(30000),
    });
    if (!r.ok) {
      const detalhe = (await r.text().catch(() => '')).slice(0, 300);
      throw new Error(`o Jira respondeu ${r.status}${detalhe ? ': ' + detalhe : ''}`);
    }
    const d = await r.json();
    const lote = d.issues || [];
    nodes.push(...lote);
    token = d.nextPageToken;
    if (d.isLast === true) return nodes;
    if (!token) {
      // Pagina cheia e sem token de continuacao: ou acabou exatamente na borda — e ai o
      // Jira teria dito isLast — ou a paginacao mudou de contrato. Falhar aqui e melhor
      // que devolver so as primeiras 100 tarefas como se fossem o projeto inteiro.
      if (lote.length >= 100) throw new Error('o Jira parou de paginar no meio da coleta');
      return nodes;
    }
  }
  throw new Error('a coleta passou de 40 paginas; o JQL deve estar errado');
}

/** Indexa por chave, como o consol.py: se a mesma tarefa vier duas vezes, a ultima vence. */
function consolidar(nodes) {
  const por = new Map();
  for (const n of nodes) {
    const F = n.fields, pai = F.parent || {};
    por.set(n.key, {
      k: n.key,
      p: F.project.key,
      s: F.summary,
      t: tipoCanonico(F.issuetype),
      st: F.status.name,
      sc: F.status.statusCategory.key,
      pr: prioridadeCanonica(F.priority?.name ?? null),
      a: F.assignee?.displayName ?? null,
      c: dia(F.created),
      r: dia(F.resolutiondate) || null,
      ep: pai.key ?? null,
      eps: pai.fields?.summary ?? null,
      lb: F.labels || [],
      sp: (F.sprint || F.customfield_10020 || []).map(s => ({
        id: s.id, n: s.name, st: s.state, b: s.boardId,
        i: dia(s.startDate), f: dia(s.endDate), c: dia(s.completeDate),
      })),
      scd: dia(F.statuscategorychangedate),
    });
  }
  return [...por.values()];
}

/** Monta {rows, epics, sprints}, exatamente como o prep.py. */
function preparar(lista) {
  const por = new Map(lista.map(i => [i.k, i]));
  // O epico de uma subtarefa esta acima da tarefa-mae: sobe pela cadeia de pais.
  const epico = (i, d = 0) => {
    if (i.t === 'Épico') return i.k;
    if (!i.ep || d > 4) return null;
    const acima = por.get(i.ep);
    return acima ? epico(acima, d + 1) : null;
  };
  const epics = {};
  for (const i of lista) if (i.t === 'Épico') epics[i.k] = i.s;

  const rows = lista.map(i => [i.k, i.s, i.t, i.st, i.sc, i.pr || '', i.a || '', i.c,
    i.r || '', epico(i) || '', i.ep || '', (i.sp || []).map(s => s.id), i.scd || '']);

  // Uma entrada por sprint, com o projeto de quem a usa.
  const sprints = {};
  for (const i of lista) {
    for (const s of i.sp || []) {
      sprints[s.id] = { n: s.n, st: s.st, i: s.i, f: s.f, c: s.c, p: i.k.split('-')[0] };
    }
  }
  return { rows, epics, sprints };
}

async function coletarJira({ email, token, site } = {}) {
  const auth = Buffer.from(`${email}:${token}`).toString('base64');
  const jql = `project in (${PROJETOS.join(', ')}) ORDER BY key ASC`;
  const onde = site || SITE_PADRAO;
  const sprint = await campoSprint(onde, auth);
  const nodes = await buscar(onde, auth, jql, sprint ? [...CAMPOS, sprint] : CAMPOS);
  if (sprint) for (const n of nodes) { n.fields.sprint = n.fields[sprint]; delete n.fields[sprint]; }
  if (!nodes.length) throw new Error('o Jira nao devolveu nenhuma tarefa');
  return { ...preparar(consolidar(nodes)), quando: new Date().toISOString() };
}

// Atualizar os dados do Jira. A coleta roda aqui mesmo, na Vercel. O caminho anterior
// passava pelo GitHub Actions, que precisa de três secrets cadastrados em Settings do
// repositório — e só quem é admin dele consegue abrir essa aba, o que não é o caso de
// quem cuida do painel. Aqui basta o token do Jira nas variáveis do projeto.
//
// O painel publicado é um HTML estático com os dados embutidos na montagem, e o disco da
// Vercel é somente leitura: esta rota não reescreve esse arquivo. Ela grava a coleta nova
// na Blob store, e o painel troca os dados embutidos pelos da Blob quando os da Blob forem
// mais novos. Por isso o painel local segue funcionando sem nada disto.
const DADOS_ARQUIVO = 'dados-jira.json';
const JIRA_EMAIL = limpar(process.env.JIRA_EMAIL);
const JIRA_TOKEN = limpar(process.env.JIRA_TOKEN);
const JIRA_SITE = limpar(process.env.JIRA_SITE);

async function lerDados() {
  const { get } = await import('@vercel/blob');
  // useCache:false pelo mesmo motivo do pair testing: a leitura vem logo depois da
  // gravacao, e o cache levaria ate 60s para propagar.
  const r = await get(DADOS_ARQUIVO, { access: 'private', useCache: false });
  if (!r || r.statusCode !== 200) return null;
  return await new Response(r.stream).json();
}

// Refaz a coleta e guarda. Devolve pronto o que a rota precisa responder.
// São ~7 páginas de 100 tarefas, uns poucos segundos — cabe no tempo de uma requisição.
async function atualizarDados() {
  const novo = await coletarJira({ email: JIRA_EMAIL, token: JIRA_TOKEN, site: JIRA_SITE });

  // Rede de segurança: se a coleta vier bem menor que a anterior, alguma coisa deu errado
  // (JQL, permissão, paginação) e é melhor recusar do que trocar o painel por um vazio.
  const antigo = await lerDados().catch(() => null);
  const antes = antigo?.rows?.length || 0;
  if (antes && novo.rows.length < antes * 0.9) {
    return {
      status: 502,
      corpo: {
        erro: `a coleta trouxe ${novo.rows.length} itens, menos de 90% dos ${antes} que o painel já tinha; nada foi gravado`,
      },
    };
  }

  const { put } = await import('@vercel/blob');
  await put(DADOS_ARQUIVO, JSON.stringify(novo), {
    access: 'private',
    addRandomSuffix: false,
    allowOverwrite: true,
    contentType: 'application/json',
  });
  return { status: 200, corpo: { ...novo, itens: novo.rows.length } };
}

const SESSAO = 'painel_sessao';
const ESTADO = 'painel_estado';
const HORAS = 12;
const RETORNO = '/auth/retorno';

const esc = t => String(t).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const assinar = v => createHmac('sha256', SEGREDO).update(v).digest('base64url');

// Empacota um objeto como corpo.assinatura, para o cookie não poder ser forjado no navegador.
function selar(dados) {
  const corpo = Buffer.from(JSON.stringify(dados)).toString('base64url');
  return `${corpo}.${assinar(corpo)}`;
}

function conferir(valor) {
  const corte = valor.lastIndexOf('.');
  if (corte < 1) return null;
  const corpo = valor.slice(0, corte);
  const veio = Buffer.from(valor.slice(corte + 1));
  const certo = Buffer.from(assinar(corpo));
  if (veio.length !== certo.length || !timingSafeEqual(veio, certo)) return null;
  try { return JSON.parse(Buffer.from(corpo, 'base64url').toString()); } catch { return null; }
}

function lerCookie(request, nome) {
  for (const parte of (request.headers.get('cookie') || '').split(';')) {
    const [chave, ...resto] = parte.trim().split('=');
    if (chave === nome) return decodeURIComponent(resto.join('='));
  }
  return null;
}

const porCookie = (nome, valor, segundos) =>
  `${nome}=${encodeURIComponent(valor)}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=${segundos}`;

const LOGO_GOOGLE = `<svg class="g" viewBox="0 0 18 18" aria-hidden="true" focusable="false">\
<path fill="#4285F4" d="M17.64 9.2c0-.64-.06-1.25-.16-1.84H9v3.48h4.84a4.14 4.14 0 0 1-1.8 2.72v2.26h2.92c1.7-1.57 2.68-3.88 2.68-6.62z"/>\
<path fill="#34A853" d="M9 18c2.43 0 4.47-.8 5.96-2.18l-2.92-2.26c-.81.54-1.84.86-3.04.86-2.34 0-4.32-1.58-5.03-3.7H.96v2.33A9 9 0 0 0 9 18z"/>\
<path fill="#FBBC05" d="M3.97 10.72a5.4 5.4 0 0 1 0-3.44V4.95H.96a9 9 0 0 0 0 8.1l3.01-2.33z"/>\
<path fill="#EA4335" d="M9 3.58c1.32 0 2.5.45 3.44 1.35l2.58-2.59C13.46.89 11.43 0 9 0A9 9 0 0 0 .96 4.95l3.01 2.33C4.68 5.16 6.66 3.58 9 3.58z"/></svg>`;

// Ícone do painel. Recebe o id do degradê porque a tela usa o ícone mais de uma vez,
// e dois degradês com o mesmo id fazem o navegador pintar o segundo com o primeiro.
const marca = (id, classe = '') => `<svg${classe ? ` class="${classe}"` : ''} viewBox="0 0 32 32" aria-hidden="true" focusable="false">\
<defs><linearGradient id="${id}" x1=".15" y1="0" x2=".85" y2="1">\
<stop offset="0" stop-color="#5ac8fa"/><stop offset="1" stop-color="#007aff"/></linearGradient></defs>\
<rect width="32" height="32" rx="8" fill="url(#${id})"/>\
<path class="tick" d="M9.5 16.8l4.6 4.6L22.8 11" fill="none" stroke="#fff" stroke-width="3.4" \
stroke-linecap="round" stroke-linejoin="round"/></svg>`;

const ICONE_ERRO = `<svg viewBox="0 0 16 16" aria-hidden="true" focusable="false"><path d="M8 2l6.5 11.5h-13z" fill="none" \
stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/><path d="M8 6.5v3M8 11.6v.1" stroke="currentColor" \
stroke-width="1.6" stroke-linecap="round"/></svg>`;

const GIRA = `<svg class="gira" viewBox="0 0 20 20" aria-hidden="true" focusable="false"><circle cx="10" cy="10" r="7.5" fill="none" \
stroke="currentColor" stroke-opacity=".18" stroke-width="2.4"/><path d="M10 2.5a7.5 7.5 0 0 1 7.5 7.5" fill="none" \
stroke="#007aff" stroke-width="2.4" stroke-linecap="round"/></svg>`;

// Os selos que orbitam o ícone na metade da arte. Só nomes de área, nunca números:
// esta página aparece antes do login e não pode mostrar dado do painel.
const SELOS = [
  ['Testes', 'linear-gradient(160deg,#30d158,#1a8a3a)', '<path d="M3 8.5l3 3 7-7" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'],
  ['Histórias', 'linear-gradient(160deg,#5ac8fa,#007aff)', '<rect x="2.5" y="3" width="11" height="10" rx="2" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M5 6.5h6M5 9.5h4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>'],
  ['Bugs', 'linear-gradient(160deg,#ff9f0a,#e8590c)', '<ellipse cx="8" cy="9" rx="3.6" ry="4.2" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M8 4.8V3M4.4 7.5L2.5 6.5M11.6 7.5l1.9-1M4.4 10.5l-1.9 1M11.6 10.5l1.9 1" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>'],
  ['Deploy', 'linear-gradient(160deg,#bf5af2,#5e5ce6)', '<path d="M8 13V3.5M4.5 7L8 3.5 11.5 7" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'],
].map(([nome, cor, icone], i) => `<div class="braco" style="transform:rotate(${i * 90}deg) translateX(190px)">\
<div style="transform:rotate(-${i * 90}deg)"><div class="contra"><div class="selo"><div class="selo-in" style="animation-delay:${(1.2 + i * .15).toFixed(2)}s">\
<span class="ic" style="background:${cor}"><svg viewBox="0 0 16 16" aria-hidden="true" focusable="false">${icone}</svg></span>${nome}\
</div></div></div></div></div>`).join('');

const FRASES = ['Testes automatizados por perfil', 'Cada critério do Jira, um a um', 'Bugs em aberto em cada sprint',
  'O caminho de cada deploy', 'Pair testing com o Figma ao lado'];

const ESTILO = `:root{color-scheme:light dark;
--bg:#ffffff;--fg:#1d1d1f;--muted:#5e5e63;--borda:rgba(0,0,0,.10);--linha:rgba(0,0,0,.08);--solido:#fff;
--anel:rgba(0,102,204,.30);--varre:rgba(0,102,204,.10);--erro:#c40012;--erro-bg:rgba(255,59,48,.10);
--ease:cubic-bezier(.32,.72,0,1);--px:0;--py:0}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
--bg:#0c0c0f;--fg:#f5f5f7;--muted:#a8a8ae;--borda:rgba(255,255,255,.12);--linha:rgba(255,255,255,.10);--solido:#1c1c1e;
--anel:rgba(92,176,255,.36);--varre:rgba(255,255,255,.14);--erro:#ff6961;--erro-bg:rgba(255,69,58,.16)}}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;min-height:100svh;display:flex;background:var(--bg);color:var(--fg);
font:400 16px/1.5 -apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI",system-ui,sans-serif;-webkit-font-smoothing:antialiased}

/* Metade da arte: sempre escura, abre como uma cortina. Tudo nela é enfeite, por isso
   fica fora da árvore de acessibilidade; o que importa está na metade da entrada. */
.arte{position:relative;flex:1 1 52%;min-height:100vh;min-height:100svh;overflow:hidden;background:#080b18;color:#fff;
display:flex;flex-direction:column;justify-content:space-between;padding:40px 48px;animation:cortina 1.1s var(--ease) both}
@keyframes cortina{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0 0 0 0)}}
.fundo{position:absolute;inset:-60px;pointer-events:none;transition:transform .9s cubic-bezier(.2,.8,.2,1);
transform:translate(calc(var(--px)*-22px),calc(var(--py)*-22px))}
.fundo i{position:absolute;display:block;border-radius:50%;filter:blur(70px);will-change:transform}
.fundo i:nth-child(1){width:38vmax;height:38vmax;top:-14vmax;left:-10vmax;background:#0a84ff;opacity:.55;animation:d1 22s ease-in-out infinite alternate}
.fundo i:nth-child(2){width:32vmax;height:32vmax;bottom:-12vmax;right:-8vmax;background:#bf5af2;opacity:.5;animation:d2 28s ease-in-out infinite alternate}
.fundo i:nth-child(3){width:26vmax;height:26vmax;top:30%;left:30%;background:#5e5ce6;opacity:.45;animation:d3 18s ease-in-out infinite alternate}
.fundo i:nth-child(4){width:18vmax;height:18vmax;top:8%;right:6%;background:#5ac8fa;opacity:.35;animation:d4 24s ease-in-out infinite alternate}
@keyframes d1{to{transform:translate3d(10vmax,12vmax,0) scale(1.15)}}
@keyframes d2{to{transform:translate3d(-12vmax,-10vmax,0) scale(.9)}}
@keyframes d3{to{transform:translate3d(-8vmax,8vmax,0) scale(1.25)}}
@keyframes d4{to{transform:translate3d(-10vmax,10vmax,0) scale(1.2)}}
.grade{position:absolute;inset:0;pointer-events:none;
background-image:linear-gradient(rgba(255,255,255,.06) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.06) 1px,transparent 1px);
background-size:48px 48px;-webkit-mask-image:radial-gradient(ellipse at 50% 45%,#000 20%,transparent 70%);
mask-image:radial-gradient(ellipse at 50% 45%,#000 20%,transparent 70%);animation:grade 20s linear infinite}
@keyframes grade{to{background-position:48px 48px,48px 48px}}
.palco{position:absolute;left:50%;top:44%;width:0;height:0;transition:transform .9s cubic-bezier(.2,.8,.2,1);
transform:translate(calc(var(--px)*16px),calc(var(--py)*12px))}
.trilha{position:absolute;left:-190px;top:-190px;width:380px;height:380px;border-radius:50%;border:1px dashed rgba(255,255,255,.22)}
.radar{position:absolute;left:-80px;top:-80px;width:160px;height:160px;border-radius:50%;border:1.5px solid rgba(255,255,255,.35);
animation:radar 4.2s cubic-bezier(.2,.8,.2,1) infinite}
.radar.r2{animation-delay:1.4s}.radar.r3{animation-delay:2.8s}
@keyframes radar{from{transform:scale(.7);opacity:.9}to{transform:scale(2.6);opacity:0}}
.nucleo{position:absolute;left:-60px;top:-60px;width:120px;height:120px;animation:pop 1s cubic-bezier(.34,1.56,.64,1) .5s both}
.nucleo-in{animation:flutua 5s ease-in-out 1.6s infinite alternate}
.nucleo svg{display:block;width:120px;height:120px;border-radius:32px;box-shadow:0 20px 50px rgba(10,132,255,.55)}
@keyframes pop{from{transform:scale(.3);opacity:0}}
@keyframes flutua{to{transform:translateY(-8px) rotate(-3deg)}}
.tick{stroke-dasharray:34;animation:risco 1s var(--ease) 1.1s both}
@keyframes risco{from{stroke-dashoffset:34}to{stroke-dashoffset:0}}
/* Os selos giram em volta do ícone sem girar o texto: a órbita roda para um lado e
   cada selo roda para o outro na mesma velocidade, então a soma dá zero. */
.orbita{position:absolute;left:0;top:0;width:0;height:0;animation:gira 40s linear infinite}
.braco{position:absolute;left:0;top:0;width:0;height:0}
.contra{animation:gira 40s linear infinite reverse}
.selo{position:absolute;transform:translate(-50%,-50%)}
.selo-in{display:flex;align-items:center;gap:8px;padding:8px 14px 8px 8px;border-radius:16px;white-space:nowrap;
background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.22);font-size:13px;font-weight:600;
-webkit-backdrop-filter:blur(18px) saturate(180%);backdrop-filter:blur(18px) saturate(180%);box-shadow:0 10px 30px rgba(0,0,0,.25);
animation:aparece 1s var(--ease) both}
.selo .ic{width:28px;height:28px;border-radius:9px;display:grid;place-items:center;color:#fff}
.selo .ic svg{width:15px;height:15px}
@keyframes gira{to{transform:rotate(360deg)}}
@keyframes aparece{from{opacity:0;transform:scale(.6);filter:blur(8px)}}
.arte-topo{position:relative;display:flex;align-items:center;gap:10px;font-size:15px;font-weight:600}
.arte-topo svg{width:28px;height:28px;border-radius:8px}
.arte-base{position:relative;display:flex;flex-direction:column;gap:14px;max-width:520px}
.manchete{margin:0;font-size:46px;line-height:52px;font-weight:700;letter-spacing:-.035em}
.palavra{display:inline-block;overflow:hidden;vertical-align:bottom;padding:0 2px 4px}
.palavra>span{display:inline-block;animation:sobe 1s var(--ease) both}
.palavra:nth-child(1)>span{animation-delay:.7s}.palavra:nth-child(2)>span{animation-delay:.8s}
.palavra:nth-child(3)>span{animation-delay:.9s}.palavra:nth-child(4)>span{animation-delay:1s}
.palavra:nth-child(5)>span{animation-delay:1.1s;background:linear-gradient(100deg,#5ac8fa,#a78bfa 45%,#f0abfc);
-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
@keyframes sobe{from{transform:translateY(110%)}}
/* A frase de apoio troca a cada 2,8 s sem script: são cinco frases na mesma
   animação de 14 s, cada uma começando um quinto depois da anterior. */
.ticker{position:relative;height:26px;overflow:hidden;font-size:16px;color:rgba(255,255,255,.82)}
.ticker span{position:absolute;left:0;top:0;white-space:nowrap;animation:frase 14s infinite both}
.pontos{display:flex;gap:6px}
.pontos i{display:block;width:6px;height:6px;border-radius:3px;background:rgba(255,255,255,.3);animation:ponto 14s infinite both}
.ticker span:nth-child(2),.pontos i:nth-child(2){animation-delay:2.8s}
.ticker span:nth-child(3),.pontos i:nth-child(3){animation-delay:5.6s}
.ticker span:nth-child(4),.pontos i:nth-child(4){animation-delay:8.4s}
.ticker span:nth-child(5),.pontos i:nth-child(5){animation-delay:11.2s}
@keyframes frase{0%{opacity:0;transform:translateY(100%)}3%,17%{opacity:1;transform:none}20%,100%{opacity:0;transform:translateY(-100%)}}
@keyframes ponto{0%{width:6px}3%,17%{width:28px;background:#fff}20%,100%{width:6px}}

/* Metade da entrada: clara (ou escura, no tema do sistema) e sem enfeite que atrapalhe. */
.entrada{position:relative;flex:1 1 48%;display:flex;flex-direction:column;justify-content:space-between;gap:32px;padding:32px 40px}
.ent-topo,.ent-base{font-size:13px;color:var(--muted);animation:surge .8s var(--ease) 1s both}
.ent-topo{text-align:right}
.form{width:100%;max-width:380px;margin:0 auto}
.form>*{animation:surge .85s var(--ease) both}
.form>:nth-child(1){animation-delay:.55s}.form>:nth-child(2){animation-delay:.65s}.form>:nth-child(3){animation-delay:.75s}
.form>:nth-child(4){animation-delay:.85s}.form>:nth-child(5){animation-delay:.9s}.form>:nth-child(6){animation-delay:.95s}
.form>:nth-child(7){animation-delay:1.05s}
@keyframes surge{from{opacity:0;transform:translateX(18px);filter:blur(6px)}}
.marca{width:52px;height:52px;margin-bottom:26px}
.marca svg{display:block;width:52px;height:52px;border-radius:14px;box-shadow:0 10px 24px var(--anel)}
.icone-erro{width:72px;height:72px;margin-bottom:24px;border-radius:22px;display:grid;place-items:center;background:var(--erro-bg);color:var(--erro)}
.icone-erro svg{width:32px;height:32px}
h1{margin:0 0 10px;font-size:34px;line-height:40px;font-weight:700;letter-spacing:-.03em;text-wrap:balance}
.sub{margin:0 0 32px;font-size:15px;line-height:23px;color:var(--muted);text-wrap:pretty}
.botao{position:relative;overflow:hidden;display:flex;align-items:center;justify-content:center;gap:12px;width:100%;min-height:54px;
padding:0 20px;border-radius:16px;border:1px solid var(--borda);background:var(--solido);color:var(--fg);text-decoration:none;
font-weight:600;font-size:16px;box-shadow:0 1px 2px rgba(0,0,0,.06);
transition:transform .3s var(--ease),box-shadow .3s ease,border-color .3s ease}
.botao:hover{transform:translateY(-2px);box-shadow:0 14px 30px rgba(0,0,0,.12);border-color:var(--anel)}
.botao:active{transform:translateY(0) scale(.97)}
.botao:focus-visible{outline:3px solid var(--anel);outline-offset:3px}
.botao svg{width:20px;height:20px;flex:none}
.botao .gira{display:none;animation:gira .85s linear infinite}
.varre{position:absolute;top:0;bottom:0;left:-60%;width:38%;pointer-events:none;
background:linear-gradient(100deg,transparent,var(--varre),transparent);transform:skewX(-20deg);animation:varre 4.8s ease-in-out 2.4s infinite}
@keyframes varre{0%{left:-60%}32%,100%{left:135%}}
.barra{position:relative;height:3px;margin-top:14px;border-radius:2px;background:var(--linha);overflow:hidden;visibility:hidden}
.barra i{position:absolute;top:0;bottom:0;width:42%;border-radius:2px;background:linear-gradient(90deg,#5ac8fa,#007aff,#bf5af2);animation:corre 1.15s cubic-bezier(.4,0,.2,1) infinite}
@keyframes corre{from{left:-42%}to{left:100%}}
/* Depois do clique o navegador ainda leva um instante para sair da página; o botão
   mostra que o pedido foi feito em vez de parecer travado. */
.conectando .botao{pointer-events:none;color:var(--muted)}
.conectando .botao .g,.conectando .varre{display:none}
.conectando .botao .gira{display:block}
.conectando .barra{visibility:visible}
.sep{display:flex;align-items:center;gap:12px;margin:28px 0 18px;font-size:12px;color:var(--muted)}
.sep::before,.sep::after{content:"";flex:1;height:1px;background:var(--linha)}
.itens{display:flex;flex-direction:column;gap:14px;margin:0;padding:0;list-style:none}
.itens li{display:flex;gap:12px;align-items:flex-start;font-size:14px;line-height:20px;color:var(--muted)}
.itens svg{flex:none;width:16px;height:16px;margin-top:2px;color:var(--fg)}
.itens b{color:var(--fg);font-weight:600}
/* Em tela estreita a arte vira uma faixa no topo só com a manchete: o ícone e a
   órbita não cabem sem cobrir o texto. */
@media (max-width:900px){body{flex-direction:column}.arte{flex:none;min-height:240px;padding:24px;gap:28px}
.palco{display:none}.manchete{font-size:30px;line-height:36px}
.entrada{padding:28px 20px}.ent-topo{display:none}}
/* Quem pediu menos movimento recebe a tela pronta: toda animação define só o estado
   inicial ou é contínua, então desligar tudo deixa o resultado final. */
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}
.ticker span:not(:first-child){display:none}.pontos i:first-child{width:28px;background:#fff}}`;

// Só mexe na decoração (paralaxe) e no aviso de "conectando". Sem este script a tela
// funciona igual: o botão é um link comum para /auth/google.
const SCRIPT = `(()=>{const r=document.documentElement,b=document.getElementById('entrar');
if(b){const t=b.querySelector('.rotulo'),orig=t.textContent;
b.addEventListener('click',()=>{document.body.classList.add('conectando');t.textContent='Conectando ao Google…'});
addEventListener('pageshow',e=>{if(e.persisted){document.body.classList.remove('conectando');t.textContent=orig}})}
if(matchMedia('(prefers-reduced-motion: reduce)').matches)return;
let q=0;addEventListener('pointermove',e=>{if(q)return;q=requestAnimationFrame(()=>{q=0;
r.style.setProperty('--px',(e.clientX/innerWidth*2-1).toFixed(3));r.style.setProperty('--py',(e.clientY/innerHeight*2-1).toFixed(3))})},{passive:true})})();`;

const ARTE = `<aside class="arte" aria-hidden="true">
<div class="fundo"><i></i><i></i><i></i><i></i></div>
<div class="grade"></div>
<div class="palco"><span class="trilha"></span><span class="radar"></span><span class="radar r2"></span><span class="radar r3"></span>
<div class="orbita">${SELOS}</div>
<div class="nucleo"><div class="nucleo-in">${marca('mn')}</div></div></div>
<div class="arte-topo">${marca('mt')}Painel de Qualidade</div>
<div class="arte-base">
<p class="manchete">${['Qualidade', 'que', 'dá', 'para', 'ver.'].map(p => `<span class="palavra"><span>${p}</span></span>`).join(' ')}</p>
<div class="ticker">${FRASES.map(f => `<span>${f}</span>`).join('')}</div>
<div class="pontos">${FRASES.map(() => '<i></i>').join('')}</div>
</div></aside>`;

const ICONE = {
  teste: '<path d="M3 8.5l3 3 7-7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>',
  historia: '<rect x="2.5" y="3" width="11" height="10" rx="2" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M5 6.5h6M5 9.5h4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>',
  cadeado: '<rect x="3" y="7" width="10" height="7" rx="2" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M5.5 7V5a2.5 2.5 0 0 1 5 0v2" fill="none" stroke="currentColor" stroke-width="1.5"/>',
};
const item = (icone, texto) => `<li><svg viewBox="0 0 16 16" aria-hidden="true" focusable="false">${ICONE[icone]}</svg><span>${texto}</span></li>`;

// Molde de tudo que aparece antes do login: a tela de entrada e os recados de erro.
// A entrada (google: true) lista o que há no painel; os recados trocam o ícone por um
// alerta e mantêm só o botão de tentar de novo.
function pagina({ titulo, sub, rotulo, destino, status = 200, google = false }) {
  const lista = google
    ? `<p class="sep">o que você encontra lá dentro</p>
<ul class="itens">${item('teste', 'Testes automatizados por bloco e por perfil')}${item('historia', 'Histórias, critérios do Jira e bugs em aberto')}${item('cadeado', `Acesso restrito a contas <b>@${esc(DOMINIO)}</b>`)}</ul>`
    : `<ul class="itens" style="margin-top:28px">${item('cadeado', `Acesso restrito a contas <b>@${esc(DOMINIO)}</b>`)}</ul>`;
  const html = `<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>${esc(titulo)} · Painel de Qualidade</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Cdefs%3E%3ClinearGradient id='g' x1='.15' y1='0' x2='.85' y2='1'%3E%3Cstop offset='0' stop-color='%235ac8fa'/%3E%3Cstop offset='1' stop-color='%23007aff'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect width='32' height='32' rx='7.5' fill='url%28%23g%29'/%3E%3Cpath d='M9.5 16.8l4.6 4.6L22.8 11' fill='none' stroke='%23fff' stroke-width='3.4' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E">
<style>${ESTILO}</style>
${ARTE}
<main class="entrada">
<div class="ent-topo">${esc([CFGP.organizacao, 'Gerenciamento de Qualidade'].filter(Boolean).join(' · '))}</div>
<div class="form">
${google ? `<div class="marca">${marca('mf')}</div>` : `<div class="icone-erro">${ICONE_ERRO}</div>`}
<h1>${esc(titulo)}</h1>
<p class="sub">${esc(sub)}</p>
<a class="botao" id="entrar" href="${destino}">${google ? LOGO_GOOGLE : ''}${GIRA}<span class="rotulo">${esc(rotulo)}</span><span class="varre"></span></a>
<div class="barra" aria-hidden="true"><i></i></div>
${lista}
</div>
<div class="ent-base">Precisa de acesso? Fale com a QA do projeto.</div>
</main>
<script>${SCRIPT}</script>
</html>`;
  return new Response(html, {
    status,
    headers: [
      ['content-type', 'text/html; charset=utf-8'],
      ['cache-control', 'no-store'],
      ['Set-Cookie', porCookie(ESTADO, '', 0)],
    ],
  });
}

const recado = (titulo, sub, status) =>
  pagina({ titulo, sub, rotulo: 'Tentar de novo', destino: '/auth/entrar', status });

export default async function proxy(request) {
  const url = new URL(request.url);
  const origem = OFICIAL || `${url.protocol}//${url.host}`;

  // Sem as credenciais o painel fica fechado, nunca aberto.
  if (!CLIENT_ID || !CLIENT_SECRET || !SEGREDO) {
    return recado('Painel sem configuração',
      'Faltam GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET ou SESSION_SECRET nas variáveis de ambiente do projeto.', 500);
  }

  if (url.pathname === '/auth/sair') {
    return new Response(null, {
      status: 302,
      headers: [['Location', '/auth/entrar'], ['Set-Cookie', porCookie(SESSAO, '', 0)]],
    });
  }

  // A tela de entrada explica de quem é o painel e por que o acesso é restrito,
  // em vez de empurrar a pessoa para o Google sem aviso.
  if (url.pathname === '/auth/entrar') {
    return pagina({
      titulo: 'Entrar',
      sub: `Use sua conta Google @${DOMINIO} para abrir o painel.`,
      rotulo: 'Entrar com o Google',
      destino: '/auth/google',
      google: true,
    });
  }

  if (url.pathname === '/auth/google') {
    const estado = randomBytes(16).toString('base64url');
    const destino = new URL('https://accounts.google.com/o/oauth2/v2/auth');
    destino.searchParams.set('client_id', CLIENT_ID);
    destino.searchParams.set('redirect_uri', origem + RETORNO);
    destino.searchParams.set('response_type', 'code');
    destino.searchParams.set('scope', 'openid email');
    destino.searchParams.set('state', estado);
    destino.searchParams.set('hd', DOMINIO); // sugere o domínio na tela do Google; quem confere é o retorno
    destino.searchParams.set('prompt', 'select_account');
    return new Response(null, {
      status: 302,
      headers: [
        ['Location', destino.toString()],
        ['Set-Cookie', porCookie(ESTADO, selar({ e: estado }), 600)],
      ],
    });
  }

  if (url.pathname === RETORNO) {
    const recusa = url.searchParams.get('error');
    if (recusa) return recado('Login não concluído', `O Google respondeu "${recusa}".`, 400);

    const codigo = url.searchParams.get('code');
    const veio = url.searchParams.get('state');
    const guardado = conferir(lerCookie(request, ESTADO) || '');
    if (!codigo || !veio || !guardado || guardado.e !== veio) {
      return recado('Login expirado', 'Esta tentativa de login não confere mais. Comece de novo.', 400);
    }

    const resposta = await fetch('https://oauth2.googleapis.com/token', {
      method: 'POST',
      headers: { 'content-type': 'application/x-www-form-urlencoded' },
      body: new URLSearchParams({
        code: codigo,
        client_id: CLIENT_ID,
        client_secret: CLIENT_SECRET,
        redirect_uri: origem + RETORNO,
        grant_type: 'authorization_code',
      }),
    });
    if (!resposta.ok) return recado('Não deu para falar com o Google', 'A troca do código falhou. Tente de novo.', 502);

    // O id_token chegou direto do Google por HTTPS, então basta conferir o conteúdo.
    const { id_token: jwt } = await resposta.json();
    let dados = null;
    try { dados = JSON.parse(Buffer.from(String(jwt).split('.')[1], 'base64url').toString()); } catch { /* fica null */ }

    const email = String(dados?.email || '').toLowerCase();
    const certo = dados
      && dados.aud === CLIENT_ID
      && ['accounts.google.com', 'https://accounts.google.com'].includes(dados.iss)
      && Number(dados.exp) * 1000 > Date.now()
      && dados.email_verified === true
      && email.endsWith('@' + DOMINIO);

    if (!certo) {
      return recado('Acesso restrito',
        `Este painel é só para contas @${DOMINIO}.${email ? ` Você entrou como ${email}.` : ''}`, 403);
    }

    return new Response(null, {
      status: 302,
      headers: [
        ['Location', '/'],
        ['Set-Cookie', porCookie(SESSAO, selar({ e: email, x: Date.now() + HORAS * 3600e3 }), HORAS * 3600)],
        ['Set-Cookie', porCookie(ESTADO, '', 0)],
      ],
    });
  }

  const sessao = conferir(lerCookie(request, SESSAO) || '');
  const logada = Boolean(sessao) && Number(sessao.x) > Date.now();

  // O painel é um HTML estático, servido de cache: é por aqui que ele descobre quem
  // está logado. Responde 401 em vez de redirecionar, porque quem chama é um fetch.
  if (url.pathname === '/auth/quem') {
    return Response.json(logada ? { email: sessao.e } : {}, {
      status: logada ? 200 : 401,
      headers: { 'cache-control': 'no-store' },
    });
  }

  // Botão "Atualizar" do painel. GET conta em que pé está a última execução, POST pede
  // uma nova. Só para quem está logado: gasta minuto do Actions da organização.
  if (url.pathname === '/api/atualizar') {
    if (!logada) {
      return Response.json({ erro: 'sem sessão' }, { status: 401, headers: { 'cache-control': 'no-store' } });
    }
    if (!JIRA_EMAIL || !JIRA_TOKEN) {
      return Response.json({
        erro: 'faltam JIRA_EMAIL e JIRA_TOKEN nas variáveis de ambiente do projeto na Vercel',
        comoResolver: 'Crie um token de API em id.atlassian.com (Gerenciar conta → Segurança → Tokens de API) e guarde na Vercel como JIRA_TOKEN, junto do seu e-mail em JIRA_EMAIL.',
      }, { status: 503, headers: { 'cache-control': 'no-store' } });
    }

    try {
      // GET só diz que dá para atualizar e quando foi a última vez; POST atualiza.
      if (request.method === 'GET') {
        const dados = await lerDados();
        return Response.json({ pronto: true, quando: dados?.quando ?? null, itens: dados?.rows?.length ?? null },
          { headers: { 'cache-control': 'no-store' } });
      }
      if (request.method === 'POST') {
        const { status, corpo } = await atualizarDados();
        return Response.json(corpo, { status, headers: { 'cache-control': 'no-store' } });
      }
    } catch (e) {
      console.error('atualizar:', e.message);
      return Response.json({ erro: `a coleta do Jira falhou: ${e.message}` },
        { status: 502, headers: { 'cache-control': 'no-store' } });
    }
    return new Response(null, { status: 405, headers: { allow: 'GET, POST' } });
  }

  // Botão "Atualizar o Git" do painel. Aqui ele não roda: o coleta_git.py precisa dos
  // espelhos dos repositórios e das credenciais de Git de quem cuida do painel, e a
  // publicação não tem nenhum dos dois. Em vez de deixar o botão sumir e a pessoa
  // procurando por quê, respondemos explicando onde é que dá para rodar.
  if (url.pathname === '/api/git') {
    if (!logada) {
      return Response.json({ erro: 'sem sessão' }, { status: 401, headers: { 'cache-control': 'no-store' } });
    }
    return Response.json({
      pronto: false,
      erro: 'a foto do Git é refeita na máquina de quem cuida do painel',
      comoResolver: 'Na sua máquina, rode py atualizar.py (que coleta o Git) e depois py publicar.py. A coleta precisa dos espelhos dos repositórios e das credenciais de Git, que a publicação não tem.',
    }, { status: 501, headers: { 'cache-control': 'no-store' } });
  }

  // A coleta guardada na Blob, para o painel trocar os dados embutidos pelos mais novos.
  // O painel manda em 'desde' a data da foto que ele já tem; quando não há novidade a
  // resposta é curta, em vez dos 130 KB da base inteira a cada abertura.
  if (url.pathname === '/api/dados') {
    if (!logada) {
      return Response.json({ erro: 'sem sessão' }, { status: 401, headers: { 'cache-control': 'no-store' } });
    }
    try {
      const dados = await lerDados();
      const desde = url.searchParams.get('desde') || '';
      // Empate de data manda a da Blob: ela foi gravada depois da montagem do arquivo.
      if (!dados || (desde && dados.quando.slice(0, 10) < desde)) {
        return Response.json({ novo: false }, { headers: { 'cache-control': 'no-store' } });
      }
      return Response.json({ novo: true, dados }, { headers: { 'cache-control': 'no-store' } });
    } catch (e) {
      console.error('dados:', e.message);
      return Response.json({ erro: 'não deu para ler a coleta guardada' },
        { status: 502, headers: { 'cache-control': 'no-store' } });
    }
  }

  // Registro do pair testing. Só para quem está logado: é escrita no repositório.
  if (url.pathname === '/api/pair') {
    if (!logada) {
      return Response.json({ erro: 'sem sessão' }, { status: 401, headers: { 'cache-control': 'no-store' } });
    }

    try {
      if (request.method === 'GET') {
        return Response.json(await lerPair(), { headers: { 'cache-control': 'no-store' } });
      }
      if (request.method === 'POST') {
        const corpo = await request.json();
        const chave = corpo.chave;
        if (!/^[A-Z]+-\d+$/.test(chave || '')) {
          return Response.json({ erro: 'chave inválida' }, { status: 400 });
        }
        const registro = await lerPair();

        // Duas marcações diferentes: 'fora' diz que a tarefa não entra no pair testing;
        // 'feito' diz que ele foi feito. Uma tarefa fora não precisa de data.
        if ('fora' in corpo) {
          registro._fora = { ...(registro._fora || {}) };
          if (corpo.fora) {
            // Quem tirou do pacote, por quê e quando. O motivo vem de uma lista fechada no
            // painel; texto livre aqui seria escrito por qualquer pessoa logada.
            const motivo = MOTIVOS_FORA.includes(corpo.motivo) ? corpo.motivo : '';
            registro._fora[chave] = { quem: sessao.e, motivo, em: new Date().toISOString().slice(0, 10) };
            delete registro[chave];
          } else {
            delete registro._fora[chave];
          }
        } else if (corpo.feito) {
          registro[chave] = new Date().toISOString().slice(0, 10);
        } else {
          delete registro[chave];
        }

        const saida = await gravarPair(registro, sessao.e, chave, corpo.feito);
        return Response.json(saida, { headers: { 'cache-control': 'no-store' } });
      }
    } catch (e) {
      console.error('pair testing:', e.message);
      return Response.json({ erro: 'não deu para gravar agora' }, { status: 502, headers: { 'cache-control': 'no-store' } });
    }
    return new Response(null, { status: 405, headers: { allow: 'GET, POST' } });
  }

  // Falsos positivos dos testes de layout. Qualquer logado lê; só a QA grava.
  if (url.pathname === '/api/layout-fp') {
    if (!logada) {
      return Response.json({ erro: 'sem sessão' }, { status: 401, headers: { 'cache-control': 'no-store' } });
    }
    const podeMarcar = QA_LAYOUT.includes(String(sessao.e || '').toLowerCase());
    try {
      if (request.method === 'GET') {
        return Response.json({ marcas: await lerLayoutFp(), podeMarcar }, { headers: { 'cache-control': 'no-store' } });
      }
      if (request.method === 'POST') {
        if (!podeMarcar) {
          return Response.json({ erro: 'só a QA marca falso positivo' }, { status: 403, headers: { 'cache-control': 'no-store' } });
        }
        const { chave, falso } = await request.json();
        if (typeof chave !== 'string' || !CHAVE_LAYOUT_FP.test(chave)) {
          return Response.json({ erro: 'chave inválida' }, { status: 400 });
        }
        const registro = await lerLayoutFp();
        if (falso) registro[chave] = { por: nomeDoEmail(sessao.e), email: sessao.e, em: new Date().toISOString().slice(0, 10) };
        else delete registro[chave];
        await gravarLayoutFp(registro);
        return Response.json({ marcas: registro, podeMarcar }, { headers: { 'cache-control': 'no-store' } });
      }
    } catch (e) {
      console.error('layout-fp:', e.message);
      return Response.json({ erro: 'não deu para gravar agora' }, { status: 502, headers: { 'cache-control': 'no-store' } });
    }
    return new Response(null, { status: 405, headers: { allow: 'GET, POST' } });
  }

  if (logada) return next();

  return new Response(null, { status: 302, headers: { Location: '/auth/entrar' } });
}

// Exportados so para o painel-fonte/testar-jira.mjs exercitar o porte da coleta.
export const _jira = { consolidar, preparar, coletarJira };
