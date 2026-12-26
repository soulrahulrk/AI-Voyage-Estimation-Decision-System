import { useState } from 'react';
import { Waves, Ship, ArrowRight, Anchor, CircleAlert } from 'lucide-react';
import { geoNaturalEarth1, geoPath } from 'd3-geo';
import { feature } from 'topojson-client';
import land from 'world-atlas/land-110m.json';
import data from './data.json';
export const brand = 'Voyage',
  Logo = Waves;
const ports = {
  Singapore: [104, 1],
  Shanghai: [121, 31],
  Mumbai: [73, 19],
  Rotterdam: [4.5, 52],
  'Los Angeles': [-118, 34],
  Seattle: [-122, 47],
  'New York': [-74, 41],
  Hamburg: [10, 54],
  Houston: [-95, 30],
  Antwerp: [4, 51],
  Tokyo: [140, 36],
  Vancouver: [-123, 49],
  Sydney: [151, -34],
  'Cape Town': [18, -34],
  Dubai: [55, 25],
  Santos: [-46, -24],
  Busan: [129, 35],
  'Long Beach': [-118, 34],
};
const shape = feature(land, land.objects.land);
const proj = geoNaturalEarth1().fitExtent(
  [
    [10, 0],
    [790, 365],
  ],
  shape
);
const path = geoPath(proj)(shape);
const dollars = (x) =>
  x.toLocaleString('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 });
const fields = [
  ['speed', 'Speed', 'kn', 14],
  ['tons', 'Daily fuel', 'tons', 30],
  ['price', 'Fuel per ton', 'USD', 540],
  ['fees', 'Port charges', 'USD', 25000],
  ['income', 'Freight income', 'USD', 180000],
];
export default function App() {
  const [route, pick] = useState(0),
    [values, edit] = useState(fields.map((f) => f[3]));
  const [name, miles] = data[route],
    [start, end] = name.split(' → '),
    [speed, tons, price, fees, income] = values.map(Number);
  const valid = values.every((v, i) => v !== '' && +v >= (i === 3 ? 0 : 0.01) && +v <= 1e8);
  const days = miles / (24 * speed),
    fuel = days * tons * price,
    cost = fuel + fees,
    profit = income - cost,
    pct = (profit * 100) / cost;
  const [a, b] = proj(ports[start]),
    [x, y] = proj(ports[end]);
  return (
    <>
      <div className="hero-title between">
        <div>
          <div className="eyebrow">Maritime operations</div>
          <h1>Voyage planner</h1>
        </div>
        <span className="tag">
          <Anchor size={16} />
          Illustrative routes · USD
        </span>
      </div>
      <div className="grid planner">
        <section className="panel stack">
          <h2 className="flex">
            <Ship size={21} />
            Voyage inputs
          </h2>
          <label>
            Route
            <select
              id="route"
              className="field"
              value={route}
              onChange={(e) => pick(+e.target.value)}
            >
              {data.map(([s], i) => (
                <option value={i} key={s}>
                  {s}
                </option>
              ))}
            </select>
          </label>
          <div className="grid costs">
            {fields.map(([id, label, unit], i) => (
              <label key={id}>
                {label}
                <span>
                  <input
                    className="field"
                    required
                    id={id}
                    type="number"
                    min={i === 3 ? 0 : 0.01}
                    max={100000000}
                    step="any"
                    value={values[i]}
                    onChange={(e) => edit(values.map((v, j) => (i === j ? e.target.value : v)))}
                  />
                  <small>{unit}</small>
                </span>
              </label>
            ))}
          </div>
          <small>
            Estimates use example distances and constant fuel consumption. The map shows port
            connections only.
          </small>
        </section>
        <div className="stack">
          <div className="ocean">
            <div className="between">
              <b className="flex">
                {start}
                <ArrowRight size={16} />
                {end}
              </b>
              <span>{miles.toLocaleString('en-US')} nm</span>
            </div>
            <svg viewBox="0 0 800 314" role="img" aria-label={name}>
              <path d={path} fill="#327173" stroke="#45858a" strokeWidth=".55" />
              <path
                d={
                  'M' +
                  a +
                  ' ' +
                  b +
                  ' Q' +
                  (a + x) / 2 +
                  ' ' +
                  Math.max(0, Math.min(b, y) - Math.abs(a - x) * 0.35 - 20) +
                  ' ' +
                  x +
                  ' ' +
                  y
                }
                fill="none"
                stroke="#9cffe3"
                strokeDasharray="6 4"
                strokeWidth="2.4"
              />
              {[
                [a, b],
                [x, y],
              ].map(([u, v], i) => (
                <g key={i}>
                  <circle cx={u} cy={v} r="14" fill="#a4fff254" />
                  <circle cx={u} cy={v} r="6" fill="#faffb0" stroke="#122e45" strokeWidth="2" />
                </g>
              ))}
            </svg>
          </div>
          <section className="panel" aria-live="polite">
            {valid ? (
              <>
                <div className="between">
                  <div>
                    <small>Estimated net profit</small>
                    <h2>{dollars(profit)}</h2>
                  </div>
                  <div className={'tag ' + (profit < 0 ? 'loss' : '')}>
                    {pct.toFixed(1)}% ·{' '}
                    {profit < 0 ? 'Loss' : pct < 5 ? 'Low' : pct < 15 ? 'Medium' : 'High'}
                  </div>
                </div>
                <div className="grid stats">
                  {[
                    ['Duration', days.toFixed(2) + ' days'],
                    ['Fuel cost', dollars(fuel)],
                    ['Total expense', dollars(cost)],
                  ].map(([k, v]) => (
                    <div key={k}>
                      <small>{k}</small>
                      <b>{v}</b>
                    </div>
                  ))}
                </div>
                <div className="notes">
                  {[
                    fuel / cost > 0.6 && 'Fuel exceeds 60% of expenses.',
                    fees / cost > 0.2 && 'Port charges exceed 20% of expenses.',
                    speed > 18 && 'High-speed fuel warning.',
                  ]
                    .filter(Boolean)
                    .map((m) => (
                      <small className="flex" key={m}>
                        <CircleAlert size={14} />
                        {m}
                      </small>
                    ))}
                </div>
              </>
            ) : (
              <p>Enter positive values up to 100 million. Port charges may be zero.</p>
            )}
          </section>
        </div>
      </div>
    </>
  );
}
