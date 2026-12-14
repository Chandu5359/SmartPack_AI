"use client";

import { useEffect, useState } from "react";
import Choice from "@/components/Choice";
import FoodPicker from "@/components/FoodPicker";
import Offline from "@/components/Offline";
import Results from "@/components/Results";
import {
  getOptions,
  getRecommendation,
  type Budget,
  type Options,
  type Query,
  type Recommendation,
} from "@/lib/api";
import { HUMIDITY, money, STORAGE, storageTemp } from "@/lib/labels";

export default function FinderPage() {
  const [opts, setOpts] = useState<Options | null>(null);
  const [q, setQ] = useState<Query | null>(null);
  const [rec, setRec] = useState<Recommendation | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getOptions()
      .then((o) => {
        setOpts(o);
        const first = o.foods.find((f) => f.food === "potato_chips") ?? o.foods[0];
        setQ({
          food: first.food,
          temp: storageTemp(first),
          rh: 60,
          target_days: Math.max(1, Math.round(first.base_shelf_days * 0.8)),
          budget: "medium",
          sustainability: 0.5,
          transparent: false,
        });
      })
      .catch((e: Error) => setError(e.message));
  }, []);

  // Re-rank shortly after any change; cancel requests that are out of date.
  useEffect(() => {
    if (!q) return;
    const ctrl = new AbortController();
    const t = setTimeout(() => {
      setBusy(true);
      getRecommendation(q, ctrl.signal)
        .then((r) => {
          setRec(r);
          setError(null);
        })
        .catch((e: Error) => !ctrl.signal.aborted && setError(e.message))
        .finally(() => !ctrl.signal.aborted && setBusy(false));
    }, 250);
    return () => {
      clearTimeout(t);
      ctrl.abort();
    };
  }, [q]);

  if (error === "offline") return <Offline />;
  if (!opts || !q) return <p className="loading">Loading…</p>;

  const set = (patch: Partial<Query>) => setQ({ ...q, ...patch });
  const chooseFood = (id: string) => {
    const f = opts.foods.find((x) => x.food === id)!;
    set({
      food: id,
      temp: storageTemp(f),
      target_days: Math.max(1, Math.round(f.base_shelf_days * 0.8)),
    });
  };
  const preset = STORAGE.find((s) => s.temp === q.temp)?.id ?? null;
  const b = opts.budgets;

  return (
    <div className="finder">
      <form className="controls" onSubmit={(e) => e.preventDefault()}>
        <section>
          <h2>What are you packing?</h2>
          <FoodPicker foods={opts.foods} value={q.food} onChange={chooseFood} />
        </section>

        <section>
          <h2>Where is it kept?</h2>
          <Choice
            label="Storage"
            options={STORAGE}
            value={preset}
            onChange={(id) => set({ temp: STORAGE.find((s) => s.id === id)!.temp })}
          />
          <label className="slider">
            <input
              type="range"
              min={-30}
              max={45}
              step={1}
              value={q.temp}
              onChange={(e) => set({ temp: Number(e.target.value) })}
              aria-label="Temperature"
            />
            <output>{q.temp}°C</output>
          </label>
        </section>

        <section>
          <h2>Air around it</h2>
          <Choice label="Humidity" options={HUMIDITY} value={q.rh} onChange={(rh) => set({ rh })} />
        </section>

        <section>
          <h2>Must stay fresh for</h2>
          <div className="stepper">
            <button
              type="button"
              aria-label="Fewer days"
              onClick={() => set({ target_days: Math.max(1, Math.round(q.target_days * 0.8)) })}
            >
              −
            </button>
            <input
              type="number"
              min={1}
              max={5000}
              value={q.target_days}
              onChange={(e) => {
                const n = Number(e.target.value);
                if (n >= 1 && n <= 5000) set({ target_days: n });
              }}
              aria-label="Days"
            />
            <span>days</span>
            <button
              type="button"
              aria-label="More days"
              onClick={() =>
                set({ target_days: Math.min(5000, Math.max(q.target_days + 1, Math.round(q.target_days * 1.25))) })
              }
            >
              +
            </button>
          </div>
        </section>

        <section>
          <h2>Budget per pack</h2>
          <Choice<Budget>
            label="Budget"
            options={[
              { id: "low", label: "Low", hint: `Up to ${money(b.low)}` },
              { id: "medium", label: "Medium", hint: `Up to ${money(b.medium)}` },
              { id: "high", label: "High", hint: `Up to ${money(b.high)}` },
            ]}
            value={q.budget}
            onChange={(budget) => set({ budget })}
          />
          <p className="hint">Up to {money(b[q.budget])} a pack</p>
        </section>

        <section>
          <h2>How green should it be?</h2>
          <label className="slider eco">
            <input
              type="range"
              min={0}
              max={1}
              step={0.05}
              value={q.sustainability}
              onChange={(e) => set({ sustainability: Number(e.target.value) })}
              aria-label="Eco-friendliness"
            />
          </label>
          <div className="slider-ends">
            <span>Not important</span>
            <span>Very important</span>
          </div>
        </section>

        <section>
          <label className="switch">
            <input
              type="checkbox"
              checked={q.transparent}
              onChange={(e) => set({ transparent: e.target.checked })}
            />
            <span className="switch-track" aria-hidden />
            Shoppers must see the food
          </label>
        </section>
      </form>

      <div className="results" aria-busy={busy} aria-live="polite">
        {error && <p className="error">{error}</p>}
        {rec && <Results rec={rec} />}
      </div>
    </div>
  );
}
