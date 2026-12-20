import { loadFont } from "@remotion/google-fonts/DMSans";
import { Easing, interpolate, spring } from "remotion";

const loaded = loadFont("normal", { weights: ["400", "500", "700", "800"], subsets: ["latin"] });
export const FONT = `${loaded.fontFamily}, "Segoe UI", Arial, sans-serif`;
export const EMOJI_FONT = `"Segoe UI Emoji", "Apple Color Emoji", "Noto Color Emoji", sans-serif`;

// Layout constants (1080 x 1920). Keep content inside safe zones (platform UI overlays).
export const SAFE = { left: 90, right: 990, top: 300, visualBottom: 1120, captionTop: 1170, captionBottom: 1450 };

export const pop = (frame: number, fps: number, delay = 0, damping = 14) =>
  spring({ frame: frame - delay, fps, config: { damping, mass: 0.7, stiffness: 140 } });

export const fadeIn = (frame: number, start: number, len = 10) =>
  interpolate(frame, [start, start + len], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

export const ease = (frame: number, a: number, b: number, from: number, to: number) =>
  interpolate(frame, [a, b], [from, to], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.33, 1, 0.68, 1),
  });

/** Evenly spread `n` reveals over the first ~75% of a scene. */
export const stagger = (i: number, n: number, dur: number, lead = 6) =>
  Math.round(lead + (i * Math.max(dur * 0.75 - lead, 10)) / Math.max(n, 1));

export const rng = (seed: number) => {
  let s = seed % 2147483647;
  if (s <= 0) s += 2147483646;
  return () => (s = (s * 16807) % 2147483647) / 2147483647;
};

export const shadow = "0 24px 60px rgba(16,44,54,0.16), 0 4px 14px rgba(16,44,54,0.08)";
