import type { ReelProps, SceneSpec } from "./types";

const spec: [string, Record<string, any>][] = [
  ["HookTitle", { title: "Why does a cold bottle get wet?", kicker: "Everyday mystery", emoji: "🧴" }],
  ["Particles", { mode: "condense", label: "water vapour (diagram)", wall_label: "cold bottle wall" }],
  ["Gauge", { label: "Air next to the bottle", unit: "°C", from: 30, to: 14, mark: 18, mark_label: "dew point" }],
  ["Steps", { steps: [{ emoji: "🌫️", text: "Vapour in the air" }, { emoji: "🧊", text: "Cold surface cools it" }, { emoji: "💧", text: "Vapour becomes droplets" }] }],
  ["Compare", { left: { title: "Guess", emoji: "🫗", text: "Leaking bottle" }, right: { title: "Reality", emoji: "🌫️", text: "Water from the air" }, verdict: "It came from the air" }],
  ["BigText", { text: "That's condensation", highlight: "condensation", sub: "gas turning into liquid" }],
  ["IconCard", { emoji: "👓", title: "Foggy glasses", sub: "same effect, different surface" }],
  ["Waves", { mode: "cancel", label: "near silence" }],
  ["Globe", { meridian_lon: 0, rotate_to_lon: 0, markers: [{ lat: 51.48, lon: 0, label: "Greenwich" }], label: "0° longitude" }],
  ["MapCompare", { highlight: "Greenland" }],
  ["Orbit", { center: { emoji: "🌍", label: "Earth" }, orbiters: [{ emoji: "🛰️", label: "Sat 1" }, { emoji: "🛰️", label: "Sat 2" }, { emoji: "🛰️", label: "Sat 3" }, { emoji: "🛰️", label: "Sat 4" }] }],
  ["Timeline", { events: [{ year: "1850s", label: "Many prime meridians" }, { year: "1884", label: "Washington conference" }, { year: "Today", label: "Greenwich is 0°" }] }],
  ["Counter", { from: 0, to: 2100, label: "Not a leap year" }],
  ["Cards", { title: "Divisible by…", items: [{ title: "4", sub: "leap year" }, { title: "100", sub: "skip" }, { title: "400", sub: "leap again" }] }],
];

const SCENE = 90;
const scenes: SceneSpec[] = spec.map(([component, props], i) => ({ idx: i, component, props, from: i * SCENE, durationInFrames: SCENE }));
const total = scenes.length * SCENE + 75;

export const sampleProps: ReelProps = {
  fps: 30,
  width: 1080,
  height: 1920,
  durationInFrames: total,
  audio: null,
  series: { key: "everyday_science", label: "Everyday Science", color: "#AAEFCA" },
  palette: { ink: "#102C36", focus: "#FF784B", paper: "#F7F4EE" },
  scenes,
  captions: scenes.map((s) => ({
    text: `Scene ${s.idx + 1}: ${s.component} component`,
    from: s.from + 5,
    to: s.from + SCENE - 5,
    emphasis: [s.component.toLowerCase()],
    words: [`Scene`, `${s.idx + 1}:`, s.component, "component"].map((t, k) => ({ text: t, from: s.from + 5 + k * 12 })),
  })),
  endCard: {
    from: scenes.length * SCENE,
    durationInFrames: 75,
    takeaway: "A cold surface pulls water out of the air.",
    sources: ["usgs.gov", "weather.gov"],
    disclosure: "AI voice · illustrated graphics",
    channel: "Everyday Explained",
  },
};
