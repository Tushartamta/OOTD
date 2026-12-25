import { useCallback, useEffect, useRef, useState } from "react";
import CameraCapture from "./CameraCapture";
import { formalityLabel } from "./labels";
import WardrobeItemCard from "./WardrobeItemCard";
import {
  deleteItem,
  fetchItems,
  fetchToday,
  markWorn,
  sendFeedback,
  uploadItem,
} from "./api";
import type { OutfitRecommendation, WardrobeItem } from "./types";

type Tab = "today" | "wardrobe";

export default function App() {
  const [tab, setTab] = useState<Tab>("today");
  const [items, setItems] = useState<WardrobeItem[]>([]);
  const [formality, setFormality] = useState(3);
  const [recs, setRecs] = useState<OutfitRecommendation[]>([]);
  const [weatherLine, setWeatherLine] = useState<string>("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [cameraOpen, setCameraOpen] = useState(false);
  const galleryInputRef = useRef<HTMLInputElement>(null);

  const loadItems = useCallback(async () => {
    try {
      setItems(await fetchItems());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load wardrobe");
    }
  }, []);

  const loadToday = useCallback(async (occasionOverride?: number) => {
    const occasion = occasionOverride ?? formality;
    setLoading(true);
    setError(null);
    try {
      const data = await fetchToday(occasion);
      setRecs(data.recommendations);
      setWeatherLine(
        `${data.weather.temp_c.toFixed(0)}°C · ${data.weather.description}`,
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not get outfits");
      setRecs([]);
    } finally {
      setLoading(false);
    }
  }, [formality]);

  useEffect(() => {
    void loadItems();
  }, [loadItems]);

  useEffect(() => {
    if (tab !== "today") return;
    const handle = window.setTimeout(() => {
      void loadToday(formality);
    }, 450);
    return () => window.clearTimeout(handle);
  }, [tab, formality, loadToday]);

  async function onUpload(file: File | null) {
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      await uploadItem(file);
      await loadItems();
      if (tab === "today") await loadToday();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  }

  async function refreshWardrobeAndMaybeToday() {
    await loadItems();
    if (tab === "today") await loadToday();
  }

  return (
    <>
      <h1>Relish</h1>
      <p className="sub">What to wear from your own wardrobe</p>

      <nav className="tabs">
        <button
          type="button"
          className={tab === "today" ? "active" : ""}
          onClick={() => setTab("today")}
        >
          Today
        </button>
        <button
          type="button"
          className={tab === "wardrobe" ? "active" : ""}
          onClick={() => setTab("wardrobe")}
        >
          Wardrobe
        </button>
      </nav>

      {error && <p className="error">{error}</p>}

      {tab === "today" && (
        <section>
          <div className="card">
            <label htmlFor="formality">
              Today’s occasion: {formality}/5 — {formalityLabel(formality)}
            </label>
            <input
              id="formality"
              type="range"
              min={1}
              max={5}
              step={1}
              value={formality}
              onChange={(e) => setFormality(Number(e.target.value))}
            />
            <p className="sub occasion-hint">
              Outfits use items within ~2 levels (e.g. occasion Business fits
              formality 2–4). Adjust each piece under Wardrobe if tags look
              wrong.
            </p>
            {weatherLine && <p className="sub">{weatherLine}</p>}
            <button
              type="button"
              className="primary"
              disabled={loading}
              onClick={() => void loadToday(formality)}
            >
              {loading ? "Styling with AI…" : "Refresh outfits"}
            </button>
          </div>

          {recs.length === 0 && !loading && (
            <p className="sub">
              Add at least one top, bottom, and pair of shoes in Wardrobe (not in
              laundry).
            </p>
          )}

          {recs.map((rec) => (
            <div key={rec.outfit_key} className="card">
              <div className="score">Score {rec.score.toFixed(2)}</div>
              <p style={{ margin: "0.5rem 0" }}>{rec.reason}</p>
              {rec.pieces.map((p) => (
                <div key={p.id} className="row" style={{ marginTop: "0.5rem" }}>
                  {p.image_url ? (
                    <img className="thumb" src={p.image_url} alt={p.type} />
                  ) : (
                    <div className="thumb placeholder">{p.slot}</div>
                  )}
                  <div>
                    <strong>
                      {p.type} · {p.color}
                    </strong>
                    <div>
                      <span className="pill">{p.slot}</span>
                      <span className="pill subtle">
                        {formalityLabel(p.formality)}
                      </span>
                    </div>
                  </div>
                </div>
              ))}
              <div className="actions">
                <button
                  type="button"
                  className="ghost"
                  onClick={() => void sendFeedback(rec.outfit_key, true)}
                >
                  👍
                </button>
                <button
                  type="button"
                  className="ghost"
                  onClick={() => void sendFeedback(rec.outfit_key, false)}
                >
                  👎
                </button>
                <button
                  type="button"
                  className="ghost"
                  onClick={() => void markWorn(rec.outfit_key)}
                >
                  Wore this
                </button>
              </div>
            </div>
          ))}
        </section>
      )}

      {tab === "wardrobe" && (
        <section>
          <div className="card">
            <p className="sub" style={{ marginTop: 0 }}>
              Add a piece to your wardrobe
            </p>
            <button
              type="button"
              className="primary"
              disabled={uploading}
              onClick={() => setCameraOpen(true)}
            >
              {uploading ? "Tagging…" : "Take photo"}
            </button>
            <div className="actions" style={{ marginTop: "0.75rem" }}>
              <button
                type="button"
                className="ghost"
                style={{ flex: 1 }}
                disabled={uploading}
                onClick={() => galleryInputRef.current?.click()}
              >
                Choose from gallery
              </button>
            </div>
            <input
              ref={galleryInputRef}
              type="file"
              accept="image/*"
              hidden
              disabled={uploading}
              onChange={(e) => {
                void onUpload(e.target.files?.[0] ?? null);
                e.target.value = "";
              }}
            />
          </div>

          <CameraCapture
            open={cameraOpen}
            onClose={() => setCameraOpen(false)}
            onCapture={(file) => void onUpload(file)}
          />

          {items.map((item) => (
            <WardrobeItemCard
              key={item.id}
              item={item}
              onChanged={refreshWardrobeAndMaybeToday}
              onRemove={async () => {
                await deleteItem(item.id);
                await refreshWardrobeAndMaybeToday();
              }}
            />
          ))}
        </section>
      )}
    </>
  );
}