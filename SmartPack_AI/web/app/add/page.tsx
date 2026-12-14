"use client";

import { useEffect, useState } from "react";
import Choice from "@/components/Choice";
import Offline from "@/components/Offline";
import { addItem, getOptions, removeItem, type Food, type Material, type Options } from "@/lib/api";
import { foodIcon, foodName, LEVELS, levelOf, STORAGE } from "@/lib/labels";

type Kind = "foods" | "materials";

const YES_NO: { id: number; label: string }[] = [
  { id: 1, label: "Yes" },
  { id: 0, label: "No" },
];

export default function AddPage() {
  const [opts, setOpts] = useState<Options | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [kind, setKind] = useState<Kind>("foods");
  const [flash, setFlash] = useState<string | null>(null);

  const reload = () =>
    getOptions()
      .then(setOpts)
      .catch((e: Error) => setError(e.message));
  useEffect(() => {
    reload();
  }, []);

  if (error === "offline") return <Offline />;
  if (!opts) return <p className="loading">Loading…</p>;

  const mine = kind === "foods" ? opts.foods.filter((f) => f.custom) : opts.materials.filter((m) => m.custom);

  const remove = async (name: string) => {
    if (!confirm(`Remove “${name}”?`)) return;
    try {
      await removeItem(kind, name);
      setFlash(`Removed ${name}`);
      reload();
    } catch (e) {
      setFlash((e as Error).message);
    }
  };

  const saved = (name: string) => {
    setFlash(`Added ${name}. You can now pick it on Find packaging.`);
    reload();
  };

  return (
    <div className="add">
      <h1>Add your own</h1>
      <Choice<Kind>
        label="What to add"
        options={[
          { id: "foods", label: "Food", icon: "🍽️" },
          { id: "materials", label: "Packaging", icon: "📦" },
        ]}
        value={kind}
        onChange={(k) => {
          setKind(k);
          setFlash(null);
        }}
      />

      {flash && (
        <p className="flash" role="status">
          {flash}
        </p>
      )}

      <div className="add-grid">
        {kind === "foods" ? (
          <FoodForm key="f" foods={opts.foods} onSaved={saved} />
        ) : (
          <MaterialForm key="m" materials={opts.materials} onSaved={saved} />
        )}

        <aside className="mine">
          <h2>{kind === "foods" ? "Your foods" : "Your packaging"}</h2>
          {mine.length === 0 ? (
            <p className="muted">Nothing added yet.</p>
          ) : (
            <ul>
              {mine.map((m) => {
                const name = kind === "foods" ? (m as Food).food : (m as Material).material;
                return (
                  <li key={name}>
                    <span>{name}</span>
                    <button type="button" className="link-btn danger" onClick={() => remove(name)}>
                      Remove
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </aside>
      </div>
    </div>
  );
}

function useSave(kind: Kind, onSaved: (n: string) => void) {
  const [err, setErr] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const save = async (name: string, like: string, values: object) => {
    setSaving(true);
    setErr(null);
    try {
      const r = await addItem(kind, name.trim(), like, values);
      onSaved(r.name);
      return true;
    } catch (e) {
      setErr((e as Error).message === "offline" ? "Can't reach the SmartPack engine" : (e as Error).message);
      return false;
    } finally {
      setSaving(false);
    }
  };
  return { err, saving, save };
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="field">
      <span className="field-label">{label}</span>
      {children}
    </div>
  );
}

function Level({ label, value, onChange }: { label: string; value: number; onChange: (v: number) => void }) {
  return (
    <Field label={label}>
      <Choice
        label={label}
        options={LEVELS}
        value={levelOf(value)}
        onChange={(id) => onChange(LEVELS.find((l) => l.id === id)!.value)}
      />
    </Field>
  );
}

/* ---------------- Food ---------------- */

const FOOD_KEYS = ["state", "storage", "process", "base_shelf_days", "fat_pct", "o2_sens",
  "moisture_sens", "light_sens", "grease_sens", "respiring"] as const;
type FoodVals = Pick<Food, (typeof FOOD_KEYS)[number]>;
const pickFood = (f: Food) => Object.fromEntries(FOOD_KEYS.map((k) => [k, f[k]])) as FoodVals;

const FAT = { low: { fat_pct: 2, grease_sens: 0.1 }, medium: { fat_pct: 15, grease_sens: 0.5 }, high: { fat_pct: 40, grease_sens: 0.9 } };

function FoodForm({ foods, onSaved }: { foods: Food[]; onSaved: (n: string) => void }) {
  const builtIn = foods.filter((f) => !f.custom);
  const [like, setLike] = useState(builtIn[0].food);
  const [name, setName] = useState("");
  const [v, setV] = useState<FoodVals>(pickFood(builtIn[0]));
  const { err, saving, save } = useSave("foods", onSaved);
  const set = (p: Partial<FoodVals>) => setV({ ...v, ...p });

  const changeLike = (id: string) => {
    setLike(id);
    setV(pickFood(foods.find((f) => f.food === id)!));
  };

  return (
    <form
      className="add-form"
      onSubmit={async (e) => {
        e.preventDefault();
        if (await save(name, like, v)) setName("");
      }}
    >
      <Field label="Name">
        <input required minLength={2} maxLength={50} value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Mango pulp" />
      </Field>
      <Field label="Most like">
        <select value={like} onChange={(e) => changeLike(e.target.value)}>
          {foods.map((f) => (
            <option key={f.food} value={f.food}>
              {foodIcon(f.food)} {foodName(f.food)}
            </option>
          ))}
        </select>
      </Field>
      <p className="hint">We copy the details from this food. Change what’s different below.</p>

      <Field label="It is">
        <Choice
          label="It is"
          options={[
            { id: "solid", label: "Solid" },
            { id: "liquid", label: "Liquid" },
            { id: "carbonated", label: "Fizzy drink" },
          ]}
          value={v.state}
          onChange={(state) => set({ state })}
        />
      </Field>
      <Field label="Kept in">
        <Choice
          label="Kept in"
          options={STORAGE.map((s) => ({ id: s.id, label: s.label, icon: s.icon }))}
          value={v.storage}
          onChange={(storage) => set({ storage })}
        />
      </Field>
      <Field label="Normally stays fresh for">
        <div className="inline-num">
          <input
            type="number"
            min={1}
            max={3650}
            required
            value={v.base_shelf_days}
            onChange={(e) => set({ base_shelf_days: Number(e.target.value) })}
          />
          <span>days</span>
        </div>
      </Field>
      <Field label="Heated after packing?">
        <Choice
          label="Heated after packing"
          options={[
            { id: "none", label: "No" },
            { id: "hot_fill", label: "Filled hot" },
            { id: "retort", label: "Cooked in pack" },
          ]}
          value={v.process}
          onChange={(process) => set({ process })}
        />
      </Field>

      <h3>How easily does it spoil from…</h3>
      <Level label="Air" value={v.o2_sens} onChange={(o2_sens) => set({ o2_sens })} />
      <Level label="Moisture" value={v.moisture_sens} onChange={(moisture_sens) => set({ moisture_sens })} />
      <Level label="Light" value={v.light_sens} onChange={(light_sens) => set({ light_sens })} />
      <Level
        label="How fatty is it?"
        value={v.grease_sens}
        onChange={(g) => set(FAT[levelOf(g)])}
      />
      <Field label="Fresh fruit or veg?">
        <Choice label="Fresh produce" options={YES_NO} value={v.respiring} onChange={(respiring) => set({ respiring })} />
      </Field>

      {err && <p className="error">{err}</p>}
      <button type="submit" className="primary" disabled={saving}>
        {saving ? "Adding…" : "Add food"}
      </button>
    </form>
  );
}

/* ---------------- Packaging ---------------- */

const MAT_KEYS = ["otr", "wvtr", "price_usd_kg", "recyclability", "biodegradable", "transparency",
  "light_barrier", "liquid_ok", "pressure_ok", "max_temp_c"] as const;
type MatVals = Pick<Material, (typeof MAT_KEYS)[number]>;
const pickMat = (m: Material) => Object.fromEntries(MAT_KEYS.map((k) => [k, m[k]])) as MatVals;

const AIR = [
  { id: "weak", label: "Weak", value: 3000 },
  { id: "medium", label: "Medium", value: 100 },
  { id: "strong", label: "Strong", value: 1 },
] as const;
const airLevel = (otr: number) => (otr > 1000 ? "weak" : otr > 10 ? "medium" : "strong");
const WET = [
  { id: "weak", label: "Weak", value: 20 },
  { id: "medium", label: "Medium", value: 5 },
  { id: "strong", label: "Strong", value: 0.5 },
] as const;
const wetLevel = (wvtr: number) => (wvtr > 10 ? "weak" : wvtr > 1 ? "medium" : "strong");
const RECYCLE = [
  { id: "no", label: "No", value: 0.1 },
  { id: "partly", label: "Partly", value: 0.5 },
  { id: "yes", label: "Yes", value: 0.9 },
] as const;
const recycleLevel = (r: number) => (r < 0.3 ? "no" : r < 0.7 ? "partly" : "yes");

function MaterialForm({ materials, onSaved }: { materials: Material[]; onSaved: (n: string) => void }) {
  const builtIn = materials.filter((m) => !m.custom);
  const [like, setLike] = useState(builtIn[0].material);
  const [name, setName] = useState("");
  const [v, setV] = useState<MatVals>(pickMat(builtIn[0]));
  const { err, saving, save } = useSave("materials", onSaved);
  const set = (p: Partial<MatVals>) => setV({ ...v, ...p });

  const changeLike = (id: string) => {
    setLike(id);
    setV(pickMat(materials.find((m) => m.material === id)!));
  };

  return (
    <form
      className="add-form"
      onSubmit={async (e) => {
        e.preventDefault();
        if (await save(name, like, v)) setName("");
      }}
    >
      <Field label="Name">
        <input required minLength={2} maxLength={50} value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Kraft paper bag" />
      </Field>
      <Field label="Most like">
        <select value={like} onChange={(e) => changeLike(e.target.value)}>
          {materials.map((m) => (
            <option key={m.material} value={m.material}>
              {m.material}
            </option>
          ))}
        </select>
      </Field>
      <p className="hint">We copy the details from this packaging. Change what’s different below.</p>

      <Field label="Price per kg (US $)">
        <div className="inline-num">
          <input
            type="number"
            min={0.01}
            max={100}
            step={0.01}
            required
            value={v.price_usd_kg}
            onChange={(e) => set({ price_usd_kg: Number(e.target.value) })}
          />
        </div>
      </Field>
      <Field label="Keeps air out">
        <Choice label="Keeps air out" options={AIR} value={airLevel(v.otr)} onChange={(id) => set({ otr: AIR.find((a) => a.id === id)!.value })} />
      </Field>
      <Field label="Keeps moisture out">
        <Choice label="Keeps moisture out" options={WET} value={wetLevel(v.wvtr)} onChange={(id) => set({ wvtr: WET.find((a) => a.id === id)!.value })} />
      </Field>
      <Field label="Blocks light">
        <Choice label="Blocks light" options={YES_NO} value={v.light_barrier >= 0.5 ? 1 : 0} onChange={(x) => set({ light_barrier: x ? 0.95 : 0.1 })} />
      </Field>
      <Field label="See-through">
        <Choice label="See-through" options={YES_NO} value={v.transparency >= 0.5 ? 1 : 0} onChange={(x) => set({ transparency: x ? 0.9 : 0.05 })} />
      </Field>
      <Field label="Holds liquids">
        <Choice label="Holds liquids" options={YES_NO} value={v.liquid_ok} onChange={(liquid_ok) => set({ liquid_ok, pressure_ok: liquid_ok ? v.pressure_ok : 0 })} />
      </Field>
      {v.liquid_ok === 1 && (
        <Field label="Holds fizzy drinks">
          <Choice label="Holds fizzy drinks" options={YES_NO} value={v.pressure_ok} onChange={(pressure_ok) => set({ pressure_ok })} />
        </Field>
      )}
      <Field label="Hottest it can take (°C)">
        <div className="inline-num">
          <input
            type="number"
            min={-50}
            max={400}
            required
            value={v.max_temp_c}
            onChange={(e) => set({ max_temp_c: Number(e.target.value) })}
          />
        </div>
      </Field>
      <Field label="Recyclable">
        <Choice label="Recyclable" options={RECYCLE} value={recycleLevel(v.recyclability)} onChange={(id) => set({ recyclability: RECYCLE.find((r) => r.id === id)!.value })} />
      </Field>
      <Field label="Compostable">
        <Choice label="Compostable" options={YES_NO} value={v.biodegradable} onChange={(biodegradable) => set({ biodegradable })} />
      </Field>

      {err && <p className="error">{err}</p>}
      <button type="submit" className="primary" disabled={saving}>
        {saving ? "Adding…" : "Add packaging"}
      </button>
    </form>
  );
}
