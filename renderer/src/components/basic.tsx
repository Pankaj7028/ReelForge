import React from "react";
import { Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { EMOJI_FONT, ease, pop, shadow, stagger } from "../theme";
import type { ComponentProps } from "../types";

const W = 900;
const H = 820;

const Emoji: React.FC<{ e: string; size: number; style?: React.CSSProperties }> = ({ e, size, style }) => (
  <span style={{ fontFamily: EMOJI_FONT, fontSize: size, lineHeight: 1, ...style }}>{e}</span>
);

const Highlighted: React.FC<{ text: string; hl?: string; color: string }> = ({ text, hl, color }) => {
  if (!hl) return <>{text}</>;
  const i = text.toLowerCase().indexOf(hl.toLowerCase());
  if (i < 0) return <>{text}</>;
  return (
    <>
      {text.slice(0, i)}
      <span style={{ color }}>{text.slice(i, i + hl.length)}</span>
      {text.slice(i + hl.length)}
    </>
  );
};

export const HookTitle: React.FC<ComponentProps> = ({ p, theme }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const words: string[] = String(p.title ?? "").split(" ");
  const e = pop(frame, fps, 0, 9);
  const bob = Math.sin(frame / 9) * 10;
  return (
    <div style={{ width: W, height: H, display: "flex", flexDirection: "column", justifyContent: "center", gap: 40 }}>
      {p.emoji ? (
        <div style={{ display: "flex", justifyContent: "center" }}>
          <div
            style={{
              width: 330, height: 330, borderRadius: "50%", background: "#fff", boxShadow: shadow,
              display: "flex", alignItems: "center", justifyContent: "center",
              transform: `scale(${e}) translateY(${bob}px)`,
            }}
          >
            <Emoji e={p.emoji} size={190} />
          </div>
        </div>
      ) : null}
      {p.kicker ? (
        <div style={{ alignSelf: "center", fontSize: 38, fontWeight: 700, color: theme.focus, letterSpacing: 2,
          textTransform: "uppercase", opacity: ease(frame, 4, 14, 0, 1) }}>{p.kicker}</div>
      ) : null}
      <div style={{ textAlign: "center", fontSize: 92, fontWeight: 800, lineHeight: 1.05, letterSpacing: -2, color: theme.ink }}>
        {words.map((w, i) => {
          const s = pop(frame, fps, 3 + i * 3, 12);
          return (
            <span key={i} style={{ display: "inline-block", marginRight: 22, opacity: s, transform: `translateY(${(1 - s) * 50}px)` }}>
              {w}
            </span>
          );
        })}
      </div>
    </div>
  );
};

export const BigText: React.FC<ComponentProps> = ({ p, theme }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = pop(frame, fps, 0);
  const underline = ease(frame, 10, 28, 0, 1);
  return (
    <div style={{ width: W, height: H, display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center" }}>
      <div style={{ background: "#fff", borderRadius: 40, padding: "60px 56px", boxShadow: shadow, transform: `scale(${0.9 + s * 0.1})`, opacity: s }}>
        <div style={{ fontSize: 84, fontWeight: 800, lineHeight: 1.08, letterSpacing: -1.5, textAlign: "center", color: theme.ink }}>
          <Highlighted text={String(p.text ?? "")} hl={p.highlight} color={theme.focus} />
        </div>
        <div style={{ height: 10, width: `${underline * 60}%`, background: theme.accent, borderRadius: 5, margin: "26px auto 0" }} />
        {p.sub ? (
          <div style={{ marginTop: 26, fontSize: 46, fontWeight: 500, textAlign: "center", opacity: ease(frame, 14, 26, 0, 0.85) }}>{p.sub}</div>
        ) : null}
      </div>
    </div>
  );
};

export const IconCard: React.FC<ComponentProps> = ({ p, theme }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = pop(frame, fps, 0, 10);
  const rot = Math.sin(frame / 14) * 4;
  return (
    <div style={{ width: W, height: H, display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", gap: 50 }}>
      <div style={{ width: 400, height: 400, borderRadius: 120, background: "#fff", boxShadow: shadow, display: "flex",
        alignItems: "center", justifyContent: "center", transform: `scale(${s}) rotate(${rot}deg)`, border: `10px solid ${theme.accent}` }}>
        <Emoji e={p.emoji || "💡"} size={230} />
      </div>
      <div style={{ fontSize: 78, fontWeight: 800, textAlign: "center", lineHeight: 1.1, opacity: ease(frame, 6, 16, 0, 1) }}>{p.title}</div>
      {p.sub ? <div style={{ fontSize: 46, textAlign: "center", opacity: ease(frame, 12, 22, 0, 0.85) }}>{p.sub}</div> : null}
    </div>
  );
};

export const ImageScene: React.FC<ComponentProps> = ({ p, dur, theme }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / Math.max(dur, 1);
  const m = p.motion || "zoom_in";
  const scale = m === "zoom_out" ? 1.18 - 0.14 * t : m.startsWith("pan") ? 1.15 : 1.02 + 0.14 * t;
  const tx = m === "pan_left" ? 40 - 80 * t : m === "pan_right" ? -40 + 80 * t : 0;
  const labels: { text: string; x: number; y: number }[] = p.labels || [];
  return (
    <div style={{ width: W, height: H, position: "relative" }}>
      <div style={{ position: "absolute", inset: 0, borderRadius: 48, overflow: "hidden", boxShadow: shadow, background: theme.accent }}>
        {p.image ? (
          <Img src={staticFile(p.image)} style={{ width: "100%", height: "100%", objectFit: "cover",
            transform: `scale(${scale}) translateX(${tx}px)` }} />
        ) : null}
      </div>
      {labels.map((l, i) => {
        const s = pop(frame, fps, stagger(i, labels.length, dur, 10));
        return (
          <div key={i} style={{ position: "absolute", left: l.x * W, top: l.y * H, transform: `translate(-50%,-50%) scale(${s})` }}>
            <div style={{ background: theme.ink, color: "#fff", fontWeight: 700, fontSize: 40, padding: "12px 24px",
              borderRadius: 999, whiteSpace: "nowrap", border: `4px solid ${theme.focus}` }}>{l.text}</div>
          </div>
        );
      })}
    </div>
  );
};

export const Steps: React.FC<ComponentProps> = ({ p, dur, theme }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const steps: { emoji?: string; text: string }[] = p.steps || [];
  const n = steps.length;
  return (
    <div style={{ width: W, height: H, display: "flex", flexDirection: "column", justifyContent: "center", gap: 34 }}>
      {p.title ? <div style={{ fontSize: 58, fontWeight: 800, marginBottom: 10, opacity: ease(frame, 0, 10, 0, 1) }}>{p.title}</div> : null}
      {steps.map((s, i) => {
        const at = stagger(i, n, dur);
        const k = pop(frame, fps, at);
        const active = frame >= at && (i === n - 1 || frame < stagger(i + 1, n, dur));
        return (
          <div key={i} style={{ display: "flex", alignItems: "center", gap: 30, opacity: k, transform: `translateX(${(1 - k) * -80}px)` }}>
            <div style={{ width: 130, height: 130, flex: "none", borderRadius: 36, background: active ? theme.focus : "#fff",
              boxShadow: shadow, display: "flex", alignItems: "center", justifyContent: "center" }}>
              {s.emoji ? <Emoji e={s.emoji} size={72} /> : <span style={{ fontSize: 64, fontWeight: 800, color: active ? "#fff" : theme.ink }}>{i + 1}</span>}
            </div>
            <div style={{ fontSize: 56, fontWeight: active ? 800 : 600, lineHeight: 1.1, opacity: active ? 1 : 0.6 }}>{s.text}</div>
          </div>
        );
      })}
    </div>
  );
};

export const Compare: React.FC<ComponentProps> = ({ p, dur, theme }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sides = [p.left || {}, p.right || {}];
  const vs = pop(frame, fps, 14);
  return (
    <div style={{ width: W, height: H, display: "flex", flexDirection: "column", justifyContent: "center", gap: 30 }}>
      <div style={{ display: "flex", gap: 30, alignItems: "stretch" }}>
        {sides.map((s: any, i: number) => {
          const k = pop(frame, fps, i * 10);
          return (
            <div key={i} style={{ flex: 1, background: "#fff", borderRadius: 40, padding: "40px 30px", boxShadow: shadow,
              textAlign: "center", opacity: k, transform: `translateY(${(1 - k) * 60}px)`,
              borderTop: `14px solid ${i === 0 ? theme.accent : theme.focus}` }}>
              {s.emoji ? <Emoji e={s.emoji} size={130} /> : null}
              <div style={{ fontSize: 52, fontWeight: 800, marginTop: 20 }}>{s.title}</div>
              <div style={{ fontSize: 40, marginTop: 14, lineHeight: 1.2, opacity: 0.85 }}>{s.text}</div>
            </div>
          );
        })}
      </div>
      <div style={{ alignSelf: "center", marginTop: -10, background: theme.ink, color: "#fff", fontSize: 40, fontWeight: 800,
        padding: "12px 30px", borderRadius: 999, transform: `scale(${vs})` }}>VS</div>
      {p.verdict ? (
        <div style={{ textAlign: "center", fontSize: 56, fontWeight: 800, color: theme.ink,
          opacity: ease(frame, dur * 0.45, dur * 0.45 + 12, 0, 1) }}>{p.verdict}</div>
      ) : null}
    </div>
  );
};

export const Counter: React.FC<ComponentProps> = ({ p, dur, theme }) => {
  const frame = useCurrentFrame();
  const from = Number(p.from ?? 0);
  const to = Number(p.to ?? 100);
  const v = interpolate(frame, [4, Math.max(dur * 0.6, 12)], [from, to], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const decimals = Number.isInteger(to) && Number.isInteger(from) ? 0 : 1;
  return (
    <div style={{ width: W, height: H, display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", gap: 20 }}>
      <div style={{ fontSize: 230, fontWeight: 800, letterSpacing: -6, color: theme.ink, fontVariantNumeric: "tabular-nums" }}>
        {p.prefix}
        {v.toLocaleString("en-IN", { maximumFractionDigits: decimals, minimumFractionDigits: decimals })}
        <span style={{ color: theme.focus }}>{p.suffix}</span>
      </div>
      <div style={{ fontSize: 56, fontWeight: 700, textAlign: "center", opacity: ease(frame, 6, 16, 0, 1) }}>{p.label}</div>
    </div>
  );
};

export const Cards: React.FC<ComponentProps> = ({ p, dur, theme }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const items: { title: string; sub?: string }[] = p.items || [];
  return (
    <div style={{ width: W, height: H, display: "flex", flexDirection: "column", justifyContent: "center", gap: 28 }}>
      {p.title ? <div style={{ fontSize: 58, fontWeight: 800, textAlign: "center" }}>{p.title}</div> : null}
      <div style={{ display: "flex", flexWrap: "wrap", gap: 28, justifyContent: "center", perspective: 1400 }}>
        {items.map((it, i) => {
          const k = pop(frame, fps, stagger(i, items.length, dur), 13);
          return (
            <div key={i} style={{ width: items.length > 2 ? 420 : 860, minHeight: 220, background: i % 2 ? theme.accent : "#fff",
              borderRadius: 36, boxShadow: shadow, padding: 36, transform: `rotateY(${(1 - k) * 90}deg)`, opacity: k,
              display: "flex", flexDirection: "column", justifyContent: "center", textAlign: "center" }}>
              <div style={{ fontSize: 60, fontWeight: 800 }}>{it.title}</div>
              {it.sub ? <div style={{ fontSize: 38, marginTop: 10, opacity: 0.85 }}>{it.sub}</div> : null}
            </div>
          );
        })}
      </div>
    </div>
  );
};

export const Timeline: React.FC<ComponentProps> = ({ p, dur, theme }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ev: { year: string; label: string }[] = p.events || [];
  const line = ease(frame, 0, dur * 0.7, 0, 1);
  return (
    <div style={{ width: W, height: H, position: "relative" }}>
      <div style={{ position: "absolute", left: 120, top: 40, width: 10, height: (H - 80) * line, background: theme.ink, borderRadius: 5 }} />
      {ev.map((e, i) => {
        const k = pop(frame, fps, stagger(i, ev.length, dur));
        const y = 40 + ((H - 160) * i) / Math.max(ev.length - 1, 1);
        return (
          <div key={i} style={{ position: "absolute", left: 80, top: y, display: "flex", alignItems: "center", gap: 36, opacity: k,
            transform: `translateX(${(1 - k) * 60}px)` }}>
            <div style={{ width: 90, height: 90, borderRadius: "50%", background: i === ev.length - 1 ? theme.focus : theme.accent,
              border: `8px solid ${theme.ink}` }} />
            <div>
              <div style={{ fontSize: 70, fontWeight: 800, lineHeight: 1 }}>{e.year}</div>
              <div style={{ fontSize: 44, marginTop: 6, maxWidth: 600 }}>{e.label}</div>
            </div>
          </div>
        );
      })}
    </div>
  );
};
