import { useService, isFile, liveUrl } from './service';
import { useState } from 'react';
import { Waves, Ship, ArrowRight, Anchor, CircleAlert, ArrowLeftRight } from 'lucide-react';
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
const fields = [
  ['speed', 'Speed', 'kn', 14, 0.01, 100],
  ['fuel_consumption', 'Daily fuel', 'tons', 30, 0.01, 10000],
  ['fuel_price', 'Fuel per ton', '', 540, 0.01, 1e8],
  ['port_charges', 'Port charges', '', 25000, 0, 1e12],
  ['other_costs', 'Other costs', '', 0, 0, 1e12],
  ['freight_income', 'Freight income', '', 180000, 0, 1e12],
];
const extra = [
  ['manual_distance', 'Distance', 'nm', '', 0.01, 100000],
  ['manual_fuel_cost', 'Total fuel cost', '', '', 0.01, 1e12],
];
const defaults = Object.fromEntries([...fields, ...extra].map(([k, , , v]) => [k, v]));
const exampleRoutes = data;
function World({ start, end, via }) {
  const coords = [start, end].map((name) => (Object.hasOwn(ports, name) ? ports[name] : null));
  const arc =
    via && coords.every(Boolean)
      ? geoPath(proj)({ type: 'LineString', coordinates: [coords[0], ...via, coords[1]] })
      : null;
  return (
    <svg viewBox="0 0 800 330" role="img" aria-label={arc ? start + ' to ' + end : 'World map'}>
      <path d={path} fill="#327173" stroke="#45858a" strokeWidth=".55" />
      {arc && <path d={arc} fill="none" stroke="#9cffe3" strokeDasharray="6 4" strokeWidth="2.6" />}
      {coords.filter(Boolean).map((point, i) => {
        const [x, y] = proj(point);
        return (
          <g key={i}>
            <circle cx={x} cy={y} r="14" fill="#a4fff254" />
            <circle cx={x} cy={y} r="6" fill="#faffb0" stroke="#122e45" strokeWidth="2" />
          </g>
        );
      })}
    </svg>
  );
}
function Summary({ result, currency, valid }) {
  const cost = (x) =>
    x.toLocaleString('en-US', {
      style: 'currency',
      currency,
      maximumFractionDigits: 2,
      minimumFractionDigits: 0,
    });
  const d = result.data;
  if (!valid)
    return (
      <p>
        Check the voyage inputs. Speed, consumption, fuel price and any overrides must be positive.
        Use different ports.
      </p>
    );
  if (result.error)
    return (
      <div role="alert" className="between">
        <p>{result.error}</p>
        <button className="btn" onClick={result.retry}>
          Retry estimate
        </button>
      </div>
    );
  if (!d) return <p role="status">Calculating voyageâ€¦</p>;
  if (d.needs_manual_distance || d.needs_manual_fuel_cost)
    return <p role="alert">{d.banners.join(' ')}</p>;
  const loss = d.net_profit < 0;
  return (
    <>
      <div className="between">
        <div>
          <small>Estimated net profit</small>
          <h2 id="profit">{cost(d.net_profit)}</h2>
        </div>
        <span className={'tag ' + (loss ? 'loss' : '')}>
          {d.profit_percent == null ? 'Review' : d.profit_percent.toFixed(1) + '% return on cost'}
          {loss ? ' Â· Loss' : ''}
        </span>
      </div>
      <div className="grid stats">
        {[
          ['Duration', d.voyage_days.toFixed(2) + ' days'],
          ['Fuel cost', cost(d.total_fuel_cost)],
          ['Total expense', cost(d.total_expense)],
          ['Fuel used', d.total_fuel_used.toFixed(1) + ' t'],
          [
            'Fuel share',
            d.fuel_percent_of_expense == null ? 'â€”' : d.fuel_percent_of_expense.toFixed(1) + '%',
          ],
          [
            'Port share',
            d.port_percent_of_expense == null ? 'â€”' : d.port_percent_of_expense.toFixed(1) + '%',
          ],
        ].map(([k, v]) => (
          <div key={k}>
            <small>{k}</small>
            <b>{v}</b>
          </div>
        ))}
      </div>
      <div className="notes">
        <div className="flex">
          <b>Cost assessment</b>
          <span className={'tag ' + (loss ? 'loss' : '')}>{d.final_decision}</span>
        </div>
        {[...d.banners, ...d.warnings, ...d.suggestions].map((m) => (
          <small className="flex" key={m}>
            <CircleAlert size={14} />
            {m}
          </small>
        ))}
      </div>
    </>
  );
}
export default function App() {
  const routes = useService('/routes');
  const list = routes.data?.routes || exampleRoutes;
  const [route, pick] = useState('0'),
    [flip, reverse] = useState(false),
    [currency, unit] = useState('USD');
  const [custom, setPorts] = useState(['', '']);
  const [values, edit] = useState(defaults);
  const manual = route === 'custom';
  const selected = list[Number(route)] || list[0];
  const pair = manual ? custom : [selected.start_port, selected.end_port];
  const [start, end] = flip ? [...pair].reverse() : pair;
  const valid =
    start.trim() &&
    end.trim() &&
    start.trim().toLowerCase() !== end.trim().toLowerCase() &&
    [...fields, ...extra].every(([id, , , , min, max]) => {
      const value = values[id];
      return value === ''
        ? id.startsWith('manual_') && !(manual && id === 'manual_distance')
        : +value >= min && +value <= max;
    });
  const body = {
    start_port: start.trim(),
    end_port: end.trim(),
    currency,
    ...Object.fromEntries(Object.entries(values).map(([k, v]) => [k, v === '' ? null : Number(v)])),
  };
  const estimate = useService('/estimate', body, Boolean(valid), 300);
  const miles =
    estimate.data?.distance_nm ??
    (values.manual_distance
      ? Number(values.manual_distance)
      : manual
        ? null
        : selected.distance_nm);
  const reference = manual || values.manual_distance !== '' ? null : selected;
  const legs = reference ? (flip ? [...reference.legs_nm].reverse() : reference.legs_nm) : [];
  function field([id, label, suffix, , min, max]) {
    const optional = id.startsWith('manual_') && !(manual && id === 'manual_distance');
    return (
      <label key={id}>
        {label}
        <span>
          <input
            className="field"
            id={id === 'freight_income' ? 'income' : id}
            type="number"
            placeholder={optional ? 'Auto' : ''}
            min={min}
            max={max}
            step="any"
            required={!optional}
            value={values[id]}
            onChange={(e) => edit({ ...values, [id]: e.target.value })}
          />
          <small>{suffix || currency}</small>
        </span>
      </label>
    );
  }
  return (
    <>
      <div className="hero-title between">
        <div>
          <div className="eyebrow">Maritime operations</div>
          <h1>Voyage planner</h1>
        </div>
        <div className="tag">
          <Anchor size={16} />
          Scenario currency
          <select aria-label="Currency" value={currency} onChange={(e) => unit(e.target.value)}>
            {['USD', 'EUR', 'INR'].map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        </div>
      </div>
      <div className="grid planner">
        <section className="panel stack">
          <h2 className="flex">
            <Ship size={21} />
            Voyage inputs
          </h2>
          <div>
            <div className="between">
              <label htmlFor="route">Route</label>
              <button className="reverse flex" onClick={() => reverse(!flip)}>
                <ArrowLeftRight size={14} />
                Reverse
              </button>
            </div>
            <select
              className="field"
              id="route"
              value={route}
              onChange={(e) => {
                pick(e.target.value);
                reverse(false);
                edit({ ...values, manual_distance: '', manual_fuel_cost: '' });
              }}
            >
              {list.map(({ start_port: a, end_port: b }, i) => (
                <option key={i} value={i}>
                  {(flip ? [b, a] : [a, b]).join(' â†’ ')}
                </option>
              ))}
              <option value="custom">Custom route</option>
            </select>
          </div>
          {manual && (
            <div className="grid costs">
              {custom.map((p, i) => (
                <label key={i}>
                  {i === Number(flip) ? 'Start port' : 'End port'}
                  <input
                    type="text"
                    className="field"
                    maxLength={100}
                    value={p}
                    onChange={(e) => setPorts(custom.map((v, j) => (i === j ? e.target.value : v)))}
                  />
                </label>
              ))}
              {field(extra[0])}
            </div>
          )}
          <div className="grid costs">{fields.map(field)}</div>
          <details key={route}>
            <summary>Manual overrides</summary>
            <div className="grid costs">
              {!manual && field(extra[0])}
              {field(extra[1])}
            </div>
            <small>Leave blank to calculate. Changing route clears overrides.</small>
          </details>
          <small>
            Published distances and constant fuel burn. Currency changes the unit only. For cost
            comparisons only, never for navigation or safety decisions.
          </small>
          {routes.error && (
            <small>
              Showing saved routes.{' '}
              <button className="reverse" onClick={routes.retry}>
                Reload routes
              </button>
            </small>
          )}
        </section>
        <div className="stack">
          <div className="ocean">
            <div className="between">
              <b className="flex">
                {start || 'Origin'}
                <ArrowRight size={16} />
                {end || 'Destination'}
              </b>
              <span>{miles > 0 ? miles.toLocaleString('en-US') + ' nm' : 'Enter distance'}</span>
            </div>
            <World
              start={start}
              end={end}
              via={
                reference ? (flip ? [...reference.waypoints].reverse() : reference.waypoints) : null
              }
            />
            <div className="source">
              {reference ? (
                <>
                  <b>{flip ? reference.via.split(' · ').reverse().join(' · ') : reference.via}</b>
                  <span>
                    {legs.length > 1
                      ? legs.map((n) => n.toLocaleString('en-US')).join(' + ') + ' = '
                      : ''}
                    {miles.toLocaleString('en-US')} nm ·{' '}
                    {Math.round(miles * 1.852).toLocaleString('en-US')} km
                  </span>
                  <a href={reference.source_url} target="_blank" rel="noopener noreferrer">
                    {reference.source} ↗
                  </a>
                  <span>
                    Schematic route · Historical or modeled reference, no live vessel tracking
                  </span>
                </>
              ) : (
                <b>Manual distance · No published route used</b>
              )}
            </div>
          </div>
          <section className="panel" aria-live="polite" aria-busy={estimate.pending}>
            {isFile ? (
              <a className="btn" href={liveUrl}>
                Open the live planner â†—
              </a>
            ) : (
              <Summary valid={valid} result={estimate} currency={currency} />
            )}
          </section>
        </div>
      </div>
    </>
  );
}
