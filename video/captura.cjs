// Captura telas do painel de exemplo (dados fictícios) e mede onde fica cada elemento,
// para os destaques do vídeo caírem no lugar certo. Uso: node captura.cjs <pasta com @playwright/test>
// Antes: py painel-fonte/build.py --exemplo (na raiz do kit).
const path = require('path');
const fs = require('fs');
const base = process.argv[2] || path.resolve(__dirname, 'node_modules');
const { chromium } = require(require.resolve('@playwright/test', { paths: [base] }));
const painel = 'file:///' + path.resolve(__dirname, '../painel-qualidade.html').split(path.sep).join('/');
const pub = path.join(__dirname, 'public');
fs.mkdirSync(pub, { recursive: true });

// [x, y, largura, altura] de um seletor (o primeiro visível), no tamanho da página.
async function caixa(page, sel) {
  return page.evaluate((s) => {
    const el = [...document.querySelectorAll(s)].find((e) => e.offsetParent !== null);
    if (!el) return null;
    const r = el.getBoundingClientRect();
    return [Math.round(r.left), Math.round(r.top + scrollY), Math.round(r.width), Math.round(r.height)];
  }, sel);
}

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, colorScheme: 'dark' });
  const R = {};
  const abrir = async (hash) => { await page.goto(painel + '#' + hash); await page.waitForTimeout(1200); };

  await abrir('loja/jira');
  await page.screenshot({ path: path.join(pub, 'jira.png') });
  await page.screenshot({ path: path.join(pub, 'jira-full.png'), fullPage: true });
  R.jira = {
    menu: await caixa(page, '.side'),
    projetos: await caixa(page, '.seg[aria-label="Projeto"]'),
    fontes: await caixa(page, '#fontesRow'),
    kpis: await caixa(page, '#kpis'),
    sprint: await caixa(page, '#sprintCard'),
    pair: await caixa(page, '#sprintCard .sp-pair, #sprintCard details'),
  };

  await abrir('loja/qase');
  await page.screenshot({ path: path.join(pub, 'qase.png') });
  R.qase = { kpis: await caixa(page, '#qKpis'), cobertura: await caixa(page, '#covCard'), lacunas: await caixa(page, '#gapCard') };

  await abrir('loja/auto');
  await page.screenshot({ path: path.join(pub, 'auto.png') });
  await page.screenshot({ path: path.join(pub, 'auto-full.png'), fullPage: true });
  R.auto = { kpis: await caixa(page, '#autoKpis'), blocos: await caixa(page, '#autoBlocos'), problemas: await caixa(page, '#autoProblemasCard'), jira: await caixa(page, '#autoJiraCard') };

  await abrir('loja/deploy');
  await page.screenshot({ path: path.join(pub, 'deploy.png') });

  // Tela inicial (painel vazio) num estado misto: Jira com dados, Qase ligado, testes e Git opcionais.
  const { execFileSync } = require('child_process');
  const inicio = path.join(pub, 'inicio.html');
  execFileSync(process.platform === 'win32' ? 'py' : 'python3', ['-X', 'utf8', '-c',
    'import sys; sys.path.insert(0, sys.argv[1]); import config as C, vazio; ' +
    'e = {"titulo": "Painel de Qualidade", "organizacao": "Time Portal", "configurado": True, "projetos": [("Portal", "ABC")], ' +
    '"fontes": {"jira": "dados", "qase": "ligado", "automacao": "livre", "git": "livre"}}; ' +
    'open(sys.argv[2], "w", encoding="utf-8").write(vazio.pagina(C, e))', path.resolve(__dirname, '../painel-fonte'), inicio]);
  await page.goto('file:///' + inicio.split(path.sep).join('/')); await page.waitForTimeout(1200);
  await page.screenshot({ path: path.join(pub, 'inicio-full.png'), fullPage: true });
  R.inicio = { hero: await caixa(page, '.hero'), arte: await caixa(page, '.arte'), cartoes: await caixa(page, '.grade'), passos: await caixa(page, '.faixa-passos') };

  await abrir('app/jira');
  await page.screenshot({ path: path.join(pub, 'app.png') });
  R.app = { menu: await caixa(page, '.side'), versao: await caixa(page, '#verSeg'), projetos: await caixa(page, '.seg[aria-label="Projeto"]') };

  fs.writeFileSync(path.join(__dirname, 'src', 'regioes.json'), JSON.stringify(R, null, 1));
  console.log(JSON.stringify(R));
  await browser.close();
})();
