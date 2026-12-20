import React, { useMemo } from "react";
import { geoEqualEarth, geoGraticule10, geoMercator, geoOrthographic, geoPath } from "d3-geo";
import { feature } from "topojson-client";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import land110 from "world-atlas/land-110m.json";
import countries110 from "world-atlas/countries-110m.json";
import { ease, pop, shadow } from "../theme";
import type { ComponentProps } from "../types";

const W = 900;
const H = 820;

const LAND: any = feature(land110 as any, (land110 as any).objects.land);
const COUNTRIES: any = feature(countries110 as any, (countries110 as any).objects.countries);

export const Globe: React.FC<ComponentProps> = ({ p, dur, theme }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const target = Number(p.rotate_to_lon ?? 0);
  const lon = interpolate(frame, [0, dur * 0.7], [target + 120, target], { extrapolateRight: "clamp" });
  const size = 760;
  const proj = geoOrthographic().scale(size / 2 - 10).translate([W / 2, H / 2]).rotate([-lon, -20]);
  const path = geoPath(proj);
  const grat = geoGraticule10();
  const markers: { lat: number; lon: number; label?: string }[] = p.markers || [];
  const meridian = p.meridian_lon === null || p.meridian_lon === undefined ? null : Number(p.meridian_lon);
  const drawM = ease(frame, dur * 0.25, dur * 0.6, 0, 1);
  const merLine = meridian === null ? null : {
    type: "LineString" as const,
    coordinates: Array.from({ length: 37 }, (_, i) => [meridian, 90 - i * 5 * drawM]) as [number, number][],
  };
  return (
    <div style={{ width: W, height: H, position: "relative" }}>
      <svg width={W} height={H} style={{ filter: "drop-shadow(0 24px 40px rgba(16,44,54,0.2))" }}>
        <path d={path({ type: "Sphere" }) || ""} fill="#dff3fb" stroke={theme.ink} strokeWidth={6} />
        <path d={path(grat) || ""} fill="none" stroke={theme.ink} strokeOpacity={0.12} strokeWidth={2} />
        <path d={path(LAND) || ""} fill={theme.accent} stroke={theme.ink} strokeWidth={2.5} />
        {merLine ? <path d={path(merLine) || ""} fill="none" stroke={theme.focus} strokeWidth={10} strokeLinecap="round" /> : null}
        {markers.map((m, i) => {
          const xy = proj([m.lon, m.lat]);
          const visible = xy && (path({ type: "Point", coordinates: [m.lon, m.lat] }) || "").length > 0;
          if (!xy || !visible) return null;
          const k = pop(frame, fps, dur * 0.55 + i * 6);
          return (
            <g key={i} transform={`translate(${xy[0]},${xy[1]}) scale(${k})`}>
              <circle r={18} fill={theme.focus} stroke="#fff" strokeWidth={6} />
              {m.label ? (
                <g transform="translate(28,-30)">
                  <rect x={0} y={-34} rx={22} width={m.label.length * 22 + 40} height={56} fill={theme.ink} />
                  <text x={20} y={6} fontSize={34} fontWeight={700} fill="#fff">{m.label}</text>
                </g>
              ) : null}
            </g>
          );
        })}
      </svg>
      {p.label ? (
        <div style={{ position: "absolute", bottom: -10, width: W, textAlign: "center", fontSize: 46, fontWeight: 800,
          opacity: ease(frame, dur * 0.4, dur * 0.4 + 10, 0, 1) }}>{p.label}</div>
      ) : null}
    </div>
  );
};

export const MapCompare: React.FC<ComponentProps> = ({ p, dur, theme }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const name = String(p.highlight || "Greenland").toLowerCase();
  const mapW = W;
  const mapH = 360;
  const [merc, equal] = useMemo(() => {
    // Mercator: fixed scale so lat 82N..35S fits (shows Greenland and Africa together).
    const s = 100;
    const yTop = s * Math.log(Math.tan(Math.PI / 4 + (85 * Math.PI) / 360));
    const m = geoMercator().scale(s).center([0, 0]).translate([mapW / 2, 12 + yTop]);
    m.clipExtent([[0, 0], [mapW, mapH + 20]]);
    const e = geoEqualEarth().fitExtent([[40, 24], [mapW - 40, mapH + 4]], { type: "Sphere" } as any);
    return [m, e];
  }, []);
  const panel = (proj: any, label: string, i: number) => {
    const path = geoPath(proj);
    const k = pop(frame, fps, i * 14);
    const glow = ease(frame, dur * 0.35, dur * 0.5, 0, 1);
    return (
      <div style={{ position: "relative", width: mapW, height: mapH + 20, background: "#fff", borderRadius: 36, boxShadow: shadow,
        overflow: "hidden", opacity: k, transform: `translateY(${(1 - k) * 50}px)` }}>
        <svg width={mapW} height={mapH + 20}>
          <path d={path({ type: "Sphere" }) || ""} fill="#e8f6fc" />
          {COUNTRIES.features.map((f: any, j: number) => {
            const hl = String(f.properties?.name || "").toLowerCase() === name;
            return (
              <path key={j} d={path(f) || ""} fill={hl ? theme.focus : theme.accent} fillOpacity={hl ? 0.5 + 0.5 * glow : 1}
                stroke={theme.ink} strokeWidth={hl ? 3 : 0.8} />
            );
          })}
        </svg>
        <div style={{ position: "absolute", top: 18, left: 22, background: theme.ink, color: "#fff", fontSize: 34, fontWeight: 800,
          padding: "8px 20px", borderRadius: 999 }}>{label}</div>
      </div>
    );
  };
  return (
    <div style={{ width: W, height: H, display: "flex", flexDirection: "column", justifyContent: "center", gap: 40 }}>
      {panel(merc, p.left_label || "Mercator", 0)}
      {panel(equal, p.right_label || "Equal-area", 1)}
    </div>
  );
};
