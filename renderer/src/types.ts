export type Palette = { ink: string; focus: string; paper: string };

export type CaptionWord = { text: string; from: number };
export type Caption = { text: string; from: number; to: number; emphasis: string[]; words?: CaptionWord[] };

export type SceneSpec = {
  idx: number;
  component: string;
  props: Record<string, any>;
  from: number;
  durationInFrames: number;
};

export type EndCardSpec = {
  from: number;
  durationInFrames: number;
  takeaway: string;
  sources: string[];
  disclosure: string;
  channel: string;
};

export type ReelProps = {
  fps: number;
  width: number;
  height: number;
  durationInFrames: number;
  audio: string | null;
  series: { key: string; label: string; color: string };
  palette: Palette;
  scenes: SceneSpec[];
  captions: Caption[];
  endCard: EndCardSpec;
};

export type ComponentProps = {
  p: Record<string, any>;
  dur: number;
  theme: Theme;
};

export type Theme = {
  ink: string;
  focus: string;
  paper: string;
  accent: string;
  font: string;
};
