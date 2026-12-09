import React from 'react';
import { AbsoluteFill, Audio, Img, Sequence, Series, interpolate, staticFile, useCurrentFrame } from 'remotion';
import narracao from './narracao.json';
import regioes from './regioes.json';
import { useGsap } from './useGsap';

export const FPS = 30;
const LEAD = 0.4; // respiro antes da fala
const TAIL = 0.8; // respiro depois da fala

const C = {
  bg: '#060b1d', bg2: '#0c1638', card: '#111c3d', line: '#24325e', ink: '#f3f6fc', muted: '#a9b4d0',
  cyan: '#06b6d4', blue: '#3b82f6', orange: '#f5a524', green: '#22c55e', red: '#f87171', violet: '#a78bfa',
};
const FONT = 'Arial, "Helvetica Neue", Helvetica, sans-serif';
const MONO = 'Consolas, "Cascadia Mono", Menlo, monospace';

type Cena = { id: string; texto: string; legenda: string; arquivo: string; duracao: number };
const CENAS = narracao as Cena[];
const quadros = (c: Cena) => Math.ceil((LEAD + c.duracao + TAIL) * FPS);
export const duracaoTotal = () => CENAS.reduce((s, c) => s + quadros(c), 0);
/* Segundo em que a cena começa no vídeo (usado pela prévia em GIF). */
export const inicioCena = (id: string) => CENAS.slice(0, CENAS.findIndex((c) => c.id === id)).reduce((s, c) => s + quadros(c), 0) / FPS;
const cena = (id: string) => CENAS.find((c) => c.id === id)!;
// Segundos (desde o início da fala) em que a palavra é dita, pela posição dela no texto.
const em = (c: Cena, palavra: string, desde = 0) => {
  const i = c.texto.indexOf(palavra, desde);
  return i < 0 ? 0 : (i / c.texto.length) * c.duracao;
};
type Regiao = [number, number, number, number];
const RG = regioes as unknown as Record<string, Record<string, Regiao>>;

/* ---------- peças comuns ---------- */

const Fundo: React.FC = () => {
  const f = useCurrentFrame();
  const x = 20 + Math.sin(f / 90) * 8;
  const y = 10 + Math.cos(f / 110) * 6;
  return (
    <AbsoluteFill style={{ background: `radial-gradient(1400px 900px at ${x}% ${y}%, ${C.bg2} 0%, #0a1230 45%, ${C.bg} 100%)` }}>
      <AbsoluteFill style={{
        backgroundImage: `linear-gradient(${C.line}33 1px, transparent 1px), linear-gradient(90deg, ${C.line}33 1px, transparent 1px)`,
        backgroundSize: '64px 64px', backgroundPosition: `${-f * 0.3}px ${-f * 0.2}px`,
        maskImage: 'radial-gradient(ellipse at center, black 30%, transparent 75%)',
      }} />
    </AbsoluteFill>
  );
};

// Legenda: divide o texto em frases e distribui o tempo pelo tamanho de cada uma.
const Legenda: React.FC<{ texto: string; duracao: number }> = ({ texto, duracao }) => {
  const f = useCurrentFrame();
  const t = f / FPS - LEAD;
  const frases = texto.split(/(?<=[.!?])\s+/);
  const total = frases.reduce((s, x) => s + x.length, 0);
  let acc = 0, atual = frases[0], ini = 0;
  for (const fr of frases) {
    const d = (fr.length / total) * duracao;
    if (t >= acc) { atual = fr; ini = acc; }
    acc += d;
  }
  const op = interpolate(t - ini, [0, 0.2], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  return (
    <div style={{ position: 'absolute', left: 0, right: 0, bottom: 22, display: 'flex', justifyContent: 'center' }}>
      <div style={{ maxWidth: 1760, background: 'rgba(6,11,29,.85)', border: `1px solid ${C.line}`, borderRadius: 14, padding: '10px 26px', color: C.ink, fontSize: 28, lineHeight: 1.35, textAlign: 'center', opacity: op, fontFamily: FONT }}>
        {atual}
      </div>
    </div>
  );
};

const Icone: React.FC<{ d: React.ReactNode; cor: string; tam?: number }> = ({ d, cor, tam = 40 }) => (
  <svg width={tam} height={tam} viewBox="0 0 24 24" fill="none" stroke={cor} strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">{d}</svg>
);
const I = {
  jira: <><path d="M4 4h11a3 3 0 0 1 3 3v13H7a3 3 0 0 1-3-3z" /><path d="M4 17a3 3 0 0 1 3-3h11" /></>,
  qase: <><ellipse cx="12" cy="5" rx="8" ry="3" /><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3" /></>,
  auto: <path d="M8 6l-6 6 6 6M16 6l6 6-6 6M14 4l-4 16" />,
  git: <><circle cx="6" cy="6" r="2.5" /><circle cx="6" cy="18" r="2.5" /><circle cx="18" cy="9" r="2.5" /><path d="M6 8.5v7M18 11.5c0 3-4 3.5-10 5" /></>,
  lock: <><rect x="5" y="11" width="14" height="10" rx="2" /><path d="M8 11V7a4 4 0 0 1 8 0v4" /></>,
  arquivo: <><path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z" /><path d="M14 3v6h6" /></>,
  pasta: <path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />,
  engrenagem: <><circle cx="12" cy="12" r="3" /><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z" /></>,
  painel: <><rect x="3" y="3" width="18" height="18" rx="2" /><path d="M3 9h18M9 21V9" /></>,
  check: <path d="M5 12l5 5 9-10" />,
};
const ENDERECO = 'painel-do-seu-time.vercel.app';

// Janela de navegador com a tela do painel e uma "câmera" que o GSAP move.
const VW = 1440, VH = 810, BASE = VW / 1920;
const foco = ([x, y, w, h]: Regiao) => {
  const s = Math.min(VW / w, VH / h) * 0.92;
  return { scale: s, x: -(x + w / 2) * s + VW / 2, y: -(y + h / 2) * s + VH / 2 };
};
const INTEIRO = { scale: BASE, x: 0, y: 0 };

const Janela: React.FC<{ url: string; chip: string; children: React.ReactNode }> = ({ url, chip, children }) => (
  <>
    <div className="chip" style={{ position: 'absolute', left: 240, top: 18, display: 'flex', alignItems: 'center', gap: 12, fontFamily: FONT, color: C.cyan, fontSize: 22, fontWeight: 700, letterSpacing: '.06em', textTransform: 'uppercase' }}>
      <span style={{ width: 10, height: 10, borderRadius: 5, background: C.cyan }} />{chip}
    </div>
    <div className="janela" style={{ position: 'absolute', left: 240, top: 62, width: VW, height: VH + 44, borderRadius: 16, overflow: 'hidden', border: `1px solid ${C.line}`, background: '#111', boxShadow: '0 40px 120px rgba(0,0,0,.6)' }}>
      <div style={{ height: 44, background: '#1b2342', display: 'flex', alignItems: 'center', gap: 8, padding: '0 18px' }}>
        {['#f87171', '#f5a524', '#22c55e'].map((c) => <span key={c} style={{ width: 13, height: 13, borderRadius: 7, background: c }} />)}
        <div style={{ marginLeft: 20, flex: 1, maxWidth: 640, height: 28, borderRadius: 8, background: '#0b1124', color: C.muted, fontFamily: FONT, fontSize: 16, display: 'flex', alignItems: 'center', gap: 8, padding: '0 12px' }}>
          <Icone d={I.lock} cor={C.green} tam={15} /><span>{url}</span>
        </div>
      </div>
      <div style={{ position: 'relative', width: VW, height: VH, overflow: 'hidden', background: '#000' }}>{children}</div>
    </div>
  </>
);

type Destaque = { em: number; ate: number; r: Regiao; cor?: string };
type Passo = { em: number; r: Regiao | 'inteiro'; dur?: number };

const Tela: React.FC<{ img: string; inicio?: Regiao; passos: Passo[]; destaques: Destaque[] }> = ({ img, inicio, passos, destaques }) => {
  const ref = useGsap<HTMLDivElement>((tl) => {
    tl.set('.cam', { transformOrigin: '0 0', ...(inicio ? foco(inicio) : INTEIRO) }, 0);
    for (const p of passos) tl.to('.cam', { ...(p.r === 'inteiro' ? INTEIRO : foco(p.r)), duration: p.dur ?? 1.2, ease: 'power3.inOut' }, LEAD + p.em);
    destaques.forEach((d, i) => {
      tl.fromTo(`.dest-${i}`, { opacity: 0, scale: 1.12 }, { opacity: 1, scale: 1, duration: 0.45, ease: 'back.out(2)' }, LEAD + d.em);
      tl.to(`.dest-${i}`, { opacity: 0, duration: 0.3 }, LEAD + d.ate);
    });
  });
  return (
    <div ref={ref} style={{ position: 'absolute', inset: 0 }}>
      <div className="cam" style={{ position: 'absolute', left: 0, top: 0, width: 1920, height: 1080 }}>
        <Img src={staticFile(img)} style={{ width: 1920, display: 'block' }} />
        {destaques.map((d, i) => (
          <div key={i} className={`dest-${i}`} style={{ position: 'absolute', left: d.r[0] - 8, top: d.r[1] - 8, width: d.r[2] + 16, height: d.r[3] + 16, borderRadius: 14, border: `4px solid ${d.cor ?? C.orange}`, boxShadow: `0 0 0 9999px rgba(0,0,0,.35), 0 0 30px ${d.cor ?? C.orange}`, opacity: 0, transformOrigin: 'center' }} />
        ))}
      </div>
    </div>
  );
};

const Cortina: React.FC<{ dur: number; children: React.ReactNode }> = ({ dur, children }) => {
  const f = useCurrentFrame();
  const op = interpolate(f, [0, 10, dur - 10, dur], [0, 1, 1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  return <AbsoluteFill style={{ opacity: op }}>{children}</AbsoluteFill>;
};

const comFala = (c: Cena, conteudo: React.ReactNode) => (
  <Cortina dur={quadros(c)}>
    {conteudo}
    <Sequence from={Math.round(LEAD * FPS)}><Audio src={staticFile(c.arquivo)} /></Sequence>
    <Legenda texto={c.legenda || c.texto} duracao={c.duracao} />
  </Cortina>
);

const Titulo: React.FC<{ eyebrow: string; texto: string }> = ({ eyebrow, texto }) => (
  <div style={{ position: 'absolute', left: 160, top: 70, fontFamily: FONT }}>
    <div className="t-eye" style={{ color: C.cyan, fontSize: 24, fontWeight: 700, letterSpacing: '.08em' }}>{eyebrow}</div>
    <div className="t-txt" style={{ color: C.ink, fontSize: 60, fontWeight: 700, marginTop: 10 }}>{texto}</div>
  </div>
);

/* ---------- cenas ---------- */

const FONTES = [
  { nome: 'Jira', txt: 'Tarefas e sprint', cor: C.blue, ic: I.jira, fala: 'Jira' },
  { nome: 'Qase', txt: 'Casos e execuções', cor: C.green, ic: I.qase, fala: 'Qase' },
  { nome: 'Playwright', txt: 'Testes automatizados', cor: C.orange, ic: I.auto, fala: 'testes automatizados' },
  { nome: 'Git', txt: 'Do código à produção', cor: C.violet, ic: I.git, fala: 'Git' },
];

const Abertura: React.FC = () => {
  const c = cena('abertura');
  const titulo = 'Painel de Qualidade';
  const ref = useGsap<HTMLDivElement>((tl) => {
    tl.from('.eyebrow', { y: 20, opacity: 0, duration: 0.6, ease: 'power2.out' }, 0.1);
    tl.from('.letra', { y: 80, opacity: 0, rotateX: -80, duration: 0.7, stagger: 0.035, ease: 'back.out(1.8)' }, 0.25);
    tl.from('.kit', { scale: 0, opacity: 0, duration: 0.5, ease: 'back.out(2.5)' }, 1.1);
    tl.from('.sub', { y: 24, opacity: 0, duration: 0.6 }, 1.3);
    tl.from('.barra', { scaleX: 0, transformOrigin: '0 50%', duration: 0.8, ease: 'power3.out' }, 1.5);
    FONTES.forEach((x, i) => tl.from(`.fonte-${i}`, { y: 60, opacity: 0, duration: 0.6, ease: 'back.out(1.6)' }, LEAD + em(c, x.fala) - 0.2));
    tl.from('.semcodigo', { y: 30, opacity: 0, duration: 0.6 }, LEAD + em(c, 'sem mexer'));
  });
  return comFala(c,
    <div ref={ref} style={{ position: 'absolute', inset: 0, fontFamily: FONT, color: C.ink, padding: '130px 200px' }}>
      <div className="eyebrow" style={{ color: C.cyan, fontSize: 26, fontWeight: 700, letterSpacing: '.08em' }}>PARA QUALQUER TIME DE QA</div>
      <div style={{ display: 'flex', alignItems: 'center', gap: 30, marginTop: 24 }}>
        <h1 style={{ fontSize: 140, margin: 0, lineHeight: 1.05, perspective: 800 }}>
          {titulo.split('').map((l, i) => <span key={i} className="letra" style={{ display: 'inline-block', whiteSpace: 'pre' }}>{l}</span>)}
        </h1>
        <span className="kit" style={{ fontSize: 56, fontWeight: 700, color: '#0b1020', background: C.cyan, borderRadius: 18, padding: '6px 26px' }}>kit</span>
      </div>
      <p className="sub" style={{ fontSize: 38, color: C.muted, margin: '26px 0 0' }}>O painel do seu time, montado a partir das suas ferramentas.</p>
      <div className="barra" style={{ width: 180, height: 6, borderRadius: 3, background: C.cyan, marginTop: 40 }} />
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 24, marginTop: 64 }}>
        {FONTES.map((x, i) => (
          <div key={x.nome} className={`fonte-${i}`} style={{ background: C.card, border: `1px solid ${C.line}`, borderTop: `5px solid ${x.cor}`, borderRadius: 18, padding: 24, display: 'flex', gap: 18, alignItems: 'center' }}>
            <div style={{ width: 64, height: 64, flex: 'none', borderRadius: 16, background: x.cor + '26', display: 'grid', placeItems: 'center' }}><Icone d={x.ic} cor={x.cor} /></div>
            <div><div style={{ fontSize: 32, fontWeight: 700 }}>{x.nome}</div><div style={{ fontSize: 21, color: C.muted, marginTop: 4 }}>{x.txt}</div></div>
          </div>
        ))}
      </div>
      <div className="semcodigo" style={{ marginTop: 44, display: 'inline-flex', gap: 14, alignItems: 'center', fontSize: 30, color: C.green }}>
        <Icone d={I.check} cor={C.green} tam={34} />Sem mexer em uma linha de código
      </div>
    </div>,
  );
};

// Caixa do diagrama
const Caixa: React.FC<{ cls: string; x: number; y: number; w: number; h: number; cor: string; ic: React.ReactNode; titulo: string; sub?: string; mono?: boolean }> = ({ cls, x, y, w, h, cor, ic, titulo, sub, mono }) => (
  <div className={cls} style={{ position: 'absolute', left: x, top: y, width: w, height: h, background: C.card, border: `2px solid ${cor}`, borderRadius: 20, display: 'flex', alignItems: 'center', gap: 18, padding: '0 22px', boxShadow: `0 0 40px ${cor}33` }}>
    <div style={{ width: 60, height: 60, flex: 'none', borderRadius: 14, background: cor + '26', display: 'grid', placeItems: 'center' }}><Icone d={ic} cor={cor} tam={34} /></div>
    <div><div style={{ fontSize: 30, fontWeight: 700, fontFamily: mono ? MONO : FONT }}>{titulo}</div>{sub && <div style={{ fontSize: 20, color: C.muted, marginTop: 4 }}>{sub}</div>}</div>
  </div>
);
const Seta: React.FC<{ cls: string; x: number; y: number; w: number; cor?: string; vertical?: boolean }> = ({ cls, x, y, w, cor = C.muted, vertical }) => (
  <div className={cls} style={{ position: 'absolute', left: x, top: y, width: vertical ? 6 : w, height: vertical ? w : 6, background: cor, borderRadius: 3, transformOrigin: vertical ? '50% 0' : '0 50%' }}>
    <div style={{ position: 'absolute', ...(vertical ? { bottom: -10, left: -7, borderLeft: '10px solid transparent', borderRight: '10px solid transparent', borderTop: `14px solid ${cor}` } : { right: -10, top: -7, borderTop: '10px solid transparent', borderBottom: '10px solid transparent', borderLeft: `14px solid ${cor}` }) }} />
  </div>
);

const Ideia: React.FC = () => {
  const c = cena('ideia');
  const ref = useGsap<HTMLDivElement>((tl) => {
    tl.from('.t-eye, .t-txt', { y: 20, opacity: 0, duration: 0.6, stagger: 0.1 }, 0.1);
    tl.from('.src', { x: -60, opacity: 0, duration: 0.5, stagger: 0.15, ease: 'back.out(1.6)' }, 0.5);
    const tCol = LEAD + em(c, 'coletores');
    tl.from('.s1', { scaleX: 0, duration: 0.5, stagger: 0.08 }, tCol - 0.3);
    tl.from('.col', { scale: 0.6, opacity: 0, duration: 0.5, ease: 'back.out(2)' }, tCol);
    const tDados = LEAD + em(c, 'pasta dados');
    tl.from('.s2', { scaleX: 0, duration: 0.5 }, tDados - 0.5);
    tl.from('.dados', { scale: 0.6, opacity: 0, duration: 0.5, ease: 'back.out(2)' }, tDados - 0.2);
    tl.from('.json', { y: 20, opacity: 0, duration: 0.3, stagger: 0.12 }, tDados + 0.2);
    const tBuild = LEAD + em(c, 'o build');
    tl.from('.s3', { scaleX: 0, duration: 0.5 }, tBuild - 0.3);
    tl.from('.build', { scale: 0.6, opacity: 0, duration: 0.5, ease: 'back.out(2)' }, tBuild);
    const tCfg = LEAD + em(c, 'configuração');
    tl.from('.cfg', { y: -40, opacity: 0, duration: 0.5, ease: 'back.out(2)' }, tCfg - 0.2);
    tl.from('.s5', { scaleY: 0, duration: 0.4 }, tCfg + 0.2);
    const tHtml = LEAD + em(c, 'único arquivo');
    tl.from('.s4', { scaleX: 0, duration: 0.5 }, tHtml - 0.4);
    tl.from('.html', { scale: 0.5, opacity: 0, duration: 0.6, ease: 'back.out(2)' }, tHtml);
    tl.to('.pulso', { opacity: 1, duration: 0.01 }, tHtml + 0.3);
    tl.fromTo('.pulso', { x: 0 }, { x: 1150, duration: 1.8, ease: 'power1.inOut', repeat: 2 }, tHtml + 0.3);
  });
  const fontes = [
    { n: 'Jira', c: C.blue, i: I.jira }, { n: 'Qase', c: C.green, i: I.qase },
    { n: 'Git', c: C.violet, i: I.git }, { n: 'Playwright', c: C.orange, i: I.auto },
  ];
  return comFala(c,
    <div ref={ref} style={{ position: 'absolute', inset: 0, fontFamily: FONT, color: C.ink }}>
      <Titulo eyebrow="COMO FUNCIONA" texto="Das ferramentas a um único HTML" />
      {fontes.map((f, i) => (
        <div key={f.n} className="src" style={{ position: 'absolute', left: 120, top: 300 + i * 125, width: 260, height: 96, background: C.card, border: `1px solid ${C.line}`, borderLeft: `6px solid ${f.c}`, borderRadius: 16, display: 'flex', alignItems: 'center', gap: 16, padding: '0 20px' }}>
          <Icone d={f.i} cor={f.c} tam={36} /><span style={{ fontSize: 30, fontWeight: 700 }}>{f.n}</span>
        </div>
      ))}
      {fontes.map((_, i) => <Seta key={i} cls="s1" x={395} y={345 + i * 125} w={95} cor={C.line} />)}
      <Caixa cls="col" x={505} y={300} w={290} h={471} cor={C.cyan} ic={I.engrenagem} titulo="Coletores" sub="coleta_jira.py, qfetch.py…" />
      <Seta cls="s2" x={805} y={532} w={70} />
      <div className="dados" style={{ position: 'absolute', left: 890, top: 430, width: 280, height: 210, background: C.card, border: `2px solid ${C.violet}`, borderRadius: 20, padding: 20 }}>
        <div style={{ display: 'flex', gap: 12, alignItems: 'center', fontSize: 30, fontWeight: 700, fontFamily: MONO }}><Icone d={I.pasta} cor={C.violet} tam={34} />dados/</div>
        {['data.json', 'qase.json', 'auto.json', 'git.json'].map((j) => <div key={j} className="json" style={{ fontFamily: MONO, fontSize: 20, color: C.muted, marginTop: 8, paddingLeft: 46 }}>{j}</div>)}
      </div>
      <Seta cls="s3" x={1180} y={532} w={70} />
      <Caixa cls="build" x={1265} y={470} w={250} h={130} cor={C.orange} ic={I.engrenagem} titulo="build.py" mono />
      <div className="cfg" style={{ position: 'absolute', left: 1225, top: 285, width: 330, height: 86, background: C.card, border: `2px solid ${C.green}`, borderRadius: 16, display: 'flex', alignItems: 'center', gap: 12, padding: '0 18px' }}>
        <Icone d={I.arquivo} cor={C.green} tam={32} /><span style={{ fontFamily: MONO, fontSize: 24, fontWeight: 700 }}>painel.config.json</span>
      </div>
      <Seta cls="s5" x={1387} y={375} w={80} cor={C.green} vertical />
      <Seta cls="s4" x={1525} y={532} w={60} />
      <div className="html" style={{ position: 'absolute', left: 1600, top: 430, width: 230, height: 210, background: `linear-gradient(160deg, ${C.cyan}, ${C.blue})`, borderRadius: 22, display: 'grid', placeItems: 'center', textAlign: 'center', boxShadow: `0 0 60px ${C.cyan}66` }}>
        <div><Icone d={I.painel} cor="#06101f" tam={70} /><div style={{ fontSize: 30, fontWeight: 700, color: '#06101f', marginTop: 8 }}>o painel</div><div style={{ fontFamily: MONO, fontSize: 17, color: '#06101f' }}>painel-qualidade.html</div></div>
      </div>
      <div className="pulso" style={{ position: 'absolute', left: 430, top: 527, width: 16, height: 16, borderRadius: 8, background: C.cyan, boxShadow: `0 0 20px ${C.cyan}`, opacity: 0 }} />
    </div>,
  );
};

const CONFIG_LINHAS: { t: string; k?: string }[] = [
  { t: '{' },
  { t: '  "titulo": "Painel de Qualidade",' },
  { t: '  "jira": { "site": "suaempresa.atlassian.net" },', k: 'site' },
  { t: '  "qase": { "ativo": true },' },
  { t: '  "login": { "dominio": "suaempresa.com.br" },' },
  { t: '  "projetos": [', k: 'projetos' },
  { t: '    {' , k: 'projetos' },
  { t: '      "chave": "ABC",', k: 'projetos' },
  { t: '      "nome": "Portal",', k: 'projetos' },
  { t: '      "modulos": ["sprint", "pair", "automacao"]', k: 'modulos' },
  { t: '    }', k: 'projetos' },
  { t: '  ]' },
  { t: '}' },
];
const corJson = (linha: string) => linha.split(/("[^"]*")/).map((p, i) =>
  p.startsWith('"') ? <span key={i} style={{ color: linha.indexOf(p + ':') >= 0 ? C.cyan : C.orange }}>{p}</span> : <span key={i}>{p}</span>);

const Config: React.FC = () => {
  const c = cena('config');
  const ref = useGsap<HTMLDivElement>((tl) => {
    tl.from('.t-eye, .t-txt', { y: 20, opacity: 0, duration: 0.6, stagger: 0.1 }, 0.1);
    tl.from('.editor', { y: 60, opacity: 0, duration: 0.7, ease: 'power3.out' }, 0.3);
    tl.from('.ln', { opacity: 0, x: -20, duration: 0.25, stagger: 0.09 }, 0.8);
    const marcas: [string, string][] = [['site', 'site do Jira'], ['projetos', 'os projetos'], ['modulos', 'quais módulos']];
    marcas.forEach(([k, fala], i) => {
      const t = LEAD + em(c, fala);
      tl.to(`.k-${k}`, { backgroundColor: 'rgba(6,182,212,.22)', duration: 0.3 }, t);
      if (i < marcas.length - 1) tl.to(`.k-${k}`, { backgroundColor: 'rgba(0,0,0,0)', duration: 0.3 }, LEAD + em(c, marcas[i + 1][1]));
    });
    ['cartão da sprint', 'pair testing', 'automação', 'versões'].forEach((fala, i) => tl.from(`.mod-${i}`, { y: 30, opacity: 0, duration: 0.45, ease: 'back.out(2)' }, LEAD + em(c, fala)));
  });
  const mods = [
    { n: 'sprint', d: 'Cartão da sprint: prazo, prontos e previsão', cor: C.blue },
    { n: 'pair', d: 'Pair testing de cada história', cor: C.green },
    { n: 'automacao', d: 'Testes do Playwright', cor: C.orange },
    { n: 'versoes', d: 'Seletor v1 × v2', cor: C.violet },
  ];
  return comFala(c,
    <div ref={ref} style={{ position: 'absolute', inset: 0, fontFamily: FONT, color: C.ink }}>
      <Titulo eyebrow="CONFIGURAÇÃO" texto="Tudo do seu time num arquivo só" />
      <div className="editor" style={{ position: 'absolute', left: 160, top: 230, width: 980, background: '#0b1124', border: `1px solid ${C.line}`, borderRadius: 18, overflow: 'hidden', boxShadow: '0 30px 90px rgba(0,0,0,.5)' }}>
        <div style={{ height: 50, background: '#1b2342', display: 'flex', alignItems: 'center', gap: 12, padding: '0 20px', fontFamily: MONO, fontSize: 20, color: C.muted }}>
          <Icone d={I.arquivo} cor={C.green} tam={22} />painel.config.json
        </div>
        <div style={{ padding: '18px 0' }}>
          {CONFIG_LINHAS.map((l, i) => (
            <div key={i} className={`ln ${l.k ? 'k-' + l.k : ''}`} style={{ fontFamily: MONO, fontSize: 25, lineHeight: '42px', padding: '0 26px', whiteSpace: 'pre', color: C.ink }}>
              <span style={{ color: '#4b5a85', marginRight: 22 }}>{String(i + 1).padStart(2, ' ')}</span>{corJson(l.t)}
            </div>
          ))}
        </div>
      </div>
      <div style={{ position: 'absolute', left: 1200, top: 260, width: 560 }}>
        <div style={{ fontSize: 26, color: C.muted, marginBottom: 18 }}>Módulos por projeto</div>
        {mods.map((m, i) => (
          <div key={m.n} className={`mod-${i}`} style={{ background: C.card, border: `1px solid ${C.line}`, borderLeft: `6px solid ${m.cor}`, borderRadius: 16, padding: '20px 24px', marginBottom: 18 }}>
            <div style={{ fontFamily: MONO, fontSize: 28, fontWeight: 700, color: m.cor }}>{m.n}</div>
            <div style={{ fontSize: 23, color: C.muted, marginTop: 6 }}>{m.d}</div>
          </div>
        ))}
      </div>
    </div>,
  );
};

type Saida = { t: string; fala: string; cor?: string };
const TERMINAL: { cmd: string; fala: string; saida: Saida[] }[] = [
  { cmd: 'py iniciar.py', fala: 'o iniciar', saida: [
    { t: 'Primeiro passo · O que você quer ligar', fala: 'quatro ferramentas' },
    { t: '   Ligar Jira? s     Ligar Qase? s', fala: 'o Jira' },
    { t: '   Ligar Testes? s   Ligar Git? n', fala: 'os testes' },
    { t: 'Jira   [ok] conectado como Ana Lima', fala: 'testado' },
    { t: 'Qase   [ok] 3 projetos encontrados', fala: 'na hora' },
    { t: 'Fluxo do time · O time faz pair testing? s', fala: 'pair testing', cor: C.orange },
    { t: '✓ configuração gravada', fala: 'No fim', cor: C.green }] },
  { cmd: 'py verificar.py', fala: 'o verificar', saida: [
    { t: '[ok] Jira  [ok] Qase  [ok] Testes  · 0 pendências', fala: 'mostra o que falta' }] },
  { cmd: 'py atualizar.py', fala: 'o atualizar', saida: [
    { t: '✓ painel-qualidade.html montado', fala: 'monta o painel', cor: C.green }] },
];
const PASSOS = [
  { t: 'O que ligar', d: 'as quatro são opcionais', cor: C.cyan, fala: 'quatro ferramentas' },
  { t: 'Jira', d: 'token testado na hora', cor: C.blue, fala: 'o Jira' },
  { t: 'Qase', d: 'projetos ligados', cor: C.green, fala: 'o Qase' },
  { t: 'Fluxo do time', d: 'sprints e pair testing?', cor: C.orange, fala: 'fluxo do time' },
  { t: 'Testes e Git', d: 'se você ligou', cor: C.violet, fala: 'o Git' },
  { t: 'Publicação', d: 'login pelo Google, opcional', cor: C.cyan, fala: 'No fim' },
];

const Comandos: React.FC = () => {
  const c = cena('comandos');
  const ref = useGsap<HTMLDivElement>((tl) => {
    tl.from('.t-eye, .t-txt', { y: 20, opacity: 0, duration: 0.6, stagger: 0.1 }, 0.1);
    tl.from('.term', { y: 60, opacity: 0, duration: 0.7, ease: 'power3.out' }, 0.3);
    tl.from('.passo', { x: 40, opacity: 0, duration: 0.5, stagger: 0.08, ease: 'power2.out' }, 0.5);
    TERMINAL.forEach((b, i) => {
      const t = LEAD + em(c, b.fala) - 0.3;
      tl.fromTo(`.cmd-${i}`, { width: 0 }, { width: b.cmd.length * 17.6 + 4, duration: 0.5, ease: `steps(${b.cmd.length})` }, t);
      b.saida.forEach((s, j) => tl.from(`.out-${i}-${j}`, { opacity: 0, y: 10, duration: 0.3 }, Math.max(t + 0.5, LEAD + em(c, s.fala) - 0.1)));
    });
    PASSOS.forEach((p, i) => {
      tl.to(`.passo-${i}`, { borderColor: p.cor, backgroundColor: p.cor + '22', duration: 0.3 }, LEAD + em(c, p.fala) - 0.1);
      tl.fromTo(`.passo-${i} .num`, { scale: 1 }, { scale: 1.25, duration: 0.2, yoyo: true, repeat: 1 }, LEAD + em(c, p.fala) - 0.1);
    });
  });
  return comFala(c,
    <div ref={ref} style={{ position: 'absolute', inset: 0, fontFamily: FONT, color: C.ink }}>
      <Titulo eyebrow="PARA COMEÇAR" texto="Configuração guiada" />
      <div className="term" style={{ position: 'absolute', left: 160, top: 220, width: 1080, height: 720, background: '#070b18', border: `1px solid ${C.line}`, borderRadius: 18, overflow: 'hidden', boxShadow: '0 30px 90px rgba(0,0,0,.5)' }}>
        <div style={{ height: 46, background: '#1b2342', display: 'flex', alignItems: 'center', gap: 8, padding: '0 18px' }}>
          {['#f87171', '#f5a524', '#22c55e'].map((k) => <span key={k} style={{ width: 13, height: 13, borderRadius: 7, background: k }} />)}
          <span style={{ marginLeft: 16, fontFamily: MONO, fontSize: 18, color: C.muted }}>painel-qualidade-kit</span>
        </div>
        <div style={{ padding: '22px 30px', fontFamily: MONO, fontSize: 29, lineHeight: '44px' }}>
          {TERMINAL.map((b, i) => (
            <div key={i} style={{ marginBottom: 18 }}>
              <div style={{ display: 'flex' }}><span style={{ color: C.green, marginRight: 14 }}>$</span><span className={`cmd-${i}`} style={{ display: 'inline-block', overflow: 'hidden', whiteSpace: 'nowrap', color: C.ink, fontWeight: 700 }}>{b.cmd}</span></div>
              {b.saida.map((s, j) => <div key={j} className={`out-${i}-${j}`} style={{ color: s.cor ?? C.muted, fontSize: 23, lineHeight: '35px', paddingLeft: 34, whiteSpace: 'pre' }}>{s.t}</div>)}
            </div>
          ))}
        </div>
      </div>
      <div style={{ position: 'absolute', left: 1290, top: 222, width: 500 }}>
        {PASSOS.map((p, i) => (
          <div key={p.t} className={`passo passo-${i}`} style={{ display: 'flex', gap: 18, alignItems: 'center', background: C.card, border: `2px solid ${C.line}`, borderRadius: 16, padding: '13px 20px', marginBottom: 12 }}>
            <div className="num" style={{ width: 50, height: 50, flex: 'none', borderRadius: 25, background: p.cor, color: '#06101f', fontSize: 26, fontWeight: 700, display: 'grid', placeItems: 'center' }}>{i + 1}</div>
            <div><div style={{ fontSize: 28, fontWeight: 700 }}>{p.t}</div><div style={{ fontSize: 20, color: C.muted, marginTop: 2 }}>{p.d}</div></div>
          </div>
        ))}
      </div>
    </div>,
  );
};

const Visao: React.FC = () => {
  const c = cena('visao');
  const j = RG.jira;
  const s = j.sprint;
  const cards = (k: number): Regiao => [s[0] + 24 + k * 396, s[1] + 86, 384, 100];
  return comFala(c,
    <Janela url={ENDERECO} chip="Visão geral · Jira">
      <Tela
        img="jira.png"
        passos={[{ em: em(c, 'indicadores') - 0.4, r: [j.kpis[0], j.kpis[1] - 20, j.kpis[2], j.kpis[3] + 40] }, { em: em(c, 'cartão da sprint') - 0.3, r: s, dur: 1.3 }]}
        destaques={[
          { em: em(c, 'indicadores'), ate: em(c, 'cartão da sprint'), r: j.kpis, cor: C.blue },
          { em: em(c, 'prazo'), ate: em(c, 'itens prontos'), r: cards(0), cor: C.cyan },
          { em: em(c, 'itens prontos'), ate: em(c, 'pair testing'), r: cards(1), cor: C.green },
          { em: em(c, 'pair testing'), ate: c.duracao + 0.7, r: j.pair, cor: C.orange },
        ]}
      />
    </Janela>,
  );
};

const Inicio: React.FC = () => {
  const c = cena('inicio');
  const r = RG.inicio;
  const area = (x: Regiao, folga = 24): Regiao => [x[0] - folga, x[1] - folga, x[2] + folga * 2, x[3] + folga * 2];
  return comFala(c,
    <Janela url="painel-qualidade.html" chip="Tela inicial · tudo opcional">
      <Tela
        img="inicio-full.png"
        inicio={[r.hero[0] - 40, 40, r.hero[2] + 80, 720]}
        passos={[{ em: em(c, 'Cada ferramenta') - 0.5, r: area(r.cartoes), dur: 1.4 }, { em: em(c, 'próximo comando') - 0.5, r: area(r.passos, 60), dur: 1.3 }]}
        destaques={[
          { em: em(c, 'mostra tudo'), ate: em(c, 'Cada ferramenta') - 0.5, r: r.arte, cor: C.cyan },
          { em: em(c, 'parte nova'), ate: em(c, 'próximo comando') - 0.5, r: r.cartoes, cor: C.green },
          { em: em(c, 'à vista'), ate: c.duracao + 0.7, r: r.passos, cor: C.blue },
        ]}
      />
    </Janela>,
  );
};

const QaseC: React.FC = () => {
  const c = cena('qase');
  const q = RG.qase;
  return comFala(c,
    <Janela url={ENDERECO} chip="Testes no Qase">
      <Tela
        img="qase.png"
        passos={[{ em: 0.2, r: [478, 170, 1224, 500] }]}
        destaques={[
          { em: em(c, 'cobertura'), ate: em(c, 'execuções'), r: q.cobertura, cor: C.green },
          { em: em(c, 'execuções'), ate: em(c, 'histórias'), r: [478, 349, 707, 303], cor: C.blue },
          { em: em(c, 'histórias'), ate: c.duracao + 0.7, r: [q.kpis[0], q.kpis[1], 294, q.kpis[3]], cor: C.orange },
        ]}
      />
    </Janela>,
  );
};

const Automacao: React.FC = () => {
  const c = cena('automacao');
  const a = RG.auto;
  return comFala(c,
    <Janela url={ENDERECO} chip="Testes automatizados · Playwright">
      <Tela
        img="auto-full.png"
        passos={[
          { em: 0.2, r: [478, 170, 1224, 760] },
          { em: em(c, 'cobertura por tarefa') - 0.6, r: [a.jira[0], a.jira[1] - 10, a.jira[2], 700], dur: 1.4 },
          { em: em(c, 'falhas') - 0.4, r: [a.problemas[0], a.problemas[1] - 10, a.problemas[2], 700], dur: 1.4 },
        ]}
        destaques={[
          { em: em(c, 'relatório'), ate: em(c, 'Cada teste'), r: a.kpis, cor: C.cyan },
          { em: em(c, 'Cada teste'), ate: em(c, 'cobertura por tarefa') - 0.6, r: a.blocos, cor: C.orange },
          { em: em(c, 'cobertura por tarefa') + 0.9, ate: em(c, 'falhas') - 0.4, r: [a.jira[0], a.jira[1], a.jira[2], 660], cor: C.green },
          { em: em(c, 'agrupadas'), ate: c.duracao + 0.7, r: [a.problemas[0], a.problemas[1], a.problemas[2], 660], cor: C.red },
        ]}
      />
    </Janela>,
  );
};

const Mini: React.FC<{ cls: string; x: number; img: string; nome: string; sub: string }> = ({ cls, x, img, nome, sub }) => (
  <div className={cls} style={{ position: 'absolute', left: x, top: 210, width: 800 }}>
    <div style={{ fontFamily: FONT, color: C.ink, fontSize: 32, fontWeight: 700 }}>{nome}</div>
    <div style={{ fontFamily: FONT, color: C.muted, fontSize: 22, margin: '4px 0 14px' }}>{sub}</div>
    <div style={{ position: 'relative', width: 800, height: 450, borderRadius: 14, overflow: 'hidden', border: `1px solid ${C.line}`, boxShadow: '0 30px 80px rgba(0,0,0,.5)' }}>
      <Img src={staticFile(img)} style={{ width: 800, display: 'block' }} />
      <div className="menu-dest" style={{ position: 'absolute', left: 2, top: 90, width: 106, height: 92, border: `3px solid ${C.orange}`, borderRadius: 10, boxShadow: `0 0 24px ${C.orange}` }} />
    </div>
  </div>
);

const Adapta: React.FC = () => {
  const c = cena('adapta');
  const ref = useGsap<HTMLDivElement>((tl) => {
    tl.from('.t-eye, .t-txt', { y: 20, opacity: 0, duration: 0.6, stagger: 0.1 }, 0.1);
    tl.from('.mini-0', { x: -80, opacity: 0, duration: 0.7, ease: 'power3.out' }, 0.4);
    tl.from('.mini-1', { x: 80, opacity: 0, duration: 0.7, ease: 'power3.out' }, 0.7);
    tl.fromTo('.menu-dest', { opacity: 0, scale: 1.2 }, { opacity: 1, scale: 1, duration: 0.45, ease: 'back.out(2)' }, LEAD + em(c, 'desligada'));
    tl.from('.idioma', { y: 40, opacity: 0, duration: 0.6, stagger: 0.25, ease: 'back.out(1.8)' }, LEAD + em(c, 'português'));
  });
  const idiomas = [['Epic', 'Épico'], ['Story', 'História'], ['Sub-task', 'Subtarefa']];
  return comFala(c,
    <div ref={ref} style={{ position: 'absolute', inset: 0, fontFamily: FONT, color: C.ink }}>
      <Titulo eyebrow="SE ADAPTA" texto="Cada projeto mostra o que tem" />
      <Mini cls="mini-0" x={140} img="jira.png" nome="Loja Online" sub="Jira · Qase · Automação · Deploy" />
      <Mini cls="mini-1" x={980} img="app.png" nome="App de Entregas" sub="só Jira, com o seletor de versão" />
      <div style={{ position: 'absolute', left: 140, top: 820, display: 'flex', gap: 22, alignItems: 'center' }}>
        <span className="idioma" style={{ fontSize: 26, color: C.muted }}>Jira em qualquer idioma:</span>
        {idiomas.map(([en, pt]) => (
          <span key={en} className="idioma" style={{ fontSize: 26, background: C.card, border: `1px solid ${C.line}`, borderRadius: 999, padding: '10px 22px' }}>
            <span style={{ fontFamily: MONO, color: C.orange }}>{en}</span> <span style={{ color: C.muted }}>→</span> <b>{pt}</b>
          </span>
        ))}
      </div>
    </div>,
  );
};

const Fechamento: React.FC = () => {
  const c = cena('fechamento');
  const ref = useGsap<HTMLDivElement>((tl) => {
    const falas = ['Configure', 'atualize', 'acompanhe'];
    falas.forEach((f, i) => {
      tl.from(`.no-${i}`, { scale: 0.4, opacity: 0, duration: 0.55, ease: 'back.out(2)' }, LEAD + em(c, f) - 0.15);
      if (i) tl.from(`.liga-${i}`, { scaleX: 0, transformOrigin: '0 50%', duration: 0.4 }, LEAD + em(c, f) - 0.4);
    });
    tl.from('.marca', { y: 50, opacity: 0, duration: 0.8, ease: 'power3.out' }, LEAD + em(c, 'do critério'));
    tl.from('.cta', { y: 30, opacity: 0, duration: 0.6, ease: 'power2.out' }, LEAD + em(c, 'README'));
  });
  const nos = [
    { nome: 'Configure uma vez', cor: C.green, ic: I.arquivo },
    { nome: 'Atualize com um comando', cor: C.orange, ic: I.engrenagem },
    { nome: 'Acompanhe a qualidade', cor: C.cyan, ic: I.painel },
  ];
  return comFala(c,
    <div ref={ref} style={{ position: 'absolute', inset: 0, fontFamily: FONT, color: C.ink, display: 'flex', flexDirection: 'column', alignItems: 'center', paddingTop: 140 }}>
      <div style={{ display: 'flex', alignItems: 'center' }}>
        {nos.map((n, i) => (
          <React.Fragment key={n.nome}>
            {i > 0 && <div className={`liga-${i}`} style={{ width: 90, height: 6, borderRadius: 3, background: C.line, marginBottom: 56 }} />}
            <div className={`no-${i}`} style={{ width: 380, display: 'grid', justifyItems: 'center', gap: 18 }}>
              <div style={{ width: 130, height: 130, borderRadius: 65, background: n.cor, display: 'grid', placeItems: 'center' }}><Icone d={n.ic} cor="#0b1020" tam={60} /></div>
              <div style={{ fontSize: 30, fontWeight: 700, whiteSpace: 'nowrap' }}>{n.nome}</div>
            </div>
          </React.Fragment>
        ))}
      </div>
      <div className="marca" style={{ display: 'flex', alignItems: 'center', gap: 26, marginTop: 90 }}>
        <span style={{ fontSize: 104, fontWeight: 700 }}>Painel de Qualidade</span>
        <span style={{ fontSize: 50, fontWeight: 700, color: '#0b1020', background: C.cyan, borderRadius: 16, padding: '4px 22px' }}>kit</span>
      </div>
      <div className="cta" style={{ marginTop: 34, display: 'flex', gap: 18, alignItems: 'center', background: C.card, border: `1px solid ${C.cyan}`, borderRadius: 999, padding: '16px 34px', fontSize: 32 }}>
        <Icone d={I.arquivo} cor={C.cyan} tam={32} />Passo a passo no <b style={{ fontFamily: MONO }}>README.md</b>
      </div>
    </div>,
  );
};

export const Video: React.FC = () => {
  const ordem: [string, React.FC][] = [
    ['abertura', Abertura], ['ideia', Ideia], ['inicio', Inicio], ['config', Config], ['comandos', Comandos],
    ['visao', Visao], ['qase', QaseC], ['automacao', Automacao], ['adapta', Adapta], ['fechamento', Fechamento],
  ];
  return (
    <AbsoluteFill style={{ background: C.bg }}>
      <Fundo />
      <Series>
        {ordem.map(([id, Comp]) => (
          <Series.Sequence key={id} durationInFrames={quadros(cena(id))}>
            <Comp />
          </Series.Sequence>
        ))}
      </Series>
    </AbsoluteFill>
  );
};
