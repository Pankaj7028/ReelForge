import type React from "react";
import type { ComponentProps } from "../types";
import { BigText, Cards, Compare, Counter, HookTitle, IconCard, ImageScene, Steps, Timeline } from "./basic";
import { Globe, MapCompare } from "./maps";
import { Gauge, Orbit, Particles, Waves } from "./science";

export const COMPONENTS: Record<string, React.FC<ComponentProps>> = {
  HookTitle,
  BigText,
  IconCard,
  Image: ImageScene,
  Steps,
  Compare,
  Counter,
  Cards,
  Timeline,
  Particles,
  Gauge,
  Waves,
  Orbit,
  Globe,
  MapCompare,
};
