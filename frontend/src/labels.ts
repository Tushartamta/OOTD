/** 1 = most casual, 5 = most formal — must match outfit engine + tagger. */
export const FORMALITY_LABELS: Record<number, string> = {
  1: "Very casual",
  2: "Casual",
  3: "Smart casual",
  4: "Business",
  5: "Formal",
};

/** 1 = lightest, 5 = heaviest — weather matching. */
export const WARMTH_LABELS: Record<number, string> = {
  1: "Very light",
  2: "Light",
  3: "Mid-season",
  4: "Warm",
  5: "Heavy / winter",
};

export function formalityLabel(level: number): string {
  return FORMALITY_LABELS[level] ?? `Level ${level}`;
}

export function warmthLabel(level: number): string {
  return WARMTH_LABELS[level] ?? `Level ${level}`;
}

export const SLOTS = [
  "top",
  "bottom",
  "shoes",
  "outerwear",
  "accessory",
] as const;

export type Slot = (typeof SLOTS)[number];