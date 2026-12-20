import React from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { EMOJI_FONT, ease, pop, rng, shadow } from "../theme";
import type { ComponentProps } from "../types";

const W = 900;
const H = 820;

export const Particles: React.FC<ComponentProps> = ({ p, dur, theme }) => {
  const frame = useCurrentFrame();
  const mode: string = p.mode || "drift";
  const r = rng(42);
  const N = 70;
  const wallX = 330;
  const t = frame / Math.max(dur, 1);
  const pts = Array.from({ length: N }, (_, i) => ({ x: 60 + r() * 780, y: 40 + r() * 700, ph: r() * 6.28, sp: 0.5 + r(), i }));
  const g = mode === "drift" ? 0 : ease(frame, dur * 0.15, dur * 0.8, 0, 1);
  const showWall = mode !== "drift" || p.wall_label;
  return (
    <div style={{ width: W, height: H, position: "relative", borderRadius: 48, background: "#fff", boxShadow: shadow, overflow: "hidden" }}>
      {showWall ? (
        <div style={{ position: "absolute", left: 0, top: 0, width: wallX, height: H, background: `linear-gradient(90deg, #cfe9f7, ${theme.accent})`,
          borderRight: `10px solid ${theme.ink}` }}>
          <div style={{ position: "absolute", bottom: 40, left: 30, right: 20, fontSize: 38, fontWeight: 800, color: theme.ink }}>
            {p.wall_label || "cold surface"}
          </div>
          <div style={{ position: "absolute", top: 40, left: 30, fontSize: 70, fontFamily: EMOJI_FONT }}>❄️</div>
        </div>
      ) : null}
      <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
        {pts.map((pt) => {
          const dx = Math.sin(frame / 12 * pt.sp + pt.ph) * 18;
          const dy = Math.cos(frame / 15 * pt.sp + pt.ph) * 18;
          let x = pt.x + dx;
          let y = pt.y + dy;
          if (showWall) x = Math.max(x, wallX + 30);
          const near = pt.i % 3 === 0;
          if (mode !== "drift" && near) {
            const tx = wallX + 24 + (pt.i % 2) * 8;
            x = interpolate(g, [0, 1], [x, tx]);
            y = interpolate(g, [0, 1], [y, 120 + (pt.i * 47) % 560]);
          }
          return <circle key={pt.i} cx={x} cy={y} r={9} fill={theme.ink} opacity={0.55} />;
        })}
        {mode === "condense"
          ? [0, 1, 2, 3, 4].map((k) => {
              const grow = ease(frame, dur * (0.45 + k * 0.06), dur * 0.95, 0, 1);
              return (
                <ellipse key={k} cx={wallX + 26} cy={170 + k * 120} rx={8 + grow * 26} ry={10 + grow * 34}
                  fill="#5fb7e6" stroke={theme.ink} strokeWidth={4} opacity={grow} />
              );
            })
          : null}
      </svg>
      {p.label ? (
        <div style={{ position: "absolute", top: 34, right: 34, background: theme.ink, color: "#fff", fontWeight: 700, fontSize: 36,
          padding: "10px 22px", borderRadius: 999, opacity: ease(frame, 4, 14, 0, 1) }}>{p.label}</div>
      ) : null}
      <div style={{ position: "absolute", bottom: 26, right: 34, fontSize: 28, opacity: 0.6 }}>Diagram · not to scale</div>
      <div style={{ position: "absolute", bottom: 0, left: 0, height: 6, width: `${t * 100}%`, background: theme.accent }} />
    </div>
  );
};

export const Gauge: React.FC<ComponentProps> = ({ p, dur, theme }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const from = Number(p.from ?? 30);
  const to = Number(p.to ?? 10);
  const mark = p.mark === null || p.mark === undefined ? null : Number(p.mark);
  const lo = Math.min(from, to, mark ?? from) - 5;
  const hi = Math.max(from, to, mark ?? from) + 5;
  const v = interpolate(frame, [6, dur * 0.75], [from, to], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const tubeH = 600;
  const yOf = (val: number) => tubeH - ((val - lo) / (hi - lo)) * tubeH;
  const reached = mark !== null && (from > to ? v <= mark : v >= mark);
  const s = pop(frame, fps, 0);
  return (
    <div style={{ width: W, height: H, display: "flex", alignItems: "center", justifyContent: "center", gap: 70, opacity: s }}>
      <div style={{ position: "relative", width: 130, height: tubeH + 120 }}>
        <div style={{ position: "absolute", left: 25, top: 0, width: 80, height: tubeH + 40, borderRadius: 40, background: "#fff",
          boxShadow: shadow, border: `8px solid ${theme.ink}` }} />
        <div style={{ position: "absolute", left: 41, top: yOf(v) + 20, width: 48, height: tubeH - yOf(v) + 30, borderRadius: 24,
          background: theme.focus }} />
        <div style={{ position: "absolute", left: 5, top: tubeH + 10, width: 120, height: 120, borderRadius: "50%",
          background: theme.focus, border: `8px solid ${theme.ink}` }} />
        {mark !== null ? (
          <div style={{ position: "absolute", left: -40, top: yOf(mark) + 16, width: 210, height: 8, background: reached ? theme.focus : theme.ink,
            borderRadius: 4 }} />
        ) : null}
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 30 }}>
        <div style={{ fontSize: 50, fontWeight: 700 }}>{p.label}</div>
        <div style={{ fontSize: 170, fontWeight: 800, letterSpacing: -4, fontVariantNumeric: "tabular-nums" }}>
          {Math.round(v)}
          <span style={{ fontSize: 80 }}>{p.unit}</span>
        </div>
        {mark !== null ? (
          <div style={{ fontSize: 48, fontWeight: 800, padding: "14px 26px", borderRadius: 999, alignSelf: "flex-start",
            background: reached ? theme.focus : "#fff", color: reached ? "#fff" : theme.ink, boxShadow: shadow,
            transform: `scale(${reached ? 1.06 : 1})` }}>
            {p.mark_label || "threshold"}: {mark}
            {p.unit}
          </div>
        ) : null}
      </div>
    </div>
  );
};

export const Waves: React.FC<ComponentProps> = ({ p, dur, theme }) => {
  const frame = useCurrentFrame();
  const mode: string = p.mode || "single";
  const path = (amp: number, phase: number, y0: number) => {
    let d = "";
    for (let x = 0; x <= W; x += 10) {
      const y = y0 + amp * Math.sin((x / W) * Math.PI * 4 + phase);
      d += `${x === 0 ? "M" : "L"}${x},${y.toFixed(1)} `;
    }
    return d;
  };
  const ph = frame / 6;
  const showB = mode === "single" ? 0 : ease(frame, dur * 0.2, dur * 0.35, 0, 1);
  const showSum = mode === "single" ? 0 : ease(frame, dur * 0.5, dur * 0.65, 0, 1);
  const sumAmp = mode === "cancel" ? interpolate(showSum, [0, 1], [90, 0]) : 90 + 80 * showSum;
  const labelStyle: React.CSSProperties = { position: "absolute", left: 20, fontSize: 36, fontWeight: 700 };
  return (
    <div style={{ width: W, height: H, position: "relative", background: "#fff", borderRadius: 48, boxShadow: shadow, overflow: "hidden" }}>
      <svg width={W} height={H}>
        <path d={path(90, ph, 170)} stroke={theme.ink} strokeWidth={10} fill="none" strokeLinecap="round" />
        {mode !== "single" ? (
          <path d={path(90, ph + (mode === "cancel" ? Math.PI : 0), 400)} stroke={theme.focus} strokeWidth={10} fill="none"
            opacity={showB} strokeLinecap="round" />
        ) : null}
        {mode !== "single" ? (
          <path d={path(sumAmp, ph, 640)} stroke="#2a9d8f" strokeWidth={12} fill="none" opacity={showSum} strokeLinecap="round" />
        ) : null}
      </svg>
      <div style={{ ...labelStyle, top: 40 }}>{mode === "single" ? p.label || "sound wave" : "noise"}</div>
      {mode !== "single" ? <div style={{ ...labelStyle, top: 280, color: theme.focus, opacity: showB }}>{mode === "cancel" ? "opposite wave" : "second wave"}</div> : null}
      {mode !== "single" ? (
        <div style={{ ...labelStyle, top: 520, color: "#2a9d8f", opacity: showSum }}>{p.label || (mode === "cancel" ? "result: near silence" : "result: louder")}</div>
      ) : null}
    </div>
  );
};

export const Orbit: React.FC<ComponentProps> = ({ p, dur, theme }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const orbiters: { emoji: string; label?: string }[] = p.orbiters || [];
  const c = p.center || { emoji: "🌍", label: "" };
  const s = pop(frame, fps, 0);
  const cx = W / 2;
  const cy = H / 2 - 20;
  return (
    <div style={{ width: W, height: H, position: "relative" }}>
      <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
        <ellipse cx={cx} cy={cy} rx={390} ry={300} fill="none" stroke={theme.ink} strokeDasharray="14 14" strokeWidth={4} opacity={0.4} />
      </svg>
      <div style={{ position: "absolute", left: cx - 140, top: cy - 140, width: 280, height: 280, borderRadius: "50%", background: "#fff",
        boxShadow: shadow, display: "flex", alignItems: "center", justifyContent: "center", transform: `scale(${s})` }}>
        <span style={{ fontFamily: EMOJI_FONT, fontSize: 170 }}>{c.emoji}</span>
      </div>
      {c.label ? (
        <div style={{ position: "absolute", left: 0, width: W, top: cy + 150, textAlign: "center", fontSize: 40, fontWeight: 800 }}>{c.label}</div>
      ) : null}
      {orbiters.map((o, i) => {
        const a = (i / Math.max(orbiters.length, 1)) * Math.PI * 2 + frame / 40;
        const k = pop(frame, fps, 6 + i * 6);
        const x = cx + Math.cos(a) * 390;
        const y = cy + Math.sin(a) * 300;
        return (
          <div key={i} style={{ position: "absolute", left: x, top: y, transform: `translate(-50%,-50%) scale(${k})`, textAlign: "center" }}>
            <div style={{ fontFamily: EMOJI_FONT, fontSize: 100 }}>{o.emoji}</div>
            {o.label ? (
              <div style={{ fontSize: 32, fontWeight: 700, background: theme.ink, color: "#fff", borderRadius: 999, padding: "6px 16px", whiteSpace: "nowrap" }}>
                {o.label}
              </div>
            ) : null}
          </div>
        );
      })}
      {p.label ? (
        <div style={{ position: "absolute", bottom: 0, left: 0, width: W, textAlign: "center", fontSize: 46, fontWeight: 800,
          opacity: ease(frame, dur * 0.3, dur * 0.3 + 10, 0, 1) }}>{p.label}</div>
      ) : null}
    </div>
  );
};
