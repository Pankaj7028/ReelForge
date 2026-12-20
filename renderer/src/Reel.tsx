import React from "react";
import { AbsoluteFill, Audio, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { COMPONENTS } from "./components";
import { Captions } from "./components/Captions";
import { EndCard } from "./components/EndCard";
import { FONT, SAFE, ease } from "./theme";
import type { ReelProps, SceneSpec, Theme } from "./types";

const Background: React.FC<{ theme: Theme }> = ({ theme }) => {
  const frame = useCurrentFrame();
  const t = frame / 30;
  const blob = (x: number, y: number, r: number, c: string, o: number, sp: number) => (
    <div
      style={{
        position: "absolute",
        left: x + Math.sin(t * sp) * 40,
        top: y + Math.cos(t * sp * 0.8) * 50,
        width: r,
        height: r,
        borderRadius: "50%",
        background: c,
        opacity: o,
        filter: "blur(60px)",
      }}
    />
  );
  return (
    <AbsoluteFill style={{ background: theme.paper, overflow: "hidden" }}>
      {blob(-260, -200, 900, theme.accent, 0.55, 0.35)}
      {blob(520, 1250, 900, theme.accent, 0.4, 0.28)}
      {blob(600, 300, 420, theme.focus, 0.08, 0.5)}
      <AbsoluteFill
        style={{
          backgroundImage: `radial-gradient(${theme.ink}14 2px, transparent 2px)`,
          backgroundSize: "44px 44px",
          opacity: 0.5,
        }}
      />
    </AbsoluteFill>
  );
};

const Header: React.FC<{ label: string; theme: Theme; total: number }> = ({ label, theme, total }) => {
  const frame = useCurrentFrame();
  const progress = frame / Math.max(total - 1, 1);
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", top: 0, left: 0, height: 10, width: `${progress * 100}%`, background: theme.focus }} />
      <div
        style={{
          position: "absolute",
          top: 190,
          left: SAFE.left,
          padding: "12px 26px",
          borderRadius: 999,
          background: theme.ink,
          color: theme.paper,
          fontFamily: FONT,
          fontWeight: 700,
          fontSize: 34,
          letterSpacing: 1.5,
          textTransform: "uppercase",
          opacity: ease(frame, 0, 12, 0, 1),
        }}
      >
        {label}
      </div>
    </AbsoluteFill>
  );
};

const SceneWrap: React.FC<{ spec: SceneSpec; theme: Theme }> = ({ spec, theme }) => {
  const frame = useCurrentFrame();
  const Comp = COMPONENTS[spec.component] ?? COMPONENTS.BigText;
  const enter = ease(frame, 0, 9, 0, 1);
  const exit = interpolate(frame, [spec.durationInFrames - 5, spec.durationInFrames], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  return (
    <AbsoluteFill
      style={{
        opacity: Math.min(enter, exit),
        transform: `translateY(${(1 - enter) * 40}px) scale(${0.98 + enter * 0.02})`,
      }}
    >
      <div style={{ position: "absolute", left: SAFE.left, top: SAFE.top, width: SAFE.right - SAFE.left, height: SAFE.visualBottom - SAFE.top }}>
        <Comp p={spec.props} dur={spec.durationInFrames} theme={theme} />
      </div>
    </AbsoluteFill>
  );
};

export const Reel: React.FC<ReelProps> = (props) => {
  const { durationInFrames } = useVideoConfig();
  const theme: Theme = { ...props.palette, accent: props.series.color, font: FONT };
  return (
    <AbsoluteFill style={{ fontFamily: FONT, color: theme.ink }}>
      <Background theme={theme} />
      {props.scenes.map((s, i) => {
        const next = props.scenes[i + 1];
        const extra = next ? 4 : 0; // tiny overlap for smooth cuts
        return (
          <Sequence key={s.idx} from={s.from} durationInFrames={s.durationInFrames + extra} name={`${s.idx}-${s.component}`}>
            <SceneWrap spec={{ ...s, durationInFrames: s.durationInFrames + extra }} theme={theme} />
          </Sequence>
        );
      })}
      <Captions captions={props.captions} theme={theme} />
      <Sequence from={props.endCard.from} durationInFrames={props.endCard.durationInFrames} name="end-card">
        <EndCard spec={props.endCard} theme={theme} />
      </Sequence>
      <Header label={props.series.label} theme={theme} total={durationInFrames} />
      {props.audio ? <Audio src={staticFile(props.audio)} /> : null}
    </AbsoluteFill>
  );
};
