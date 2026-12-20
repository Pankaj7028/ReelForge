import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { FONT, pop, shadow } from "../theme";
import type { EndCardSpec, Theme } from "../types";

export const EndCard: React.FC<{ spec: EndCardSpec; theme: Theme }> = ({ spec, theme }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const a = pop(frame, fps, 0);
  const b = pop(frame, fps, 8);
  return (
    <AbsoluteFill style={{ background: theme.paper, alignItems: "center", justifyContent: "center", fontFamily: FONT }}>
      <div style={{ position: "absolute", inset: 0, background: theme.accent, opacity: 0.45 }} />
      <div
        style={{
          width: 860,
          marginTop: -140,
          background: "#fff",
          borderRadius: 40,
          padding: "60px 56px",
          boxShadow: shadow,
          transform: `translateY(${(1 - a) * 60}px)`,
          opacity: a,
        }}
      >
        <div style={{ fontSize: 34, fontWeight: 700, color: theme.focus, letterSpacing: 2, textTransform: "uppercase" }}>
          Remember
        </div>
        <div style={{ fontSize: 60, fontWeight: 800, color: theme.ink, lineHeight: 1.15, marginTop: 18 }}>{spec.takeaway}</div>
        <div style={{ height: 4, background: theme.accent, margin: "40px 0 28px", borderRadius: 2 }} />
        <div style={{ opacity: b, fontSize: 32, color: theme.ink, lineHeight: 1.4 }}>
          <b>Sources:</b> {spec.sources.join(" · ") || "see caption"}
          <div style={{ marginTop: 14, fontSize: 28, opacity: 0.75 }}>{spec.disclosure}</div>
        </div>
      </div>
      <div style={{ position: "absolute", bottom: 560, fontSize: 36, fontWeight: 700, color: theme.ink, opacity: b }}>
        {spec.channel}
      </div>
    </AbsoluteFill>
  );
};
