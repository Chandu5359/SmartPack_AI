import type { Food } from "./api";

const FOOD_ICON: Record<string, string> = {
  potato_chips: "🥔", roasted_nuts: "🥜", biscuits: "🍪", bread: "🍞",
  breakfast_cereal: "🥣", rice: "🍚", roasted_coffee: "☕", tea_leaves: "🍵",
  spices_ground: "🌶️", milk_powder: "🍼", fresh_milk: "🥛", yogurt: "🥄",
  hard_cheese: "🧀", butter: "🧈", fresh_meat: "🥩", processed_meat: "🥓",
  fish_fillet: "🐟", ready_meal_chilled: "🍱", ready_meal_retort: "🥫",
  frozen_vegetables: "🥦", frozen_meat: "🍖", ice_cream: "🍨", leafy_greens: "🥬",
  cut_fruits: "🍉", tomatoes: "🍅", fruit_juice: "🧃", soft_drink: "🥤",
  mineral_water: "💧", beer: "🍺", edible_oil: "🫒", peanut_butter: "🫙",
  jam: "🍓", tomato_ketchup: "🍟", chocolate: "🍫",
};

export const foodIcon = (id: string) => FOOD_ICON[id] ?? "🍽️";

export const foodName = (id: string) => {
  const s = id.replace(/_/g, " ");
  return s.charAt(0).toUpperCase() + s.slice(1);
};

export const STORAGE = [
  { id: "ambient", label: "Room", icon: "🏠", temp: 25 },
  { id: "chilled", label: "Fridge", icon: "❄️", temp: 4 },
  { id: "frozen", label: "Freezer", icon: "🧊", temp: -18 },
] as const;

export const storageTemp = (f: Food) => STORAGE.find((s) => s.id === f.storage)?.temp ?? 25;

export const HUMIDITY = [
  { id: 40, label: "Dry" },
  { id: 60, label: "Normal" },
  { id: 85, label: "Humid" },
] as const;

export const money = (usd: number) =>
  usd < 0.1 ? `${(usd * 100).toFixed(1)}¢` : `$${usd.toFixed(2)}`;

export const days = (d: number) => (d < 10 ? d.toFixed(1) : Math.round(d).toString());

/** Low / Medium / High picker that stores a 0..1 value. */
export const LEVELS = [
  { id: "low", label: "Low", value: 0.2 },
  { id: "medium", label: "Medium", value: 0.5 },
  { id: "high", label: "High", value: 0.9 },
] as const;
export const levelOf = (v: number) => (v < 0.35 ? "low" : v < 0.7 ? "medium" : "high");
