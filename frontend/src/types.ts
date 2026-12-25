export type WardrobeItem = {
  id: number;
  image_url: string | null;
  type: string;
  slot: string;
  color: string;
  pattern: string;
  formality: number;
  warmth: number;
  in_laundry: boolean;
  notes: string | null;
  last_worn_at: string | null;
  created_at: string;
};

export type OutfitPiece = {
  id: number;
  slot: string;
  type: string;
  color: string;
  formality: number;
  image_url: string | null;
};

export type OutfitRecommendation = {
  outfit_key: string;
  score: number;
  reason: string;
  pieces: OutfitPiece[];
};

export type WeatherSummary = {
  temp_c: number;
  description: string;
  needed_warmth: number;
};

export type TodayResponse = {
  weather: WeatherSummary;
  recommendations: OutfitRecommendation[];
};