import type { TodayResponse, WardrobeItem } from "./types";

const API = "/api";

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || res.statusText);
  }
  return res.json() as Promise<T>;
}

export async function fetchItems(): Promise<WardrobeItem[]> {
  return json(await fetch(`${API}/items`));
}

export async function uploadItem(file: File): Promise<WardrobeItem> {
  const form = new FormData();
  form.append("file", file);
  return json(
    await fetch(`${API}/items/upload`, { method: "POST", body: form }),
  );
}

export async function updateItem(
  id: number,
  patch: Partial<
    Pick<
      WardrobeItem,
      | "type"
      | "slot"
      | "color"
      | "pattern"
      | "formality"
      | "warmth"
      | "in_laundry"
      | "notes"
    >
  >,
): Promise<WardrobeItem> {
  return json(
    await fetch(`${API}/items/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(patch),
    }),
  );
}

export async function deleteItem(id: number): Promise<void> {
  const res = await fetch(`${API}/items/${id}`, { method: "DELETE" });
  if (!res.ok) throw new Error(await res.text());
}

export async function fetchToday(
  occasionFormality: number,
): Promise<TodayResponse> {
  return json(
    await fetch(`${API}/outfits/today`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ occasion_formality: occasionFormality }),
    }),
  );
}

export async function sendFeedback(
  outfitKey: string,
  liked: boolean,
): Promise<void> {
  const res = await fetch(`${API}/outfits/feedback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ outfit_key: outfitKey, liked }),
  });
  if (!res.ok) throw new Error(await res.text());
}

export async function markWorn(outfitKey: string): Promise<void> {
  const res = await fetch(
    `${API}/outfits/wear/${encodeURIComponent(outfitKey)}`,
    { method: "POST" },
  );
  if (!res.ok) throw new Error(await res.text());
}