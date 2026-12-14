"use client";

import { useRef, useState } from "react";
import type { Food } from "@/lib/api";
import { foodIcon, foodName } from "@/lib/labels";

export default function FoodPicker({
  foods,
  value,
  onChange,
}: {
  foods: Food[];
  value: string;
  onChange: (id: string) => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [q, setQ] = useState("");

  const shown = foods.filter((f) => foodName(f.food).toLowerCase().includes(q.toLowerCase()));

  const pick = (id: string) => {
    onChange(id);
    dialog.current?.close();
  };

  return (
    <>
      <button type="button" className="food-current" onClick={() => dialog.current?.showModal()}>
        <span className="food-current-icon" aria-hidden>
          {foodIcon(value)}
        </span>
        <span className="food-current-name">{foodName(value)}</span>
        <span className="food-current-change">Change</span>
      </button>

      <dialog
        ref={dialog}
        className="picker"
        aria-label="Choose a food"
        onClose={() => setQ("")}
        onClick={(e) => e.target === dialog.current && dialog.current?.close()}
      >
        <div className="picker-head">
          <input
            autoFocus
            type="search"
            placeholder="Search foods"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && shown[0] && pick(shown[0].food)}
          />
          <button type="button" className="icon-btn" onClick={() => dialog.current?.close()} aria-label="Close">
            ✕
          </button>
        </div>
        <div className="picker-grid">
          {shown.map((f) => (
            <button
              key={f.food}
              type="button"
              className="food-tile"
              aria-pressed={f.food === value}
              onClick={() => pick(f.food)}
            >
              <span aria-hidden>{foodIcon(f.food)}</span>
              {foodName(f.food)}
            </button>
          ))}
          {shown.length === 0 && (
            <p className="muted">
              No match. <a href="/add">Add it yourself</a>
            </p>
          )}
        </div>
      </dialog>
    </>
  );
}
