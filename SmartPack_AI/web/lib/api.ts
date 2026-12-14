export type Food = {
  food: string;
  category: string;
  state: "solid" | "liquid" | "carbonated";
  storage: "ambient" | "chilled" | "frozen";
  process: "none" | "hot_fill" | "retort";
  base_shelf_days: number;
  fat_pct: number;
  o2_sens: number;
  moisture_sens: number;
  light_sens: number;
  grease_sens: number;
  respiring: number;
  custom: boolean;
  [k: string]: unknown;
};

export type Material = {
  material: string;
  family: string;
  pack_format: string;
  otr: number;
  wvtr: number;
  price_usd_kg: number;
  recyclability: number;
  biodegradable: number;
  transparency: number;
  light_barrier: number;
  liquid_ok: number;
  pressure_ok: number;
  max_temp_c: number;
  custom: boolean;
  [k: string]: unknown;
};

export type Options = { foods: Food[]; materials: Material[]; budgets: Record<Budget, number> };
export type Budget = "low" | "medium" | "high";

export type Query = {
  food: string;
  temp: number;
  rh: number;
  target_days: number;
  budget: Budget;
  sustainability: number;
  transparent: boolean;
};

export type Result = {
  rank: number;
  material: string;
  format: string;
  score: number;
  topsis_score: number;
  topsis_rank: number;
  usable: boolean;
  shelf_days: number;
  cost: number;
  co2_g: number;
  eco: number;
  pros: string[];
  cons: string[];
  details: string[];
};

export type Recommendation = {
  results: Result[];
  target_days: number;
  budget_usd: number;
  ahp_weights: Record<string, number>;
  consistency_ratio: number;
  model_used: boolean;
};

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path, {
      ...init,
      headers: { "Content-Type": "application/json", ...init?.headers },
    });
  } catch {
    throw new Error("offline");
  }
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    if (res.status >= 500 && !body.detail) throw new Error("offline");
    throw new Error(typeof body.detail === "string" ? body.detail : "Something went wrong");
  }
  return body as T;
}

export const getOptions = () => call<Options>("/api/options");

export const getRecommendation = (q: Query, signal?: AbortSignal) =>
  call<Recommendation>("/api/recommend", { method: "POST", body: JSON.stringify(q), signal });

export const addItem = (kind: "foods" | "materials", name: string, like: string, values: object) =>
  call<{ ok: true; name: string }>(`/api/${kind}`, {
    method: "POST",
    body: JSON.stringify({ name, like, values }),
  });

export const removeItem = (kind: "foods" | "materials", name: string) =>
  call<{ ok: true }>(`/api/${kind}/${encodeURIComponent(name)}`, { method: "DELETE" });
