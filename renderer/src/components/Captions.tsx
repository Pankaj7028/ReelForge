import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { FONT, SAFE, pop } from "../theme";
import type { Caption, Theme } from "../types";

const clean = (w: string) => w.toLowerCase().replace(/[^a-z0-9']/g, "");

export const Captions: React.FC<{ captions: Caption[]; theme: Theme }> = ({ captions, theme }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const cur = captions.find((c) => frame >= c.from && frame < c.to);
  if (!cur) return null;
  const emph = new Set(cur.emphasis.map(clean));
  const words = cur.words && cur.words.length ? cur.words : cur.text.split(" ").map((t) => ({ text: t, from: cur.from }));
  const s = pop(frame, fps, cur.from, 16);
  return (
    <AbsoluteFill>
      <div
        style={{
          position: "absolute",
          left: SAFE.left,
          width: 810,
          top: SAFE.captionTop,
          height: SAFE.captionBottom - SAFE.captionTop,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <div
          style={{
            transform: `scale(${0.92 + s * 0.08})`,
            background: theme.ink,
            borderRadius: 28,
            padding: "22px 34px",
            maxWidth: 810,
            textAlign: "center",
            fontFamily: FONT,
            fontWeight: 800,
            fontSize: 64,
            lineHeight: 1.15,
            letterSpacing: -0.5,
            boxShadow: "0 14px 40px rgba(16,44,54,0.25)",
          }}
        >
          {words.map((w, i) => {
            const spoken = frame >= w.from;
            const isEmph = emph.has(clean(w.text));
            const color = isEmph ? theme.focus : spoken ? "#FFFFFF" : "rgba(255,255,255,0.55)";
            return (
              <span key={i} style={{ color, transition: "none" }}>
                {w.text}
                {i < words.length - 1 ? " " : ""}
              </span>
            );
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};
