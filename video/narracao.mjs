// Gera a narração em pt-BR (voz neural feminina Francisca) e mede a duração de cada trecho.
// Uso: node narracao.mjs
import { MsEdgeTTS, OUTPUT_FORMAT } from 'msedge-tts';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const VOZ = 'pt-BR-FranciscaNeural';
const RITMO = '+4%';

export const CENAS = [
  { id: 'abertura', texto: 'Este é o kit do Painel de Qualidade. Com ele, qualquer QA monta o painel do próprio time, a partir do Jira, do Qase, dos testes automatizados e do Git, sem mexer em uma linha de código.' },
  { id: 'ideia', texto: 'O funcionamento é simples. Os coletores buscam os dados de cada fonte e guardam tudo em arquivos na pasta dados. Depois, o build junta esses dados com a configuração do time e gera um único arquivo HTML: o painel.' },
  { id: 'inicio', texto: 'Ao clonar, o painel começa vazio, sem dado nenhum, e mostra tudo o que ele pode fazer. Cada ferramenta é opcional: o painel ganha uma parte nova a cada uma que você liga, e o próximo comando fica sempre à vista.' },
  { id: 'config', texto: 'Tudo o que é do seu time fica no painel ponto config ponto json: o site do Jira, os projetos, e quais módulos cada projeto liga, como o cartão da sprint, o pair testing, a automação ou o seletor de versões.' },
  { id: 'comandos', texto: 'Para começar, o iniciar mostra as quatro ferramentas, e você liga só as que o seu time usa: o Jira, o Qase, os testes ou o Git. Cada acesso é testado na hora. Com o Jira, ele também pergunta do fluxo do time, como as sprints e o pair testing. No fim, o verificar mostra o que falta, e o atualizar coleta tudo e monta o painel.' },
  { id: 'visao', texto: 'O resultado é este painel. Na visão geral ficam os indicadores do Jira e o cartão da sprint ativa, com o prazo do desenvolvimento, os itens prontos para teste e o pair testing de cada história.' },
  { id: 'qase', texto: 'Se o time usa o Qase, entram a cobertura por épico, as execuções e as histórias que ainda não têm casos de teste.' },
  { id: 'automacao', texto: 'Para a automação, basta rodar o Playwright com o relatório em JSON. Cada teste marcado com a chave do Jira e o critério de aceite vira cobertura por tarefa, e as falhas com o mesmo erro são agrupadas em um problema só.' },
  { id: 'adapta', texto: 'O painel se adapta ao que você ligou. Uma ferramenta desligada simplesmente não aparece, e dá para usar o painel até sem o Jira. Com ele, funciona em português ou em inglês.' },
  { id: 'fechamento', texto: 'Configure uma vez, atualize com um comando e acompanhe a qualidade do seu time, do critério de aceite à produção. O passo a passo completo está no README do kit.' },
];

const pastaAudio = path.resolve('public/audio');
fs.mkdirSync(pastaAudio, { recursive: true });

const tts = new MsEdgeTTS();
await tts.setMetadata(VOZ, OUTPUT_FORMAT.AUDIO_24KHZ_96KBITRATE_MONO_MP3);

const saida = [];
for (const cena of CENAS) {
  const tmp = path.join(pastaAudio, '_' + cena.id);
  fs.mkdirSync(tmp, { recursive: true });
  const { audioFilePath } = await tts.toFile(tmp, cena.texto, { rate: RITMO });
  const destino = path.join(pastaAudio, cena.id + '.mp3');
  fs.renameSync(audioFilePath, destino);
  fs.rmSync(tmp, { recursive: true, force: true });
  const info = execFileSync('npx', ['remotion', 'ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', 'public/audio/' + cena.id + '.mp3'], { encoding: 'utf8', shell: true });
  const duracao = parseFloat(info.trim().split(/\s+/).pop());
  console.log(cena.id, duracao.toFixed(2) + 's');
  saida.push({ ...cena, arquivo: 'audio/' + cena.id + '.mp3', duracao });
}
tts.close();
// A legenda mostra "painel.config.json"; a voz lê "painel ponto config ponto json".
for (const c of saida) c.legenda = c.texto.replace('painel ponto config ponto json', 'painel.config.json');
fs.writeFileSync('src/narracao.json', JSON.stringify(saida, null, 2));
console.log('total', saida.reduce((s, c) => s + c.duracao, 0).toFixed(1) + 's');
