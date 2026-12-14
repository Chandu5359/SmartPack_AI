"use client";

import { useState } from "react";
import type { Recommendation, Result } from "@/lib/api";
import { days, money } from "@/lib/labels";

function Facts({ r, target, budget }: { r: Result; target: number; budget: number }) {
  return (
    <ul className="facts">
      <li data-ok={r.shelf_days >= target}>
        <span aria-hidden>🗓️</span>
        Fresh for <b>{days(r.shelf_days)} days</b>
      </li>
      <li data-ok={r.cost <= budget}>
        <span aria-hidden>💰</span>
        <b>{money(r.cost)}</b> a pack
      </li>
      <li data-ok={r.eco >= 5}>
        <span aria-hidden>🌱</span>
        Eco <b>{Math.round(r.eco)}/10</b>
      </li>
    </ul>
  );
}

function Tags({ r }: { r: Result }) {
  return (
    <ul className="tags">
      {r.pros.map((p) => (
        <li key={p} className="pro">
          {p}
        </li>
      ))}
      {r.cons.map((c) => (
        <li key={c} className="con">
          {c}
        </li>
      ))}
    </ul>
  );
}

function FreshnessChart({ items, target }: { items: Result[]; target: number }) {
  const scale = Math.max(target, ...items.map((r) => r.shelf_days)) * 1.12;
  const pct = (d: number) => `${Math.min(100, (d / scale) * 100)}%`;
  return (
    <figure className="fresh">
      <figcaption>How long the food stays fresh</figcaption>
      <div className="fresh-rows">
        <div className="fresh-row fresh-head" aria-hidden>
          <span />
          <span className="fresh-track-bare">
            <span className="fresh-goal" style={{ left: pct(target) }}>
              Your goal: {Math.round(target)} days
            </span>
          </span>
          <span />
        </div>
        {items.map((r) => (
          <div key={r.material} className="fresh-row">
            <span className="fresh-name" title={r.material}>{r.material}</span>
            <span className="fresh-track">
              <span
                className="fresh-bar"
                data-ok={r.shelf_days >= target}
                style={{ width: pct(r.shelf_days) }}
              />
              <span className="fresh-goal-line" style={{ left: pct(target) }} />
            </span>
            <span className="fresh-days">{days(r.shelf_days)}</span>
          </div>
        ))}
      </div>
    </figure>
  );
}

function OptionRow({ r, target, budget }: { r: Result; target: number; budget: number }) {
  return (
    <details className="option">
      <summary>
        <span className="option-rank">{r.rank}</span>
        <span className="option-name">
          {r.material}
          <small>{r.format}</small>
        </span>
        <span className="option-verdict" data-ok={r.cons.length === 0}>
          {r.cons[0] ?? "Good fit"}
        </span>
      </summary>
      <div className="option-body">
        <Facts r={r} target={target} budget={budget} />
        <Tags r={r} />
      </div>
    </details>
  );
}

export default function Results({ rec }: { rec: Recommendation }) {
  const [showAll, setShowAll] = useState(false);
  const [expert, setExpert] = useState(false);
  const usable = rec.results.filter((r) => r.usable);
  const unusable = rec.results.filter((r) => !r.usable);
  const [best, ...rest] = usable;
  const { target_days: target, budget_usd: budget } = rec;

  if (!best) {
    return (
      <div className="empty">
        <h2>No packaging works for this</h2>
        <p>Try a colder place, fewer days, or turn off “Shoppers must see the food”.</p>
      </div>
    );
  }

  const others = showAll ? rest : rest.slice(0, 4);

  return (
    <>
      <article className="sticker" key={best.material}>
        <p className="sticker-kicker">Best pick</p>
        <h1>{best.material}</h1>
        <p className="sticker-format">{best.format}</p>
        <Facts r={best} target={target} budget={budget} />
        <Tags r={best} />
      </article>

      <FreshnessChart items={usable.slice(0, 5)} target={target} />

      {rest.length > 0 && (
        <section className="others">
          <h2>Other options</h2>
          {others.map((r) => (
            <OptionRow key={r.material} r={r} target={target} budget={budget} />
          ))}
          {rest.length > 4 && (
            <button type="button" className="link-btn" onClick={() => setShowAll(!showAll)}>
              {showAll ? "Show fewer" : `Show all ${rest.length}`}
            </button>
          )}
        </section>
      )}

      {unusable.length > 0 && (
        <details className="wont">
          <summary>Won’t work ({unusable.length})</summary>
          <ul>
            {unusable.map((r) => (
              <li key={r.material}>
                <span>{r.material}</span>
                <span className="con-text">{r.cons[0]}</span>
              </li>
            ))}
          </ul>
        </details>
      )}

      <button type="button" className="link-btn expert-toggle" onClick={() => setExpert(!expert)}>
        {expert ? "Hide expert view" : "Expert view"}
      </button>
      {expert && <Expert rec={rec} />}
    </>
  );
}

function Expert({ rec }: { rec: Recommendation }) {
  const w = rec.ahp_weights;
  return (
    <section className="expert">
      <p>
        AI ranking ({rec.model_used ? "gradient-boosting model" : "rule engine"}) compared with
        AHP-TOPSIS. AHP weights: shelf life {w["Shelf-life fit"].toFixed(2)}, cost{" "}
        {w["Cost"].toFixed(2)}, sustainability {w["Sustainability"].toFixed(2)}. Consistency
        ratio {rec.consistency_ratio.toFixed(3)}.
      </p>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>AI rank</th>
              <th>Material</th>
              <th>AI score</th>
              <th>TOPSIS rank</th>
              <th>TOPSIS score</th>
              <th>CO₂ g/pack</th>
            </tr>
          </thead>
          <tbody>
            {rec.results.map((r) => (
              <tr key={r.material}>
                <td>{r.rank}</td>
                <td>{r.material}</td>
                <td>{r.score.toFixed(3)}</td>
                <td>{r.topsis_rank}</td>
                <td>{r.topsis_score.toFixed(3)}</td>
                <td>{r.co2_g}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h3>Why the top 3</h3>
      {rec.results.slice(0, 3).map((r) => (
        <div key={r.material}>
          <h4>{r.material}</h4>
          <ul>
            {r.details.map((d) => (
              <li key={d}>{d}</li>
            ))}
          </ul>
        </div>
      ))}
    </section>
  );
}
