import React from 'react';
import { Composition } from 'remotion';
import { Video, duracaoTotal, FPS } from './Video';

export const Root: React.FC = () => (
  <Composition id="KitPainel" component={Video} durationInFrames={duracaoTotal()} fps={FPS} width={1920} height={1080} />
);
