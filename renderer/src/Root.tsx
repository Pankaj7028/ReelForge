import React from "react";
import { Composition } from "remotion";
import { Reel } from "./Reel";
import { sampleProps } from "./sample";
import type { ReelProps } from "./types";

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="Reel"
      component={Reel as unknown as React.FC<Record<string, unknown>>}
      defaultProps={sampleProps as unknown as Record<string, unknown>}
      durationInFrames={sampleProps.durationInFrames}
      fps={sampleProps.fps}
      width={sampleProps.width}
      height={sampleProps.height}
      calculateMetadata={({ props }) => {
        const p = props as unknown as ReelProps;
        return { durationInFrames: p.durationInFrames, fps: p.fps, width: p.width, height: p.height };
      }}
    />
  );
};
