import { useEffect, useState } from "react";
import { updateItem } from "./api";
import { formalityLabel, SLOTS, warmthLabel } from "./labels";
import type { WardrobeItem } from "./types";

type Props = {
  item: WardrobeItem;
  onChanged: () => void | Promise<void>;
  onRemove: () => void | Promise<void>;
};

export default function WardrobeItemCard({ item, onChanged, onRemove }: Props) {
  const [formality, setFormality] = useState(item.formality);
  const [warmth, setWarmth] = useState(item.warmth);
  const [slot, setSlot] = useState(item.slot);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setFormality(item.formality);
    setWarmth(item.warmth);
    setSlot(item.slot);
  }, [item.formality, item.warmth, item.slot, item.in_laundry]);

  async function save(
    patch: Partial<
      Pick<WardrobeItem, "formality" | "warmth" | "slot" | "in_laundry">
    >,
  ) {
    setSaving(true);
    try {
      await updateItem(item.id, patch);
      await onChanged();
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="card">
      <div className="row">
        {item.image_url ? (
          <img className="thumb" src={item.image_url} alt={item.type} />
        ) : (
          <div className="thumb placeholder">—</div>
        )}
        <div style={{ flex: 1 }}>
          <strong>
            {item.type} · {item.color}
          </strong>
          <div>
            <span className="pill">{item.pattern}</span>
            {item.in_laundry && <span className="pill">laundry</span>}
            {saving && <span className="pill">saving…</span>}
          </div>
        </div>
      </div>

      <div className="item-field">
        <label htmlFor={`slot-${item.id}`}>Category (slot)</label>
        <select
          id={`slot-${item.id}`}
          value={slot}
          disabled={saving}
          onChange={(e) => {
            const v = e.target.value;
            setSlot(v);
            void save({ slot: v });
          }}
        >
          {SLOTS.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
      </div>

      <div className="item-field">
        <label htmlFor={`formality-${item.id}`}>
          Formality: {formality}/5 — {formalityLabel(formality)}
        </label>
        <input
          id={`formality-${item.id}`}
          type="range"
          min={1}
          max={5}
          step={1}
          value={formality}
          disabled={saving}
          onChange={(e) => setFormality(Number(e.target.value))}
          onMouseUp={(e) =>
            void save({
              formality: Number((e.target as HTMLInputElement).value),
            })
          }
          onTouchEnd={(e) =>
            void save({
              formality: Number((e.target as HTMLInputElement).value),
            })
          }
        />
      </div>

      <div className="item-field">
        <label htmlFor={`warmth-${item.id}`}>
          Warmth: {warmth}/5 — {warmthLabel(warmth)}
        </label>
        <input
          id={`warmth-${item.id}`}
          type="range"
          min={1}
          max={5}
          step={1}
          value={warmth}
          disabled={saving}
          onChange={(e) => setWarmth(Number(e.target.value))}
          onMouseUp={(e) =>
            void save({ warmth: Number((e.target as HTMLInputElement).value) })
          }
          onTouchEnd={(e) =>
            void save({ warmth: Number((e.target as HTMLInputElement).value) })
          }
        />
      </div>

      <p className="sub item-hint">
        Today matches outfits within ~2 formality levels of your occasion
        slider.
      </p>

      <div className="actions">
        <button
          type="button"
          className="ghost"
          disabled={saving}
          onClick={() => void save({ in_laundry: !item.in_laundry })}
        >
          {item.in_laundry ? "Mark clean" : "In laundry"}
        </button>
        <button
          type="button"
          className="ghost"
          disabled={saving}
          onClick={() => void onRemove()}
        >
          Remove
        </button>
      </div>
    </div>
  );
}