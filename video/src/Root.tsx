import React from 'react';
import { Composition, Sequence, Series } from 'remotion';
import { Video, duracaoTotal, inicioCena, FPS } from './Video';

// Prévia para o README (GIF): três trechos do vídeo, sem áudio. [início em segundos, duração em segundos]
// O início vem da cena, para a prévia não desalinhar quando a narração muda de duração.
const TRECHOS: [number, number][] = [[2.2, 5], [inicioCena('ideia') + 3.3, 8], [inicioCena('visao') + 0.7, 5.5]];
const Previa: React.FC = () => (
  <Series>
    {TRECHOS.map(([ini, dur]) => (
      <Series.Sequence key={ini} durationInFrames={Math.round(dur * FPS)}>
        <Sequence from={-Math.round(ini * FPS)}><Video /></Sequence>
      </Series.Sequence>
    ))}
  </Series>
);

export const Root: React.FC = () => (
  <>
    <Composition id="KitPainel" component={Video} durationInFrames={duracaoTotal()} fps={FPS} width={1920} height={1080} />
    <Composition id="Previa" component={Previa} durationInFrames={TRECHOS.reduce((s, [, d]) => s + Math.round(d * FPS), 0)} fps={FPS} width={1920} height={1080} />
  </>
);
